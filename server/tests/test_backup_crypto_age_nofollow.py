import os
import re
import stat
import tempfile
import unittest
from pathlib import Path

BACKUP = Path(__file__).resolve().parent.parent / "src" / "trameo" / "backup"


def _load_helpers(path: Path, anchor: str):
    source = path.read_text(encoding="utf-8")
    m = re.search(rf"(def _open_regular_read\(.*?)(?=\n\nclass {anchor}:)", source, re.DOTALL)
    assert m is not None, f"helpers not found in {path}"
    ns = {"Path": Path, "os": os, "stat": stat}
    exec(compile(m.group(1), str(path), "exec"), ns)
    return ns


class BackupCryptoAgeNoFollowTest(unittest.TestCase):
    def test_crypto_helpers_refuse_symlink_fifo_and_existing_write(self):
        ns = _load_helpers(BACKUP / "crypto.py", "Sealer")
        self._check(ns)

    def test_age_helpers_refuse_symlink_fifo_and_existing_write(self):
        ns = _load_helpers(BACKUP / "age.py", "AgeSealer")
        self._check(ns)

    def _check(self, ns):
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / "secret.bin"
            secret.write_bytes(b"SECRET")
            link = Path(d) / "link.bin"
            os.symlink(secret, link)
            with self.assertRaises(OSError):
                ns["_open_regular_read"](link)
            fifo = Path(d) / "pipe"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                ns["_open_regular_read"](fifo)
            with ns["_open_regular_read"](secret) as f:
                self.assertEqual(f.read(), b"SECRET")
            with self.assertRaises(FileExistsError):
                ns["_open_new_write"](link)
            self.assertEqual(secret.read_bytes(), b"SECRET")
            fresh = Path(d) / "fresh.tmp"
            with ns["_open_new_write"](fresh) as f:
                f.write(b"ok")
            self.assertEqual(fresh.read_bytes(), b"ok")


if __name__ == "__main__":
    unittest.main()
