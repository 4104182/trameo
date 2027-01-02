from __future__ import annotations

import ast
import unittest
from pathlib import Path
from typing import Any, TypeGuard
from uuid import UUID, uuid4


BUTTONS_PATH = Path(__file__).resolve().parents[1] / "src" / "trameo" / "api" / "v1" / "buttons.py"


def _slice_funcs(source: str, names: tuple[str, ...]) -> str:
    chunks: list[str] = []
    for name in names:
        start = source.index(f"def {name}(")
        lines = source[start:].splitlines(keepends=True)
        body = [lines[0]]
        for line in lines[1:]:
            if line.strip() and not line[0].isspace():
                break
            body.append(line)
        chunks.append("".join(body))
    return "\n\n".join(chunks)


def _load_helpers(root: Any) -> dict[str, Any]:
    source = BUTTONS_PATH.read_text(encoding="utf-8")
    code = _slice_funcs(source, ("_find", "_is_block_id", "_placed_in"))
    ast.parse(code, filename=str(BUTTONS_PATH))
    ns: dict[str, Any] = {
        "Any": Any,
        "TypeGuard": TypeGuard,
        "UUID": UUID,
        "Doc": Any,
        "XmlFragment": object,
        "CONTENT": "content",
        "BUTTON": "automationButton",
        "fragment_to_json": lambda _frag: root,
    }
    exec(compile(code, str(BUTTONS_PATH), "exec"), ns)
    return ns


class _FakeDoc:
    def get(self, _key: str, type: Any = None) -> object:
        return object()


class TestApiButtonsNodeGuards(unittest.TestCase):
    def test_find_tolerates_non_dict_attrs_and_non_list_content(self) -> None:
        h = _load_helpers(None)
        find = h["_find"]
        doc = {
            "type": "doc",
            "attrs": 123,
            "content": [
                {"type": "paragraph", "attrs": "bad", "content": 456},
                {"type": "automationButton", "attrs": {"blockId": "btn-1", "automation": "a1"}},
            ],
        }
        self.assertEqual(find(doc, "btn-1"), {"blockId": "btn-1", "automation": "a1"})
        self.assertIsNone(find({"type": "doc", "content": 999}, "btn-1"))
        self.assertIsNone(find({"type": "automationButton", "attrs": ["bad"]}, "btn-1"))

    def test_placed_in_tolerates_non_dict_attrs_and_non_list_content(self) -> None:
        aid = uuid4()
        root = {
            "type": "doc",
            "attrs": "bad",
            "content": [
                {"type": "paragraph", "attrs": 99, "content": 77},
                {"type": "automationButton", "attrs": {"blockId": "b1", "automation": str(aid)}},
            ],
        }
        h = _load_helpers(root)
        self.assertEqual(h["_placed_in"](_FakeDoc(), {str(aid)}), {(aid, "b1")})

        h2 = _load_helpers({"type": "doc", "content": 123})
        self.assertEqual(h2["_placed_in"](_FakeDoc(), {str(aid)}), set())

        h3 = _load_helpers("not-a-dict")
        self.assertEqual(h3["_placed_in"](_FakeDoc(), {str(aid)}), set())


if __name__ == "__main__":
    unittest.main()
