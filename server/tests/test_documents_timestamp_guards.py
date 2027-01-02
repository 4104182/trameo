from __future__ import annotations

import pathlib
import types
import unittest
from math import isfinite
from uuid import UUID

DOCS_DIR = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "documents"


def _load_edited_at():
    src = (DOCS_DIR / "page_lists.py").read_text(encoding="utf-8")
    start = src.index("def _edited_at(")
    end = src.index("\n\ndef ", start)
    ns: dict[str, object] = {"Map": dict, "UUID": UUID, "Any": object, "finite": isfinite}
    exec(compile(src[start:end], "page_lists.py", "exec"), ns)
    return ns["_edited_at"]


def _load_instant():
    src = (DOCS_DIR / "tree.py").read_text(encoding="utf-8")
    start = src.index("def _instant(")
    end = src.index("\n\ndef ", start)
    ns: dict[str, object] = {"MAX_INSTANT": 253402300799999.0}
    exec(compile(src[start:end], "tree.py", "exec"), ns)
    return ns["_instant"]


class TestDocumentsTimestampGuards(unittest.TestCase):
    def test_edited_at_ignores_bool_and_nonfinite_values(self) -> None:
        edited_at = _load_edited_at()
        pid = UUID("00000000-0000-0000-0000-000000000001")
        for bad in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                pages = {str(pid): {"editedAt": bad, "createdAt": 1234.0}}
                self.assertEqual(edited_at(pages, pid), 1234.0)
                pages_both_bad = {str(pid): {"editedAt": bad, "createdAt": bad}}
                self.assertEqual(edited_at(pages_both_bad, pid), 0.0)
        self.assertEqual(edited_at({str(pid): {"editedAt": 5678}}, pid), 5678.0)

    def test_instant_rejects_bool(self) -> None:
        instant = _load_instant()
        for bad in (True, False):
            with self.subTest(bad=bad):
                self.assertIsNone(instant(bad))
        self.assertEqual(instant(1000), 1000.0)
        self.assertEqual(instant(float("nan")), 0.0)


if __name__ == "__main__":
    unittest.main()
