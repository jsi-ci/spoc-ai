"""Generate and score complete ESA Wormhole fleets locally. No submission methods."""

import argparse
import csv
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["MPLBACKEND"] = "Agg"
from prepare import prepare


def read_vector(p):
    x = json.loads(p.read_text())[0]["decisionVector"]
    if len(x) != 6000 or any(type(n) != int or not 0 <= n <= 10000 for n in x):
        raise ValueError(
            "Expected exactly 6,000 valid integer node IDs or padding zeros"
        )
    paths = []
    for j in range(0, 6000, 500):
        r = x[j : j + 500]
        k = r.index(0) if 0 in r else 500
        if any(r[k:]):
            raise ValueError("Unexpected values after zero padding")
        paths.append(r[:k])
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--verify",
        type=Path,
        metavar="JSON",
        help="Check one decision vector with the official evaluator",
    )
    mode.add_argument(
        "--replay",
        type=Path,
        metavar="CSV",
        help="Check every CSV row, including objective and constraints",
    )
    parser.add_argument(
        "--output", type=Path, help="New or empty destination directory"
    )
    parser.add_argument("--seed", type=int, default=109)
    parser.add_argument(
        "--nodes", type=int, default=18000, help="Branch search LP budget"
    )
    parser.add_argument(
        "--price", type=float, default=0.06, help="Reduced-cost walk cutoff"
    )
    parser.add_argument(
        "--cutoff",
        type=float,
        default=273.8,
        help="Initial pruning threshold, not an incumbent",
    )
    parser.add_argument(
        "--cache", type=Path, help="Reuse a dual directory from a previous run"
    )
    args = parser.parse_args()
    base = Path(__file__).resolve().parent
    for attr in ("verify", "replay", "output", "cache"):
        path = getattr(args, attr)
        if path:
            setattr(args, attr, path.resolve())
    os.chdir(base)
    prepare()
    start = time.time()
    out = args.output or base / "runs" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    if out.exists() and any(out.iterdir()):
        parser.error("Output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.json").write_text(
        json.dumps(
            {"start_unix": start, "arguments": vars(args)}, default=str, indent=2
        )
    )
    if args.verify or args.replay:
        from evaluate import Recorder

        rec = Recorder(out, start)
        if args.verify:
            _, ok = rec.evaluate(read_vector(args.verify), "verify")
            if not ok:
                raise ValueError("ESA constraints violated")
        else:
            with args.replay.open(newline="") as f:
                for r in csv.DictReader(f):
                    _score, ok = rec.evaluate(
                        json.loads(r["paths_json"]), "replay-" + r["evaluation"]
                    )
                    actual = rec.last
                    expected = [float(r[field]) for field in rec.fields[2:6]]
                    if any(
                        abs(u - v) > 1e-8 for u, v in zip(actual, expected)
                    ) or ok != bool(int(r["feasible"])):
                        raise ValueError(
                            f"Different result at row {r['evaluation']}: {expected} vs {actual}"
                        )
    else:
        if not 0 < args.price <= 1:
            parser.error("Use a price cutoff in (0,1]")
        cache = args.cache or out / "dual"
        if not args.cache:
            from reduce import reduce_graph

            reduce_graph(output=cache)
        from search import branch, narrow

        pairs = branch(narrow(args.price, cache), args.seed, args.nodes, args.cutoff)
        if not pairs:
            raise RuntimeError(
                "No qualifying pair. Increase --nodes, --price or --cutoff."
            )
        (out / "pairs.json").write_text(json.dumps(pairs))
        from evaluate import Recorder
        from fill import fill

        rec = Recorder(out, start)
        for node, pair in pairs:
            paths = fill(pair)
            rec.evaluate(paths, "node-" + str(node))
    if rec.best == float("inf"):
        raise RuntimeError("No feasible fleet")
    print(
        "Best verified score",
        rec.best,
        "after",
        rec.count,
        "fitness calls in",
        round(time.time() - start, 3),
        "seconds",
    )
    print("Output directory", out)


if __name__ == "__main__":
    main()
