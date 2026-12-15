from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .feedback import build_retry_prompt
from .repair import repair_json
from .schema_coerce import coerce_and_validate


@dataclass
class MendResult:
    ok: bool
    data: Any = None
    repaired: bool = False
    errors: list[str] = field(default_factory=list)
    retry_prompt: str = ""


def mend(raw: str, schema: dict[str, Any] | None = None) -> MendResult:
    try:
        data, repaired = repair_json(raw)
    except Exception as exc:
        err = f"unparseable JSON syntax ({exc})"
        return MendResult(ok=False, data=None, repaired=False, errors=[err], retry_prompt=build_retry_prompt([err]))

    if schema is None:
        return MendResult(ok=True, data=data, repaired=repaired)

    coerced, errors = coerce_and_validate(data, schema)
    if errors:
        return MendResult(
            ok=False,
            data=coerced,
            repaired=repaired,
            errors=errors,
            retry_prompt=build_retry_prompt(errors),
        )
    return MendResult(ok=True, data=coerced, repaired=True if repaired else False)


__all__ = ["mend", "MendResult", "repair_json", "coerce_and_validate", "build_retry_prompt"]
