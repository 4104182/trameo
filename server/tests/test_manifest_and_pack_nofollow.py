import os
import re
import stat
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "trameo"
MAN_PY = SRC / "core" / "modules" / "manifest.py"
PCK_PY = SRC / "plugins" / "pack.py"


def _load_block(path: Path, pattern: str):
    source = path.read_text(encoding="utf-8")
    m = re.search(pattern, source, re.DOTALL)
    assert m is not None, f"helper block not found in {path}"
    ns = {"Path": Path, "os": os, "stat": stat}
    exec(compile(m.group(1), str(path), "exec"), ns)
    return ns


class ManifestAndPackNoFollowTest(unittest.TestCase):
    def test_manifest_read_refuses_symlink_and_fifo(self):
        ns = _load_block(MAN_PY, r"(def _read_regular_text\(.*?)(?=\n\ndef read_manifest\()")
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / "secret.json"
            real.write_text('{"id":"mod"}', encoding="utf-8")
            link = Path(d) / "trameo-module.json"
            os.symlink(real, link)
            with self.assertRaises(OSError):
                ns["_read_regular_text"](link)
            fifo = Path(d) / "pipe.json"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_read_regular_text"](fifo)
            self.assertEqual(ns["_read_regular_text"](real), '{"id":"mod"}')

    def test_pack_read_refuses_symlink_and_fifo(self):
        ns = _load_block(PCK_PY, r"(def _read_regular_bytes\(.*?)(?=\n\ndef pack\()")
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / "asset.js"
            real.write_bytes(b"export default 1;")
            link = Path(d) / "link.js"
            os.symlink(real, link)
            with self.assertRaises(OSError):
                ns["_read_regular_bytes"](link)
            fifo = Path(d) / "pipe.js"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_read_regular_bytes"](fifo)
            self.assertEqual(ns["_read_regular_bytes"](real), b"export default 1;")


if __name__ == "__main__":
    unittest.main()
