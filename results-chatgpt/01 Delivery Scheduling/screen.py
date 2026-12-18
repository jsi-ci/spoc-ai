"""Rescore window proposals with the full three-material LP relaxation."""

from pathlib import Path
from finish import relaxation


def proposals(files):
    for path in files:
        for line in Path(path).read_text().splitlines():
            tokens = line.split()
            if len(tokens) < 23:
                continue
            row = tuple(map(int, tokens[:23]))
            yield row, float(tokens[23]) if len(tokens) > 23 else 0.0


def screen(files, out, limit=None):
    seen = set()
    if Path(out).exists():
        seen = {row for row, _ in proposals([out])}
    found = sorted(proposals(files), key=lambda p: -p[1])
    with open(out, "a", buffering=1) as f:
        for row, value in found:
            if row in seen:
                continue
            seen.add(row)
            b = relaxation(row[:12], row[12:])
            print(*row, b, value, file=f)
            if limit is not None:
                limit -= 1
                if limit <= 0:
                    break


if __name__ == "__main__":
    import sys

    screen(sys.argv[2:], sys.argv[1])
