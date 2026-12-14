# Changelog

## 0.1.0 - 2026-12-14

- Initial pure-Python release of `cross-os-lint` (zero runtime dependencies).
- Detects `case-collision`, `windows-illegal-char`, `trailing-dot-or-space`, `windows-reserved-name`, `segment-too-long`, and `max-path-length`.
- Inspects `git ls-files -z` by default or walks the filesystem with `--no-git`, with `pretty`, `json`, and `github` output formats.
- Includes `.pre-commit-hooks.yaml` for Python/C++/Rust repos without Node.js.
