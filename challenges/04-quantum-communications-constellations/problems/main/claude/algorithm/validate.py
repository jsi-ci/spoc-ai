"""Compares the fast kernel with the unmodified official fitness() on random designs and on the final solutions."""
import os, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np
from qcc_eval import Evaluator, J2, LB, UB, HERE
os.chdir(os.path.join(HERE, "official")); sys.path.insert(0, ".")
import constellations_udp as C
rng = np.random.default_rng(3); E = Evaluator(None); D = []
def official(x): return C.udp.fitness([float(v) for v in x[:10]] + [int(v) for v in x[10:20]])
for _ in range(60):
    x = LB + (UB - LB) * rng.random(16); x[10:] = [rng.integers(l, u + 1) for l, u in zip(LB[10:], UB[10:])]
    j, d, q = E(x, 4, True, True); f = official(np.r_[x, q[0]])
    if f[0] < 1.2: D.append((f[0] - j[0], f[1] - J2(x)[0], f[2]))
D = np.array(D); print(f"random designs with all links feasible: {len(D)}  J1 official-kernel: min {D[:,0].min():.2e} max {D[:,0].max():.2e}  J2 max diff {abs(D[:,1]).max():.1e}  rover constraint max {D[:,2].max():.1f}")
f = os.path.join(HERE, "solutions.csv")
if os.path.exists(f):
    X = np.loadtxt(f, delimiter=",", skiprows=1)[:, 5:25]; F = np.array([official(x) for x in X]); J, _ = E(X, 3, False)
    print(f"final solutions: {len(X)}  max J1 difference {abs(F[:,0]-J).max():.2e}  constraints max {F[:,2].max():.2f} {F[:,3].max():.2f}  official score {C.combine_scores([list(v) for v in F]):.4f}")
