"""Re-run a saved vector at full precision under ESA's complete UDP."""

import csv
import gc
import json
import sys
import time
from pathlib import Path

import heyoka as hy

from trajectory.load import udp_module as u


def prepare():
    # Keep compiled Taylor integration code within a modest RAM budget.
    hy.set_nthreads(1)
    if hasattr(hy.llvm_state, "set_memcache_limit"):
        hy.llvm_state.set_memcache_limit(40 * 1024**2)
    if hasattr(hy.llvm_state, "set_diskcache_enabled"):
        hy.llvm_state.set_diskcache_enabled(False)
    gc.set_threshold(200, 5, 5)


def run(path):
    y = json.loads(path.read_text())[0]["decisionVector"]
    print("start", path, time.time(), flush=True)
    t0 = time.time()
    value = u.udp.fitness(y)[0]
    t1 = time.time()
    print("result", path.name, value, t0, t1, t1 - t0, flush=True)
    log = path.parent / "rechecks.csv"
    new = not log.exists()
    with log.open("a") as f:
        w = csv.writer(f)
        if new:
            w.writerow(
                [
                    "representation",
                    "started_unix",
                    "finished_unix",
                    "udp_seconds",
                    "score",
                ]
            )
        w.writerow([path.name, t0, t1, t1 - t0, value])
    return value


if __name__ == "__main__":
    prepare()
    for arg in sys.argv[1:]:
        run(Path(arg))
