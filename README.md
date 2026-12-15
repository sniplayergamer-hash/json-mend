# json-mend

**Zero-dependency Python library & CLI that repairs broken LLM JSON against a JSON Schema — and generates a minimal 1-line retry prompt when repair fails.**

Local and smaller LLMs frequently break structured output with markdown fences, trailing commas, single quotes, Python `True`/`None`, truncated closing braces, or stringified numbers (`"42"` instead of `42`). `json-mend` fixes what can be fixed deterministically in under 1 ms and tells the model *exactly* which field failed in one cheap line.

## Quickstart

```python
from json_mend import mend

raw = '''Here is the result:
```json
{ 'name': 'Ada', 'age': '36', 'active': True, }
```'''

schema = {
    "type": "object",
    "required": ["name", "age", "active"],
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "active": {"type": "boolean"},
    },
}

result = mend(raw, schema=schema)
if result.ok:
    print(result.data)        # {'name': 'Ada', 'age': 36, 'active': True}
else:
    print(result.retry_prompt)  # 1-line feedback to feed back into your LLM retry loop
```

### CLI Pipe Mode

```bash
echo '```json\n{"ok": "true",}\n```' | json-mend --schema schema.json
```

## Why `json-mend`?

| Feature | `json-mend` | `json-repair` | `instructor` |
|---|---|---|---|
| External Dependencies | **0** (Python stdlib) | 0 | Pydantic + OpenAI/Anthropic SDKs |
| Syntax Repair (fences, truncation, comments) | **Yes** | Yes | Relies on LLM retry |
| JSON Schema Type Coercion (`"42"` -> `42`) | **Yes** | No | Yes |
| Minimal 1-Line Retry Feedback | **Yes** | No | Full Pydantic traceback |
| Works with Any Local / Custom LLM Client | **Yes** | Yes | Provider adapters |

## When to Use (and When NOT to Use)

- **Use `json-mend`** when you run local models (Ollama, llama.cpp, vLLM, Qwen, Llama) or lightweight pipelines and want deterministic JSON + schema repair with zero dependency bloat.
- **Do NOT use `json-mend`** if you need full JSON Schema Draft 2020-12 `$ref`/`oneOf` resolution; use `jsonschema` for complex recursive schemas.

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
