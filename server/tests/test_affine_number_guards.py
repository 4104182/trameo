from __future__ import annotations

import math
import pathlib
import unittest
from typing import Any

AFFINE_PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "transfer" / "affine.py"


def _load_image_method():
    src = AFFINE_PATH.read_text(encoding="utf-8")
    start = src.index("    def image(")
    end = src.index("\n    def attachment(", start)
    body = "\n".join(line[4:] if line.startswith("    ") else line for line in src[start:end].splitlines())
    ns: dict[str, Any] = {
        "math": math,
        "Any": Any,
        "Node": dict[str, Any],
        "media_block": lambda _f: {"type": "image", "attrs": {}},
        "tr": lambda s: s,
    }
    exec(compile(body, "affine.py", "exec"), ns)
    return ns["image"]


class _DummyCtx:
    def file(self, _sid: str, _a: Any, _b: Any) -> str:
        return "file-id"

    def warn(self, _msg: str) -> None:
        pass


class _DummySelf:
    c = _DummyCtx()


class TestAffineNumberGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.image_fn = staticmethod(_load_image_method())
        cls.dummy = _DummySelf()

    def test_image_ignores_bool_and_nonfinite_dimensions(self) -> None:
        for w, h in (
            (True, 10),
            (10, False),
            (10, float("nan")),
            (float("inf"), 10),
            (10, float("-inf")),
        ):
            with self.subTest(w=w, h=h):
                nodes = self.image_fn(self.dummy, {"width": w, "height": h})
                self.assertNotIn("naturalWidth", nodes[0]["attrs"])
                self.assertNotIn("naturalHeight", nodes[0]["attrs"])

        ok = self.image_fn(self.dummy, {"width": 640.0, "height": 480.0})
        self.assertEqual(ok[0]["attrs"]["naturalWidth"], 640)
        self.assertEqual(ok[0]["attrs"]["naturalHeight"], 480)

    def test_row_created_at_expr_rejects_bool_and_nonfinite(self) -> None:
        src = AFFINE_PATH.read_text(encoding="utf-8")
        lines = src.splitlines()
        idx = next(i for i, l in enumerate(lines) if "created_ms=" in l and "created" in l)
        if lines[idx].strip().endswith("("):
            parts = []
            for j in range(idx, len(lines)):
                parts.append(lines[j])
                if lines[j].strip().endswith("),"):
                    break
            expr = "\n".join(parts).strip().removeprefix("created_ms=").rstrip(",")
        else:
            expr = lines[idx].strip().removeprefix("created_ms=").rstrip(",")
        for bad in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                got = eval(expr, {"math": math, "created": bad})
                self.assertIsNone(got)
        self.assertEqual(eval(expr, {"math": math, "created": 1700000000000}), 1700000000000.0)


if __name__ == "__main__":
    unittest.main()
