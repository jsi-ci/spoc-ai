"""Reheat orders of the sparse block with the eight linking vertices movable."""

from boundary import TwinGraph, order_kernel
from medium_core import anchors
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import json

P = Path(__file__).with_name("partial")


def run(i):
    g = TwinGraph()
    rows = [set(map(int, g.edges[g.offset[j] : g.offset[j + 1]])) for j in range(g.n)]
    rows.extend(set(range(g.n, len(g.groups))) for _ in anchors)
    for j in range(g.n):
        for v in rows[j]:
            rows[v].add(j)
    # A simplicial twin class can be taken safely at the beginning.
    alive = set(range(len(rows)))
    early = []
    while True:
        ready = sorted(
            v
            for v in alive
            if all((rows[v] & alive) <= rows[w] for w in rows[v] & alive)
        )
        if not ready:
            break
        early += ready
        alive.difference_update(ready)
    left = sorted(alive)
    idx = {v: j for j, v in enumerate(left)}
    flat = [sorted(idx[v] for v in rows[j] & alive) for j in left]
    off = np.cumsum([0] + list(map(len, flat)), dtype=np.int32)
    adj = np.array(sum(flat, []), np.int32)
    weight = g.weight[left]
    labels = {v: j for j, grp in enumerate(g.groups) for v in grp}
    origin = i % 5
    initial = json.loads((P / f"sparse_{origin}_3.json").read_text()) + anchors
    p = np.array(
        list(dict.fromkeys(idx[labels[v]] for v in initial if labels[v] in alive)),
        np.int32,
    )
    beta = [0.17, 0.23, 0.33, 0.41, 0.53, 0.78][i % 6]
    for j in range(12):
        start = [0.4, 0.31, 0.52, 0.24][(i + j) % 4]
        if j < 2 and i % 2 == 0:
            start = 0.13
        w = order_kernel()(
            len(p),
            len(p),
            off,
            adj,
            weight,
            p,
            12 * i + j + 111,
            390000,
            start,
            0.001,
            beta,
            1,
        )
        seq = [v for u in early + [left[z] for z in p] for v in g.groups[u]]
        print(i, j, w, flush=True)
        (P / f"open_{i}_{j}.json").write_text(json.dumps(seq))


if __name__ == "__main__":
    order_kernel()
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(run, range(6)))
