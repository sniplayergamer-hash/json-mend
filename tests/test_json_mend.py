import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from json_mend import mend  # noqa: E402


class TestJsonMend(unittest.TestCase):
    def test_repairs_fenced_trailing_comma_and_comments(self):
        raw = '''Sure! Here is your JSON:
```json
{
  // user record
  'name': 'Ada',
  "active": True,
  "score": "42",
}
```'''
        schema = {
            "type": "object",
            "required": ["name", "active", "score"],
            "properties": {
                "name": {"type": "string"},
                "active": {"type": "boolean"},
                "score": {"type": "integer"},
            },
        }
        res = mend(raw, schema=schema)
        self.assertTrue(res.ok)
        self.assertEqual(res.data, {"name": "Ada", "active": True, "score": 42})

    def test_repairs_truncated_json(self):
        raw = '{"items": ["a", "b"], "count": 2'
        res = mend(raw)
        self.assertTrue(res.ok)
        self.assertEqual(res.data, {"items": ["a", "b"], "count": 2})

    def test_strips_extra_properties_when_disallowed(self):
        raw = '{"id": "7", "extra": "noise"}'
        schema = {
            "type": "object",
            "additionalProperties": False,
            "properties": {"id": {"type": "integer"}},
        }
        res = mend(raw, schema=schema)
        self.assertTrue(res.ok)
        self.assertEqual(res.data, {"id": 7})

    def test_emits_minimal_one_line_retry_feedback_on_missing_required(self):
        raw = '{"name": "Ada", "age": "not-a-number"}'
        schema = {
            "type": "object",
            "required": ["name", "email"],
            "properties": {
                "name": {"type": "string"},
                "email": {"type": "string"},
                "age": {"type": "integer"},
            },
        }
        res = mend(raw, schema=schema)
        self.assertFalse(res.ok)
        self.assertIn("missing required field 'email'", res.retry_prompt)
        self.assertIn("field 'age' must be integer", res.retry_prompt)
        self.assertEqual(len(res.retry_prompt.splitlines()), 1)

    def test_cli_pipe(self):
        with tempfile.TemporaryDirectory() as td:
            schema_path = Path(td) / "schema.json"
            schema_path.write_text(json.dumps({
                "type": "object",
                "required": ["ok"],
                "properties": {"ok": {"type": "boolean"}},
            }), encoding="utf-8")
            env = {"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
            proc = subprocess.run(
                [sys.executable, "-m", "json_mend.cli", "--schema", str(schema_path), "--compact"],
                input='```json\n{"ok": "true",}\n```',
                text=True,
                capture_output=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout.strip(), '{"ok": true}')


if __name__ == "__main__":
    unittest.main()
