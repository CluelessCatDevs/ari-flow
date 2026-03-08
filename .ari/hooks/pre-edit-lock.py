#!/usr/bin/env python3
"""Pre-edit file lock for parallel S6 execution.

Before an agent writes a file, creates a timestamp-based lock file.
If another agent holds the lock (within 30s timeout), the edit is
blocked with exit code 2 and the agent retries.

Usage: pre-edit-lock.py <file_path>
"""

import os
import sys
import time
from pathlib import Path

LOCK_TIMEOUT = 30  # seconds


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(0)  # No file path, allow

    file_path = sys.argv[1]
    lock_path = Path(f"{file_path}.lock")

    # Check if lock exists and is still valid
    if lock_path.exists():
        try:
            lock_time = float(lock_path.read_text().strip())
            elapsed = time.time() - lock_time
            if elapsed < LOCK_TIMEOUT:
                print(f"File locked by another agent ({elapsed:.0f}s ago): {file_path}",
                      file=sys.stderr)
                sys.exit(2)  # Blocked — agent should retry
            # Lock expired, remove it
            lock_path.unlink(missing_ok=True)
        except (ValueError, OSError):
            lock_path.unlink(missing_ok=True)

    # Create lock
    try:
        lock_path.write_text(str(time.time()))
    except OSError as e:
        print(f"Warning: Could not create lock: {e}", file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()
