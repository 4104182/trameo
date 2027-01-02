from __future__ import annotations

import ast
import unittest
from contextlib import nullcontext
from pathlib import Path
from typing import Any
from collections.abc import Mapping


CATALOG_PATH = Path(__file__).resolve().parents[1] / "src" / "trameo" / "notifications" / "catalog.py"


class _Rendered:
    def __init__(self, title: str, body: str = "") -> None:
        self.title = title
        self.body = body


def _tr(text: str, **kwargs: Any) -> str:
    return text.format(**kwargs) if kwargs else text


def _load_helpers() -> dict[str, Any]:
    source = CATALOG_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(CATALOG_PATH))
    wanted = {
        "_payload",
        "_excerpt",
        "_failing",
        "_automation_message",
        "_automation_failed",
        "_automation_suspended",
        "kind_name",
    }
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    mod = ast.Module(body=selected, type_ignores=[])
    ns: dict[str, Any] = {
        "Any": Any,
        "Mapping": Mapping,
        "Rendered": _Rendered,
        "speaking": lambda _lang: nullcontext(),
        "tr": _tr,
        "EMAIL": "email",
        "BELL": "bell",
        "APPRISE": "apprise",
        "WEBHOOK": "webhook",
        "WEBPUSH": "webpush",
    }
    exec(compile(mod, str(CATALOG_PATH), "exec"), ns)
    return ns


class TestNotificationsCatalogPayloadGuards(unittest.TestCase):
    def test_non_mapping_payload_does_not_crash_renderers(self) -> None:
        h = _load_helpers()
        for bad in (None, 123, "bad", ["x"]):
            with self.subTest(payload=bad):
                n = {"payload": bad}
                self.assertEqual(h["_excerpt"](n), "")
                self.assertIsInstance(h["_failing"](n, {}, "en"), _Rendered)
                self.assertIsInstance(h["_automation_message"](n, {}, "en"), _Rendered)
                self.assertIsInstance(h["_automation_failed"](n, {}, "en"), _Rendered)
                self.assertIsInstance(h["_automation_suspended"](n, {}, "en"), _Rendered)

    def test_valid_mapping_payload_preserved(self) -> None:
        h = _load_helpers()
        self.assertEqual(h["_excerpt"]({"payload": {"excerpt": "hello"}}), "hello")
        msg = h["_automation_message"](
            {"payload": {"title": "Alert", "message": "Body", "name": "Daily"}}, {}, "en"
        )
        self.assertEqual(msg.title, "Alert")
        self.assertEqual(msg.body, "Body")
        failed = h["_automation_failed"](
            {"payload": {"name": "Sync", "error": "depth"}}, {}, "en"
        )
        self.assertIn("Sync", failed.title)
        self.assertEqual(failed.body, "Too many automations triggered one another.")


if __name__ == "__main__":
    unittest.main()
