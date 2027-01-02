from __future__ import annotations

import importlib
import sys
import types
import unittest
from pathlib import Path
from typing import Any

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _stub_module(name: str, **attrs: Any) -> None:
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod


class _ChannelKind:
    def __init__(self, *args: Any, describe: Any = None, **kwargs: Any) -> None:
        self.describe = describe


def _load_webhook_module():
    _stub_module("httpx", AsyncBaseTransport=object)
    _stub_module("trameo.core.crypto", KeyBox=object)
    _stub_module("trameo.core.network", AddressPolicy=object)
    _stub_module(
        "trameo.core.webhooks",
        WebhookError=RuntimeError,
        check_headers=lambda h: h,
        check_url=lambda u: u,
        post_json=None,
    )
    _stub_module(
        "trameo.notifications.registry",
        WEBHOOK="webhook",
        ChannelKind=_ChannelKind,
        DeliveryError=RuntimeError,
        Message=Any,
        Recipient=Any,
    )
    _stub_module("trameo.notifications.sealed", seal=lambda *a: "s", unseal=lambda *a: "u")
    if "trameo.notifications.webhook_channel" in sys.modules:
        del sys.modules["trameo.notifications.webhook_channel"]
    return importlib.import_module("trameo.notifications.webhook_channel")


class TestWebhookChannelDescribeGuards(unittest.TestCase):
    def test_describe_requires_list_for_header_names(self) -> None:
        mod = _load_webhook_module()
        kind = mod.webhook_kind(box=object(), policy=object())

        for bad in (123, "X-Custom", {"X-Custom": "1"}):
            with self.subTest(header_names=bad):
                out = kind.describe({"summary": "https://example.org", "header_names": bad})
                self.assertEqual(out["header_names"], [])

        valid = kind.describe(
            {"summary": "https://example.org", "header_names": ["X-A", "X-B"], "secret": "s"}
        )
        self.assertEqual(valid["header_names"], ["X-A", "X-B"])
        self.assertTrue(valid["signed"])


if __name__ == "__main__":
    unittest.main()
