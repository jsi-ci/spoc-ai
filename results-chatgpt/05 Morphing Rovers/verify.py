"""Run ESA's complete unmodified UDP and save diagnostic information."""

import json
import sys
from pathlib import Path

import numpy as np

from record import Log


def check(x, stage):
    import torch

    import official

    torch.set_num_threads(1)
    log = Log(stage)
    udp = official.morphing_rover_UDP()
    lo, hi = udp.get_bounds()
    assert len(x) == len(lo) == 19133 and np.all(np.isfinite(x))
    assert np.all(np.asarray(x) >= lo) and np.all(np.asarray(x) <= hi)
    assert np.all(np.asarray(x[-7:]) == np.round(x[-7:]))
    f = Path("runs") / (stage + ".json")
    f.write_text(json.dumps(x, separators=(",", ":"), allow_nan=False))
    result = official.Record()
    score = udp.fitness(x, result)[0]
    log.add("ESA.udp.fitness", "all", str(f), score)
    log.flush()
    rec = []
    for i in range(30):
        d = result[i // 5][i % 5]
        pos = official.SCENARIO_POSITIONS[i // 5, i % 5, 2:].numpy()
        delta = np.linalg.norm(pos - [d["x"][-1], d["y"][-1]])
        rec.append(
            [
                i // 5 + 1,
                i % 5 + 1,
                len(d["x"]) - 1,
                delta,
                int(delta <= 6),
                d["fitness"][0],
            ]
        )
    np.savetxt(
        "runs/" + stage + ".details",
        rec,
        fmt=["%d", "%d", "%d", "%.8g", "%d", "%.12g"],
        delimiter=",",
        header="map,scenario,moves,final_distance,recovered,score",
        comments="",
    )
    print("Official score", score, "retrieved", sum(r[4] for r in rec))
    print(np.array(rec)[:, -1].reshape(6, 5))
    return score


if __name__ == "__main__":
    check(
        json.loads(Path(sys.argv[1]).read_text()),
        sys.argv[2] if len(sys.argv) > 2 else "verification",
    )
