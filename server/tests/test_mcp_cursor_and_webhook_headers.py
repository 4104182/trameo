import base64
import binascii
import json
import re
import unittest
from pathlib import Path
from typing import Any

SRC = Path(__file__).resolve().parent.parent / "src" / "trameo"
MCP_PY = SRC / "api" / "mcp.py"
WH_PY = SRC / "notifications" / "webhook_channel.py"


class _BadArguments(Exception):
    pass


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"Non-finite JSON constant: {token}")


def _load_position():
    source = MCP_PY.read_text(encoding="utf-8")
    m = re.search(r"(def _position\(cursor: Any\).*?)(?=\n\nasync def _workspace_resources)", source, re.DOTALL)
    assert m is not None, "_position not found"
    block = m.group(1).replace(
        "except ValueError, TypeError, binascii.Error:",
        "except (ValueError, TypeError, binascii.Error):",
    )
    ns = {
        "Any": Any,
        "base64": base64,
        "binascii": binascii,
        "json": json,
        "BadArguments": _BadArguments,
        "_reject_json_constant": _reject_json_constant,
    }
    exec(compile(block, str(MCP_PY), "exec"), ns)
    return ns["_position"]


class McpCursorAndWebhookHeadersTest(unittest.TestCase):
    def test_mcp_cursor_rejects_booleans_and_accepts_ints(self):
        pos = _load_position()
        for bad in ("[true, false]", "[true, 0]", "[0, false]", '{"a":1,"b":2}'):
            cur = base64.urlsafe_b64encode(bad.encode()).decode()
            with self.assertRaises(_BadArguments):
                pos(cur)
        good = base64.urlsafe_b64encode(b"[2, 15]").decode()
        self.assertEqual(pos(good), (2, 15))

    def test_webhook_channel_validates_headers_json_object(self):
        source = WH_PY.read_text(encoding="utf-8")
        self.assertIn("webhook headers are invalid JSON", source)
        self.assertIn("isinstance(parsed_headers, dict)", source)
        self.assertIn("isinstance(k, str) and isinstance(v, str)", source)


if __name__ == "__main__":
    unittest.main()
