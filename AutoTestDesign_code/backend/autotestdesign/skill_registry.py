from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


PROJECT_SKILL_DIR = Path(__file__).resolve().parents[1] / "project_skills"


@dataclass
class ProjectSkill:
    skill_id: str
    name: str
    description: str
    path: str
    category: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


TECHNIQUE_SKILL_MAP = {
    "Equivalence Partitioning": "black-box-test-design",
    "Boundary Value Analysis": "black-box-test-design",
    "Decision Table Testing": "black-box-test-design",
    "State Transition Testing": "white-box-state-modeling",
}


def load_project_skills(skill_dir: str | Path = PROJECT_SKILL_DIR) -> list[ProjectSkill]:
    root = Path(skill_dir)
    if not root.exists():
        return []
    skills = []
    for skill_file in sorted(root.glob("*/SKILL.md")):
        metadata = _read_frontmatter(skill_file)
        skill_id = metadata.get("name") or skill_file.parent.name
        skills.append(
            ProjectSkill(
                skill_id=skill_id,
                name=skill_id.replace("-", " ").title(),
                description=metadata.get("description", ""),
                path=str(skill_file),
                category=_category_for(skill_id),
            )
        )
    return skills


def skill_ids_for_test_case(technique: str) -> list[str]:
    skill_ids = []
    technique_skill = TECHNIQUE_SKILL_MAP.get(technique)
    if technique_skill:
        skill_ids.append(technique_skill)
    skill_ids.append("oracle-generation")
    return skill_ids


def _read_frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    metadata: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"')
    return metadata


def _category_for(skill_id: str) -> str:
    if "ieee829" in skill_id or "document" in skill_id:
        return "Documentation"
    if "black-box" in skill_id:
        return "Test Design"
    if "white-box" in skill_id:
        return "Test Modeling"
    if "risk" in skill_id:
        return "Risk"
    if "harness" in skill_id:
        return "Execution"
    if "export" in skill_id or "optimization" in skill_id:
        return "Output"
    if "oracle" in skill_id:
        return "Oracle"
    return "Analysis"
