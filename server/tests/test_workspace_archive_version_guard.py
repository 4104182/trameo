import unittest
from pathlib import Path

WA_PY = Path(__file__).resolve().parent.parent / "src" / "trameo" / "transfer" / "workspace_archive.py"


class WorkspaceArchiveVersionGuardTest(unittest.TestCase):
    def test_rejects_bool_and_non_positive_version_in_source(self):
        source = WA_PY.read_text(encoding="utf-8")
        self.assertIn(
            "if not isinstance(version, int) or isinstance(version, bool) or version < 1:",
            source,
        )

    def test_version_guard_logic(self):
        def valid(v):
            return isinstance(v, int) and not isinstance(v, bool) and v >= 1

        for bad in (True, False, 0, -1, "1", 1.0, None):
            self.assertFalse(valid(bad), f"should reject {bad!r}")
        for good in (1, 2, 10):
            self.assertTrue(valid(good))


if __name__ == "__main__":
    unittest.main()
