import pathlib
import re
import unittest
from typing import Any


def _load_content_length():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "api"
        / "limits.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _content_length\(scope: Scope\) -> int \| None:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_content_length not found in api/limits.py"
    ns: dict[str, Any] = {"Scope": dict[str, Any]}
    exec(match.group(0), ns)
    return ns["_content_length"]


class TestLimitsContentLengthGuard(unittest.TestCase):
    def test_parses_valid_ascii_content_length(self):
        fn = _load_content_length()
        self.assertEqual(fn({"headers": [(b"content-length", b"42")]}), 42)
        self.assertEqual(fn({"headers": [(b"content-length", b" 0 ")]}), 0)
        self.assertIsNone(fn({"headers": []}))
        self.assertIsNone(fn({"headers": [(b"content-length", b"-1")]}))
        self.assertIsNone(fn({"headers": [(b"content-length", b"abc")]}))

    def test_rejects_latin1_superscript_digits_and_oversized_int(self):
        fn = _load_content_length()
        for raw in (b"\xb2", b"\xb3", b"\xb9", b"9" * 5000):
            with self.subTest(raw_len=len(raw)):
                self.assertIsNone(fn({"headers": [(b"content-length", raw)]}))


if __name__ == "__main__":
    unittest.main()
