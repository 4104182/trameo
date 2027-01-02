import os
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src" / "trameo" / "api" / "v1"


def _load_helper(path: Path):
    source = path.read_text(encoding="utf-8")
    m = re.search(
        r"(def _open_new_write\(path: Path\):.*?return os\.fdopen.*?\n\s+raise\n)",
        source,
        re.DOTALL,
    )
    assert m is not None, f"_open_new_write not found in {path}"
    ns = {"Path": Path, "os": os}
    exec(compile(m.group(1), str(path), "exec"), ns)
    return ns["_open_new_write"]


class UploadEndpointsNoFollowTest(unittest.TestCase):
    def test_extensions_upload_refuses_symlink_and_existing_file(self):
        fn = _load_helper(ROOT / "extensions.py")
        with tempfile.TemporaryDirectory() as d:
            victim = Path(d) / "victim.zip"
            victim.write_bytes(b"KEEP")
            link = Path(d) / "upload.zip"
            os.symlink(victim, link)
            with self.assertRaises(FileExistsError):
                fn(link)
            self.assertEqual(victim.read_bytes(), b"KEEP")
            fresh = Path(d) / "fresh.zip"
            with fn(fresh) as out:
                out.write(b"ok")
            self.assertEqual(fresh.read_bytes(), b"ok")

    def test_imports_upload_refuses_symlink_and_existing_file(self):
        fn = _load_helper(ROOT / "imports.py")
        with tempfile.TemporaryDirectory() as d:
            victim = Path(d) / "victim.part"
            victim.write_bytes(b"KEEP")
            link = Path(d) / "upload.part"
            os.symlink(victim, link)
            with self.assertRaises(FileExistsError):
                fn(link)
            self.assertEqual(victim.read_bytes(), b"KEEP")
            fresh = Path(d) / "fresh.part"
            with fn(fresh) as out:
                out.write(b"ok")
            self.assertEqual(fresh.read_bytes(), b"ok")


if __name__ == "__main__":
    unittest.main()
