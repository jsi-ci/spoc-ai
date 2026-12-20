"""Combine phase sweeps on dense rings with inclination DP on connectors."""

import time
import numpy as np
import timing as T
import dense
from search import Prefix, block, parts, refine
from argparse import ArgumentParser


def fill(prev, ids, width, starts, lv=-2):
    q, d, f = dense.solve(ids, prev.last, prev.t, width=width, starts=starts, level=lv)
    if not prev.ids:
        d = np.r_[0.0, d]
        f = np.r_[0.0, f]
    return Prefix(prev.ids + q, prev.dep + list(d), prev.tof + list(f), prev.spare)


def trim(prior, count):
    return [
        p for a in [True, False] for p in [z for z in prior if z.spare == a][:count]
    ]


def run(
    rev=1,
    flip=0,
    w=4,
    cw=120,
    lv=0,
    wt=1.0,
    noise=0.0,
    seed=1,
    cut=0.04,
    sp=1,
    starts=10,
    keep=2,
    polish=1,
    finals=2,
    ds=2,
):
    name = "large"
    T.start()
    st = time.monotonic()
    x = T.setup(name)
    tag = f"hybrid-fast-r{rev}f{flip}-w{w}c{cw}-b{starts}k{keep}l{lv}-p{sp}-s{seed}-h{wt}n{noise}-a{cut}d{ds}"
    blocks = parts(x, rev, cut, flip)
    prior = [Prefix([], [], [], bool(sp))]
    for b, ids in enumerate(blocks):
        if b in (2, 5):
            prior = block(
                ids,
                prior,
                cw,
                10,
                19,
                lv,
                seed + b,
                False,
                sp and (sp == 1 or sp == b),
                wt,
                noise,
            )
        elif b == 7:
            # Leave one target unvisited in all dense sweeps. Price that
            # terminal only through the official evaluator.
            for p in prior[:finals]:
                phase = (
                    x[ids, 4]
                    + x[ids, 5]
                    + 86400 * (4.9048695e12 / x[ids, 0] ** 3) ** 0.5 * (p.t + 7)
                )
                order = np.argsort(phase % (2 * np.pi))
                gap = (phase[order] - phase[np.roll(order, 1)]) % (2 * np.pi)
                for k in np.argsort(gap)[-ds:]:
                    j = int(ids[order[k]])
                    q = fill(p, ids[ids != j], w, starts)
                    q = q.add(j, T.leg(q.last, j, q.t, 1 + 10 * q.spare), q.spare)
                    val = q.save(name, tag + "-end" + str(j))
                    print("raw", val, round(time.monotonic() - st, 2), flush=True)
                    if polish and val < 1e6:
                        z = refine(q, polish)
                        print(
                            "polished",
                            z.save(name, tag + "-end" + str(j) + "-ref" + str(polish)),
                            round(time.monotonic() - st, 2),
                            flush=True,
                        )
            return
        else:
            fresh = []
            for p in trim(prior, keep):
                for sub in range(keep if b in [0, 1, 4] else 1):
                    # Multiple cuts on the moving ring give alternate exits.
                    try:
                        q = fill(p, ids, w, starts * (1 + sub))
                    except ValueError:
                        continue
                    fresh.append(q)
            prior = sorted(fresh, key=lambda p: p.t)
            prior = list({(p.last, p.spare): p for p in prior[::-1]}.values())
            prior.sort(key=lambda p: p.t)
        if not prior:
            print("empty", b)
            return
        print(
            b,
            len(ids),
            len(prior),
            [
                round(min([p.t for p in prior if p.spare == a] or [999]), 5)
                for a in [True, False]
            ],
            round(time.monotonic() - st, 2),
            flush=True,
        )


if __name__ == "__main__":
    parser = ArgumentParser()
    import inspect

    for k, v in inspect.signature(run).parameters.items():
        parser.add_argument("--" + k, type=type(v.default), default=v.default)
    run(**vars(parser.parse_args()))
