from __future__ import annotations

import csv
import re
from io import StringIO
from pathlib import Path
from typing import Iterable

from .models import CoverageItem, RequirementInput, StructuredRequirement
from .risk import score_requirement


REQUIRED_COLUMNS = ["requirement_id", "module", "title", "raw_text", "source"]
CSV_COLUMN_ALIASES = {
    "requirement_id": ["requirement_id", "id", "req_id", "需求编号", "需求id", "编号"],
    "module": ["module", "模块", "模块名"],
    "title": ["title", "name", "需求名称", "需求名", "标题"],
    "raw_text": ["raw_text", "description", "需求描述", "描述", "需求内容", "原始需求"],
    "source": ["source", "来源"],
    "acceptance": ["acceptance", "验收标准", "期望结果"],
    "version": ["version", "版本", "需求版本"],
    "business_priority": ["business_priority", "priority", "业务优先级", "优先级"],
}

def load_requirements_from_csv(path_or_text: str | Path) -> list[RequirementInput]:
    """Load requirements from a CSV path or raw CSV string."""
    candidate = _resolve_existing_path(path_or_text)
    is_path = candidate is not None
    if is_path:
        text = candidate.read_text(encoding="utf-8")
    else:
        text = str(path_or_text)

    reader = csv.DictReader(StringIO(text))
    fieldnames = [str(item or "").strip() for item in (reader.fieldnames or [])]
    normalized_mapping = _build_csv_column_mapping(fieldnames)
    if _has_required_csv_columns(normalized_mapping):
        requirements = _load_requirements_from_csv_reader(reader, normalized_mapping)
        if requirements:
            return requirements

    fallback = _load_requirements_from_loose_csv(text)
    if fallback:
        return fallback

    raise ValueError("无法识别 CSV 结构。请使用英文表头，或使用中文表头如：需求编号,需求名称,需求描述,验收标准。")


def parse_plain_text(text: str, module: str = "Authentication") -> list[RequirementInput]:
    """Parse free text into requirement records using line and sentence boundaries."""
    records: list[RequirementInput] = []
    explicit_chunks = _split_text_by_requirement_ids(text)
    if explicit_chunks:
        chunks = explicit_chunks
    else:
        chunks = [line.strip(" -\t") for line in text.splitlines() if line.strip()]
    if len(chunks) <= 1:
        chunks = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]

    for index, chunk in enumerate(chunks, start=1):
        match = re.match(r"(?P<id>[A-Za-z]+[-_]?\d+(?:\.\d+)?)\s*(?:[:：.\-]\s*)?(?P<body>.+)", chunk)
        requirement_id = match.group("id").upper() if match else f"REQ-{index:03d}"
        body = match.group("body") if match else chunk
        title = body.split(".")[0][:80]
        records.append(
            RequirementInput(
                requirement_id=requirement_id,
                module=module,
                title=title,
                raw_text=body,
                source="plain_text",
            )
        )
    return records


def _split_text_by_requirement_ids(text: str) -> list[str]:
    pattern = re.compile(r"(?P<id>[A-Za-z]{1,6}-\d+(?:\.\d+)?)")
    matches = list(pattern.finditer(str(text)))
    if len(matches) < 2:
        return []

    chunks: list[str] = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        chunk = str(text[start:end]).strip()
        if chunk:
            chunks.append(chunk)
    return chunks


def _build_csv_column_mapping(fieldnames: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for canonical_name, aliases in CSV_COLUMN_ALIASES.items():
        lowered_aliases = {alias.strip().lower() for alias in aliases}
        for original_name in fieldnames:
            normalized_name = original_name.strip().lower()
            if normalized_name in lowered_aliases:
                mapping[canonical_name] = original_name
                break
    return mapping


def _resolve_existing_path(path_or_text: str | Path) -> Path | None:
    raw = str(path_or_text)
    if "\n" in raw or len(raw) >= 260:
        return None
    direct = Path(raw)
    candidates = [
        direct,
        Path(__file__).resolve().parents[1] / raw,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _has_required_csv_columns(mapping: dict[str, str]) -> bool:
    return all(column in mapping for column in ["requirement_id", "title", "raw_text"])


def _load_requirements_from_csv_reader(
    reader: csv.DictReader,
    mapping: dict[str, str],
) -> list[RequirementInput]:
    requirements: list[RequirementInput] = []
    for index, row in enumerate(reader, start=1):
        requirement_id = str(row.get(mapping["requirement_id"], "") or "").strip()
        title = str(row.get(mapping["title"], "") or "").strip()
        raw_text = str(row.get(mapping["raw_text"], "") or "").strip()
        acceptance_text = str(row.get(mapping.get("acceptance", ""), "") or "").strip()
        if acceptance_text:
            raw_text = f"{raw_text}；验收标准：{acceptance_text}" if raw_text else acceptance_text
        if not raw_text:
            continue
        requirements.append(
            RequirementInput(
                requirement_id=requirement_id or f"REQ-{index:03d}",
                module=str(row.get(mapping.get("module", ""), "") or "").strip() or "General",
                title=title or raw_text[:80],
                raw_text=raw_text,
                source=str(row.get(mapping.get("source", ""), "") or "").strip() or "csv",
                version=str(row.get(mapping.get("version", ""), "") or "").strip() or "1.0",
                business_priority=str(row.get(mapping.get("business_priority", ""), "") or "").strip() or "Medium",
            )
        )
    return requirements


def _load_requirements_from_loose_csv(text: str) -> list[RequirementInput]:
    lines = [line.strip() for line in str(text).splitlines() if line.strip()]
    if len(lines) < 2:
        return []

    header = lines[0]
    if not any(token in header for token in ["需求编号", "requirement_id", "需求名称", "title", "需求描述", "raw_text"]):
        return []

    requirements: list[RequirementInput] = []
    for index, line in enumerate(lines[1:], start=1):
        parts = [part.strip() for part in line.split(",", 3)]
        if len(parts) < 3:
            continue
        requirement_id = parts[0]
        title = parts[1] if len(parts) > 1 else f"Requirement {index}"
        raw_text = parts[2] if len(parts) > 2 else ""
        acceptance = parts[3] if len(parts) > 3 else ""
        if acceptance:
            raw_text = f"{raw_text}；验收标准：{acceptance}" if raw_text else acceptance
        if not raw_text:
            continue
        requirements.append(
            RequirementInput(
                requirement_id=requirement_id or f"REQ-{index:03d}",
                module="General",
                title=title or raw_text[:80],
                raw_text=raw_text,
                source="csv",
            )
        )
    return requirements


def parse_requirements(requirements: Iterable[RequirementInput]) -> list[StructuredRequirement]:
    return [structure_requirement(requirement) for requirement in requirements]


def structure_requirement(requirement: RequirementInput) -> StructuredRequirement:
    text = requirement.raw_text
    lower_text = text.lower()
    input_fields = _extract_fields(lower_text)
    data_ranges = _extract_ranges(text, input_fields)
    conditions = _extract_conditions(text)
    expected_actions = _extract_expected_actions(text)
    coverage_items = _build_coverage_items(
        requirement=requirement,
        input_fields=input_fields,
        data_ranges=data_ranges,
        conditions=conditions,
        expected_actions=expected_actions,
    )
    return StructuredRequirement(
        requirement=requirement,
        coverage_items=coverage_items,
    )


def _extract_fields(lower_text: str) -> list[dict[str, str]]:
    patterns = {
        "username": {
            "aliases": ["username", "user name", "login id"],
            "range": "3-20 characters; letters, digits, underscore",
        },
        "password": {
            "aliases": ["password"],
            "range": "8-64 characters; at least one letter and one digit",
        },
        "credentials": {
            "aliases": ["credential", "credentials"],
            "range": "valid or invalid credential pair",
        },
        "failed_attempt_count": {
            "aliases": ["failed attempt", "failed login", "attempt"],
            "range": "0-3 failed attempts before lockout",
        },
        "account_status": {
            "aliases": ["account status", "locked", "active account", "disabled"],
            "range": "active, locked, disabled",
        },
        "session": {
            "aliases": ["session", "timeout", "authenticated"],
            "range": "active, expired, absent",
        },
    }
    fields = []
    for field_name, config in patterns.items():
        if any(alias in lower_text for alias in config["aliases"]):
            fields.append({"name": field_name, "data_range": config["range"]})
    return fields


def _extract_ranges(text: str, fields: list[dict[str, str]]) -> list[dict[str, str]]:
    ranges = [{"field": field["name"], "range": field["data_range"]} for field in fields]
    for match in re.finditer(r"(\d+)\s*(?:-|to|and)\s*(\d+)\s*(characters?|attempts?|minutes?)", text, re.I):
        ranges.append(
            {
                "field": "detected_numeric_range",
                "range": f"{match.group(1)}-{match.group(2)} {match.group(3).lower()}",
            }
        )
    return _unique_dicts(ranges)


def _extract_conditions(text: str) -> list[str]:
    matches = re.findall(r"\b(if|when|unless|after|before)\b([^.;]+)", text, flags=re.I)
    conditions = [f"{word} {body}".strip() for word, body in matches]
    if not conditions and any(keyword in text.lower() for keyword in ["valid", "invalid", "locked", "expired"]):
        conditions.append("implicit validity or account-state condition")
    return _unique_strings(conditions)


def _extract_expected_actions(text: str) -> list[str]:
    actions = []
    for match in re.finditer(r"\b(shall|must|should|will)\b([^.;]+)", text, re.I):
        actions.append(match.group(2).strip())
    if not actions:
        action_keywords = ["redirect", "display", "lock", "reject", "create", "invalidate", "allow", "deny"]
        for keyword in action_keywords:
            if keyword in text.lower():
                actions.append(f"{keyword} behavior stated by requirement")
    return _unique_strings(actions)


def _build_coverage_items(
    requirement: RequirementInput,
    input_fields: list[dict[str, str]],
    data_ranges: list[dict[str, str]],
    conditions: list[str],
    expected_actions: list[str],
) -> list[CoverageItem]:
    items: list[CoverageItem] = []
    req_id = requirement.requirement_id
    requirement_risk_score = int(round(score_requirement(requirement).total_score))

    for field in input_fields:
        items.append(
            CoverageItem(
                item_id=f"{req_id}-CI-FIELD-{field['name'].upper()}",
                requirement_id=req_id,
                item_type="Input Field",
                name=field["name"],
                description=f"Validate input field '{field['name']}'.",
                risk_score=_coverage_item_risk_score(requirement_risk_score, "Input Field"),
                data_range=field["data_range"],
                rationale="Coverage item extracted from input-field analysis.",
                coverage_criterion="Equivalence Partitioning",
                target_coverage_level="100% of input fields",
                parent_item_id="",
            )
        )
        items.append(
            CoverageItem(
                item_id=f"{req_id}-CI-EP-{field['name'].upper()}",
                requirement_id=req_id,
                item_type="Equivalence Partition",
                name=f"{field['name']} valid and invalid classes",
                description=f"Partition '{field['name']}' into valid, invalid, empty, and malformed classes.",
                risk_score=_coverage_item_risk_score(requirement_risk_score, "Equivalence Partition"),
                data_range=field["data_range"],
                rationale="Supports ISO 29119-4 equivalence partitioning.",
                coverage_criterion="Equivalence Partitioning",
                target_coverage_level="One test case per partition class",
                parent_item_id=f"{req_id}-CI-FIELD-{field['name'].upper()}",
            )
        )

    for data_range in data_ranges:
        if any(char.isdigit() for char in data_range["range"]):
            items.append(
                CoverageItem(
                    item_id=f"{req_id}-CI-BVA-{_slug(data_range['field']).upper()}-{len(items)+1}",
                    requirement_id=req_id,
                    item_type="Boundary",
                    name=f"{data_range['field']} boundary values",
                    description=f"Exercise boundary values for {data_range['field']}.",
                    risk_score=_coverage_item_risk_score(requirement_risk_score, "Boundary"),
                    data_range=data_range["range"],
                    rationale="Supports ISO 29119-4 boundary value analysis.",
                    coverage_criterion="Boundary Value Analysis",
                    target_coverage_level="2-value or 3-value boundary per range edge",
                    parent_item_id=f"{req_id}-CI-FIELD-{data_range['field'].upper()}",
                )
            )

    for index, condition in enumerate(conditions, start=1):
        items.append(
            CoverageItem(
                item_id=f"{req_id}-CI-COND-{index:02d}",
                requirement_id=req_id,
                item_type="Condition",
                name=f"Condition {index}",
                description=condition,
                risk_score=_coverage_item_risk_score(requirement_risk_score, "Condition"),
                rationale="Supports decision table condition identification.",
                coverage_criterion="Decision Table Testing",
                target_coverage_level="All condition combinations",
                parent_item_id="",
            )
        )

    for index, action in enumerate(expected_actions, start=1):
        items.append(
            CoverageItem(
                item_id=f"{req_id}-CI-ACTION-{index:02d}",
                requirement_id=req_id,
                item_type="Expected Action",
                name=f"Expected action {index}",
                description=action,
                risk_score=_coverage_item_risk_score(requirement_risk_score, "Expected Action"),
                rationale="Supports oracle generation and expected-result traceability.",
                coverage_criterion="Decision Table Testing",
                target_coverage_level="All expected actions verified",
                parent_item_id="",
            )
        )

    return _unique_coverage_items(items)


def _slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_") or "item"


def _unique_strings(values: list[str]) -> list[str]:
    seen: set[str] = set()
    unique = []
    for value in values:
        cleaned = re.sub(r"\s+", " ", value).strip()
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            unique.append(cleaned)
    return unique


def _unique_dicts(values: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str]] = set()
    unique = []
    for value in values:
        key = (value.get("field", ""), value.get("range", ""))
        if key not in seen:
            seen.add(key)
            unique.append(value)
    return unique


def _unique_coverage_items(values: list[CoverageItem]) -> list[CoverageItem]:
    seen: set[str] = set()
    unique = []
    for item in values:
        if item.item_id not in seen:
            seen.add(item.item_id)
            unique.append(item)
    return unique


def _coverage_item_risk_score(requirement_risk_score: int, item_type: str) -> int:
    adjustment_by_type = {
        "Input Field": -8,
        "Equivalence Partition": -2,
        "Boundary": 4,
        "Condition": 8,
        "Expected Action": 6,
    }
    adjustment = adjustment_by_type.get(item_type, 0)
    return max(0, min(100, int(round(requirement_risk_score + adjustment))))
