"""Generate orders or verify the best existing population with ESA's local UDP."""

import argparse
import importlib
from engine import Run, GRAPHS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", choices=[*GRAPHS, "all"])
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run the official evaluator on the best population",
    )
    parser.add_argument(
        "--existing",
        action="store_true",
        help="Skip generation and read the evaluation log",
    )
    args = parser.parse_args()
    for name in GRAPHS if args.problem == "all" else [args.problem]:
        run = Run(name)
        if not args.existing:
            solver = importlib.import_module(name + "_solver")
            for label, p, t in solver.candidates():
                w = run.add(
                    label,
                    p,
                    t,
                    profile=name != "small" and not label.startswith("closure_"),
                )
                print(name, label, t, w, flush=True)
        run.finish(args.verify)


if __name__ == "__main__":
    main()
