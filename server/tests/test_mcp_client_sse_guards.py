import unittest
from pathlib import Path

MCP_CLIENT_PY = Path(__file__).resolve().parent.parent / "src" / "trameo" / "ai" / "mcp_client.py"


class McpClientSseGuardsTest(unittest.TestCase):
    def test_sse_content_type_is_case_insensitive(self):
        source = MCP_CLIENT_PY.read_text(encoding="utf-8")
        self.assertIn('kind.split(";", 1)[0].strip().lower() == "text/event-stream"', source)

    def test_sse_id_match_rejects_bool_for_int(self):
        source = MCP_CLIENT_PY.read_text(encoding="utf-8")
        self.assertIn('type(m.get("id")) is type(expected_id)', source)
        self.assertFalse(type(True) is type(1))
        self.assertTrue(type(1) is type(1))


if __name__ == "__main__":
    unittest.main()
