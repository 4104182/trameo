from __future__ import annotations

import asyncio
import sys
import types
import unittest
from pathlib import Path
from typing import Any
from uuid import uuid4

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

if "trameo.blocks.content" not in sys.modules:
    content_mod = types.ModuleType("trameo.blocks.content")
    content_mod.MAX_DEPTH = 32
    content_mod.Node = dict[str, Any]
    sys.modules["trameo.blocks.content"] = content_mod

from trameo.blocks.synced import collect_synced_ids, expand_synced, node_weight, sync_id


class TestBlocksSyncedGuards(unittest.TestCase):
    def test_sync_id_ignores_non_dict_attrs(self) -> None:
        sid = uuid4()
        self.assertEqual(sync_id({"syncId": str(sid)}), sid)
        for bad in (None, 123, "bad", ["syncId"]):
            with self.subTest(attrs=bad):
                self.assertIsNone(sync_id(bad))  # type: ignore[arg-type]

    def test_collect_synced_ids_tolerates_malformed_nodes_and_content(self) -> None:
        sid = uuid4()
        doc = {
            "type": "doc",
            "content": [
                "not-a-dict",
                {"type": "paragraph", "content": 99},
                {"type": "syncedBlock", "attrs": "bad"},
                {"type": "syncedBlock", "attrs": {"syncId": str(sid)}},
            ],
        }
        self.assertEqual(collect_synced_ids(doc), [sid])
        self.assertEqual(collect_synced_ids({"type": "doc", "content": 123}), [])

    def test_node_weight_tolerates_malformed_nodes_text_and_content(self) -> None:
        doc = {
            "type": "doc",
            "content": [
                "not-a-dict",
                {"type": "text", "text": 12345},
                {"type": "paragraph", "content": 77},
                {"type": "text", "text": "abc"},
            ],
        }
        nodes, chars = node_weight(doc)
        self.assertEqual(nodes, 4)
        self.assertEqual(chars, 3)

    def test_expand_synced_tolerates_malformed_content(self) -> None:
        sid = uuid4()
        synced_doc = {"type": "doc", "content": 123}

        async def load(target: Any) -> Any:
            return synced_doc if target == sid else None

        doc = {
            "type": "doc",
            "content": [
                "not-a-dict",
                {"type": "paragraph", "content": 99},
                {"type": "syncedBlock", "attrs": {"syncId": str(sid)}},
            ],
        }
        out = asyncio.run(expand_synced(doc, load))
        self.assertEqual(out["content"][2], {"type": "syncedBlock", "attrs": {"syncId": str(sid)}})


if __name__ == "__main__":
    unittest.main()
