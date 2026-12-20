"""Bindings to the transfer kernel, local ESA evaluation and lossless CSV logging."""

from pathlib import Path
import numpy as np
import os, sys, time, ctypes as C, csv, json, importlib, fcntl

ROOT = Path(__file__).resolve().parent
ESA = ROOT / "esa_sources"
sys.path[:0] = [str(ESA), str(ESA / "pk/lib/python3.12/site-packages")]
OUT = Path(os.environ.get("KTTSP_OUT", ROOT / "runs")).resolve()
OUT.mkdir(parents=True, exist_ok=True)
D = C.c_double
I = C.c_int
P = C.c_void_p
K = None


def setup(name):
    global K, A, minimum
    fname = dict(small="easy", medium="medium", large="hard")[name] + ".kttsp"
    f = ESA / "data/spoc4/kttsp/problems" / fname
    A = np.loadtxt(f, skiprows=5)
    minimum = max(
        float(x.read_text().splitlines()[2].split()[3])
        for x in [f, ESA / "github" / fname]
    )
    K = C.CDLL(str(ROOT / "kernel.so"))
    K.configure.argtypes = [I, P, D]
    K.configure.restype = None
    K.configure(len(A), A.ctypes.data, minimum)
    K.transfer.argtypes = [I, I, D, I, P]
    K.transfer.restype = None
    return A


def leg(i, j, t, level=1):
    r = (D * 2)()
    K.transfer(i, j, t, level, r)
    return r[0], r[1]


def start():
    with open(OUT / "clock", "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        s = f.read()
        if not s:
            s = str(time.time_ns())
            f.write(s)
        return int(s)


def record(name, order, departures, tofs, method, udp=None):
    t0 = start()
    if udp is None:
        udp = importlib.import_module(name).udp
    n = udp.n_tomatoes
    x = list(map(float, departures)) + list(map(float, tofs)) + list(map(int, order))
    assert len(x) == 3 * n - 2
    fit = udp.fitness(x)
    elapsed = time.time_ns() - t0
    bounds = udp.get_bounds()
    legal = (
        all(a <= z <= b for a, z, b in zip(bounds[0], x, bounds[1]))
        and min(tofs) >= dict(small=0.001, medium=0.01, large=0.001)[name]
        and max(a + b - c for a, b, c in zip(departures, tofs, departures[1:])) <= 1e-12
        and fit[0] <= udp.max_time
    )
    valid = bool(legal and fit[1:4] == [0, 0, 0] and fit[4] <= 0)
    with open(OUT / (name + ".csv"), "a+", newline="") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        w = csv.writer(f)
        counter = OUT / (name + ".count")
        if not f.tell():
            w.writerow(
                [
                    "evaluation",
                    "elapsed_seconds",
                    "method",
                    "score_days",
                    "valid",
                    "permutation_residual",
                    "dv_residual",
                    "time_residual",
                    "excess_exceptions",
                    "bounds_and_chronology",
                    "x",
                ]
            )
            i = 1
        else:
            i = 1 + int(counter.read_text())
        w.writerow(
            [
                i,
                "%.9f" % (elapsed / 1e9),
                method,
                fit[0],
                int(valid),
                *fit[1:],
                int(legal),
                json.dumps(x, separators=(",", ":")),
            ]
        )
        f.flush()
        counter.write_text(str(i))
        best = OUT / (name + ".json")
        if valid and (
            not best.exists() or json.loads(best.read_text())["score"] > fit[0]
        ):
            tmp = best.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(
                    dict(evaluation=i, score=fit[0], x=x, fitness=fit, method=method)
                )
            )
            tmp.replace(best)
            print(name, method, i, fit, flush=True)
        if not valid:
            print("rejected", name, i, fit, legal, flush=True)
    return fit[0] if valid else 1e6
