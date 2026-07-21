from __future__ import annotations

import os
from pathlib import Path

from autotestdesign.remote_claude import RemoteClaudeConfig


ENV_CANDIDATES = [Path(".env.local"), Path(".env")]
DEFAULT_LOCAL_SKILLS_ROOT = Path(__file__).resolve().parents[1] / "project_skills"


def load_env_files() -> Path | None:
    for env_path in ENV_CANDIDATES:
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'").strip('"')
            if key and key not in os.environ:
                os.environ[key] = value
        return env_path
    return None


def current_remote_claude_config() -> RemoteClaudeConfig:
    return RemoteClaudeConfig(
        enabled=True,
        host=os.getenv("AUTOTESTDESIGN_REMOTE_HOST", "").strip(),
        user=os.getenv("AUTOTESTDESIGN_REMOTE_USER", "root").strip() or "root",
        password=os.getenv("AUTOTESTDESIGN_REMOTE_PASSWORD", "").strip(),
        model=os.getenv("AUTOTESTDESIGN_REMOTE_MODEL", "deepseek-v4-flash").strip() or "deepseek-v4-flash",
        remote_workdir=os.getenv("AUTOTESTDESIGN_REMOTE_WORKDIR", "~/autotestdesign-workspace").strip() or "~/autotestdesign-workspace",
        max_turns=int(os.getenv("AUTOTESTDESIGN_REMOTE_MAX_TURNS", "4")),
        timeout_seconds=int(os.getenv("AUTOTESTDESIGN_REMOTE_TIMEOUT", "600")),
        remote_skills_dir=os.getenv("AUTOTESTDESIGN_REMOTE_SKILLS_DIR", ".claude/skills").strip() or ".claude/skills",
        remote_projects_dir=os.getenv("AUTOTESTDESIGN_REMOTE_PROJECTS_DIR", "workspace-projects").strip() or "workspace-projects",
        local_skills_root=os.getenv("AUTOTESTDESIGN_LOCAL_SKILLS_ROOT", str(DEFAULT_LOCAL_SKILLS_ROOT)).strip()
        or str(DEFAULT_LOCAL_SKILLS_ROOT),
    )


def ensure_remote_ready(config: RemoteClaudeConfig) -> None:
    if not config.is_configured():
        raise RuntimeError("请先在 `.env.local` 或 `.env` 中配置服务器地址、用户、密码和模型。")
