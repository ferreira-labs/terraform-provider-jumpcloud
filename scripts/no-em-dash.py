"""Fail when a file contains the em dash character (U+2014). Managed by shr-foundation.

Usage (pre-commit passes the file names): python3 scripts/no-em-dash.py FILE...
"""

import sys

DASH = chr(0x2014)


def main(paths):
    bad = 0
    for p in paths:
        try:
            lines = open(p, encoding="utf-8").read().splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for no, line in enumerate(lines, 1):
            if DASH in line:
                print(f"{p}:{no}: em dash found; use a colon or rewrite the sentence")
                bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
