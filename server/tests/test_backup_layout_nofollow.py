from __future__ import annotations

import contextlib
import json
import os
import pathlib
import stat
import tempfile
import unittest
from pathlib import Path
from typing import Any

LAYOUT_PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "backup" / "layout.py"


def _load_layout_helpers():
    src = LAYOUT_PATH.read_text(encoding="utf-8")
    # Compatibility shim for Python <3.14 running files with PEP 758 except syntax.
    src = src.replace("except OSError, ValueError:", "except (OSError, ValueError):")
    start = src.index("def write_json(")
    end = src.index("\n\n@dataclass(", start)
    ns: dict[str, Any] = {
        "contextlib": contextlib,
        "os": os,
        "json": json,
        "stat": stat,
        "Path": Path,
        "Any": Any,
    }
    exec(compile(src[start:end], "layout.py", "exec"), ns)
    return ns["write_json"], ns["read_json"]


class TestBackupLayoutNoFollow(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        write_json, read_json = _load_layout_helpers()
        cls.write_json = staticmethod(write_json)
        cls.read_json = staticmethod(read_json)

    def test_read_json_rejects_symlink_and_reads_regular_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target.json"
            target.write_text('{"ok": true}\n', encoding="utf-8")
            link = root / "manifest.json"
            link.symlink_to(target)

            self.assertEqual(self.read_json(target), {"ok": True})
            self.assertIsNone(self.read_json(link))

    def test_write_json_does_not_overwrite_symlink_target_of_tmp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            victim = root / "victim.txt"
            victim.write_text("KEEP", encoding="utf-8")
            dest = root / "manifest.json"
            tmp_link = root / f".{dest.name}.tmp"
            tmp_link.symlink_to(victim)

            with self.assertRaises(FileExistsError):
                self.write_json(dest, {"written": True})
            self.assertEqual(victim.read_text(encoding="utf-8"), "KEEP")

            tmp_link.unlink()
            self.write_json(dest, {"written": True})
            self.assertEqual(self.read_json(dest), {"written": True})


if __name__ == "__main__":
    unittest.main()
