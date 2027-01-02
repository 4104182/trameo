import hashlib
import os
import re
import secrets
import stat
import tempfile
import unittest
from pathlib import Path

RUN_PY = Path(__file__).resolve().parent.parent / "src" / "trameo" / "backup" / "run.py"


def _load_helpers():
    source = RUN_PY.read_text(encoding="utf-8")
    # Slice the helper + target functions directly so the test also runs on Python 3.13
    # (run.py uses PEP 758 syntax elsewhere in the module).
    m = re.search(
        r"(def _open_regular_read\(.*?)(?=\n\ndef _source_blob\()",
        source,
        re.DOTALL,
    )
    assert m is not None, "Could not locate backup/run.py helper block"
    ns = {
        "Path": Path,
        "hashlib": hashlib,
        "os": os,
        "stat": stat,
        "secrets": secrets,
        "_CHUNK": 1024 * 1024,
    }
    exec(compile(m.group(1), str(RUN_PY), "exec"), ns)
    return ns


class BackupRunNoFollowSafetyTest(unittest.TestCase):
    def test_sha256_refuses_symlink(self):
        ns = _load_helpers()
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / "secret.bin"
            secret.write_bytes(b"SECRET")
            link = Path(d) / "blob"
            os.symlink(secret, link)
            with self.assertRaises(OSError):
                ns["_sha256"](link)

    def test_sha256_refuses_fifo_without_blocking(self):
        ns = _load_helpers()
        with tempfile.TemporaryDirectory() as d:
            fifo = Path(d) / "pipe"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_sha256"](fifo)

    def test_copy_hashed_refuses_symlink_source(self):
        ns = _load_helpers()
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / "secret.bin"
            secret.write_bytes(b"SECRET")
            link = Path(d) / "src"
            os.symlink(secret, link)
            dst = Path(d) / "dst"
            with self.assertRaises(OSError):
                ns["_copy_hashed"](link, dst)
            self.assertFalse(dst.exists())

    def test_copy_hashed_regular_file_ok(self):
        ns = _load_helpers()
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "src.bin"
            src.write_bytes(b"hello backup")
            dst = Path(d) / "out" / "dst.bin"
            digest = ns["_copy_hashed"](src, dst)
            self.assertEqual(digest, hashlib.sha256(b"hello backup").hexdigest())
            self.assertEqual(dst.read_bytes(), b"hello backup")


if __name__ == "__main__":
    unittest.main()
