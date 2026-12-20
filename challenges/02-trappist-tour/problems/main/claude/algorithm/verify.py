"""Independent check of results/submission.json with nothing but the official ESA evaluator."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'official')); os.environ.setdefault('MPLBACKEND', 'Agg')
import trappist_tour_udp as T
sub = json.load(open(os.path.join(HERE, 'results', 'submission.json')))[0]
lb, ub = map(np.array, T.udp.get_bounds()); P = []
for n, x in enumerate(sub['decisionVector']):
    x = np.array(x); f = T.udp.fitness(list(x))
    assert len(x) == 34 and np.all(x >= lb) and np.all(x <= ub), f'bounds violated in {n}'
    assert f[2] == 0 and f[3] <= 0, f'constraint violated in {n}'
    P.append(np.array(f[:2]))
assert len(P) <= 100
score = T.combine_scores(P)
board = [float(l.split(',')[2]) for l in open(os.path.join(HERE, 'leaderboard.csv')).read().splitlines()[1:]]
print(f'{len(P)} solutions, all feasible and within bounds')
print(f'official score : {score:.3f}')
print(f'best on board  : {min(board):.3f}   rank if submitted: {1 + sum(b <= score for b in board)} of {len(board)+1}')
