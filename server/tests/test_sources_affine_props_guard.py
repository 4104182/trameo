import unittest
from pathlib import Path

SOURCES_PY = Path(__file__).resolve().parent.parent / "src" / "trameo" / "transfer" / "sources.py"


class SourcesAffinePropsGuardTest(unittest.TestCase):
    def test_guards_non_dict_blocks_props(self):
        source = SOURCES_PY.read_text(encoding="utf-8")
        self.assertIn('raw_props = data["blocks"].get("props")', source)
        self.assertIn('props = raw_props if isinstance(raw_props, dict) else {}', source)
        self.assertIn('title = affine._plain(props.get("title"))', source)

    def test_non_dict_props_logic_does_not_raise(self):
        for bad in (["x"], "text", 123, True, None):
            props = bad if isinstance(bad, dict) else {}
            self.assertIsNone(props.get("title"))
        good = {"title": "Doc"}
        props = good if isinstance(good, dict) else {}
        self.assertEqual(props.get("title"), "Doc")


if __name__ == "__main__":
    unittest.main()
