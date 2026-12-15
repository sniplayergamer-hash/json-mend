"""Minimal 1-line retry prompt generator for failed LLM structured outputs."""
from __future__ import annotations


def build_retry_prompt(errors: list[str]) -> str:
    if not errors:
        return ""
    joined = "; ".join(errors[:5])
    return f"Invalid JSON output: {joined}. Return valid JSON matching the schema only."
