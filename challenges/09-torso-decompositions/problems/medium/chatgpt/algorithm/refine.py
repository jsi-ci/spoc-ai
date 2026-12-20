"""Parallel annealing schedules for the sparse elimination subproblem."""

from boundary import anneal, order_kernel
from medium_solver import baseline, extract
import time
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

P = Path(__file__).with_name("partial")
P.mkdir(exist_ok=True)


def worker(arg):
    i, seq, schedule = arg
    for j, (count, start, end, beta) in enumerate(schedule):
        t = time.time()
        seed = i * 39047 + j * 631 + 7
        w, seq = anneal(seq, seed, count, start, end, beta)
        table = {}
        extract(seq, table)
        test = min(k for k in table if len(table[k][0]) == len(seq))
        print(i, j, w, test, time.time() - t, flush=True)
        assert w == test
        (P / f"sparse_{i}_{j}.json").write_text(json.dumps(seq))
    return w


def main():
    order_kernel()
    seq = next(baseline())
    args = []
    for i, b in enumerate([0.35, 0.6, 1.0, 0.25, 1.2]):
        schedule = [
            (750000, 0.58, 0.02, b),
            (1450000, 0.185, 0.002, b),
            (1750000, 0.105, 0.001, b * 1.35),
            (1900000, 0.055, 0.0002, b * 1.75),
        ]
        args.append((i, seq, schedule))
    with ProcessPoolExecutor(5) as pool:
        print(list(pool.map(worker, args)))


if __name__ == "__main__":
    main()
