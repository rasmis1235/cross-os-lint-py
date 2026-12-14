# cross-os-lint (Python)

Pure-Python, zero-dependency CLI & pre-commit hook to catch Windows/macOS/Linux filename, case-collision, reserved-name, and path-length bugs before they break checkouts on teammates' machines or CI runners.

This is the pure-Python sibling of the npm [`cross-os-lint`](https://www.npmjs.com/package/cross-os-lint) package, built for Python/C++/Rust repositories and `pre-commit` setups without Node.js.

## Checks

- `case-collision`: File or directory case collisions (`User.py` vs `user.py`, `Src/a.py` vs `src/b.py`) via `git ls-files` even when authored on Linux.
- `windows-illegal-char`: Characters `< > : " | ? * \ 0x00..0x1f` forbidden on Windows/NTFS.
- `trailing-dot-or-space`: Path segments ending in `.` or space.
- `windows-reserved-name`: `CON`, `PRN`, `AUX`, `NUL`, `COM1`..`COM9` (`COM¹`/`²`/`³`), `LPT1`..`LPT9` (`LPT¹`/`²`/`³`), with or without extensions.
- `segment-too-long`: Any path segment exceeding 255 UTF-8 bytes.
- `max-path-length`: Relative paths exceeding 200 characters (configurable via `--max-path`, error in `--strict` mode).

## Usage

```bash
pip install cross-os-lint
cross-os-lint
cross-os-lint --strict --format github
cross-os-lint --max-path 180 --ignore "docs/**"
```

## pre-commit

```yaml
repos:
  - repo: https://github.com/rasmis1235/cross-os-lint-py
    rev: v0.1.0
    hooks:
      - id: cross-os-lint
        args: ["--strict"]
```
