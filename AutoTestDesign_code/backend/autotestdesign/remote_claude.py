from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import re
import shlex
import subprocess
import tempfile
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_CODE_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rb", ".php", ".md", ".txt"}
DEFAULT_REMOTE_SKILLS_DIR = ".claude/skills"
DEFAULT_LOCAL_SKILLS_ROOT = Path(__file__).resolve().parents[1] / "project_skills"
DEFAULT_REMOTE_PROJECTS_DIR = "workspace-projects"
DEFAULT_LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
DEFAULT_REQUIRED_SKILL_IDS = [
    "requirement-analysis",
    "risk-prioritization",
    "black-box-test-design",
    "white-box-state-modeling",
    "oracle-generation",
    "suite-optimization",
]
JSON_OUTPUT_START = "AUTOTESTDESIGN_JSON_START"
JSON_OUTPUT_END = "AUTOTESTDESIGN_JSON_END"

_deployed_skills_cache: dict[str, str] = {}


def _skill_content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@dataclass
class RemoteClaudeConfig:
    enabled: bool = False
    host: str = ""
    user: str = "root"
    password: str = ""
    model: str = "deepseek-v4-flash"
    remote_workdir: str = "~"
    max_turns: int = 4
    timeout_seconds: int = 600
    remote_skills_dir: str = DEFAULT_REMOTE_SKILLS_DIR
    remote_projects_dir: str = DEFAULT_REMOTE_PROJECTS_DIR
    local_skills_root: str = str(DEFAULT_LOCAL_SKILLS_ROOT)
    log_dir: str = str(DEFAULT_LOG_DIR)
    required_skill_ids: list[str] = field(default_factory=lambda: list(DEFAULT_REQUIRED_SKILL_IDS))

    def is_configured(self) -> bool:
        return self.enabled and bool(self.host and self.user and self.password and self.model)


def _log_prompt_result(
    config: RemoteClaudeConfig,
    prompt: str,
    raw_output: str,
    success: bool,
    exit_code: int,
    error_message: str = "",
) -> None:
    log_dir = Path(config.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "prompt_results.jsonl"
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "success": success,
        "exit_code": exit_code,
        "prompt_head": prompt[:500],
        "prompt_len": len(prompt),
        "raw_output": raw_output,
    }
    if error_message:
        entry["error"] = error_message
    with open(log_file, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_remote_prompt(prompt: str, config: RemoteClaudeConfig, skill_ids: list[str] | None = None) -> str:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    final_prompt = build_prompt_with_skills(prompt, skill_ids or [])
    prompt_b64 = base64.b64encode(final_prompt.encode("utf-8")).decode("ascii")
    remote_command = _build_remote_command(prompt_b64, config)
    completed = _run_expect_process(config, "ssh", ["-o", "StrictHostKeyChecking=no", f"{config.user}@{config.host}", remote_command])
    raw_output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
    cleaned = cleanup_terminal_output(raw_output)
    if completed.returncode != 0:
        _log_prompt_result(config, final_prompt, raw_output, success=False, exit_code=completed.returncode, error_message=cleaned)
        raise RuntimeError(cleaned or f"Remote Claude Code command failed with code {completed.returncode}.")
    _log_prompt_result(config, final_prompt, raw_output, success=True, exit_code=0)
    return cleaned


def ensure_remote_skills(config: RemoteClaudeConfig, skill_ids: list[str] | None = None) -> list[dict[str, str]]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    selected_ids = _normalize_skill_ids(skill_ids or config.required_skill_ids)
    local_skills = {skill["skill_id"]: skill for skill in list_local_skills(config.local_skills_root)}
    missing = [skill_id for skill_id in selected_ids if skill_id not in local_skills]
    if missing:
        raise RuntimeError(f"Local Claude Code skills not found: {', '.join(missing)}")

    remote_skills_root = _resolve_remote_skills_dir(config)
    remote_skills_root_expr = _shell_path_expr(remote_skills_root)
    _run_remote_shell(
        config,
        " && ".join(
            [
                f"mkdir -p {remote_skills_root_expr}",
                f"mkdir -p {shlex.quote('/tmp/autotestdesign-skills')}",
            ]
        ),
    )

    deployed: list[dict[str, str]] = []
    for skill_id in selected_ids:
        skill = local_skills[skill_id]
        content_hash = _skill_content_hash(skill["content"])
        if _deployed_skills_cache.get(skill_id) == content_hash:
            remote_file = f"{remote_skills_root}/{skill_id}/SKILL.md"
            deployed.append({"skill_id": skill_id, "remote_path": remote_file, "cached": True})
            continue

        remote_dir = f"{remote_skills_root}/{skill_id}"
        remote_file = f"{remote_dir}/SKILL.md"
        remote_dir_expr = _shell_path_expr(remote_dir)
        remote_file_expr = _shell_path_expr(remote_file)
        content_b64 = base64.b64encode(skill["content"].encode("utf-8")).decode("ascii")
        command = " && ".join(
            [
                f"mkdir -p {remote_dir_expr}",
                f"CONTENT_B64={shlex.quote(content_b64)}",
                f"printf %s \"$CONTENT_B64\" | base64 -d > {remote_file_expr}",
            ]
        )
        _run_remote_shell(config, command)
        _deployed_skills_cache[skill_id] = content_hash
        deployed.append({"skill_id": skill_id, "remote_path": remote_file})
    return deployed


def deploy_local_project(config: RemoteClaudeConfig, local_project_path: str | Path) -> dict[str, str]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    project_info = resolve_local_project_path(local_project_path)
    remote_projects_dir = _resolve_remote_projects_dir(config)
    remote_project_dir = f"{remote_projects_dir}/{project_info['name']}"
    remote_projects_dir_expr = _shell_path_expr(remote_projects_dir)
    remote_project_dir_expr = _shell_path_expr(remote_project_dir)
    remote_archive = f"/tmp/autotestdesign-project-{project_info['name']}.tar.gz"

    archive_path = Path(tempfile.gettempdir()) / f"{project_info['name']}.autotestdesign.tar.gz"
    if archive_path.exists():
        archive_path.unlink()
    try:
        create_project_tarball(project_info["parent_dir"], project_info["name"], archive_path)
        _run_remote_shell(config, f"mkdir -p {remote_projects_dir_expr}")
        completed = _run_expect_process(
            config,
            "scp",
            [
                "-o",
                "StrictHostKeyChecking=no",
                str(archive_path),
                f"{config.user}@{config.host}:{remote_archive}",
            ],
        )
        raw_output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
        cleaned = cleanup_terminal_output(raw_output)
        if completed.returncode != 0:
            raise RuntimeError(cleaned or f"远端项目上传失败，返回码 {completed.returncode}。")
        _run_remote_shell(
            config,
            " && ".join(
                [
                    f"mkdir -p {remote_projects_dir_expr}",
                    f"rm -rf {remote_project_dir_expr}",
                    f"tar -xzf {shlex.quote(remote_archive)} -C {remote_projects_dir_expr}",
                    f"rm -f {shlex.quote(remote_archive)}",
                    f"test -d {remote_project_dir_expr}",
                ]
            ),
        )
    finally:
        if archive_path.exists():
            archive_path.unlink()

    return {
        "local_project_path": str(project_info["full_path"]),
        "project_name": str(project_info["name"]),
        "remote_project_dir": remote_project_dir,
        "remote_projects_dir": remote_projects_dir,
    }


def clone_github_project(config: RemoteClaudeConfig, repo_url: str) -> dict[str, str]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    normalized_url = str(repo_url).strip()
    if not normalized_url:
        raise RuntimeError("GitHub 仓库地址不能为空。")
    project_name = _repo_name_from_url(normalized_url)
    if not project_name:
        raise RuntimeError("无法从 GitHub 地址解析项目名。")

    remote_projects_dir = _resolve_remote_projects_dir(config)
    remote_project_dir = f"{remote_projects_dir}/{project_name}"
    remote_projects_dir_expr = _shell_path_expr(remote_projects_dir)
    remote_project_dir_expr = _shell_path_expr(remote_project_dir)
    _run_remote_shell(
        config,
        " && ".join(
            [
                f"mkdir -p {remote_projects_dir_expr}",
                f"rm -rf {remote_project_dir_expr}",
                f"git clone --depth 1 {shlex.quote(normalized_url)} {remote_project_dir_expr}",
                f"test -d {remote_project_dir_expr}",
            ]
        ),
    )
    return {
        "repo_url": normalized_url,
        "project_name": project_name,
        "remote_project_dir": remote_project_dir,
        "remote_projects_dir": remote_projects_dir,
    }


def list_remote_projects(config: RemoteClaudeConfig) -> list[dict[str, str]]:
    if not config.is_configured():
        raise RuntimeError("Remote Claude Code is not fully configured.")

    remote_projects_dir = _resolve_remote_projects_dir(config)
    remote_projects_dir_expr = _shell_path_expr(remote_projects_dir)
    output = _run_remote_shell(
        config,
        " && ".join(
            [
                f"mkdir -p {remote_projects_dir_expr}",
                f"find {remote_projects_dir_expr} -mindepth 1 -maxdepth 1 -type d | sort",
            ]
        ),
    )

    projects: list[dict[str, str]] = []
    for line in output.splitlines():
        remote_project_dir = line.strip()
        if not remote_project_dir:
            continue
        projects.append(
            {
                "project_name": Path(remote_project_dir).name,
                "remote_project_dir": remote_project_dir,
                "remote_projects_dir": remote_projects_dir,
            }
        )
    return projects


def ask_current_workspace_via_claude(config: RemoteClaudeConfig, remote_project_dir: str) -> str:
    runtime_config = replace(config, remote_workdir=remote_project_dir)
    prompt = (
        "请只回答你当前所在的工作区路径，不要附加解释、标题、代码块或多余文字。"
        "如果你能访问当前工作目录，请返回该目录路径。"
    )
    return run_remote_prompt(prompt, runtime_config, skill_ids=[])


def list_local_skills(skills_root: str | Path = DEFAULT_LOCAL_SKILLS_ROOT) -> list[dict[str, str]]:
    root = Path(skills_root)
    if not root.exists():
        return []

    skills: list[dict[str, str]] = []
    for skill_file in sorted(root.glob("*/SKILL.md")):
        content = skill_file.read_text(encoding="utf-8")
        metadata = _read_frontmatter(content)
        skill_id = metadata.get("name") or skill_file.parent.name
        skills.append(
            {
                "skill_id": skill_id,
                "description": metadata.get("description", ""),
                "content": content,
                "path": str(skill_file),
            }
        )
    return skills


def build_prompt_with_skills(prompt: str, skill_ids: list[str]) -> str:
    normalized = _normalize_skill_ids(skill_ids)
    if not normalized:
        return prompt
    skill_list = "\n".join(f"- {skill_id}" for skill_id in normalized)
    return "\n".join(
        [
            "You are an AutoTestDesign pipeline agent. Your task is defined by the Claude Code skill(s) loaded from .claude/skills/ in this workspace:",
            skill_list,
            "",
            "INSTRUCTIONS:",
            "- Read and follow the skill's SKILL.md as your binding specification — it defines the goal, extraction rules, field schemas, quality checks, and output contract.",
            "- The JSON payload below contains the input data for this task. Apply the skill's rules to this data.",
            "- Do NOT invent behavior, fields, or data not supported by the input or the skill spec.",
            "- Preserve designer-reviewed IDs and edits as authoritative.",
            "- Keep IDs stable and include the traceability fields required by the active skill schema.",
            "- You may inspect files and use tools when the skill or task requires it.",
            "- Do not write the final answer to a file and do not ask for approval to write the final answer.",
            "- Print the final result to stdout only.",
            "- The final response must contain exactly one JSON object matching the skill's Output Contract.",
            f"- Wrap the final JSON object between {JSON_OUTPUT_START} and {JSON_OUTPUT_END}.",
            "- Do not put markdown fences, prose, logs, or explanations between those markers.",
            "",
            "INPUT DATA:",
            prompt,
        ]
    )


def collect_code_context(
    target_code_path: str | Path,
    max_files: int = 10,
    max_chars_per_file: int = 5000,
    max_total_chars: int = 18000,
) -> str:
    target = Path(target_code_path)
    if not target.exists():
        return f"[Code path not found: {target}]"

    files: list[Path]
    if target.is_file():
        files = [target]
    else:
        discovered = sorted(
            path
            for path in target.rglob("*")
            if path.is_file()
            and path.suffix.lower() in DEFAULT_CODE_EXTENSIONS
            and ".venv" not in path.parts
            and "__pycache__" not in path.parts
            and ".git" not in path.parts
        )
        files = discovered[:max_files]

    parts: list[str] = []
    used = 0
    for file_path in files:
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = file_path.read_text(encoding="utf-8", errors="replace")
        excerpt = text[:max_chars_per_file]
        block = f"\n### FILE: {file_path}\n```text\n{excerpt}\n```\n"
        if used + len(block) > max_total_chars and parts:
            break
        parts.append(block)
        used += len(block)

    if not parts:
        return f"[No readable source files found under: {target}]"
    return "".join(parts)


def _sanitize_json_control_chars(json_text: str) -> str:
    """Replace raw (unescaped) control characters inside JSON string values
    with their JSON escape sequences.

    LLMs occasionally emit literal newlines, tabs, carriage returns, or other
    ASCII control characters inside JSON strings without the required ``\\``
    escaping, which causes ``json.loads`` to fail.  This function walks the
    text character-by-character, tracking whether we are inside a JSON string
    literal, and replaces any raw control character found there with its
    backslash escape form.
    """
    result: list[str] = []
    i = 0
    in_string = False
    escape_next = False

    while i < len(json_text):
        ch = json_text[i]

        if escape_next:
            result.append(ch)
            escape_next = False
        elif ch == "\\" and in_string:
            result.append(ch)
            escape_next = True
        elif ch == '"':
            in_string = not in_string
            result.append(ch)
        elif in_string:
            if ch == "\n":
                result.append("\\n")
            elif ch == "\r":
                result.append("\\r")
            elif ch == "\t":
                result.append("\\t")
            elif ch == "\b":
                result.append("\\b")
            elif ch == "\f":
                result.append("\\f")
            elif "\x00" <= ch <= "\x1f":
                result.append(f"\\u{ord(ch):04x}")
            else:
                result.append(ch)
        else:
            result.append(ch)

        i += 1

    return "".join(result)


def _try_parse_json_payload(text: str) -> dict[str, Any] | None:
    """Attempt ``json.loads`` on *text*; if it fails with a control-character
    error, sanitize and retry once.  Returns the parsed ``dict`` or ``None``.
    """
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass

    # Retry after sanitizing control characters inside JSON strings
    sanitized = _sanitize_json_control_chars(text)
    if sanitized == text:
        return None
    try:
        payload = json.loads(sanitized)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass

    return None


def extract_json_payload(text: str) -> dict[str, Any]:
    """Extract a JSON object from model response text.

    Extraction strategies (tried in order):

    1. AutoTestDesign markers (``AUTOTESTDESIGN_JSON_START`` /
       ``AUTOTESTDESIGN_JSON_END``)
    2. Fenced code block (`` ```json ... ``` ``)
    3. Parse entire text as JSON directly
    4. Scan for ``{`` and ``raw_decode``

    Control-character sanitisation is applied transparently so that
    LLM-emitted raw newlines / tabs inside string values do not cause a
    hard failure.
    """
    decoder = json.JSONDecoder()
    stripped = text.strip()

    # Strategy 0: AutoTestDesign markers
    marker_pattern = rf"{re.escape(JSON_OUTPUT_START)}\s*(.*?)\s*{re.escape(JSON_OUTPUT_END)}"
    marker_match = re.search(marker_pattern, stripped, flags=re.S)
    if marker_match:
        marker_payload = marker_match.group(1).strip()
        payload = _try_parse_json_payload(marker_payload)
        if payload is not None:
            return payload
        # If sanitisation didn't help, re-raise so the original error is preserved
        try:
            json.loads(marker_payload)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Remote Claude Code response contained AutoTestDesign JSON markers, "
                f"but the marked payload was not valid JSON: {error}"
            ) from error
        # Should not get here — marker_payload parsed as non-dict
        raise ValueError(
            "Remote Claude Code response contained AutoTestDesign JSON markers, "
            "but the marked payload was not a JSON object."
        )

    # Strategy 1: fenced code block
    fenced_match = re.search(r"```(?:json)?\s*(.*?)\s*```", stripped, flags=re.S)
    if fenced_match:
        block = fenced_match.group(1).strip()
        payload = _try_parse_json_payload(block)
        if payload is not None:
            return payload

    # Strategy 2: treat the whole text as JSON
    payload = _try_parse_json_payload(stripped)
    if payload is not None:
        return payload

    # Strategy 3: scan for { and raw_decode (also with sanitisation fallback)
    for match in re.finditer(r"\{", stripped):
        segment = stripped[match.start() :]
        try:
            payload, _ = decoder.raw_decode(segment)
        except json.JSONDecodeError:
            # Try sanitised version
            sanitized_segment = _sanitize_json_control_chars(segment)
            if sanitized_segment != segment:
                try:
                    payload, _ = json.JSONDecoder().raw_decode(sanitized_segment)
                except json.JSONDecodeError:
                    continue
                if isinstance(payload, dict):
                    return payload
            continue
        if isinstance(payload, dict):
            return payload

    # All strategies failed — include raw text in the error
    tail = stripped[-800:] if len(stripped) > 800 else stripped
    raise ValueError(
        "Remote Claude Code response did not contain a valid JSON object. "
        f"Response tail ({len(stripped)} chars total):\n{tail}"
    )


_ANSI_RE = re.compile(
    r"\x1b\[[0-9;?]*[a-zA-Z]"
    r"|\x1b[\[\(][0-9;=<>]*[mhllu]"
    r"|\x1b[PX^_].*?\x1b\\"
    r"|\x1b[=>\]].*?(?:\x1b\\|\x07)"
    r"|\x1b%[@G]"
    r"|\x1b[#0-9]"
    r"|\x1b\[[0-9]*[M@]"
    r"|\x1b\].*?\x07"
    r"|\x1b[<=>/?FGHIJKLMNOPQRSTUVWXYZcfghijklnopqrsuvwxy]"
    r"|\x1b[|~]"
    r"|\x1b[@DEFGHIJKLMNOPQRSTUVWXYZ\\]"
    r"|\x1b[cgmnr]",
)


def cleanup_terminal_output(output: str) -> str:
    cleaned = _ANSI_RE.sub("", str(output))
    cleaned = cleaned.replace("\r", "").replace("\x07", "")
    lines: list[str] = []
    for line in cleaned.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if "spawn ssh" in stripped:
            continue
        if "bash -lc" in stripped:
            continue
        if stripped.endswith("'s password:"):
            continue
        lines.append(line)
    return "\n".join(lines).strip()

def _build_remote_command(prompt_b64: str, config: RemoteClaudeConfig) -> str:
    remote_workdir = config.remote_workdir.strip() or "~"
    workdir_expr = remote_workdir if remote_workdir in {"~", "$HOME"} or remote_workdir.startswith("~/") else shlex.quote(remote_workdir)
    command = " && ".join(
        [
            f"cd {workdir_expr}",
            f"PROMPT_B64={shlex.quote(prompt_b64)}",
            "PROMPT_FILE=/tmp/autotestdesign_prompt.txt",
            "printf %s \"$PROMPT_B64\" | base64 -d > \"$PROMPT_FILE\"",
            (
                f"claude -p --model {shlex.quote(config.model)} --output-format text "
                f"--max-turns {int(config.max_turns)} "
                "\"$(cat \"$PROMPT_FILE\")\" < /dev/null"
            ),
        ]
    )
    return f"bash -lc {shlex.quote(command)}"


def _run_remote_shell(config: RemoteClaudeConfig, command: str) -> str:
    completed = _run_expect_process(
        config,
        "ssh",
        ["-o", "StrictHostKeyChecking=no", f"{config.user}@{config.host}", f"bash -lc {shlex.quote(command)}"],
    )
    raw_output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
    cleaned = cleanup_terminal_output(raw_output)
    if completed.returncode != 0:
        raise RuntimeError(cleaned or f"Remote shell command failed with code {completed.returncode}.")
    return cleaned


def _run_expect_process(config: RemoteClaudeConfig, executable: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    quoted_args = " ".join(_tcl_quote(argument) for argument in args)
    script = "\n".join(
        [
            f"set timeout {max(1, int(config.timeout_seconds))}",
            f"spawn {executable} {quoted_args}",
            "expect {",
            '  -re ".*password:" {',
            f"    send -- {_tcl_quote(config.password + chr(13))}",
            "    exp_continue",
            "  }",
            "  eof",
            "}",
        ]
    )
    return subprocess.run(
        ["expect", "-c", script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )


def _resolve_remote_skills_dir(config: RemoteClaudeConfig) -> str:
    remote_skills_dir = config.remote_skills_dir.strip() or DEFAULT_REMOTE_SKILLS_DIR
    if remote_skills_dir.startswith("/") or remote_skills_dir.startswith("~/") or remote_skills_dir in {"~", "$HOME"}:
        return remote_skills_dir
    remote_workdir = config.remote_workdir.strip() or "~"
    if remote_workdir in {"~", "$HOME"}:
        return f"~/{remote_skills_dir}".replace("//", "/")
    if remote_workdir.startswith("~/"):
        return f"{remote_workdir}/{remote_skills_dir}".replace("//", "/")
    return f"{remote_workdir}/{remote_skills_dir}".replace("//", "/")


def _resolve_remote_projects_dir(config: RemoteClaudeConfig) -> str:
    remote_projects_dir = config.remote_projects_dir.strip() or DEFAULT_REMOTE_PROJECTS_DIR
    if remote_projects_dir.startswith("/") or remote_projects_dir.startswith("~/") or remote_projects_dir in {"~", "$HOME"}:
        return remote_projects_dir
    remote_workdir = config.remote_workdir.strip() or "~"
    if remote_workdir in {"~", "$HOME"}:
        return f"~/{remote_projects_dir}".replace("//", "/")
    if remote_workdir.startswith("~/"):
        return f"{remote_workdir}/{remote_projects_dir}".replace("//", "/")
    return f"{remote_workdir}/{remote_projects_dir}".replace("//", "/")


def _normalize_skill_ids(skill_ids: list[str]) -> list[str]:
    values: list[str] = []
    seen: set[str] = set()
    for raw in skill_ids:
        skill_id = str(raw).strip()
        if skill_id and skill_id not in seen:
            seen.add(skill_id)
            values.append(skill_id)
    return values


def _shell_path_expr(path: str) -> str:
    value = str(path).strip()
    if value in {"~", "$HOME"} or value.startswith("~/"):
        return value
    return shlex.quote(value)


def _repo_name_from_url(repo_url: str) -> str:
    parsed = urlparse(repo_url)
    path = parsed.path or repo_url
    name = Path(path).name
    if name.endswith(".git"):
        name = name[:-4]
    return name.strip()


def resolve_local_project_path(local_project_path: str | Path) -> dict[str, Path | str]:
    full_path = Path(local_project_path).expanduser().resolve()
    if not full_path.exists():
        raise RuntimeError(f"本地项目路径不存在：{full_path}")
    if not full_path.is_dir():
        raise RuntimeError(f"本地项目路径不是目录：{full_path}")
    return {
        "full_path": full_path,
        "name": full_path.name,
        "parent_dir": full_path.parent,
    }


def create_project_tarball(parent_dir: str | Path, directory_name: str, archive_path: str | Path) -> None:
    parent = Path(parent_dir)
    archive = Path(archive_path)
    source_dir = parent / directory_name
    if archive.exists():
        archive.unlink()
    with tempfile.TemporaryDirectory() as temp_dir:
        staging_root = Path(temp_dir) / directory_name
        shutil.copytree(
            source_dir,
            staging_root,
            dirs_exist_ok=False,
            ignore=shutil.ignore_patterns(".git", "node_modules", ".DS_Store", "__pycache__", ".venv", ".pytest_cache"),
        )
        subprocess.run(
            ["tar", "-czf", str(archive), "-C", temp_dir, directory_name],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )


def _read_frontmatter(content: str) -> dict[str, str]:
    match = re.match(r"^---\n([\s\S]*?)\n---", content)
    if not match:
        return {}
    metadata: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"')
    return metadata


def _tcl_quote(value: str) -> str:
    escaped = (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("$", "\\$")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
    )
    return f'"{escaped}"'
