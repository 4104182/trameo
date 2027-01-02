import os
import re
import stat
import tempfile
import unittest
from pathlib import Path

IMP_PY = Path(__file__).resolve().parent.parent / "src" / "trameo" / "core" / "modules" / "imports.py"


def _load_helper():
    source = IMP_PY.read_text(encoding="utf-8")
    m = re.search(r"(def _read_regular_text\(.*?)(?=\n\ndef _python_imports\()", source, re.DOTALL)
    assert m is not None, "_read_regular_text not found"
    ns = {"Path": Path, "os": os, "stat": stat}
    exec(compile(m.group(1), str(IMP_PY), "exec"), ns)
    return ns["_read_regular_text"]


class ModulesImportsNoFollowTest(unittest.TestCase):
    def test_refuses_symlink_and_fifo(self):
        fn = _load_helper()
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / "secret.py"
            real.write_text("import os\n", encoding="utf-8")
            link = Path(d) / "link.py"
            os.symlink(real, link)
            with self.assertRaises(OSError):
                fn(link)
            fifo = Path(d) / "pipe.py"
            os.mkfifo(fifo)
            with self.assertRaises(OSError):
                fn(fifo)
            self.assertEqual(fn(real), "import os\n")

    def test_core_imports_skips_symlinks(self):
        source = IMP_PY.read_text(encoding="utf-8")
        self.assertIn("if path.is_symlink() or not path.is_file()", source)


if __name__ == "__main__":
    unittest.main()
