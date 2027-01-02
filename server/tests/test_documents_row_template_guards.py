from __future__ import annotations

import pathlib
import re
import unittest
from dataclasses import dataclass
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "documents" / "row_template.py"


@dataclass
class RenderedRowTemplate:
    content: list[dict[str, Any]]
    unknown: list[str]


def _load_loop_fn():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("    content: list[Node] = []\n")
    end = src.index("\n\ndef day_text(", start)
    body = "def _run(template):\n"
    body += "    unknown = []\n"
    body += "    walk = lambda b: b\n"
    body += src[start:end]
    ns: dict[str, Any] = {
        "Node": dict[str, Any],
        "RenderedRowTemplate": RenderedRowTemplate,
        "_PARENT_MACRO": re.compile(r"^\{\{parent\}\}$"),
        "_plain_text": lambda b: b.get("text", ""),
    }
    exec(compile(body, "row_template.py", "exec"), ns)
    return ns["_run"]


class TestDocumentsRowTemplateGuards(unittest.TestCase):
    def test_guards_non_dict_template_and_blocks_and_non_list_content(self) -> None:
        fn = _load_loop_fn()
        self.assertEqual(fn("not-a-dict").content, [])
        self.assertEqual(fn({"content": "not-a-list"}).content, [])
        res = fn({"content": ["not-a-dict", {"type": "paragraph", "text": "ok"}]})
        self.assertEqual(res.content, [{"type": "paragraph", "text": "ok"}])


if __name__ == "__main__":
    unittest.main()
