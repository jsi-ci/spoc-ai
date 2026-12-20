"""Merge the per-process evaluation logs into one numbered CSV and export the best solution."""
import os, glob, json, pickle, sys
import numpy as np
from evlog import OUT, t_start


def merge_logs(dst):
    rows = []
    for f in glob.glob(OUT + "/logs/*.csv"):
        with open(f) as h:
            for line in h:
                p = line.rstrip("\n").split(",", 4)
                if len(p) == 5 and p[4]: rows.append((float(p[0]), p))
    rows.sort(key=lambda r: r[0])
    best = 0.0; rec = []
    with open(dst, "w") as o:
        o.write("evaluation,elapsed_s,stage,operator,score,best_score_so_far,n_visits,route_start_then_visits\n")
        for k, (t, p) in enumerate(rows, 1):
            J = float(p[3])
            if J > best: best = J; rec.append((k, t, J, p[1], p[2]))
            o.write(f"{k},{t:.3f},{p[1]},{p[2]},{-J:.6f},{-best:.6f},{p[4].count(' ')},{p[4]}\n")
    return len(rows), rec


def export_solution(r, folder):
    from verify import official, check
    m = official(); f, ok, x = check(m, r)
    assert all(ok.values()), ok
    n = len(r["ids"])
    with open(f"{folder}/best_schedule.csv", "w") as o:
        o.write("visit,asteroid_id,material,mass,arrival_day,stay_days,tof_days,fuel_after_stay\n")
        f1 = r["fp"]
        for i in range(n):
            a = int(r["ids"][i]); tof = r["a"][i] - r["a"][i-1] - r["dw"][i-1] if i else 0.0
            o.write(f"{i},{a},{m.asteroid_materials[a]},{m.asteroid_masses[a]:.6f},{r['a'][i]:.9f},{r['dw'][i]:.9f},{tof:.6f},{f1[i]:.6f}\n")
    # same structure as ESA's submission_helper.create_submission; written locally only, never uploaded
    with open(f"{folder}/best_solution_submission_format.json", "w") as o:
        json.dump([{"decisionVector": np.asarray(x).tolist(), "problem": "mine-the-belt", "challenge": "spoc-mining", "name": "", "description": ""}], o)
    return f, ok


def best_of_run():
    """best route among everything the stages saved"""
    R = [pickle.load(open(f, "rb")) for f in glob.glob(OUT + "/best_*.pkl")]
    return max((r for r in R if isinstance(r, dict)), key=lambda r: r["J"])


if __name__ == "__main__":
    dst = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(dst, exist_ok=True)
    n, rec = merge_logs(dst + "/evaluations.csv")
    print("evaluations logged:", n)
    with open(dst + "/best_history.csv", "w") as o:
        o.write("evaluation,elapsed_s,score,stage,operator\n")
        for k, t, J, s, op in rec: o.write(f"{k},{t:.3f},{-J:.6f},{s},{op}\n")
    f, ok = export_solution(best_of_run(), dst)
    print("official fitness of exported solution:", repr(float(f))); print(ok)
