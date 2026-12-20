"""Score a solution with the unmodified official evaluator (pykep 2.6) and check every stated rule."""
import sys, os, json, pickle, importlib.util
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def official():
    cwd = os.getcwd(); os.chdir(HERE)
    s = importlib.util.spec_from_file_location("official", HERE + "/mine_the_belt_official.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); os.chdir(cwd)
    return m


def chromosome(m, r):
    ids = [int(x) for x in r["ids"]]
    return m.convert_to_chromosome(np.concatenate([r["a"], r["dw"], np.array(ids, float)]))


def check(m, r, verbose=False):
    x = chromosome(m, r); n = len(r["ids"])
    f = m.udp.fitness(x, verbose)
    lb, ub = m.udp.get_bounds()
    ids = x[20000:20000 + n]
    ok = dict(equality=f[1] == 0, inequality=max(f[2:]) <= 0, bounds=bool(np.all(x >= lb) and np.all(x <= ub)), length=len(x) == 30000,
              integer_ids=bool(np.all(ids == np.round(ids))), unique_ids=len(set(ids)) == n, permutation=len(set(x[20000:])) == 10000,
              arrivals_in_window=bool(np.all(np.diff(x[:n]) > 0) and x[n - 1] <= 1827), min_stay_1_day=bool(np.all(x[10001:10000 + n] >= 1)),
              max_stay_60=bool(np.all(x[10000:10000 + n] <= 60)))
    return f[0], ok, x


def check_vector(m, x, verbose=False):
    """same checks for a ready-made 30000-entry decision vector"""
    n = int(np.max(np.nonzero(x[:10000])[0])) + 1
    ids = x[20000:20000 + n]; r = dict(ids=ids, a=x[:n], dw=x[10000:10000 + n])
    f, ok, y = check(m, r, verbose)
    ok["same_as_file"] = m.udp.fitness(x)[0] == f
    return f, ok, n


if __name__ == "__main__":
    # python verify.py <solution.json | route.pkl> [-v]
    m = official(); p = sys.argv[1]; v = "-v" in sys.argv
    if p.endswith(".json"):
        f, ok, n = check_vector(m, np.array(json.load(open(p))[0]["decisionVector"], float), v)
    else:
        r = pickle.load(open(p, "rb")); f, ok, _ = check(m, r, v); n = len(r["ids"])
    print("official fitness", repr(float(f)), "| visits after the start", n - 1); print(ok)
