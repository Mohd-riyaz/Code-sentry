"""Safely extract a bounded GitHub ZIP archive into a temporary workspace.

This helper only extracts files. It does not execute repository code or verify
that a patch is correct.
"""

from __future__ import annotations

import io
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from app.core.errors import ValidationError


MAX_ARCHIVE_FILES = 10_000
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024
MAX_SINGLE_FILE_BYTES = 20 * 1024 * 1024


def extract_revision_archive(archive: bytes) -> Path:
    """Extract a GitHub ZIP into a new temporary workspace.

    The caller owns the returned directory and must remove it when finished.
    On failure, this function removes the directory before raising.
    """
    workspace = Path(tempfile.mkdtemp(prefix="codesentry-revision-"))

    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as zip_file:
            entries = zip_file.infolist()

            if not entries:
                raise ValidationError("Repository archive is empty.")

            if len(entries) > MAX_ARCHIVE_FILES:
                raise ValidationError("Repository archive has too many entries.")

            root_name: str | None = None
            seen_paths: set[str] = set()
            declared_total = 0
            validated: list[tuple[zipfile.ZipInfo, Path]] = []

            # Validate every entry before extracting any file.
            for entry in entries:
                name = entry.filename

                if (
                    not name
                    or "\x00" in name
                    or "\\" in name
                    or name.startswith("/")
                ):
                    raise ValidationError("Archive contains an unsafe path.")

                # Reject empty, current-directory, and parent-directory parts.
                raw_parts = name.rstrip("/").split("/")

                if any(part in ("", ".", "..") for part in raw_parts):
                    raise ValidationError("Archive contains path traversal.")

                if ":" in raw_parts[0]:
                    raise ValidationError("Archive contains an unsafe root path.")

                if root_name is None:
                    root_name = raw_parts[0]
                elif raw_parts[0] != root_name:
                    raise ValidationError(
                        "Archive contains more than one top-level directory."
                    )

                # GitHub archives contain a top-level repository directory.
                if len(raw_parts) == 1:
                    if not entry.is_dir():
                        raise ValidationError(
                            "Archive contains a file outside its root directory."
                        )
                    continue

                relative_parts = raw_parts[1:]

                if any(":" in part for part in relative_parts):
                    raise ValidationError("Archive contains an unsafe path.")

                relative = PurePosixPath(*relative_parts)
                relative_name = relative.as_posix()

                if relative_name in seen_paths:
                    raise ValidationError("Archive contains duplicate paths.")

                seen_paths.add(relative_name)

                if entry.flag_bits & 0x1:
                    raise ValidationError("Encrypted archive entries are unsupported.")

                # ZIP entries created on Unix can describe symlinks or other
                # special files. Accept only regular files and directories.
                mode = (entry.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)

                if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ValidationError(
                        "Archive contains a symbolic link or special file."
                    )

                if entry.is_dir():
                    if file_type not in (0, stat.S_IFDIR):
                        raise ValidationError("Archive directory type is invalid.")
                elif file_type not in (0, stat.S_IFREG):
                    raise ValidationError("Archive file type is invalid.")

                if entry.file_size > MAX_SINGLE_FILE_BYTES:
                    raise ValidationError("Archive contains an oversized file.")

                declared_total += entry.file_size

                if declared_total > MAX_EXTRACTED_BYTES:
                    raise ValidationError(
                        "Archive exceeds the extracted-size limit."
                    )

                target = workspace.joinpath(*relative.parts)
                validated.append((entry, target))

            extracted_total = 0

            for entry, target in validated:
                if entry.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                target.parent.mkdir(parents=True, exist_ok=True)

                # Exclusive creation prevents overwriting an existing path.
                with zip_file.open(entry, "r") as source, target.open("xb") as output:
                    file_total = 0

                    while chunk := source.read(64 * 1024):
                        file_total += len(chunk)
                        extracted_total += len(chunk)

                        if file_total > MAX_SINGLE_FILE_BYTES:
                            raise ValidationError(
                                "Archive file exceeded the size limit."
                            )

                        if extracted_total > MAX_EXTRACTED_BYTES:
                            raise ValidationError(
                                "Archive exceeded the extracted-size limit."
                            )

                        output.write(chunk)

                    if file_total != entry.file_size:
                        raise ValidationError(
                            "Archive file size did not match its metadata."
                        )

        return workspace

    except (zipfile.BadZipFile, OSError) as exc:
        shutil.rmtree(workspace, ignore_errors=True)
        raise ValidationError("Could not safely extract repository archive.") from exc

    except Exception:
        shutil.rmtree(workspace, ignore_errors=True)
        raise