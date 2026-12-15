"""Zero-dependency lightweight JSON Schema coercion and validation."""
from __future__ import annotations

from typing import Any


def _coerce_value(val: Any, expected: str) -> tuple[Any, bool]:
    if expected == "string":
        if isinstance(val, str):
            return val, True
        if isinstance(val, (int, float, bool)):
            return str(val), True
        return val, False
    if expected == "integer":
        if isinstance(val, bool):
            return val, False
        if isinstance(val, int):
            return val, True
        if isinstance(val, str) and val.strip().lstrip("-").isdigit():
            return int(val.strip()), True
        if isinstance(val, float) and val.is_integer():
            return int(val), True
        return val, False
    if expected == "number":
        if isinstance(val, bool):
            return val, False
        if isinstance(val, (int, float)):
            return val, True
        if isinstance(val, str):
            try:
                return float(val.strip()), True
            except ValueError:
                return val, False
        return val, False
    if expected == "boolean":
        if isinstance(val, bool):
            return val, True
        if isinstance(val, str):
            low = val.strip().lower()
            if low in ("true", "yes", "1"):
                return True, True
            if low in ("false", "no", "0"):
                return False, True
        return val, False
    if expected == "array":
        return (val, True) if isinstance(val, list) else (val, False)
    if expected == "object":
        return (val, True) if isinstance(val, dict) else (val, False)
    if expected == "null":
        return (None, True) if val is None else (val, False)
    return val, True


def coerce_and_validate(data: Any, schema: dict[str, Any], path: str = "$") -> tuple[Any, list[str]]:
    errors: list[str] = []
    expected_type = schema.get("type")

    if isinstance(expected_type, str):
        data, ok = _coerce_value(data, expected_type)
        if not ok:
            errors.append(f"field '{path}' must be {expected_type}")
            return data, errors

    if "enum" in schema and data not in schema["enum"]:
        allowed = ", ".join(repr(x) for x in schema["enum"])
        errors.append(f"field '{path}' must be one of [{allowed}]")

    if isinstance(data, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in data or data[req] is None:
                req_type = props.get(req, {}).get("type", "any")
                errors.append(f"missing required field '{req}' ({req_type})")

        if schema.get("additionalProperties") is False and props:
            for extra in list(data.keys()):
                if extra not in props:
                    del data[extra]

        for key, prop_schema in props.items():
            if key in data and data[key] is not None:
                coerced, sub_errs = coerce_and_validate(data[key], prop_schema, key)
                data[key] = coerced
                errors.extend(sub_errs)

    elif isinstance(data, list) and "items" in schema:
        item_schema = schema["items"]
        new_list = []
        for idx, item in enumerate(data):
            coerced, sub_errs = coerce_and_validate(item, item_schema, f"{path}[{idx}]")
            new_list.append(coerced)
            errors.extend(sub_errs)
        data = new_list

    return data, errors
