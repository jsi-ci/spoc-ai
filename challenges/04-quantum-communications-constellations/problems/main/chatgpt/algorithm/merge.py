"""Chronological CSV export of every completed search and validation call."""

from pathlib import Path
import heapq, os, csv, json, collections, time


def read_stream(p, replay=False):
    with open(p, "rb") as f:
        assert f.readline().startswith(b"finish_ns,stage,worker,local_id,evaluator,")
        prev = 0
        for seq, line in enumerate(f, 1):
            t, stage, worker, local, evaluator, measures = line.rstrip(b"\r\n").split(b",", 5)
            assert int(local) == seq and int(t) >= prev and measures.count(b",") == 24
            prev = int(t)
            yield prev, b"replay" if replay else stage, worker, local, evaluator, measures


def merge(folder, output=None, extra=None):
    folder = Path(folder)
    t0 = int((folder / "start_ns").read_text())
    output = output or folder / "evaluations.csv"
    paths = sorted(folder.glob("*-*.csv"))
    if extra:
        paths += sorted(Path(extra).glob("*-*.csv"))
    assert paths
    lookup = {}
    result = None
    if (folder / "best.json").exists():
        data = json.loads((folder / "best.json").read_text())[0]["decisionVector"]
        lookup = {tuple(map(float, x)): i for i, x in enumerate(data, 1)}
        result = json.loads((folder / "score.json").read_text())["score"]
    counts = collections.Counter()
    by_method = collections.Counter()
    seen = collections.defaultdict(set)
    last = t0
    with open(output, "xb", buffering=2**20) as out:
        out.write(
            b"evaluation,elapsed_s,stage,worker,worker_evaluation,evaluator,J1,J2,c_rover_km,c_sat_km,single_score,verified_design_id,completed_set_score,a1,e1,i1,w1,eta1,a2,e2,i2,w2,eta2,S1,P1,F1,S2,P2,F2,r1,r2,r3,r4\n"
        )
        for n, (t, stage, worker, local, method, row) in enumerate(
            heapq.merge(*(read_stream(p, bool(extra and p.parent == Path(extra))) for p in paths)),
            1,
        ):
            assert t >= last
            last = t
            scores = row.split(b",", 5)
            val = scores[-1]
            design = total = b""
            if method == b"ESA" and stage in (b"verify", b"replay") and lookup:
                idx = lookup[tuple(map(float, val.split(b",")))]
                design = str(idx).encode()
                assert idx not in seen[stage]
                seen[stage].add(idx)
                if len(seen[stage]) == len(lookup):
                    total = str(result).encode()
            counts[stage.decode()] += 1
            by_method[method.decode()] += 1
            elapsed = ("%d.%09d" % divmod(t - t0, 10**9)).encode()
            out.write(
                b",".join(
                    [
                        str(n).encode(),
                        elapsed,
                        stage,
                        worker,
                        local,
                        method,
                        *scores[:5],
                        design,
                        total,
                        val,
                    ]
                )
                + b"\n"
            )
    assert all(len(s) == len(lookup) for s in seen.values())
    stats = {
        "total": n,
        "by_evaluator": dict(by_method),
        "by_stage": dict(counts),
        "optimization_start_ns": t0,
        "last_evaluation_ns": last,
    }
    (folder / "counts.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    import sys

    merge(Path(sys.argv[1]), extra=sys.argv[2] if len(sys.argv) > 2 else None)
