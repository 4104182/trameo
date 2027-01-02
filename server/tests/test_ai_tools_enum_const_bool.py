from __future__ import annotations

import pathlib
import re
import unittest
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "api" / "ai_tools.py"


def _load_closed_value():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _json_equal(") if "def _json_equal(" in src else src.index("def _closed_value(")
    end = src.index("\n\ndef closed_arguments(", start)
    ns: dict[str, Any] = {
        "re": re,
        "_CLOSED_TEXT": {},
        "_bounds": lambda _prop: None,
    }
    exec(compile(src[start:end], "ai_tools.py", "exec"), ns)
    return ns["_closed_value"]


class TestAiToolsEnumConstBool(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.closed_value = staticmethod(_load_closed_value())

    def test_enum_distinguishes_bool_from_int(self) -> None:
        self.assertFalse(self.closed_value({"enum": [1, 2]}, True))
        self.assertFalse(self.closed_value({"enum": [0]}, False))
        self.assertFalse(self.closed_value({"enum": [True]}, 1))
        self.assertFalse(self.closed_value({"enum": [False]}, 0))
        self.assertTrue(self.closed_value({"enum": [1, 2]}, 1))
        self.assertTrue(self.closed_value({"enum": [True]}, True))

    def test_const_distinguishes_bool_from_int(self) -> None:
        self.assertFalse(self.closed_value({"const": 1}, True))
        self.assertFalse(self.closed_value({"const": 0}, False))
        self.assertFalse(self.closed_value({"const": True}, 1))
        self.assertFalse(self.closed_value({"const": False}, 0))
        self.assertTrue(self.closed_value({"const": 1}, 1))
        self.assertTrue(self.closed_value({"const": True}, True))


if __name__ == "__main__":
    unittest.main()
