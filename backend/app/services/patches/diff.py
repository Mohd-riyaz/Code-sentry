"""Unified diff parsing, validation, and application.

Security properties:
* Reject unsafe paths through validate_paths.
* Optionally restrict paths to files in an allowed set.
* Check that patch context matches the supplied file content.

Callers remain responsible for invoking validate_paths and enforcing size and
file-count limits before applying a patch.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.core.errors import ValidationError


HUNK_HEADER_RE = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@"
)


@dataclass
class DiffFile:
    old_path: str
    new_path: str
    hunks: list[DiffHunk] = field(default_factory=list)


@dataclass
class DiffHunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[str] = field(default_factory=list)


@dataclass
class ParsedDiff:
    files: list[DiffFile] = field(default_factory=list)

    @property
    def file_paths(self) -> list[str]:
        return sorted({diff_file.new_path for diff_file in self.files})


def parse_unified_diff(text: str) -> ParsedDiff:
    """Parse a unified diff. Raise ValidationError for malformed input."""
    if not text or not text.strip():
        raise ValidationError("Patch is empty.")

    if "\x00" in text:
        raise ValidationError("Patch contains NUL bytes.")

    lines = text.replace("\r\n", "\n").rstrip("\n").split("\n")

    files: list[DiffFile] = []
    current: DiffFile | None = None
    hunk: DiffHunk | None = None
    saw_header = False

    for raw in lines:
        if raw.startswith("diff --git"):
            saw_header = True
            continue

        if raw.startswith("--- "):
            old_path = _strip_path(raw[4:])
            current = DiffFile(
                old_path=old_path,
                new_path=old_path,
            )
            files.append(current)
            hunk = None
            continue

        if raw.startswith("+++ "):
            if current is None:
                raise ValidationError(
                    "Patch has a '+++' header without a preceding "
                    "'---' header."
                )

            current.new_path = _strip_path(raw[4:])
            continue

        if raw.startswith("@@"):
            match = HUNK_HEADER_RE.match(raw)

            if not match:
                raise ValidationError(
                    f"Malformed hunk header: {raw[:60]}"
                )

            if current is None:
                raise ValidationError(
                    "Patch hunk appears before any file header."
                )

            (
                old_start_text,
                old_count_text,
                new_start_text,
                new_count_text,
            ) = match.groups()

            old_start = int(old_start_text)
            old_count = (
                int(old_count_text)
                if old_count_text is not None
                else 1
            )
            new_start = int(new_start_text)
            new_count = (
                int(new_count_text)
                if new_count_text is not None
                else 1
            )

            hunk = DiffHunk(
                old_start=old_start,
                old_count=old_count,
                new_start=new_start,
                new_count=new_count,
            )
            current.hunks.append(hunk)
            continue

        if hunk is not None:
            if raw.startswith("\\"):
                # Ignore the "\ No newline at end of file" marker.
                continue

            if raw.startswith(("+", "-", " ")):
                hunk.lines.append(raw)
                continue

            if raw == "":
                hunk.lines.append(" ")
                continue

            raise ValidationError(
                f"Unexpected line inside hunk: {raw[:60]!r}"
            )

        if raw.strip() and current is None and not saw_header:
            raise ValidationError(
                "Patch does not look like a unified diff."
            )

    if not files:
        raise ValidationError("Patch contains no file headers.")

    for diff_file in files:
        if not diff_file.hunks:
            raise ValidationError(
                f"Patch file '{diff_file.new_path}' has no hunks."
            )

        for file_hunk in diff_file.hunks:
            old_seen = sum(
                1
                for line in file_hunk.lines
                if line[:1] in (" ", "-")
            )
            new_seen = sum(
                1
                for line in file_hunk.lines
                if line[:1] in (" ", "+")
            )

            if (
                old_seen != file_hunk.old_count
                or new_seen != file_hunk.new_count
            ):
                raise ValidationError(
                    "Malformed hunk: header says "
                    f"-{file_hunk.old_count}/+{file_hunk.new_count} "
                    f"lines but the hunk has -{old_seen}/+{new_seen}."
                )

    return ParsedDiff(files=files)


def _strip_path(path: str) -> str:
    path = path.strip().split("\t")[0]

    if path == "/dev/null":
        return "/dev/null"

    if path.startswith(("a/", "b/")):
        path = path[2:]

    return path


def validate_paths(
    paths: list[str],
    *,
    allowed: set[str] | None = None,
) -> None:
    """Reject unsafe paths and optionally restrict them to an allowed set."""
    for path in paths:
        if path == "/dev/null":
            continue

        if (
            not path
            or path.startswith("/")
            or "\\" in path
            or "\x00" in path
        ):
            raise ValidationError(
                f"Unsafe file path in patch: '{path[:80]}'."
            )

        if ":" in path and re.match(r"^[A-Za-z]:", path):
            raise ValidationError(
                f"Drive-absolute path not allowed: '{path[:80]}'."
            )

        parts = path.split("/")

        if any(part in ("..", "") for part in parts):
            raise ValidationError(
                f"Path traversal detected in patch path: '{path[:80]}'."
            )

        if allowed is not None and path not in allowed:
            raise ValidationError(
                f"Patch modifies '{path}', which is not part of "
                "the reviewed revision."
            )


def apply_diff(content: str, diff: DiffFile) -> str:
    """Apply one file's hunks. Raise ValidationError on a context mismatch."""
    lines = content.split("\n")
    result: list[str] = []
    cursor = 0

    for hunk in diff.hunks:
        old_start = (
            hunk.old_start
            if hunk.old_count
            else hunk.old_start + 1
        )
        target_index = old_start - 1

        if target_index < cursor:
            raise ValidationError(
                "Patch hunks overlap or are out of order."
            )

        if target_index > len(lines):
            raise ValidationError(
                "Patch hunk starts beyond end of file."
            )

        result.extend(lines[cursor:target_index])
        cursor = target_index

        expected_old: list[str] = []
        new_lines: list[str] = []

        for line in hunk.lines:
            tag, body = line[0], line[1:]

            if tag == " ":
                expected_old.append(body)
                new_lines.append(body)
            elif tag == "-":
                expected_old.append(body)
            elif tag == "+":
                new_lines.append(body)

        actual = lines[cursor : cursor + len(expected_old)]

        if actual != expected_old:
            raise ValidationError(
                "Patch does not apply cleanly to the recorded revision "
                f"for '{diff.new_path}' "
                f"(context mismatch near line {old_start})."
            )

        result.extend(new_lines)
        cursor += len(expected_old)

    result.extend(lines[cursor:])
    return "\n".join(result)


def diff_stats(text: str) -> tuple[int, int]:
    additions = sum(
        1
        for line in text.split("\n")
        if line.startswith("+") and not line.startswith("+++")
    )
    deletions = sum(
        1
        for line in text.split("\n")
        if line.startswith("-") and not line.startswith("---")
    )

    return additions, deletions