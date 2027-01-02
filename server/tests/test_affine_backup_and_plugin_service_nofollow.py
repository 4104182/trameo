import os
import re
import stat
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src" / "trameo"
AFF_PY = ROOT / "transfer" / "affine_backup.py"
SVC_PY = ROOT / "plugins" / "service.py"


def _load_block(path: Path, pattern: str, extra_ns: dict):
    source = path.read_text(encoding="utf-8")
    m = re.search(pattern, source, re.DOTALL)
    assert m is not None, f"Could not slice block from {path}"
    ns = {"Path": Path, "os": os, "stat": stat, **extra_ns}
    exec(compile(m.group(1), str(path), "exec"), ns)
    return ns


class AffineBackupAndPluginServiceNoFollowTest(unittest.TestCase):
    def test_is_backup_refuses_symlink(self):
        ns = _load_block(
            AFF_PY,
            r"(def _open_regular_read\(.*?)(?=\n\n# Yjs to plain JSON)",
            {"SQLITE_MAGIC": b"SQLite format 3\x00"},
        )
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / "secret.affine"
            secret.write_bytes(b"SQLite format 3\x00")
            link = Path(d) / "upload.affine"
            os.symlink(secret, link)
            with self.assertRaises(OSError):
                ns["is_backup"](link)

    def test_is_backup_refuses_fifo(self):
        ns = _load_block(
            AFF_PY,
            r"(def _open_regular_read\(.*?)(?=\n\n# Yjs to plain JSON)",
            {"SQLITE_MAGIC": b"SQLite format 3\x00"},
        )
        with tempfile.TemporaryDirectory() as d:
            fifo = Path(d) / "upload.affine"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["is_backup"](fifo)

    def test_is_backup_regular_file_ok(self):
        ns = _load_block(
            AFF_PY,
            r"(def _open_regular_read\(.*?)(?=\n\n# Yjs to plain JSON)",
            {"SQLITE_MAGIC": b"SQLite format 3\x00"},
        )
        with tempfile.TemporaryDirectory() as d:
            valid = Path(d) / "valid.affine"
            valid.write_bytes(b"SQLite format 3\x00payload")
            self.assertTrue(ns["is_backup"](valid))

    def test_open_new_write_refuses_existing_symlink_and_file(self):
        ns = _load_block(
            SVC_PY,
            r"(def _open_new_write\(.*?)(?=\n\nclass ExtensionService:)",
            {},
        )
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "real.zip"
            target.write_bytes(b"keep")
            link = Path(d) / "upload.zip"
            os.symlink(target, link)
            with self.assertRaises(FileExistsError):
                ns["_open_new_write"](link)
            fresh = Path(d) / "fresh.zip"
            with ns["_open_new_write"](fresh) as handle:
                handle.write(b"ok")
            self.assertEqual(fresh.read_bytes(), b"ok")


if __name__ == "__main__":
    unittest.main()
