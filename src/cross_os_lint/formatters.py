"""Output formatters for cross-os-lint Python CLI."""

from __future__ import annotations

import json

from cross_os_lint.rules import LintResult


def format_result(result: LintResult, output_format: str = "pretty") -> str:
    """Format LintResult as pretty text, JSON, or GitHub Actions annotations."""
    if output_format == "json":
        return json.dumps(
            {
                "ok": result.ok,
                "filesChecked": result.files_checked,
                "errors": result.errors,
                "warnings": result.warnings,
                "issues": [
                    {
                        "rule": i.rule,
                        "severity": i.severity,
                        "path": i.path,
                        **({"relatedPath": i.related_path} if i.related_path else {}),
                        "message": i.message,
                    }
                    for i in result.issues
                ],
            },
            indent=2,
        )

    if output_format == "github":
        lines = [
            f"::{i.severity} file={i.path}::[{i.rule}] {i.message}"
            for i in result.issues
        ]
        return "\n".join(lines)

    lines: list[str] = []
    for i in result.issues:
        lines.append(f"{i.path}: {i.severity}[{i.rule}] {i.message}")
    summary = f"Checked {result.files_checked} file(s): {result.errors} error(s), {result.warnings} warning(s)."
    if lines:
        lines.append("")
    lines.append(summary)
    return "\n".join(lines)
