"""Tests for applying patches to a validation workspace."""

from pathlib import Path

import pytest

from app.core.errors import ValidationError
from app.services.validation.workspace_patch import apply_patch_to_workspace


def test_applies_patch_to_existing_file(tmp_path: Path):
    target = tmp_path / "example.py"
    target.write_text("old_value = 1\n", encoding="utf-8")

    patch = """\
--- a/example.py
+++ b/example.py
@@ -1 +1 @@
-old_value = 1
+new_value = 2
"""

    apply_patch_to_workspace(tmp_path, patch)

    assert target.read_text(encoding="utf-8") == "new_value = 2\n"


def test_rejects_context_mismatch_without_changing_file(tmp_path: Path):
    target = tmp_path / "example.py"
    target.write_text("actual_value = 1\n", encoding="utf-8")

    patch = """\
--- a/example.py
+++ b/example.py
@@ -1 +1 @@
-other_value = 1
+new_value = 2
"""

    with pytest.raises(ValidationError):
        apply_patch_to_workspace(tmp_path, patch)

    assert target.read_text(encoding="utf-8") == "actual_value = 1\n"


def test_rejects_path_traversal(tmp_path: Path):
    patch = """\
--- a/../outside.py
+++ b/../outside.py
@@ -1 +1 @@
-old
+new
"""

    with pytest.raises(ValidationError):
        apply_patch_to_workspace(tmp_path, patch)


def test_rejects_new_file(tmp_path: Path):
    patch = """\
--- /dev/null
+++ b/new_file.py
@@ -0,0 +1 @@
+value = 1
"""

    with pytest.raises(ValidationError, match="existing files only"):
        apply_patch_to_workspace(tmp_path, patch)


def test_rejects_deleted_file(tmp_path: Path):
    patch = """\
--- a/example.py
+++ /dev/null
@@ -1 +0,0 @@
-old_value = 1
"""

    with pytest.raises(ValidationError, match="existing files only"):
        apply_patch_to_workspace(tmp_path, patch)


def test_rejects_rename(tmp_path: Path):
    patch = """\
--- a/old_name.py
+++ b/new_name.py
@@ -1 +1 @@
-old_value = 1
+new_value = 2
"""

    with pytest.raises(ValidationError, match="existing files only"):
        apply_patch_to_workspace(tmp_path, patch)


def test_rejects_symbolic_link(tmp_path: Path):
    outside = tmp_path.parent / f"{tmp_path.name}-outside.py"
    outside.write_text("old_value = 1\n", encoding="utf-8")

    link = tmp_path / "example.py"
    link.symlink_to(outside)

    patch = """\
--- a/example.py
+++ b/example.py
@@ -1 +1 @@
-old_value = 1
+new_value = 2
"""

    try:
        with pytest.raises(ValidationError, match="symbolic link"):
            apply_patch_to_workspace(tmp_path, patch)

        assert outside.read_text(encoding="utf-8") == "old_value = 1\n"
    finally:
        outside.unlink(missing_ok=True)