"""Build full chromosomes from solution lines and score them with the unmodified official UDP."""
import os, sys, csv, time, collections
os.environ.setdefault('MPLBACKEND', 'Agg')
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
def get_udp():
    cwd = os.getcwd(); os.chdir(os.path.join(ROOT, 'official')); sys.path.insert(0, os.path.join(ROOT, 'official'))
    try: import udp_official
    finally: os.chdir(cwd)
    return udp_official.udp
def chromosome(udp, trip):
    """trip: iterable of (asteroid, station, opportunity); windows = first/last assigned arrival"""
    W = collections.defaultdict(list)
    for a, s, o in trip: W[s].append(udp.db[a][s][o - 1][0])
    x = []
    for s in range(1, 13): x += [min(W[s]), max(W[s])]
    d = {a: (s, o) for a, s, o in trip}; assert len(d) == len(list(trip))
    for a in range(1, 341): x += [a, *(d.get(a, (0, 1)))]
    return [float(v) for v in x[:24]] + [int(v) for v in x[24:]]
def parse(line):
    q = line.split(); return float(q[0]), list(map(int, q[7:19])), [tuple(map(int, t.split(':'))) for t in q[19:]]
if __name__ == '__main__':
    udp = get_udp(); L = [l for f in sys.argv[1:] for l in open(f)]; L.sort(key=lambda l: -float(l.split()[0]))
    v, od, trip = parse(L[0]); x = chromosome(udp, trip); print('claimed', v, 'len', len(x), 'official', udp.fitness(x)); udp.pretty(x)
    lb, ub = udp.get_bounds(); print('bounds ok', all(l <= q <= u for l, q, u in zip(lb, x, ub)))
    w = sorted((x[2 * i], x[2 * i + 1], i + 1) for i in range(12)); print('gaps', [round(b[0] - a[1], 3) for a, b in zip(w, w[1:])])
