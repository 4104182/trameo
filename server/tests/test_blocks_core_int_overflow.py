from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any


def _load_int_fn():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "blocks" / "core.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def _int(")
    end = source.index("\ndef ", start + 1)
    fn_src = source[start:end].replace(
        "except TypeError, ValueError, OverflowError:",
        "except (TypeError, ValueError, OverflowError):",
    ).replace(
        "except TypeError, ValueError:",
        "except (TypeError, ValueError):",
    )
    ns: dict[str, Any] = {"Any": Any}
    exec(fn_src, ns)
    return ns["_int"]


class TestBlocksCoreIntOverflow(unittest.TestCase):
    def setUp(self) -> None:
        self._int = _load_int_fn()

    def test_standard_values(self) -> None:
        self.assertEqual(self._int(3, 1), 3)
        self.assertEqual(self._int(3.9, 1), 3)
        self.assertEqual(self._int("4", 1), 4)
        self.assertEqual(self._int(True, 1), 1)
        self.assertEqual(self._int(float("inf"), 1), 1)
        self.assertEqual(self._int(float("nan"), 1), 1)
        self.assertEqual(self._int("nope", 7), 7)

    def test_huge_int_returns_fallback_instead_of_overflow(self) -> None:
        self.assertEqual(self._int(10**400, 1), 1)
        self.assertEqual(self._int(-(10**400), 1), 1)


if __name__ == "__main__":
    unittest.main()
