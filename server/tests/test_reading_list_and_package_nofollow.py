import hashlib
import os
import re
import stat
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src" / "trameo"
RL_PY = ROOT / "api" / "v1" / "reading_list.py"
PKG_PY = ROOT / "plugins" / "package.py"


def _load_block(path: Path, pattern: str, extra_ns: dict):
    source = path.read_text(encoding="utf-8")
    m = re.search(pattern, source, re.DOTALL)
    assert m is not None, f"Could not slice block from {path}"
    ns = {"Path": Path, "os": os, "stat": stat, **extra_ns}
    exec(compile(m.group(1), str(path), "exec"), ns)
    return ns


class ReadingListAndPackageNoFollowTest(unittest.TestCase):
    def test_reading_list_open_refuses_symlink(self):
        ns = _load_block(
            RL_PY,
            r"(def _open_regular_read\(.*?)(?=\n\ndef _sizes\()",
            {},
        )
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / "secret.bin"
            secret.write_bytes(b"SECRET")
            link = Path(d) / "img"
            os.symlink(secret, link)
            with self.assertRaises(OSError):
                ns["_open_regular_read"](link)

    def test_reading_list_open_refuses_fifo(self):
        ns = _load_block(
            RL_PY,
            r"(def _open_regular_read\(.*?)(?=\n\ndef _sizes\()",
            {},
        )
        with tempfile.TemporaryDirectory() as d:
            fifo = Path(d) / "pipe"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_open_regular_read"](fifo)

    def test_package_sha256_file_refuses_symlink_and_fifo(self):
        ns = _load_block(
            PKG_PY,
            r"(def _open_regular_read\(.*?)(?=\n\ndef trusted_keys\()",
            {"hashlib": hashlib},
        )
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / "secret.bin"
            secret.write_bytes(b"SECRET")
            link = Path(d) / "pkg.zip"
            os.symlink(secret, link)
            with self.assertRaises(OSError):
                ns["sha256_file"](link)
            fifo = Path(d) / "pkg.pipe"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["sha256_file"](fifo)

    def test_package_sha256_file_regular_file_ok(self):
        ns = _load_block(
            PKG_PY,
            r"(def _open_regular_read\(.*?)(?=\n\ndef trusted_keys\()",
            {"hashlib": hashlib},
        )
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "mod.zip"
            f.write_bytes(b"trameo module")
            self.assertEqual(
                ns["sha256_file"](f),
                hashlib.sha256(b"trameo module").hexdigest(),
            )


if __name__ == "__main__":
    unittest.main()
