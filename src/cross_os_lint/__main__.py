"""Module entrypoint for python -m cross_os_lint."""

from __future__ import annotations

import sys

from cross_os_lint.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
