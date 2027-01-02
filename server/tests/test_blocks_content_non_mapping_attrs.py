from __future__ import annotations

import ast
import unittest
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

TARGET = Path(__file__).resolve().parents[1] / "src" / "trameo" / "blocks" / "content.py"
TARGET_FUNCS = {"_attrs", "_insert", "_write_runs"}


class _FakeXmlElement:
    def __init__(self, tag: str, attrs: dict[str, Any]) -> None:
        self.tag = tag
        self.attrs = attrs
        self.children: list[Any] = []


class _FakeXmlText:
    def __init__(self) -> None:
        self.writes: list[tuple[str, dict[str, Any]]] = []

    def insert(self, _index: int, value: str, marks: dict[str, Any]) -> None:
        self.writes.append((value, marks))


class _FakeChildren:
    def __init__(self) -> None:
        self.items: list[Any] = []

    def insert(self, index: int, value: Any) -> Any:
        self.items.insert(index, value)
        return value


def _load_functions() -> dict[str, Any]:
    source = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(TARGET))
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in TARGET_FUNCS
    ]
    module = ast.Module(body=selected, type_ignores=[])
    ns: dict[str, Any] = {
        "Any": Any,
        "Mapping": Mapping,
        "Node": Mapping[str, Any],
        "Sequence": Sequence,
        "XmlElement": _FakeXmlElement,
        "XmlText": _FakeXmlText,
        "_compatible": lambda marks: marks,
        "_safe_links": lambda marks: marks,
        "storable": lambda value: value,
    }
    exec(compile(module, filename=str(TARGET), mode="exec"), ns)
    return ns


class BlocksContentNonMappingAttrsTests(unittest.TestCase):
    def test_insert_ignores_non_mapping_attrs(self) -> None:
        ns = _load_functions()
        insert = ns["_insert"]
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(attrs=bad):
                children = _FakeChildren()
                insert(children, 0, [{"type": "paragraph", "attrs": bad}])
                self.assertEqual(len(children.items), 1)
                self.assertEqual(children.items[0].attrs, {})

    def test_write_runs_ignores_non_mapping_mark_attrs(self) -> None:
        ns = _load_functions()
        write_runs = ns["_write_runs"]
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(attrs=bad):
                text = _FakeXmlText()
                write_runs(
                    text,
                    [{"type": "text", "text": "hi", "marks": [{"type": "bold", "attrs": bad}]}],
                )
                self.assertEqual(text.writes, [("hi", {"bold": {}})])


if __name__ == "__main__":
    unittest.main()
