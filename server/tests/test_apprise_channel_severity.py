from __future__ import annotations

import asyncio
import importlib
import sys
import types
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _stub_module(name: str, **attrs: Any) -> None:
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod


class _ChannelKind:
    def __init__(self, _id: str, _name: str, deliver: Any = None, **kwargs: Any) -> None:
        self.deliver = deliver


def _load_apprise_module():
    _stub_module("trameo.core.crypto", KeyBox=object)
    _stub_module(
        "trameo.core.i18n",
        speaking=lambda _lang: nullcontext(),
        tr=lambda s, **kw: s.format(**kw) if kw else s,
    )
    _stub_module("trameo.core.network", AddressPolicy=object, BlockedAddress=Exception, guarded_sockets=None)
    _stub_module(
        "trameo.notifications.registry",
        APPRISE="apprise",
        ChannelKind=_ChannelKind,
        DeliveryError=RuntimeError,
        Message=Any,
        Recipient=Any,
    )
    _stub_module(
        "trameo.notifications.sealed",
        seal=lambda *a: "sealed",
        unseal=lambda *a: "ntfys://ntfy.example.org/topic",
    )
    if "trameo.notifications.apprise_channel" in sys.modules:
        del sys.modules["trameo.notifications.apprise_channel"]
    return importlib.import_module("trameo.notifications.apprise_channel")


class TestAppriseChannelSeverity(unittest.TestCase):
    def test_unknown_severity_does_not_crash_deliver(self) -> None:
        mod = _load_apprise_module()
        sent: list[tuple[str, bool]] = []
        orig_send = mod._send
        mod._send = lambda url, title, body, urgent, policy: sent.append((url, urgent))
        try:
            kind = mod.apprise_kind(box=object(), policy=object())
            recipient = SimpleNamespace(language="en")
            messages = [
                SimpleNamespace(severity="critical", title="T1", body="B1", link=""),
                SimpleNamespace(severity="high", title="T2", body="B2", link=""),
            ]
            asyncio.run(kind.deliver(recipient, {"url": "sealed"}, messages, True, uuid4()))
            self.assertEqual(len(sent), 1)
            self.assertIn("priority=high", sent[0][0])
            self.assertFalse(sent[0][1])

            sent.clear()
            only_unknown = [SimpleNamespace(severity="unknown", title="T3", body="B3", link="")]
            asyncio.run(kind.deliver(recipient, {"url": "sealed"}, only_unknown, False, uuid4()))
            self.assertEqual(len(sent), 1)
            self.assertIn("priority=default", sent[0][0])
            self.assertFalse(sent[0][1])
        finally:
            mod._send = orig_send


if __name__ == "__main__":
    unittest.main()
