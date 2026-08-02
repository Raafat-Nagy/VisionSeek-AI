"""Fast unit tests for dataset-upload path and archive protections."""
import io
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.config import settings
from app.services.search_service import SearchService


def test_save_file_rejects_path_traversal(tmp_path: Path):
    with pytest.raises(ValueError, match="escapes"):
        SearchService._save_file(b"data", "../../outside.jpg", tmp_path / "images")


def test_save_file_keeps_nested_path_inside_target(tmp_path: Path):
    relative, size = SearchService._save_file(b"data", "nested/image.jpg", tmp_path / "images")
    assert relative == Path("nested/image.jpg")
    assert size == 4
    assert (tmp_path / "images" / relative).read_bytes() == b"data"


def test_invalid_zip_is_rejected(tmp_path: Path):
    service = SearchService.__new__(SearchService)
    invalid = tmp_path / "invalid.zip"
    invalid.write_bytes(b"not a zip")
    with pytest.raises(HTTPException) as error:
        service._process_zip_upload(invalid, mode="append", destination=tmp_path / "images")
    assert error.value.status_code == 400
