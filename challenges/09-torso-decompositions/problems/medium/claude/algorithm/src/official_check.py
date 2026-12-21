"""Build the 20-point submission from the archive and score it with the UNMODIFIED official evaluator.
    python src/official_check.py small|medium|large     -> writes <problem>/submission_*.json and <problem>/official_scores.json
Nothing is sent anywhere."""
import importlib.util, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from archive import Archive, select
from torso_core import profile_of_order, order_from_parent


def vectors(problem):
    A = Archive(problem); t, o, c = A.load(); hv, ws = select(t, A.n); X = []
    for w in ws:
        prof, md, par, d = profile_of_order(A.adj, o[w].astype(np.int64), A.W)
        perm, th, M = order_from_parent(par.astype(np.int64), d.astype(np.int64), w)
        assert th == t[w] and sorted(perm) == list(range(A.n))
        X.append([int(v) for v in perm] + [int(th)])
    return X, hv, ws


if __name__ == '__main__':
    p = sys.argv[1]; X, hv, ws = vectors(p)
    sp = importlib.util.spec_from_file_location('evaluator', os.path.join(ROOT, 'official_eval', f'evaluator_{p}.py'))
    ev = importlib.util.module_from_spec(sp); sp.loader.exec_module(ev)
    t0 = time.time(); F = np.array([[float(a) for a in ev.udp.fitness(x)] for x in X]); s = float(ev.combine_scores(F))
    out = os.path.join(ROOT, p); os.makedirs(out, exist_ok=True)
    json.dump([{'decisionVector': X, 'problem': f'{p}-graph', 'challenge': 'spoc-3-torso-decompositions'}],
              open(os.path.join(out, f'submission_{p}-graph.json'), 'w'))
    json.dump({'problem': f'{p}-graph', 'official_score': s, 'width_threshold_pairs': [[int(a), int(b)] for a, b in F],
               'official_evaluation_seconds': round(time.time() - t0, 2)}, open(os.path.join(out, 'official_scores.json'), 'w'), indent=1)
    print(p, 'vectors', len(X), 'official score', s, 'fast score', -hv)
    assert int(round(s)) == -hv
