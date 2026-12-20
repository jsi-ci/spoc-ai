"""Log of every complete solution evaluated (one CSV part per process; merged and numbered at the end)."""
import os, time, fcntl
OUT = os.environ.get("MTB_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))


def t_start():
    """Wall-clock origin of the optimization run: created by the first process that evaluates anything."""
    p = OUT + "/t_opt_start.txt"
    os.makedirs(OUT + "/logs", exist_ok=True)
    with open(p, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); s = f.read().strip()
        if not s:
            s = repr(time.time()); f.write(s); f.flush()
    return float(s)


class EvalLog:
    def __init__(self, stage):
        self.t0 = t_start(); self.stage = stage
        self.f = open(f"{OUT}/logs/{stage}_{os.getpid()}.csv", "w", buffering=1)      # line-buffered: nothing is lost if a worker is stopped
        self.n = 0

    def add(self, J, ids, op="", feasible=True):
        self.n += 1
        self.f.write(f"{time.time()-self.t0:.3f},{self.stage},{op},{J:.6f},{' '.join(map(str, ids))}\n")

    def flush(self):
        self.f.flush()
