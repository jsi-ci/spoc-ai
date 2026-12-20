"""Recombine promising supports and vary candidate lists around them."""

import numpy as np
from search import Pack
from patterns import matrix
from pathlib import Path
import time, sys


def collect(files):
    for f in files:
        for line in Path(f).read_text().splitlines():
            _, _, b, t, v, *idx = line.split()
            yield float(b), float(v), np.array(idx, int)


def islands(k, files, seed, out, nrep=120, steps=40000):
    r = np.load("cols.npz")["r"]
    y = np.load("constants.npz")["y"]
    c = np.load("lp%d.npz" % k)["rc"]
    rng = np.random.default_rng(seed)
    hit = np.flatnonzero(c < 7.5)
    M = matrix(r[hit], len(y)).T.astype(np.float32).tocsr()
    code = np.full(len(r), -1, int)
    code[hit] = np.arange(len(hit))
    elite = []

    def record(b, v, idx):
        quality = v + (b - 0.08) * sum(c[idx])
        ni = set(idx)
        for j, (q, ix) in enumerate(elite):
            if len(ni.intersection(ix)) > k * 0.75:
                if quality > q:
                    elite[j] = (quality, idx)
                break
        else:
            elite.append((quality, idx))
        elite.sort(key=lambda t: -t[0])
        del elite[32:]
        return quality

    for b, v, idx in collect(files):
        record(b, v, idx)
    tic = time.perf_counter()
    with open(out, "x") as stream:
        for i in range(nrep):
            opt = elite[int(len(elite) * rng.random() ** 3)][1]
            alt = elite[int(len(elite) * rng.random() ** 1.5)][1]
            if i % 4 == 0:
                size = int(rng.uniform(1000, 3900))
                # Close to an incumbent after excising 1–2 intersections, or supported by LP.
                near = opt[code[opt] >= 0]
                overlap = M @ M[code[near]].T.toarray()
                conflict = np.maximum(0, (overlap.sum(1) - overlap.max(1)) * 0.06)
                close = np.maximum(0.0, (overlap.max(1) - 23) * 0.10)
                priority = c.copy()
                priority[hit] += (
                    conflict * rng.random() ** 0.7
                    - rng.uniform(0.25, 1.8) * close
                    + rng.normal(0, 0.35, len(hit))
                )
                ix = np.union1d(np.argsort(priority)[:size], np.concatenate([e[1] for e in elite]))
                a = Pack(r, y, c, len(ix), ix)
            b = float(rng.uniform(0.04, 0.32))
            temp = float(rng.uniform(0.8, 2.1))
            s = int(rng.integers(1 << 30))
            x = opt.copy()
            if i % 4 == 1:
                x = np.intersect1d(opt, alt)
            elif i % 4 == 2:
                x = alt.copy()
            rng.shuffle(x)
            x = x[: int(rng.integers(14, k + 3))]
            v, ind = a.run(s, k, steps, b, temp, x)
            quality = record(b, v, ind)
            print(i, s, b, temp, v, *ind, file=stream, flush=True)
            print(
                i,
                round(time.perf_counter() - tic, 2),
                round(quality, 2),
                round(elite[0][0], 2),
                len(elite),
                flush=True,
            )


if __name__ == "__main__":
    import glob

    k, seed, nrep, steps = map(int, sys.argv[1:5])
    files = sorted(glob.glob("w*%d*.txt" % k))
    islands(k, files, seed, sys.argv[5], nrep, steps)
