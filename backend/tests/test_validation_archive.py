"""Tests for safe repository archive extraction."""

from __future__ import annotations

import io
import shutil
import stat
import zipfile

import pytest

from app.core.errors import ValidationError
from app.services.validation.archive import extract_revision_archive


def make_zip(entries: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries:
            archive.writestr(name, content)

    return buffer.getvalue()


def test_extracts_regular_files():
    archive = make_zip(
        [
            ("repository-sha/README.md", b"hello\n"),
            ("repository-sha/src/example.py", b"print('hello')\n"),
        ]
    )

    workspace = extract_revision_archive(archive)

    try:
        assert (workspace / "README.md").read_bytes() == b"hello\n"
        assert (workspace / "src/example.py").read_bytes() == b"print('hello')\n"
    finally:
        shutil.rmtree(workspace)


@pytest.mark.parametrize(
    "unsafe_path",
    [
        "repository-sha/../outside.txt",
        "/absolute/outside.txt",
        "repository-sha/dir\\outside.txt",
        "repository-sha/./file.txt",
    ],
)
def test_rejects_unsafe_paths(unsafe_path):
    archive = make_zip([(unsafe_path, b"unsafe")])

    with pytest.raises(ValidationError):
        extract_revision_archive(archive)


def test_rejects_symbolic_link():
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        entry = zipfile.ZipInfo("repository-sha/link")
        entry.create_system = 3
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(entry, "/etc/passwd")

    with pytest.raises(ValidationError, match="symbolic link"):
        extract_revision_archive(buffer.getvalue())


def test_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr(
        "app.services.validation.archive.MAX_SINGLE_FILE_BYTES",
        4,
    )

    archive = make_zip([("repository-sha/file.txt", b"12345")])

    with pytest.raises(ValidationError, match="oversized"):
        extract_revision_archive(archive)


def test_rejects_multiple_top_level_directories():
    archive = make_zip(
        [
            ("repository-one/file.txt", b"one"),
            ("repository-two/file.txt", b"two"),
        ]
    )

    with pytest.raises(ValidationError, match="top-level"):
        extract_revision_archive(archive)


def test_cleans_up_workspace_on_failure(monkeypatch, tmp_path):
    workspace = tmp_path / "workspace"

    def make_workspace(*, prefix):
        workspace.mkdir()
        return str(workspace)

    monkeypatch.setattr(
        "app.services.validation.archive.tempfile.mkdtemp",
        make_workspace,
    )

    archive = make_zip([("repository-sha/../outside.txt", b"unsafe")])

    with pytest.raises(ValidationError):
        extract_revision_archive(archive)

    assert not workspace.exists()
    assert not (tmp_path / "outside.txt").exists()