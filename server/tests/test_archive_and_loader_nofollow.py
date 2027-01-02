import os
import re
import stat
import tempfile
import unittest
from pathlib import Path
from typing import IO

SRC = Path(__file__).resolve().parent.parent / "src" / "trameo"
ARC_PY = SRC / "transfer" / "archive.py"
LDR_PY = SRC / "plugins" / "loader.py"


def _load_block(path: Path, pattern: str, extra_ns: dict):
    source = path.read_text(encoding="utf-8")
    m = re.search(pattern, source, re.DOTALL)
    assert m is not None, f"block not found in {path}"
    ns = {"Path": Path, "os": os, "stat": stat, "IO": IO, **extra_ns}
    exec(compile(m.group(1), str(path), "exec"), ns)
    return ns


class ArchiveAndLoaderNoFollowTest(unittest.TestCase):
    def test_archive_open_refuses_symlink_and_fifo_and_returns_fstat_size(self):
        ns = _load_block(
            ARC_PY,
            r"(def _open_regular_read\(.*?)(?=\n\nclass Archive:)",
            {},
        )
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / "real.zip"
            real.write_bytes(b"1234567")
            link = Path(d) / "link.zip"
            os.symlink(real, link)
            with self.assertRaises(OSError):
                ns["_open_regular_read"](link)
            fifo = Path(d) / "pipe.zip"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_open_regular_read"](fifo)
            handle, size = ns["_open_regular_read"](real)
            with handle:
                self.assertEqual(size, 7)
                self.assertEqual(handle.read(), b"1234567")

    def test_loader_helpers_refuse_symlink_fifo_and_existing_write(self):
        ns = _load_block(
            LDR_PY,
            r"(def _read_regular_text\(.*?)(?=\n\ndef read_state\()",
            {},
        )
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / "state.json"
            real.write_text('{"modules":[]}\n', encoding="utf-8")
            link = Path(d) / "link.json"
            os.symlink(real, link)
            with self.assertRaises(OSError):
                ns["_read_regular_text"](link)
            fifo = Path(d) / "pipe.json"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_read_regular_text"](fifo)
            self.assertEqual(ns["_read_regular_text"](real), '{"modules":[]}\n')
            with self.assertRaises(FileExistsError):
                ns["_write_new_text"](link, "overwrite")
            self.assertEqual(real.read_text(encoding="utf-8"), '{"modules":[]}\n')
            fresh = Path(d) / "fresh.json"
            ns["_write_new_text"](fresh, "ok")
            self.assertEqual(fresh.read_text(encoding="utf-8"), "ok")


if __name__ == "__main__":
    unittest.main()
