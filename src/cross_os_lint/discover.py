"""Path discovery via git ls-files -z or safe filesystem walk."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

SKIP_DIRS: frozenset[str] = frozenset({".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"})


def discover_paths(
    cwd: Path,
    targets: list[str] | None = None,
    *,
    use_git: bool = True,
) -> tuple[list[str], bool]:
    """Return (relative_paths, posix_input) discovered under cwd."""
    root = cwd.resolve()
    target_args = targets or ["."]

    if use_git:
        try:
            cmd = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *target_args]
            res = subprocess.run(cmd, capture_output=True, shell=False, check=False)
            if res.returncode == 0:
                entries = [chunk.decode("utf-8", errors="replace") for chunk in res.stdout.split(b"\x00") if chunk]
                return entries, True
        except OSError:
            pass

    discovered: list[str] = []
    for raw_target in target_args:
        target = (root / raw_target).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"Target escapes root directory: {raw_target}") from exc

        if not target.exists():
            raise FileNotFoundError(f"Target path does not exist: {raw_target}")

        if target.is_file():
            discovered.append(target.relative_to(root).as_posix())
            continue

        for dirpath, dirnames, filenames in os.walk(target, followlinks=False):
            current = Path(dirpath)
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not (current / d).is_symlink())
            for fname in sorted(filenames):
                fpath = current / fname
                if fpath.is_symlink():
                    continue
                discovered.append(fpath.relative_to(root).as_posix())

    return discovered, True
