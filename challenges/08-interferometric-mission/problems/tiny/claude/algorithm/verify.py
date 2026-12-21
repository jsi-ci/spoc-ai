"""Re-evaluate the delivered chromosomes with the unmodified official UDPs (heyoka 3.2.0)."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from load_udp import load
import fasteval as fe, finalize as fz
for name in ['tiny', 'dro', 'halo']:
    p = os.path.join(ROOT, 'results', f'{name}_best.json')
    if not os.path.exists(p): print(name, 'missing'); continue
    d = json.load(open(p)); x = np.array(d['x']); u = load(name)
    lb, ub = map(np.array, u.get_bounds())
    f = u.fitness(list(x))[0]; fz.log_official(name, x, f, 'verify.py')
    es = fe.epoch_scores(u, fe.chrom_to_states(x, u.n_sat))
    print(f'{name:5s} official fitness {f:.9f}  (rounded {f:.3f})  in bounds: {bool(np.all(x >= lb) and np.all(x <= ub))}  per-epoch distinct-difference sums {es.sum(1).tolist()}')
