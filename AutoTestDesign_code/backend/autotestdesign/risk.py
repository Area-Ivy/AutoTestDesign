from __future__ import annotations

from dataclasses import replace

from .id_utils import default_risk_id
from .models import RequirementInput, RiskScore


WEIGHTS = {
    "impact": 0.30,
    "likelihood": 0.25,
    "security_impact": 0.20,
    "complexity": 0.15,
    "usage_frequency": 0.10,
}


def score_requirement(requirement: RequirementInput) -> RiskScore:
    text = f"{requirement.module} {requirement.title} {requirement.raw_text}".lower()
    likelihood = _factor(
        text,
        base=50,
        keywords={"invalid": 18, "boundary": 10, "timeout": 14, "failed": 18, "duplicate": 18, "empty": 12, "malformed": 14},
    )
    impact = _factor(
        text,
        base=58,
        keywords={"login": 15, "dashboard": 10, "reject": 10, "redirect": 8, "lock": 15, "vote": 14, "accept": 14, "owner": 16, "permission": 16},
    )
    security_impact = _factor(
        text,
        base=45,
        keywords={"password": 25, "credential": 24, "session": 22, "lock": 25, "authenticated": 22, "owner": 20, "script": 24, "xss": 24},
    )
    complexity = _factor(
        text,
        base=40,
        keywords={"if": 10, "when": 12, "after": 16, "attempt": 16, "timeout": 14, "only": 12, "repeated": 16, "pagination": 12},
    )
    usage_frequency = _factor(
        text,
        base=60,
        keywords={"login": 22, "logout": 10, "dashboard": 16, "session": 14, "question": 16, "answer": 16, "vote": 16, "search": 12},
    )

    total = (
        impact * WEIGHTS["impact"]
        + likelihood * WEIGHTS["likelihood"]
        + security_impact * WEIGHTS["security_impact"]
        + complexity * WEIGHTS["complexity"]
        + usage_frequency * WEIGHTS["usage_frequency"]
    )
    priority = "High" if total >= 75 else "Medium" if total >= 45 else "Low"
    rationale = (
        "Weighted risk score = impact 30% + likelihood 25% + security impact 20% "
        "+ complexity 15% + usage frequency 10%."
    )
    risk_category = _derive_risk_category(text, security_impact)
    residual_risk = _derive_residual_risk(priority, complexity)

    return RiskScore(
        requirement_id=requirement.requirement_id,
        likelihood=likelihood,
        impact=impact,
        security_impact=security_impact,
        complexity=complexity,
        usage_frequency=usage_frequency,
        total_score=round(total, 2),
        priority=priority,
        rationale=rationale,
        risk_category=risk_category,
        residual_risk=residual_risk,
        risk_id=default_risk_id(requirement.requirement_id),
    )


def score_requirements(requirements: list[RequirementInput]) -> list[RiskScore]:
    return [
        replace(score_requirement(requirement), risk_id=default_risk_id(requirement.requirement_id, index))
        for index, requirement in enumerate(requirements, start=1)
    ]


def _factor(text: str, base: int, keywords: dict[str, int]) -> int:
    value = base
    for keyword, boost in keywords.items():
        if keyword in text:
            value += boost
    return max(0, min(100, value))


def _derive_risk_category(text: str, security_impact: int) -> str:
    """Derive the ISTQB-aligned risk category from requirement text."""
    security_keywords = {"password", "credential", "hijack", "injection", "token", "session", "lock", "authenticated", "permission", "owner", "script", "xss"}
    performance_keywords = {"timeout", "latency", "throughput", "concurrent", "load"}
    if any(kw in text for kw in security_keywords) or security_impact >= 70:
        return "Security"
    if any(kw in text for kw in performance_keywords):
        return "Performance"
    return "Functional"


def _derive_residual_risk(priority: str, complexity: int) -> str:
    """Estimate residual risk after testing based on priority and complexity."""
    if priority == "High":
        return "Medium — High-priority tests reduce but may not eliminate risk; complex logic warrants continued monitoring"
    if priority == "Medium":
        return "Low — Medium-priority tests address main scenarios; residual risk is acceptable for release"
    return "Minimal — Low-priority tests cover edge cases; residual risk is negligible"
