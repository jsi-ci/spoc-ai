"""Common elimination, population selection, logging and official verification."""

from pathlib import Path
import array
import base64
import csv
import functools
import importlib
import json
import os
import sys
import time
import zlib
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "official" / "data" / "spoc3" / "torso"
GRAPHS = {"small": "easy", "medium": "medium", "large": "hard"}
ID = "spoc-3-torso-decompositions"
RESULTS = Path(os.environ.get("TORSO_RESULTS", HERE / "run"))
RESULTS.mkdir(parents=True, exist_ok=True)


@functools.lru_cache(None)
def graph(name):
    edges = [
        tuple(map(int, line.split()))
        for line in (DATA / (GRAPHS[name] + ".gr")).read_text().splitlines()
    ]
    a = [set() for _ in range(max(max(x) for x in edges) + 1)]
    for v, w in edges:
        a[v].add(w)
        a[w].add(v)
    return a


def mask(s):
    return sum(1 << int(i) for i in s)


def members(s):
    while s:
        v = (s & -s).bit_length() - 1
        yield v
        s &= s - 1


@functools.lru_cache(None)
def bits(name):
    return [mask(q) for q in graph(name)]


def eliminate(a, live, v):
    """Fill the live neighbourhood. Removed vertices are ignored via the live mask."""
    live ^= 1 << v
    b = a[v] & live
    for w in members(b):
        a[w] |= b
    return live


def degrees(name, perm):
    """Exact simulation by bitset clique insertion, with filled-clique reuse."""
    a = bits(name).copy()
    n = len(a)
    assert len(perm) == n and set(perm) == set(range(n))
    live = (1 << n) - 1
    recent = [0] * n
    deg = []
    for v in perm:
        live ^= 1 << v
        b = a[v] & live
        d = b.bit_count()
        if d > 500:
            return [501] * n
        deg.append(d)
        if d > 1 and b & ~recent[v]:
            for w in members(b):
                a[w] |= b
                recent[w] = b
    return deg


def encode(p):
    u = array.array("H", p)
    if sys.byteorder != "little":
        u.byteswap()
    return base64.b64encode(zlib.compress(u.tobytes(), 3)).decode()


def decode(s):
    return np.frombuffer(zlib.decompress(base64.b64decode(s)), dtype="<u2").tolist()


def choose(candidates, n, cap=20):
    """Exact cardinality-constrained hypervolume DP on the nondominated pairs."""
    front = []
    best = n
    for t, w in sorted(candidates):
        if w < best:
            front.append((t, w))
            best = w
    if not front:
        return 0, []
    scores = [(n - t) * (n - w) for t, w in front]
    paths = [[x] for x in front]
    for count in range(2, min(cap, len(front)) + 1):
        for j in range(len(front) - 1, count - 2, -1):
            t, w = front[j]
            scores[j], i = max(
                (scores[i] + (n - t) * (front[i][1] - w), i)
                for i in range(count - 2, j)
            )
            paths[j] = paths[i] + [front[j]]
    return max(zip(scores, paths))


FIELDS = [
    "evaluation",
    "elapsed_s",
    "stage",
    "method",
    "threshold",
    "width",
    "score",
    "permutation_or_refs",
]


class Run:
    def __init__(self, name):
        self.name = name
        self.n = len(graph(name))
        self.base = RESULTS / name
        self.base.mkdir(exist_ok=True)
        clock = RESULTS / "started.txt"
        try:
            with clock.open("x") as out:
                print(time.time(), file=out)
        except FileExistsError:
            pass
        self.start = float(clock.read_text())
        self.file = self.base / "evaluations.csv"
        self.num = 0
        self.pts = {}
        self.refs = {}
        if self.file.exists():
            with self.file.open() as f:
                for r in csv.DictReader(f):
                    self.num = int(r["evaluation"])
                    if r["stage"] == "search":
                        key = int(r["threshold"]), int(r["width"])
                        self.pts.setdefault(key, self.num)
                        self.refs[self.num] = r["permutation_or_refs"]
        self.out = self.file.open("a", buffering=1, newline="")
        self.csv = csv.writer(self.out)
        if not self.num:
            self.csv.writerow(FIELDS)

    def log(self, stage, label, t, w, score, rep):
        self.num += 1
        self.csv.writerow(
            [
                self.num,
                f"{time.time() - self.start:.6f}",
                stage,
                label,
                t,
                w,
                score,
                rep,
            ]
        )
        return self.num

    def add(self, label, p, t, profile=False):
        p = list(map(int, p))
        d = degrees(self.name, p)
        assert 0 <= t < self.n
        w = max(d[t:])
        rep = encode(p)
        ref = self.log("search", label, t, w, -(self.n - t) * (self.n - w), rep)
        self.refs[ref] = rep
        self.pts.setdefault((t, w), ref)
        if profile:
            high = 0
            for i in range(self.n - 1, -1, -1):
                if d[i] > high:
                    if i + 1 != t and i + 1 < self.n:
                        r = self.log(
                            "search",
                            label,
                            i + 1,
                            high,
                            -(self.n - i - 1) * (self.n - high),
                            "@" + str(ref),
                        )
                        self.pts.setdefault((i + 1, high), r)
                        self.refs[r] = "@" + str(ref)
                    high = d[i]
            if t:
                r = self.log(
                    "search", label, 0, high, -self.n * (self.n - high), "@" + str(ref)
                )
                self.pts.setdefault((0, high), r)
                self.refs[r] = "@" + str(ref)
        return w

    def permutation(self, i):
        s = self.refs[i]
        return decode(self.refs[int(s[1:])] if s.startswith("@") else s)

    def finish(self, official=False):
        hv, keys = choose(self.pts, self.n)
        idx = [self.pts[k] for k in keys]
        xs = [self.permutation(i) + [t] for i, (t, w) in zip(idx, keys)]
        print(self.name, -hv, keys, flush=True)
        self.log("population", "DP", "", "", -hv, " ".join(map(str, idx)))
        assert 1 <= len(xs) <= 20
        if official:
            mod = importlib.import_module("official." + self.name)
            mod.pt.set_num_threads(1)
            fs = []
            checked = []
            for x, i, (t, w) in zip(xs, idx, keys):
                pair = list(map(int, mod.udp.fitness(x)))
                fs.append(pair)
                fw, ft = pair
                checked.append(
                    self.log(
                        "official",
                        "udp.fitness",
                        ft,
                        fw,
                        -(self.n - ft) * (self.n - fw),
                        "@" + str(i),
                    )
                )
                assert pair == [w, t], (pair, [w, t])
            result = mod.combine_scores(np.array(fs))
            self.log(
                "verified",
                "combine_scores",
                "",
                "",
                result,
                " ".join(map(str, checked)),
            )
            assert result == -hv
            print("Official", self.name, result, flush=True)
            (self.base / "verification.json").write_text(
                json.dumps(dict(score=result, fitness=fs, rows=idx), indent=2)
            )
        (self.base / "solution.json").write_text(
            json.dumps(
                [dict(challenge=ID, problem=self.name + "-graph", decisionVector=xs)]
            )
        )
        return hv, keys
