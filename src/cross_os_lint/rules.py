"""Core cross-platform path linting rules matching cross-os-lint."""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_MAX_PATH_LENGTH = 200
MAX_SEGMENT_BYTES = 255

WINDOWS_RESERVED_RE = re.compile(r"^(?:con|prn|aux|nul|com[1-9\u00b9\u00b2\u00b3]|lpt[1-9\u00b9\u00b2\u00b3])$", re.IGNORECASE)
WINDOWS_ILLEGAL_CHAR_RE = re.compile(r'[<>:"|?*\x00-\x1f\\]')


@dataclass(frozen=True)
class LintIssue:
    """Single filename or path portability issue."""

    rule: str
    severity: str
    path: str
    message: str
    related_path: str | None = None


@dataclass(frozen=True)
class LintResult:
    """Aggregated lint result across checked paths."""

    ok: bool
    files_checked: int
    errors: int
    warnings: int
    issues: list[LintIssue]


def _compile_glob(pattern: str) -> re.Pattern[str]:
    norm = pattern.replace("\\", "/").lstrip("./").rstrip("/")
    parts: list[str] = ["^"]
    i = 0
    n = len(norm)
    while i < n:
        if norm[i : i + 3] == "**/":
            parts.append("(?:.*/)?")
            i += 3
        elif norm[i : i + 2] == "**":
            parts.append(".*")
            i += 2
        elif norm[i] == "*":
            parts.append("[^/]*")
            i += 1
        elif norm[i] == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(norm[i]))
            i += 1
    parts.append("$")
    return re.compile("".join(parts))


def is_ignored(rel_path: str, compiled_patterns: list[re.Pattern[str]]) -> bool:
    """Return True if rel_path matches any compiled ignore glob."""
    return any(p.match(rel_path) is not None for p in compiled_patterns)


def normalize_path(raw: str, posix_input: bool = False) -> str:
    """Normalize input relative path into forward-slash canonical form."""
    p = raw if posix_input else raw.replace("\\", "/")
    if p.startswith("./"):
        p = p[2:]
    return p.rstrip("/")


def _format_char_description(ch: str) -> str:
    code = ord(ch)
    if code < 0x20:
        return f"control character (0x{code:02x})"
    return f"'{ch}'"


def lint_paths(
    paths: list[str] | tuple[str, ...],
    *,
    max_path_length: int = DEFAULT_MAX_PATH_LENGTH,
    strict: bool = False,
    ignore: list[str] | None = None,
    posix_input: bool = False,
) -> LintResult:
    """Validate relative paths against Windows/macOS/Linux portability rules."""
    compiled_ignores = [_compile_glob(pat) for pat in (ignore or []) if pat]

    unique_paths: list[str] = []
    seen_exact: set[str] = set()
    for raw in paths:
        norm = normalize_path(raw, posix_input=posix_input)
        if not norm or norm == ".":
            continue
        if compiled_ignores and is_ignored(norm, compiled_ignores):
            continue
        if norm not in seen_exact:
            seen_exact.add(norm)
            unique_paths.append(norm)

    unique_paths.sort()

    issues: list[LintIssue] = []
    seen_files: dict[str, str] = {}
    seen_dirs: dict[str, str] = {}
    reported_dir_collisions: set[str] = set()

    for rel_path in unique_paths:
        segments = [seg for seg in rel_path.split("/") if seg]
        if not segments:
            continue

        # 1. Directory case collisions (e.g. Src/a.py vs src/b.py)
        for i in range(len(segments) - 1):
            dir_prefix = "/".join(segments[: i + 1])
            lower_dir = dir_prefix.lower()
            prev_dir = seen_dirs.get(lower_dir)
            if prev_dir is None:
                seen_dirs[lower_dir] = dir_prefix
            elif prev_dir != dir_prefix:
                collision_key = f"{prev_dir}\x00{dir_prefix}"
                if collision_key not in reported_dir_collisions:
                    reported_dir_collisions.add(collision_key)
                    issues.append(
                        LintIssue(
                            rule="case-collision",
                            severity="error",
                            path=dir_prefix,
                            related_path=prev_dir,
                            message=f"Directory case collision with '{prev_dir}' (breaks Windows/macOS checkouts).",
                        )
                    )

        # 2. Full file case collisions (e.g. User.py vs user.py)
        lower_file = rel_path.lower()
        prev_file = seen_files.get(lower_file)
        if prev_file is None:
            seen_files[lower_file] = rel_path
        else:
            issues.append(
                LintIssue(
                    rule="case-collision",
                    severity="error",
                    path=rel_path,
                    related_path=prev_file,
                    message=f"File case collision with '{prev_file}' (overwrites on Windows/macOS).",
                )
            )

        # 3. Segment-level rules
        for seg in segments:
            illegal_match = WINDOWS_ILLEGAL_CHAR_RE.search(seg)
            if illegal_match:
                issues.append(
                    LintIssue(
                        rule="windows-illegal-char",
                        severity="error",
                        path=rel_path,
                        message=f"Segment '{seg}' contains Windows-illegal {_format_char_description(illegal_match.group(0))}.",
                    )
                )

            if seg not in {".", ".."} and (seg.endswith(".") or seg.endswith(" ")):
                issues.append(
                    LintIssue(
                        rule="trailing-dot-or-space",
                        severity="error",
                        path=rel_path,
                        message=f"Segment '{seg}' ends with a dot or space (invalid on Windows).",
                    )
                )

            trimmed = seg.rstrip(". ")
            stem = trimmed.split(".", 1)[0] if trimmed else ""
            if stem and WINDOWS_RESERVED_RE.match(stem):
                issues.append(
                    LintIssue(
                        rule="windows-reserved-name",
                        severity="error",
                        path=rel_path,
                        message=f"Segment '{seg}' uses Windows reserved device name '{stem}'.",
                    )
                )

            byte_len = len(seg.encode("utf-8"))
            if byte_len > MAX_SEGMENT_BYTES:
                issues.append(
                    LintIssue(
                        rule="segment-too-long",
                        severity="error",
                        path=rel_path,
                        message=f"Segment '{seg}' is {byte_len} UTF-8 bytes (exceeds 255-byte filesystem limit).",
                    )
                )

        # 4. Relative path length guard
        if max_path_length > 0 and len(rel_path) > max_path_length:
            issues.append(
                LintIssue(
                    rule="max-path-length",
                    severity="error" if strict else "warning",
                    path=rel_path,
                    message=f"Relative path is {len(rel_path)} chars (exceeds {max_path_length}; risks Windows MAX_PATH failures).",
                )
            )

    errors = sum(1 for item in issues if item.severity == "error")
    warnings = len(issues) - errors
    return LintResult(
        ok=errors == 0,
        files_checked=len(unique_paths),
        errors=errors,
        warnings=warnings,
        issues=issues,
    )
