"""Tests for preparing a patched validation workspace."""

from __future__ import annotations

import io
import shutil
import zipfile

import pytest

from app.core.errors import ValidationError
from app.services.validation.workspace import prepare_patched_workspace


COMMIT_SHA = "0123456789abcdef0123456789abcdef01234567"


def make_archive() -> bytes:
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "repository-sha/example.py",
            "old_value = 1\n",
        )
        archive.writestr(
            "repository-sha/tests/test_example.py",
            "def test_example():\n    assert True\n",
        )

    return buffer.getvalue()


class FakeGitHub:
    def __init__(self) -> None:
        self.calls = []

    def download_revision_archive(
        self,
        repository_name: str,
        commit_sha: str,
    ) -> bytes:
        self.calls.append((repository_name, commit_sha))
        return make_archive()


def test_prepares_full_workspace_with_patch():
    github = FakeGitHub()

    patch = """\
--- a/example.py
+++ b/example.py
@@ -1 +1 @@
-old_value = 1
+new_value = 2
"""

    workspace = prepare_patched_workspace(
        github,
        "example/repository",
        COMMIT_SHA,
        patch,
    )

    try:
        assert github.calls == [("example/repository", COMMIT_SHA)]
        assert (workspace / "example.py").read_text() == "new_value = 2\n"
        assert (workspace / "tests/test_example.py").is_file()
    finally:
        shutil.rmtree(workspace)


def test_removes_workspace_if_patch_fails(monkeypatch, tmp_path):
    github = FakeGitHub()
    workspace = tmp_path / "workspace"

    def make_workspace(*, prefix):
        workspace.mkdir()
        return str(workspace)

    monkeypatch.setattr(
        "app.services.validation.archive.tempfile.mkdtemp",
        make_workspace,
    )

    patch = """\
--- a/example.py
+++ b/example.py
@@ -1 +1 @@
-wrong_content = 1
+new_value = 2
"""

    with pytest.raises(ValidationError):
        prepare_patched_workspace(
            github,
            "example/repository",
            COMMIT_SHA,
            patch,
        )

    assert not workspace.exists()

def test_validation_service_prepares_real_revision(monkeypatch, tmp_path):
    """The real-adapter branch must use the review's recorded head SHA."""
    from types import SimpleNamespace

    from app.models.repository import Repository
    from app.models.review import ReviewRun
    from app.services.validation.service import ValidationService

    review = SimpleNamespace(
        id="review-1",
        repository_id="repo-1",
        head_sha=COMMIT_SHA,
    )
    repository = SimpleNamespace(full_name="example/repository")
    patch = SimpleNamespace(unified_diff="example diff")
    github = SimpleNamespace(is_mock=False)

    class FakeDatabase:
        def get(self, model, record_id):
            if model is ReviewRun and record_id == "review-1":
                return review
            if model is Repository and record_id == "repo-1":
                return repository
            return None

    calls = []

    def fake_prepare(**kwargs):
        calls.append(kwargs)
        return tmp_path

    monkeypatch.setattr(
        "app.services.validation.service.prepare_patched_workspace",
        fake_prepare,
    )

    service = object.__new__(ValidationService)
    service.db = FakeDatabase()
    service.repositories = SimpleNamespace(github=github)

    result = service._build_workspace("review-1", patch)

    assert result == tmp_path
    assert calls == [
        {
            "github": github,
            "repository_name": "example/repository",
            "commit_sha": COMMIT_SHA,
            "unified_diff": "example diff",
        }
    ]