"""Re-score the complete saved population using the untouched ESA evaluator."""

import json, hashlib, argparse
import multiprocessing as mp
from engine import *

digests = {
    "udp.py": "88637e1f28009364f4bdfba3f0e4334162d281353cbb6b6a8863017d03c69131",
    "data/spoc2/constellations/rovers.txt": "aeab692283f60b9d0fcd2db7af480f2572176811d0c3cfceabac5bd94c17cd08",
}


def integrity():
    for path, sha in digests.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha:
            raise RuntimeError(f"Unexpected ESA file: {path}")


def generate():
    from quality import stages, load, vec

    a = load(stages + ["quality"])
    ids = subset.select(a[:, :2])
    elite = a[ids]
    x = [vec(row) for row in elite]
    record = {
        "decisionVector": x,
        "problem": "quantum-communications-constellations",
        "challenge": "spoc-2-quantum-communications-constellations",
        "name": "Orbital trade-offs",
        "description": "Offline optimization, SpOC 2",
    }
    path = root / "best.json"
    with path.open("x") as out:
        json.dump([record], out, indent=2, allow_nan=False)
    return path, elite[:, :4]


def worker(job):
    rank, group = job
    log = Log("verify", rank)
    out = []
    try:
        for i, x in group:
            f = log.exact(x)
            out.append((i, x, f))
    finally:
        log.close()
    return out


def validate(path, workers=8, expected=None):
    data = json.loads(Path(path).read_text())
    assert len(data) == 1
    xs = data[0]["decisionVector"]
    assert 0 < len(xs) <= 100 and all(len(x) == 20 for x in xs)
    # Distribute large constellations first.
    indexed = sorted(
        enumerate(xs), key=lambda q: q[1][10] * q[1][11] + q[1][13] * q[1][14], reverse=True
    )
    t0 = time.time_ns()
    with mp.get_context("fork").Pool(workers) as pool:
        groups = pool.map(worker, [(i, indexed[i::workers]) for i in range(workers)])
    result = sorted(v for group in groups for v in group)
    values = np.asarray([v[2] for v in result])
    assert np.isfinite(values).all() and (values[:, 2:] <= 0).all(), "Infeasible design"
    assert len(subset.select(values[:, :2])) == len(values), "Dominated design"
    total = float(combine_scores(values.tolist()))
    cross = subset.score(values[:, :2])
    assert abs(total - cross) < 1e-8
    stats = {
        "score": total,
        "independent_score": cross,
        "count": len(xs),
        "min_rover_km": float(3000 - values[:, 2].max()),
        "min_satellite_km": float(50 - values[:, 3].max()),
        "j1_range": [float(values[:, 0].min()), float(values[:, 0].max())],
        "j2_range": [float(values[:, 1].min()), float(values[:, 1].max())],
        "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "validation_start_ns": t0,
        "validation_end_ns": time.time_ns(),
    }
    if expected is not None:
        stats["max_abs_screen_error"] = np.abs(values - expected).max(axis=0).tolist()
    with (root / "frontier.csv").open("x") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "design",
                "J1",
                "J2",
                "rover_constraint",
                "satellite_constraint",
                "leave_one_out_loss",
                *columns,
            ]
        )
        for i, x, f in result:
            loss = subset.score(np.delete(values[:, :2], i, axis=0)) - total
            writer.writerow([i + 1, *f, loss, *x])
    (root / "score.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--file", help="Score a saved ESA-format population instead of selecting the search result"
    )
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    integrity()
    start()
    fn, expected = (args.file, None) if args.file else generate()
    validate(fn, args.workers, expected)
