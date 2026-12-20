"""Verify the bundled decision vectors locally with the original ESA evaluators."""

import argparse
import json
from engine import GRAPHS, HERE, ID, Run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", nargs="?", choices=[*GRAPHS, "all"], default="all")
    args = parser.parse_args()
    for name in GRAPHS if args.problem == "all" else [args.problem]:
        base = HERE / "results" / name
        (item,) = json.loads((base / "solution.json").read_text())
        ref = json.loads((base / "verification.json").read_text())
        assert (item["challenge"], item["problem"]) == (ID, name + "-graph")
        pop = item["decisionVector"]
        assert 1 <= len(pop) <= 20 and len(pop) == len(ref["fitness"])
        run = Run(name)
        if run.num:
            raise FileExistsError(
                "For verification, choose an unused TORSO_RESULTS directory."
            )
        for j, (x, (w, t)) in enumerate(zip(pop, ref["fitness"])):
            assert all(type(v) == int for v in x)
            assert x[-1] == t
            actual = run.add(f"file_{j + 1}", x[:-1], t)
            assert actual == w
        hv, keys = run.finish(official=True)
        assert hv == -ref["score"] and len(keys) == len(pop)


if __name__ == "__main__":
    main()
