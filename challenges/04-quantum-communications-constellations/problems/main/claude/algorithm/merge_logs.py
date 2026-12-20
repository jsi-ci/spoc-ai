"""merge_logs.py <run folder>: merges the per-worker logs into evaluation_log.csv (chronological, with running set score)."""
import bisect, csv, glob, sys
import numpy as np
from qcc_eval import Evaluator
from optimize import ROVERS
run = sys.argv[1]; rows = []
for f in glob.glob(f"{run}/accepted_w*.csv"):
    r = csv.reader(open(f)); next(r); rows += list(r)
for q in (csv.DictReader(open(f"{run}/official_log.csv")) if glob.glob(f"{run}/official_log.csv") else []):
    rows.append(["official", "", q["elapsed_s"], "official_code", q["J1"], q["J2"]] + [q[k] for k in "a1 e1 i1 w1 eta1 a2 e2 i2 w2 eta2 S1 P1 F1 S2 P2 F2 r1 r2 r3 r4".split()])
# the kernel picks the 4 rovers internally; recompute them for the log (left blank if the logged J1 is not reproduced)
E = {True: Evaluator(None, threads=2), False: Evaluator(ROVERS, threads=2)}; miss = 0
for pol in (True, False):
    g = [r for r in rows if r[0] != "official" and (r[3] == "polish") == pol]
    if not g: continue
    J, _, Q = E[pol](np.array([r[6:22] for r in g], float), 1, False, True)
    for r, j, q in zip(g, J, Q):
        ok = abs(j - float(r[4])) < 2e-6; miss += not ok; r += [int(v) for v in q] if ok else [""] * 4
print("rows whose rovers could not be recovered:", miss)
rows.sort(key=lambda r: float(r[2])); C, J, hv = [], [], 0.0                # running front, J2 ascending / J1 descending
with open(f"{run}/evaluation_log.csv", "w", newline="") as h:
    w = csv.writer(h); w.writerow("log_id,worker,worker_exact_eval_no,elapsed_s,stage,J1,J2,set_score_so_far,a1,e1,i1,w1,eta1,a2,e2,i2,w2,eta2,S1,P1,F1,S2,P2,F2,r1,r2,r3,r4".split(","))
    for n, r in enumerate(rows, 1):
        j, c = float(r[4]), float(r[5]); k = bisect.bisect_right(C, c)
        if j < 1.2 and c < 1.4 and (k == 0 or J[k - 1] > j):
            e = k - 1 if k and C[k - 1] == c else k; m = k
            while m < len(J) and J[m] >= j: m += 1
            C[e:m] = [c]; J[e:m] = [j]
            b = [1.2] + J; hv = 1e4 * sum((b[i] - J[i]) * (1.4 - C[i]) for i in range(len(J)))
        w.writerow([n, *r[:6], f"{-hv:.4f}", *r[6:]])
print(len(rows), "rows, final running set score (no 100-point limit)", -hv)
