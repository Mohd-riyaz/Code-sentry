"""Apply supported patches to an extracted validation workspace."""

from __future__ import annotations

from pathlib import Path

from app.core.errors import ValidationError
from app.services.patches.diff import (
    apply_diff,
    parse_unified_diff,
    validate_paths,
)


def apply_patch_to_workspace(workspace: Path, unified_diff: str) -> None:
    """Apply modifications to existing regular files.

    New files, deleted files, and renames are not yet supported.
    The caller owns the temporary workspace and must clean it up on failure.
    """
    root = workspace.resolve()

    if not root.is_dir():
        raise ValidationError("Validation workspace is unavailable.")

    parsed = parse_unified_diff(unified_diff)

    paths: list[str] = []

    for diff_file in parsed.files:
        if (
            diff_file.old_path == "/dev/null"
            or diff_file.new_path == "/dev/null"
            or diff_file.old_path != diff_file.new_path
        ):
            raise ValidationError(
                "Validation currently supports modifications to existing "
                "files only; additions, deletions, and renames are unsupported."
            )

        paths.extend([diff_file.old_path, diff_file.new_path])

    validate_paths(paths)

    # Prepare all changes before writing any of them.
    changes: list[tuple[Path, str]] = []
    seen: set[str] = set()

    for diff_file in parsed.files:
        relative_path = diff_file.new_path

        if relative_path in seen:
            raise ValidationError(
                f"Patch contains duplicate file sections: '{relative_path}'."
            )

        seen.add(relative_path)

        target = root / relative_path

        # Refuse symlinks in every component of the path.
        current = root
        for part in Path(relative_path).parts:
            current = current / part
            if current.is_symlink():
                raise ValidationError(
                    f"Patch path contains a symbolic link: '{relative_path}'."
                )

        resolved = target.resolve()

        if not resolved.is_relative_to(root) or not target.is_file():
            raise ValidationError(
                f"Patch file is missing or outside the workspace: "
                f"'{relative_path}'."
            )

        try:
            content = target.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise ValidationError(
                f"Cannot read patch file as UTF-8: '{relative_path}'."
            ) from exc

        updated = apply_diff(content, diff_file)
        changes.append((target, updated))

    for target, updated in changes:
        try:
            target.write_text(updated, encoding="utf-8")
        except OSError as exc:
            raise ValidationError(
                "Could not write the patch to the validation workspace."
            ) from exc