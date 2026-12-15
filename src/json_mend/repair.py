"""Deterministic syntax repair for malformed LLM JSON outputs."""
from __future__ import annotations

import json
import re
from typing import Any


def _extract_json_region(raw: str) -> str:
    text = raw.strip()
    fence = re.search(r"```(?:json|JSON)?\s*\n([\s\S]*?)(?:```|$)", text)
    if fence:
        text = fence.group(1).strip()

    first_obj = text.find("{")
    first_arr = text.find("[")
    starts = [i for i in (first_obj, first_arr) if i != -1]
    if starts:
        text = text[min(starts):]
    return text.strip()


def _strip_comments(text: str) -> str:
    out: list[str] = []
    in_str = False
    quote_ch = ""
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote_ch:
                in_str = False
            i += 1
            continue
        if ch in ('"', "'"):
            in_str = True
            quote_ch = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _normalize_quotes_and_literals(text: str) -> str:
    out: list[str] = []
    in_double = False
    in_single = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_double:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
            continue
        if in_single:
            if ch == "\\" and i + 1 < n:
                nxt = text[i + 1]
                out.append("'" if nxt == "'" else "\\" + nxt)
                i += 2
                continue
            if ch == '"':
                out.append('\\"')
                i += 1
                continue
            if ch == "'":
                out.append('"')
                in_single = False
                i += 1
                continue
            out.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            out.append(ch)
            i += 1
            continue
        if ch == "'":
            in_single = True
            out.append('"')
            i += 1
            continue
        out.append(ch)
        i += 1

    res = "".join(out)
    res = re.sub(r"\bTrue\b", "true", res)
    res = re.sub(r"\bFalse\b", "false", res)
    res = re.sub(r"\bNone\b", "null", res)
    res = re.sub(r",\s*([}\]])", r"\1", res)
    return res


def _close_truncated(text: str) -> str:
    stack: list[str] = []
    in_str = False
    escaped = False
    for ch in text:
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            stack.append("}")
        elif ch == "[":
            stack.append("]")
        elif ch in ("}", "]") and stack and stack[-1] == ch:
            stack.pop()

    fixed = text
    if in_str:
        fixed += '"'
    fixed = re.sub(r",\s*$", "", fixed.rstrip())
    if stack:
        fixed += "".join(reversed(stack))
    return fixed


def repair_json(raw: str) -> tuple[Any, bool]:
    """Parse raw LLM text into Python data. Returns (data, was_repaired)."""
    try:
        return json.loads(raw), False
    except Exception:
        pass

    candidate = _extract_json_region(raw)
    candidate = _strip_comments(candidate)
    candidate = _normalize_quotes_and_literals(candidate)
    candidate = _close_truncated(candidate)
    candidate = re.sub(r",\s*([}\]])", r"\1", candidate)
    return json.loads(candidate), True
