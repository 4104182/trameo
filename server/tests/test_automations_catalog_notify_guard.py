from __future__ import annotations

import ast
import asyncio
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4


CATALOG_PATH = Path(__file__).resolve().parents[1] / "src" / "trameo" / "automations" / "catalog.py"


class _StepError(Exception):
    pass


class _Event:
    def __init__(self, event_type: str, recipients: list[UUID], **kwargs: Any) -> None:
        self.event_type = event_type
        self.recipients = recipients
        self.kwargs = kwargs


def _load_notify():
    source = CATALOG_PATH.read_text(encoding="utf-8")
    # Slice `_notify` directly so the test works under Python 3.13 despite PEP 758 syntax on line 48.
    start = source.index("async def _notify(")
    lines = source[start:].splitlines(keepends=True)
    body: list[str] = [lines[0]]
    for line in lines[1:]:
        if line.strip() and not line[0].isspace():
            break
        body.append(line)
    func_src = "".join(body)
    ast.parse(func_src, filename=str(CATALOG_PATH))
    namespace: dict[str, Any] = {
        "Any": Any,
        "UUID": UUID,
        "uuid4": uuid4,
        "StepError": _StepError,
        "Event": _Event,
        "NOTIFY_EVENT": "automations.notify",
        "SEVERITIES": ("low", "normal", "high", "urgent"),
        "Context": Any,
    }
    exec(compile(func_src, str(CATALOG_PATH), "exec"), namespace)
    return namespace["_notify"]


def _make_context(members: list[UUID], author_id: UUID, captured: list[list[_Event]]):
    async def get_members(_workspace_id: UUID) -> list[UUID]:
        return members

    async def notify(events: list[_Event]) -> list[_Event]:
        captured.append(events)
        return events

    async def require_page(_page_id: UUID, _perm: str) -> None:
        return None

    return SimpleNamespace(
        workspace_id=uuid4(),
        author_id=author_id,
        triggered_by=None,
        automation_id=uuid4(),
        automation_name="test-auto",
        run_id=uuid4(),
        service=SimpleNamespace(rights=SimpleNamespace(members=get_members)),
        notify=notify,
        require_page=require_page,
    )


class TestAutomationsCatalogNotifyToGuard(unittest.TestCase):
    def test_notify_rejects_non_list_to_and_accepts_valid_list(self) -> None:
        notify = _load_notify()
        author = uuid4()
        other = uuid4()

        for bad in (123, {"author": True}, "author"):
            with self.subTest(to=bad):
                captured: list[list[_Event]] = []
                ctx = _make_context([author, other], author, captured)
                with self.assertRaises(_StepError):
                    asyncio.run(notify(ctx, {"to": bad}))
                self.assertEqual(captured, [])

        captured = []
        ctx = _make_context([author, other], author, captured)
        result = asyncio.run(notify(ctx, {"to": ["author", str(other)]}))
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0][0].recipients, [author, other])
        self.assertEqual(len(result["sent"]), 1)


if __name__ == "__main__":
    unittest.main()
