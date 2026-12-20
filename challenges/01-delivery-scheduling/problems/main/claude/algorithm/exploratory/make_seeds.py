"""Pick diverse near-optimal (order, cuts) schedules from the outer-search logs.
usage: make_seeds.py out.txt n_per_order minscore_gap order1 order2 ... (orders in log code, 10=A 11=B 12=C)"""
import sys, glob, gzip, numpy as np
def safe(h):  # a run killed by its time limit leaves a truncated gzip tail
    try: yield from h
    except EOFError: return
out, npo, gap = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); orders = sys.argv[4:]; D = {o: {} for o in orders}
for f in sorted(glob.glob('runs/log_*.csv.gz')):
    with gzip.open(f, 'rt') as h:
        for l in safe(h):
            q = l.rstrip().split(',')
            if len(q) < 6 or q[2] not in D or q[5] != 'lp': continue
            D[q[2]][q[3]] = float(q[4])
res = []
for o in orders:
    it = sorted(D[o].items(), key=lambda t: -t[1]); top = it[0][1]; it = [t for t in it if t[1] >= top - gap][:20000]
    C = np.array([list(map(int, c.split())) for c, _ in it]); V = np.array([v for _, v in it]); pick = [0]; d = np.minimum(np.abs(C - C[0]), 400).sum(1).astype(float)
    while len(pick) < min(npo, len(it)):
        j = int(np.argmax(d - 60000 * (top - V))); pick.append(j); d = np.minimum(d, np.minimum(np.abs(C - C[j]), 400).sum(1))
    code = {c: i + 1 for i, c in enumerate('123456789ABC')}
    print(o, 'schedules', len(D[o]), 'top', top, 'picked', len(pick), 'worst', V[pick].min())
    res += [(V[j], k, o, C[j]) for k, j in enumerate(pick)]
with open(out, 'w') as f:
    for v, k, o, c in sorted(res, key=lambda t: t[1]): f.write(f"{v:.6f} " + ' '.join(str(code[x]) for x in o) + ' ' + ' '.join(map(str, c)) + '\n')
