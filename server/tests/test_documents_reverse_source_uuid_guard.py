from __future__ import annotations

import ast
import unittest
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4


REVERSE_PATH = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "reverse.py"


class _FakeDoc:
    def __init__(self, props: list[Any]) -> None:
        self.props = props

    def get(self, _key: str, type: Any = None) -> dict[str, Any]:
        return {}


def _load_reverse(live_ids: set[UUID]) -> dict[str, Any]:
    source = REVERSE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(REVERSE_PATH))
    wanted = {"_source_uuid", "_reverse_props", "reverse_sources", "reverse_columns"}
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    mod = ast.Module(body=selected, type_ignores=[])
    live = {
        uid: SimpleNamespace(id=uid, title=f"DB-{str(uid)[:4]}")
        for uid in live_ids
    }
    ns: dict[str, Any] = {
        "Any": Any,
        "Counter": Counter,
        "Doc": Any,
        "LinkedColumns": lambda names, values: SimpleNamespace(names=names, values=values),
        "Map": dict,
        "Mapping": Mapping,
        "MAX_MULTI": 100,
        "PAGES": "pages",
        "PROP_PREFIX": "p:",
        "PageNode": Any,
        "PropertyDef": Any,
        "REVERSE_RELATION": "reverseRelation",
        "UUID": UUID,
        "clean_property_name": lambda s: s,
        "database_rows": lambda _root, _db: [],
        "live_databases": lambda _root: live,
        "normalize_value": lambda _prop, _val: [],
        "read_properties": lambda doc: doc.props,
    }
    exec(compile(mod, str(REVERSE_PATH), "exec"), ns)
    return ns


class TestDocumentsReverseSourceUuidGuard(unittest.TestCase):
    def test_invalid_source_uuid_is_skipped_without_crashing(self) -> None:
        valid_source = uuid4()
        target_db = uuid4()
        bad_prop = SimpleNamespace(
            id="r_bad", name="Bad", type="reverseRelation", source="not-a-uuid", source_property="rel"
        )
        good_prop = SimpleNamespace(
            id="r_good", name="Good", type="reverseRelation", source=str(valid_source), source_property="rel"
        )
        source_rel = SimpleNamespace(
            id="rel", name="Target", type="relation", relation_to=str(target_db)
        )
        db_doc = _FakeDoc([bad_prop, good_prop])
        src_doc = _FakeDoc([source_rel])
        ns = _load_reverse({valid_source})
        self.assertEqual(ns["reverse_sources"]("root", db_doc), [valid_source])
        result = ns["reverse_columns"]("root", target_db, db_doc, {valid_source: src_doc})
        self.assertIn("r_good", result.names)
        self.assertNotIn("r_bad", result.names)


if __name__ == "__main__":
    unittest.main()
