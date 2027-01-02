from __future__ import annotations

import importlib
import sys
import types
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from typing import Any

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _stub_module(name: str, **attrs: Any) -> None:
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod


def _load_webpush_module():
    _stub_module("httpx", AsyncBaseTransport=object)
    _stub_module("trameo.core.crypto", KeyBox=object)
    _stub_module(
        "trameo.core.i18n",
        speaking=lambda _lang: nullcontext(),
        tr=lambda s, **kw: s.format(**kw) if kw else s,
    )
    _stub_module("trameo.core.network", AddressPolicy=object)
    _stub_module(
        "trameo.core.webpush",
        PushError=RuntimeError,
        Subscription=object,
        SubscriptionGone=RuntimeError,
        Vapid=object,
        b64url=lambda b: b,
        send=None,
    )
    _stub_module(
        "trameo.notifications.registry",
        WEBPUSH="webpush",
        ChannelGone=RuntimeError,
        ChannelKind=object,
        DeliveryError=RuntimeError,
        Message=Any,
        Recipient=Any,
    )
    _stub_module("trameo.notifications.sealed", seal=lambda *a: "s", unseal=lambda *a: "u")
    if "trameo.notifications.webpush_channel" in sys.modules:
        del sys.modules["trameo.notifications.webpush_channel"]
    return importlib.import_module("trameo.notifications.webpush_channel")


class TestWebpushChannelSeverity(unittest.TestCase):
    def test_push_message_falls_back_to_normal_for_unknown_severity(self) -> None:
        mod = _load_webpush_module()
        mixed = [
            SimpleNamespace(severity="critical", title="T1", body="B1", link="", page_id=None),
            SimpleNamespace(severity="high", title="T2", body="B2", link="", page_id=None),
        ]
        self.assertEqual(mod.push_message(mixed, "en")["severity"], "high")

        low_and_unknown = [
            SimpleNamespace(severity="low", title="T3", body="B3", link="", page_id=None),
            SimpleNamespace(severity="unknown", title="T4", body="B4", link="", page_id=None),
        ]
        self.assertEqual(mod.push_message(low_and_unknown, "en")["severity"], "unknown")

        self.assertEqual(mod.push_message([], "en")["severity"], "normal")


if __name__ == "__main__":
    unittest.main()
