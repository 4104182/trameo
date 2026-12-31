from pathlib import Path

import pytest

from trameo.files.storage import LocalStorage


def test_local_storage_path_rejects_trailing_newline_and_non_str(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    valid = "a" * 64

    assert storage.path(valid) == tmp_path / "sha256" / "aa" / "aa" / valid

    for bad in (f"{valid}\n", valid.upper(), "a" * 63, "../" + "a" * 61, None, 123):
        with pytest.raises(ValueError, match="invalid digest"):
            storage.path(bad)  # type: ignore[arg-type]


def test_local_storage_stored_ignores_trailing_newline_filename(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    valid = "b" * 64
    blob_dir = tmp_path / "sha256" / "bb" / "bb"
    blob_dir.mkdir(parents=True)
    (blob_dir / valid).write_bytes(b"ok")
    (blob_dir / f"{valid}\n").write_bytes(b"bad")

    assert list(storage.stored()) == [valid]
