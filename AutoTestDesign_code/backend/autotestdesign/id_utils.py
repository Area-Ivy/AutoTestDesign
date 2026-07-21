from __future__ import annotations

import re


def default_risk_id(requirement_id: object, index: int | None = None) -> str:
    """Return the official default risk ID for a requirement row.

    Bootcamp Q&A detailed-design artifacts use requirement-level module risk IDs:
    QA-FR-01 maps to QA-R-001, QA-FR-12 maps to QA-R-012. Other projects keep
    the generic AutoTestDesign fallback behavior.
    """
    req_id = str(requirement_id or "").strip()
    match = re.fullmatch(r"QA-FR-(\d{1,3})", req_id, flags=re.IGNORECASE)
    if match:
        return f"QA-R-{int(match.group(1)):03d}"
    if index is not None:
        return f"R-{index:03d}"
    if req_id:
        return f"R-{req_id}"
    return "R-001"
