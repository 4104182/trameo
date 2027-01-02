from __future__ import annotations

import ast
import unittest
from pathlib import Path
from typing import Any


IMPORTER_PATH = Path(__file__).resolve().parents[1] / "src" / "trameo" / "api" / "importer.py"


def _load_set_image_sizes():
    source = IMPORTER_PATH.read_text(encoding="utf-8")
    start = source.index("def _set_image_sizes(")
    lines = source[start:].splitlines(keepends=True)
    body = [lines[0]]
    for line in lines[1:]:
        if line.strip() and not line[0].isspace():
            break
        body.append(line)
    func_src = "".join(body)
    ast.parse(func_src, filename=str(IMPORTER_PATH))
    ns: dict[str, Any] = {"Any": Any}
    exec(compile(func_src, str(IMPORTER_PATH), "exec"), ns)
    return ns["_set_image_sizes"]


class TestApiImporterImageSizesGuards(unittest.TestCase):
    def test_tolerates_malformed_nodes_attrs_and_content(self) -> None:
        set_image_sizes = _load_set_image_sizes()
        doc: dict[str, Any] = {
            "type": "doc",
            "content": [
                "not-a-dict",
                {"type": "image", "attrs": None},
                {"type": "image", "attrs": "bad"},
                {"type": "paragraph", "content": 123},
                {"type": "image", "attrs": {"fileId": "img-1"}},
            ],
        }
        set_image_sizes(doc, {"img-1": (800, 600)})
        self.assertEqual(
            doc["content"][4]["attrs"],
            {"fileId": "img-1", "naturalWidth": 800, "naturalHeight": 600},
        )
        set_image_sizes("not-a-dict", {"img-1": (800, 600)})  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
