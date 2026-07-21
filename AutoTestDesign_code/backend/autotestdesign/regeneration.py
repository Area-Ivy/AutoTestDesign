from __future__ import annotations

import json
from typing import Any


def normalize_regeneration_context(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    feedback = str(value.get("feedback") or "").strip()
    if not feedback:
        return None
    previous_result = value.get("previous_result", {})
    return {
        "feedback": feedback,
        "previous_result": previous_result,
    }


def append_regeneration_instructions(prompt: str, regeneration_context: dict[str, Any] | None) -> str:
    context = normalize_regeneration_context(regeneration_context)
    if not context:
        return prompt
    context_blob = json.dumps(context, ensure_ascii=False, separators=(",", ":"))
    return (
        f"{prompt}\n\n"
        "REGENERATION INSTRUCTIONS:\n"
        "The user is dissatisfied with the previous generated content and wants a revised generation.\n"
        "Use regeneration_context.feedback as the user's improvement advice and regeneration_context.previous_result "
        "as the prior result to improve from.\n"
        "You must still follow the original output schema exactly.\n"
        "Do not invent requirements, code behavior, risk evidence, coverage links, or test expectations that are not supported by the input evidence.\n"
        "Keep existing IDs stable where possible, unless the feedback explicitly asks to split, merge, remove, or add items.\n"
        f"regeneration_context: {context_blob}"
    )
