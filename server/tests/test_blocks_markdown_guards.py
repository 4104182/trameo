from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path
from typing import Any

MARKDOWN_PATH = Path(__file__).resolve().parents[1] / "src" / "trameo" / "blocks" / "markdown.py"


def _load_serializer():
    if "trameo.blocks.content" not in sys.modules:
        content_mod = types.ModuleType("trameo.blocks.content")
        content_mod.Node = dict[str, Any]
        sys.modules["trameo.blocks.content"] = content_mod
    if "trameo.blocks.migrations" not in sys.modules:
        mig_mod = types.ModuleType("trameo.blocks.migrations")
        mig_mod.stored_version = lambda _node: 0
        sys.modules["trameo.blocks.migrations"] = mig_mod

    source = MARKDOWN_PATH.read_text(encoding="utf-8")
    # Provide TYPE_CHECKING-only names for Python 3.13 (target repo uses Python 3.14 PEP 649).
    ns: dict[str, Any] = {
        "__name__": "trameo.blocks.markdown",
        "BlockConverter": Any,
        "MarkConverter": Any,
    }
    exec(compile(source, str(MARKDOWN_PATH), "exec"), ns)
    return ns["MarkdownSerializer"]


class _BoldMark:
    raw = False

    def open(self, _attrs: Any) -> str:
        return "**"

    def close(self, _attrs: Any) -> str:
        return "**"


class TestBlocksMarkdownGuards(unittest.TestCase):
    def test_inline_fallback_and_text_tolerate_malformed_content_and_marks(self) -> None:
        serializer_cls = _load_serializer()
        ser = serializer_cls({}, {"bold": _BoldMark()})
        node = {
            "type": "paragraph",
            "content": [
                "bad-child",
                {"type": "text", "text": "ok", "marks": ["bad-mark", {"type": "bold"}]},
            ],
        }
        self.assertEqual(ser.inline(node), "**ok**")
        self.assertEqual(ser.block(node), "**ok**")
        self.assertEqual(ser.text(node), "ok")

        bad_content = {"type": "paragraph", "content": 123}
        self.assertEqual(ser.inline(bad_content), "")
        self.assertEqual(ser.block(bad_content), "<!-- trameo:paragraph {} -->")
        self.assertEqual(ser.text(bad_content), "")

        bad_marks = {
            "type": "paragraph",
            "content": [{"type": "text", "text": "plain", "marks": 99}],
        }
        self.assertEqual(ser.inline(bad_marks), "plain")


if __name__ == "__main__":
    unittest.main()
