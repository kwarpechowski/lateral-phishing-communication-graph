#!/usr/bin/env python3
"""R8-S3: local pattern scan (tree + full history of the current branch).

Patterns come from the file named by the SCAN_PATTERNS_FILE environment
variable, which lives OUTSIDE the repository. Without the variable the
script exits with an error. Any hit fails the scan.

Pure stdlib; run via scripts/verify.sh or directly from the repo root.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    var = os.environ.get("SCAN_PATTERNS_FILE", "")
    if not var:
        print("scan_patterns: SCAN_PATTERNS_FILE not set - cannot run", file=sys.stderr)
        return 2
    pfile = Path(var)
    if not pfile.is_absolute():
        print(
            "scan_patterns: SCAN_PATTERNS_FILE must be an absolute path",
            file=sys.stderr,
        )
        return 2
    if not pfile.exists():
        print(f"scan_patterns: {var} does not exist", file=sys.stderr)
        return 2
    patterns = [
        l.strip()
        for l in pfile.read_text(encoding="utf-8").splitlines()
        if l.strip() and not l.startswith("#")
    ]

    repo = Path(__file__).resolve().parent.parent
    hits = 0

    # 1) working tree
    for f in repo.rglob("*"):
        if not f.is_file() or ".git" in f.parts:
            continue
        try:
            t = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pat in patterns:
            if pat in t:
                print(f"[tree] {f}: pattern hit")
                hits += 1

    # 2) full history of HEAD
    log = subprocess.run(
        ["git", "log", "-p", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    ).stdout
    for pat in patterns:
        n = log.count(pat)
        if n:
            print(f"[history] pattern hit x{n}")
            hits += n

    if hits:
        print(f"scan_patterns: {hits} hit(s) - FAIL", file=sys.stderr)
        return 1
    print(f"scan_patterns: clean ({len(patterns)} patterns, tree + history)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
