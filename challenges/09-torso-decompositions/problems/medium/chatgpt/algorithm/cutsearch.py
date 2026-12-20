"""Generate and cache vertex sets in the sparse half of Medium."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from boundary import grow, kernel, order_interior
from medium_core import anchors, g
from medium_solver import extract

P = Path(__file__).with_name("partial")
P.mkdir(exist_ok=True)


def worker(i):
    out = []
    for s in grow(i, 560000, 3, 179):
        out.append(sorted(s))
    (P / f"cuts_{i}.json").write_text(json.dumps(out))
    return i


def cuts():
    kernel()
    with ProcessPoolExecutor(3) as pool:
        for i in pool.map(worker, range(9)):
            print(i, flush=True)


def compressed(table):
    seqs = {}
    for path in sorted(P.glob("cuts*.json")):
        for interior in json.loads(path.read_text()):
            s = set(interior)
            b = len((set.union(*(g[i] for i in s)) | set(anchors)) - s)
            if b not in seqs or len(s) > len(seqs[b]):
                seqs[b] = s
    best = 0
    for b, s in sorted(seqs.items()):
        if len(s) > best:
            extract(order_interior(s), table)
            best = max(len(s), best)
    for path in sorted(P.glob("sparse_*.json")):
        extract(json.loads(path.read_text()), table)


if __name__ == "__main__":
    cuts()
