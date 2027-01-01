"""Guard tests for fd/unlink/open hygiene in trameo.backup."""

from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "src" / "trameo" / "backup"


class BackupFdGuardsTest(unittest.TestCase):
    def test_age_fdopen_sets_write_sentinel_before_write_and_guards_unlink(self) -> None:
        src = (ROOT / "age.py").read_text(encoding="utf-8")
        # Must not leave `with os.fdopen(write, "wb") as identity:` followed by `write = -1` after the with-block.
        bad_pattern = re.compile(
            r'with\s+os\.fdopen\(write,\s*"wb"\)\s+as\s+identity:\s*\n\s+identity\.write\([^\n]+\)\s*\n\s+write\s*=\s*-1'
        )
        self.assertIsNone(
            bad_pattern.search(src),
            "age.py must mark write = -1 before writing so finally never double-closes write",
        )
        # Every tmp.unlink(missing_ok=True) in finally must be guarded against OSError.
        for match in re.finditer(r"tmp\.unlink\(missing_ok=True\)", src):
            before = src[max(0, match.start() - 80) : match.start()]
            self.assertIn(
                "suppress(OSError)",
                before,
                f"age.py tmp.unlink at offset {match.start()} must be guarded against OSError",
            )

    def test_layout_lock_open_uses_nofollow_and_fdopen_close_guard(self) -> None:
        src = (ROOT / "layout.py").read_text(encoding="utf-8")
        self.assertIn(
            "O_NOFOLLOW",
            src,
            "layout.py os.open on lock file must include O_NOFOLLOW",
        )
        self.assertNotRegex(
            src,
            r"except FileExistsError:\s*\n\s+return False\s*\n\s+with os\.fdopen\(fd,",
            "layout.py os.fdopen(fd, ...) must be guarded by except BaseException closing fd",
        )


if __name__ == "__main__":
    unittest.main()
