"""Recombine independent final search streams and deepen local exchanges."""

import sys
import numpy as np
from pool import Evolution, loadpool


def run(tag, tags):
    r = Evolution("i", tag)
    pool = list(loadpool(r, tags))
    head = pool[0]
    print("start pool", len(pool), head[:2], flush=True)
    for branch in pool[1:48]:
        head = r.merge(head, branch)
    for i in range(8):
        other = r.improve(head, 10389 + i * 1381, 30000 + 6000 * i, i % 3)
        head = r.merge(head, other)
        if head[0] < -33567.5641:
            break
    print(head[:2], flush=True)
    r.file.close()


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2:])
