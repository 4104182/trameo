from __future__ import annotations

import math
import pathlib
import unittest
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "documents" / "rollup.py"


def _load_is_number():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _is_number(")
    end = src.index("\n\ndef _item_key(", start)
    ns: dict[str, Any] = {"math": math, "Any": Any}
    exec(compile(src[start:end], "rollup.py", "exec"), ns)
    return ns["_is_number"]


class TestDocumentsRollupNumberGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.is_number = staticmethod(_load_is_number())

    def test_rejects_bool_and_nonfinite_floats(self) -> None:
        for bad in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                self.assertFalse(self.is_number(bad))
        self.assertTrue(self.is_number(0))
        self.assertTrue(self.is_number(42.5))


if __name__ == "__main__":
    unittest.main()
