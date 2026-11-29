"""Prepare a patched repository revision for validation."""

from __future__ import annotations

import shutil
from pathlib import Path

from app.services.github.base import GitHubAdapter
from app.services.validation.archive import extract_revision_archive
from app.services.validation.workspace_patch import apply_patch_to_workspace


def prepare_patched_workspace(
    github: GitHubAdapter,
    repository_name: str,
    commit_sha: str,
    unified_diff: str,
) -> Path:
    """Download a revision, extract it, and apply a supported patch.

    The caller owns the returned directory and must remove it after use.
    If patch application fails, this function removes the workspace.
    """
    archive = github.download_revision_archive(repository_name, commit_sha)
    workspace = extract_revision_archive(archive)

    try:
        apply_patch_to_workspace(workspace, unified_diff)
    except Exception:
        shutil.rmtree(workspace, ignore_errors=True)
        raise

    return workspace