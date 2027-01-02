from __future__ import annotations

import math
import pathlib
import unittest
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "blocks" / "core.py"


def _load_span():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _span(")
    end = src.index("\n\ndef _cell(", start)
    ns: dict[str, Any] = {
        "math": math,
        "Node": dict[str, Any],
        "_attr": lambda node, key, default: (node.get("attrs") or {}).get(key, default),
    }
    exec(compile(src[start:end], "core.py", "exec"), ns)
    return ns["_span"]


class TestBlocksCoreSpanGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.span = staticmethod(_load_span())

    def test_nonfinite_colspan_falls_back_to_one(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf"), True, False, 1.5, -2):
            with self.subTest(bad=bad):
                self.assertEqual(self.span({"attrs": {"colspan": bad}}), 1)
        self.assertEqual(self.span({"attrs": {"colspan": 3.0}}), 3)
        self.assertEqual(self.span({"attrs": {"colspan": 5000}}), 1000)


if __name__ == "__main__":
    unittest.main()
