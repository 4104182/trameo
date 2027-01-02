from __future__ import annotations

import pathlib
import unittest
from dataclasses import dataclass
from typing import Any, Callable

NOTION_PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "transfer" / "notion.py"


@dataclass
class PlannedValue:
    name: str
    kind: str
    value: Any
    colors: Any = None


def _load_planned_property():
    src = NOTION_PATH.read_text(encoding="utf-8")
    start = src.index("def planned_property(")
    end = src.index("\n\ndef notion_person(", start)
    ns: dict[str, Any] = {
        "Any": Any,
        "Callable": Callable,
        "PlannedValue": PlannedValue,
        "_plain": lambda v: str(v or ""),
        "_option_colors": lambda _opts: None,
        "date_node": lambda _v: None,
        "_id": lambda v: v if isinstance(v, str) else None,
        "property_value": lambda _p: None,
    }
    exec(compile(src[start:end], "notion.py", "exec"), ns)
    return ns["planned_property"]


class TestNotionPropertyGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.convert = staticmethod(_load_planned_property())

    def test_number_and_formula_number_reject_bool(self) -> None:
        for val in (True, False):
            with self.subTest(kind="number", val=val):
                self.assertIsNone(self.convert("N", {"type": "number", "number": val}, lambda _x: ""))
            with self.subTest(kind="formula", val=val):
                prop = {"type": "formula", "formula": {"type": "number", "number": val}}
                self.assertIsNone(self.convert("F", prop, lambda _x: ""))
        ok = self.convert("N", {"type": "number", "number": 42}, lambda _x: "")
        self.assertEqual(ok.value, 42)

    def test_files_external_and_relation_guard_non_dict_entries(self) -> None:
        files_prop = {
            "type": "files",
            "files": [
                {"name": "bad", "type": "external", "external": "https://not-a-dict"},
                {"name": "ok", "type": "external", "external": {"url": "https://example.com/a.pdf"}},
            ],
        }
        got = self.convert("Files", files_prop, lambda _x: "")
        self.assertEqual(got.value, [{"url": "https://example.com/a.pdf", "name": "ok"}])

        rel_prop = {"type": "relation", "relation": ["not-a-dict", {"id": "abc"}]}
        rel = self.convert("Rel", rel_prop, lambda rid: f"T:{rid}" if rid else "")
        self.assertEqual(rel.value, "T:abc")


if __name__ == "__main__":
    unittest.main()
