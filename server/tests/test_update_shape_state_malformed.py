from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trameo.core.update_shape import UpdateMalformed, shape_of


class TestUpdateShapeStateMalformed(unittest.TestCase):
    def test_truncated_state_raises_update_malformed(self) -> None:
        valid_empty_update = b"\x00\x00"
        for bad_state in (b"", b"\x01", b"\x01\x02"):
            with self.subTest(state=bad_state):
                with self.assertRaises(UpdateMalformed):
                    shape_of(valid_empty_update, state=bad_state)


if __name__ == "__main__":
    unittest.main()
