from __future__ import annotations

import pathlib
import re
import unittest
from typing import Any
from uuid import UUID

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "documents" / "page_links.py"


def _load_helpers():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _text_attr(")
    end = src.index("\n\ndef excerpt_around(", start)
    ns: dict[str, Any] = {
        "Node": dict[str, Any],
        "UUID": UUID,
        "_APP_LINK": re.compile(r"^/page/([0-9a-fA-F-]{36})$"),
        "_uuid": lambda v: UUID(v) if isinstance(v, str) else None,
    }
    exec(compile(src[start:end], "page_links.py", "exec"), ns)
    return ns["_text_attr"], ns["_inline_text"], ns["_link_target"]


class TestDocumentsPageLinksGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        ta, it, lt = _load_helpers()
        cls.text_attr = staticmethod(ta)
        cls.inline_text = staticmethod(it)
        cls.link_target = staticmethod(lt)

    def test_guards_non_dict_attrs_and_marks(self) -> None:
        pid = "00000000-0000-0000-0000-000000000001"
        self.assertEqual(self.text_attr({"attrs": "bad"}, "label"), "")
        self.assertEqual(self.inline_text({"type": "text", "content": "bad"}), "text" if False else "")
        self.assertEqual(self.inline_text({"type": "paragraph", "content": ["bad", {"type": "text", "text": "ok"}]}), "ok")
        self.assertIsNone(self.link_target({"type": "pageLink", "attrs": "bad"}))
        self.assertIsNone(self.link_target({"type": "text", "marks": "bad"}))
        self.assertIsNone(self.link_target({"type": "text", "marks": ["bad", {"type": "link", "attrs": "bad"}]}))
        self.assertEqual(
            self.link_target({"type": "text", "marks": [{"type": "link", "attrs": {"href": f"/page/{pid}"}}]}),
            UUID(pid),
        )


if __name__ == "__main__":
    unittest.main()
