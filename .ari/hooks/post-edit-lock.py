#!/usr/bin/env python3
"""Post-edit file lock cleanup.

Removes the lock file after a successful edit.

Usage: post-edit-lock.py <file_path>
"""

import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(0)

    file_path = sys.argv[1]
    lock_path = Path(f"{file_path}.lock")
    lock_path.unlink(missing_ok=True)
    sys.exit(0)


if __name__ == "__main__":
    main()
