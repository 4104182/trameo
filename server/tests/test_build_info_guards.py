import json
import logging
import os
import re
import stat
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

BI_PY = Path(__file__).resolve().parent.parent / "src" / "trameo" / "build_info.py"


@dataclass(frozen=True)
class _BuildInfo:
    commit: str
    release: bool
    date: str


def _load_from_file():
    source = BI_PY.read_text(encoding="utf-8")
    m = re.search(
        r"(def _reject_json_constant\(.*?)(?=\n\n(?:def (?!_read_regular_text|_from_file)|@|\Z))",
        source,
        re.DOTALL,
    )
    assert m is not None, "_from_file block not found"
    block = m.group(1).replace("except OSError, ValueError:", "except (OSError, ValueError):")
    ns = {
        "Path": Path,
        "os": os,
        "stat": stat,
        "json": json,
        "BuildInfo": _BuildInfo,
        "logger": logging.getLogger("test_build_info"),
    }
    exec(compile(block, str(BI_PY), "exec"), ns)
    return ns["_from_file"]


class BuildInfoGuardsTest(unittest.TestCase):
    def test_rejects_non_object_json_without_crashing(self):
        fn = _load_from_file()
        with tempfile.TemporaryDirectory() as d:
            for payload in ("[]", '"hello"', "null", "123"):
                p = Path(d) / "build.json"
                p.write_text(payload, encoding="utf-8")
                self.assertIsNone(fn(p))

    def test_refuses_symlink_and_fifo(self):
        fn = _load_from_file()
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / "real.json"
            real.write_text('{"commit":"abc123def456","release":true,"date":"2027-01-01"}', encoding="utf-8")
            link = Path(d) / "build.json"
            os.symlink(real, link)
            self.assertIsNone(fn(link))
            fifo = Path(d) / "pipe.json"
            os.mkfifo(fifo)
            self.assertIsNone(fn(fifo))
            info = fn(real)
            self.assertIsNotNone(info)
            self.assertEqual(info.commit, "abc123def456")
            self.assertTrue(info.release)


if __name__ == "__main__":
    unittest.main()
