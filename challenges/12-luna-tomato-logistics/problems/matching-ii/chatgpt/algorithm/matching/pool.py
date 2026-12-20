"""Population loading and feasible evolutionary operators."""
from run import *


def readlog(f, m):
    """Expand the differential journal of a new run."""
    x = np.zeros(m, np.uint8)
    with gzip.open(f, 'rt') as fi:
        try:
            for d in csv.DictReader(fi):
                ids = np.fromstring(d['xor_previous_rows_0_based'], sep=' ', dtype=int)
                x[ids] ^= 1
                yield float(d['score']), d['run']+'#'+d['evaluation'], x.copy()
        except EOFError:
            # During concurrent searches an upstream writer can still be open.
            return


def loadpool(r, tags):
    """Select the best representatives, breaking ties by the run and call ID."""
    rows = []
    missing = set()
    for tag in tags:
        path = Path('results') / (r.prob+'-'+tag+'.csv.gz')
        if path.exists():
            rows.extend(readlog(path, r.m))
        else:
            missing.add(tag)
    if missing:
        # The distributed archive contains the full vectors of the original
        # campaign. It also supplies inputs to the optional experiment drivers.
        from solve import archive
        found = set()
        for d, x in archive(r.prob):
            if d['run'] in missing:
                found.add(d['run'])
                rows.append((float(d['score']), d['run']+'#'+d['run_evaluation'], x))
        if missing != found:
            raise ValueError(f'No evaluations for {missing-found}')
    rows.sort(key=lambda t: (t[0], t[1]))
    seen = set()
    for v, label, x in rows:
        k = round(v*1000)
        if k not in seen:
            yield v, label, x
        seen.add(k)


class Evolution(Run):
    def __init__(self, *args):
        super().__init__(*args)
        self.cross = compile_so('crossover')
        self.cross.merge_pair.restype = None

    def merge(self, left, right):
        """Exact weighted independent set on the bipartite conflict graph."""
        x = np.zeros(self.m, np.uint8)
        self.cross.merge_pair(self.n, self.m, ptr(self.a), ptr(left[2]),
                              ptr(right[2]), ptr(x))
        score = self.evaluate(x, kind='mincut', a=left[1], b=right[1])
        return score, self.tag+'#'+str(self.number), x

    def improve(self, parent, seed, budget, mode):
        """Search alternating exchanges, with budget in thousands of DFS nodes."""
        if not hasattr(self, 'local'):
            self.local = compile_so('local')
            self.local.improve.restype = None
        x = parent[2].copy()
        self.local.improve(self.n, self.m, ptr(self.a), ptr(x), seed, budget, mode)
        score = self.evaluate(x, kind='improve', a=parent[1], seed=seed,
                              budget=budget, mode=mode)
        return score, self.tag+'#'+str(self.number), x


def cross_pool(r, parents):
    champion = parents[0]
    for _ in range(3):
        v = champion[0]
        for x in parents[1:30]:
            champion = r.merge(champion, x)
        if champion[0] >= v-1e-5:
            break
    return champion


if __name__ == '__main__':
    r = Evolution(*sys.argv[1:3])
    cross_pool(r, list(loadpool(r, sys.argv[3:])))
