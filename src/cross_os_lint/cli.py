"""Command-line interface for pure-Python cross-os-lint."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cross_os_lint import __version__
from cross_os_lint.discover import discover_paths
from cross_os_lint.formatters import format_result
from cross_os_lint.rules import DEFAULT_MAX_PATH_LENGTH, lint_paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cross-os-lint",
        description="Catch Windows/macOS/Linux filename, case-collision, reserved-name, and path-length bugs.",
    )
    parser.add_argument("targets", nargs="*", help="Files or directories to check (default: .).")
    parser.add_argument(
        "--format",
        choices=("pretty", "json", "github"),
        default="pretty",
        help="Output format (default: pretty).",
    )
    parser.add_argument(
        "--max-path",
        type=int,
        default=DEFAULT_MAX_PATH_LENGTH,
        help="Max relative path length; 0 disables (default: 200).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings (e.g. max-path-length) as errors.",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        help="Ignore glob pattern (repeatable).",
    )
    parser.add_argument(
        "--no-git",
        action="store_true",
        help="Walk filesystem instead of using git ls-files.",
    )
    parser.add_argument(
        "--cwd",
        default=".",
        help="Working directory to inspect (default: .).",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"cross-os-lint {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_path < 0:
        print("cross-os-lint error: --max-path must be a non-negative integer.", file=sys.stderr)
        return 2

    try:
        paths, posix_input = discover_paths(
            Path(args.cwd),
            targets=args.targets or None,
            use_git=not args.no_git,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"cross-os-lint error: {exc}", file=sys.stderr)
        return 2

    result = lint_paths(
        paths,
        max_path_length=args.max_path,
        strict=args.strict,
        ignore=args.ignore,
        posix_input=posix_input,
    )
    output = format_result(result, args.format)
    if output:
        print(output)
    return 0 if result.ok else 1
