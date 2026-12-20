"""Run a tuned independent search on one or all public KTTSP instances."""

import argparse
import json
import timing as T
from retime import retime


def small():
    from sm_dp import Search
    from sm_polish import refine

    Search(T.setup("small"), 1, 115, 0.51).search()
    refine()


def medium():
    from stages import init, job, tofile, Prefix, tail
    from condition import approach
    from mid import prep, alt

    init()
    # The parameters below were selected by sweeping ring boundaries, target
    # epochs and exit vertices. Every leg and intermediate order is regenerated.
    tofile(
        [
            job(([(0, 0, "L")], [Prefix([], [], [], True)], 150, 6, 1, ns, j, 0, 12))
            for j, ns in enumerate([0.0, 0.16, 0.33])
        ],
        "low",
    )
    tofile([approach((23, t, 107)) for t in (18.9, 19.35, 20.38)], "early")
    tofile([prep(True)], "polar")
    links = tofile([alt((74, 100, t, True)) for t in (89.4, 88.0)], "returning")
    exits = job(([(96, 98, "C"), (98, 121, "H")], links, 385, 7, 0.6, 0.18, 98, 0, 8))
    tail((exits, 375, "guided-rings", 6))


def large():
    import hybrid

    hybrid.run(
        rev=1,
        flip=0,
        w=4,
        cw=280,
        lv=0,
        wt=1.6,
        noise=0.12,
        seed=23,
        cut=0.12,
        starts=16,
        keep=3,
        finals=1,
        ds=2,
    )


if __name__ == "__main__":
    methods = {"small": small, "medium": medium, "large": large}
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("problem", choices=["all", *methods])
    which = args.parse_args().problem
    T.start()
    for name in methods if which == "all" else [which]:
        methods[name]()
        path = T.OUT / (name + ".json")
        if not path.exists():
            raise RuntimeError(f"No valid route for {name} in this search")
        for q in (2, 3):
            retime(name, q)
        report = json.loads(path.read_text())
        print("Best", name, report["score"], "days, evaluation", report["evaluation"])
