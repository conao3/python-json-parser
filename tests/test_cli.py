import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def run_cli(
    *args: str, input_data: bytes = b"", env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-m", "json_parser", *args],
        input=input_data,
        capture_output=True,
        timeout=10,
        check=False,
        env={**os.environ, **(env or {})},
    )


class CliTests(unittest.TestCase):
    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"FILE", result.stdout)

    def test_validate_multiline_utf8_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "sample.json")
            path.write_text('{\n  "地名": ["東京", {}, []]\n}\n', encoding="utf-8")
            result = run_cli(str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr, b"")

    def test_stdin_validation_accepts_any_top_level_value(self):
        for document in (b"null", b"true", b"-12.5", b'"text"'):
            with self.subTest(document=document):
                result = run_cli("-", input_data=document)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"")

    def test_validation_rejects_invalid_or_empty_stdin(self):
        for document in (b"[] false", b'{"name":', b" \r\n", b'"\xff"'):
            with self.subTest(document=document):
                result = run_cli("-", input_data=document)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"json-parser:", result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_validate_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            result = run_cli(str(Path(temp, "missing.json")))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"missing.json", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_repl_continues_after_bad_input_and_exits_on_eof(self):
        result = run_cli(input_data=b'\n{"x":]\n{"name":"Alice"}\n[1, false, null]\n')
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"user> ", result.stdout)
        self.assertIn(b"ValueString(value='Alice')", result.stdout)
        self.assertIn(
            b"ValueInteger(value=1), ValueFalse(), ValueNull()", result.stdout
        )
        self.assertEqual(result.stderr.count(b"json-parser:"), 1)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_repl_continues_after_deeply_nested_lines(self):
        for depth in (250, 100_000):
            with self.subTest(depth=depth):
                document = b"[" * depth + b"]" * depth
                result = run_cli(input_data=document + b"\n1\n")
                self.assertEqual(result.returncode, 0, result.stderr[-500:])
                self.assertIn(b"value=1", result.stdout)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_repl_continues_after_invalid_utf8(self):
        for encoding in ("utf-8:strict", "utf-8:surrogateescape"):
            with self.subTest(encoding=encoding):
                result = run_cli(
                    input_data=b'"\xff"\n1\n"\xe6\xb5\xb7"\n',
                    env={"PYTHONIOENCODING": encoding},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(b"value=1", result.stdout)
                self.assertIn("value='海'".encode(), result.stdout)
                self.assertEqual(result.stderr.count(b"json-parser:"), 1)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_repl_escapes_unencodable_output(self):
        cases = (
            ("ascii:strict", rb"value='\xe9\u6d77'"),
            ("latin-1:strict", b"value='\xe9\\u6d77'"),
            ("utf-8:strict", "value='é海'".encode()),
        )
        for encoding, expected in cases:
            with self.subTest(encoding=encoding):
                result = run_cli(
                    input_data=b'"\\u00e9\\u6d77"\n1\n',
                    env={"PYTHONIOENCODING": encoding},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout.splitlines(),
                    [b"user> " + expected, b"user> value=1", b"user> "],
                )
                self.assertEqual(result.stderr, b"")
