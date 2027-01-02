from __future__ import annotations

import pathlib
import unittest
from math import isfinite
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "documents" / "rows.py"


def _load_number():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _number(")
    end = src.index("\n\ndef _account(", start)
    ns: dict[str, Any] = {"finite": isfinite}
    exec(compile(src[start:end], "rows.py", "exec"), ns)
    return ns["_number"]


class TestDocumentsRowsNumberGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.number = staticmethod(_load_number())

    def test_rejects_bool_and_nonfinite_floats(self) -> None:
        for bad in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                self.assertIsNone(self.number(bad))
        self.assertEqual(self.number(42), 42.0)
        self.assertEqual(self.number(3.5), 3.5)


if __name__ == "__main__":
    unittest.main()
