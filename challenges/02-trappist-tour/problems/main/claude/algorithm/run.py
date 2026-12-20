"""
Trappist Tour optimiser - entry point.

  python run.py                     full pipeline (about 2-3 h on 2 cores)
  python run.py --smoke             3-minute functional test on two arrival windows
  python run.py --procs 16          use more cores
  python run.py --stages refine,export     only re-run some stages (results are cumulative in runs/)

Stages: broad  - unrestricted beam over all 42 opening pairs (learns that b->c dominates)
        focus  - b->c openings, large first-leg burns allowed, all arrival windows
        lowdv  - same, high DV weights around the zero-launch-excess arrival date
        deep   - repeats focus with shifted windows, twice the beam and a stronger energy weight
        refine - local trade-off arcs + hypervolume coordinate ascent on the best 100 points
        evolve - basin hopping from a wide pool of near-front tours and prefix/suffix crossover
        export - submission.json, front.csv, evaluation_log.csv
"""
import argparse, json, os, sys, time, glob, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import *

FOCUS = dict(p1=0, p2=1, n1step=.03, capp=[0, 0, 3000, 700, 200, 200, 200], capg=[0, 0, 1500, 400, 120, 120, 120],
             thr=[0, 2500., 900., 700., 600., 500., 500.], N1=60000)
DEEP = dict(FOCUS, Bp=[0, 0, 6000, 8000, 8000, 6000, 4000], B=[0, 0, 3000, 4000, 4000, 3000, 2500],
            capp=[0, 0, 6000, 1600, 600, 500, 500], capg=[0, 0, 3000, 900, 350, 300, 300], wE=[0, 0, .5, .32, .2, .12, .05])

def jobs_for(stage, w=3.0):
    from beam import ET
    J = []
    if stage in ('broad', 'focus', 'deep'):
        a0, cfg = {'broad': (1239., {}), 'focus': (1281., FOCUS), 'deep': (1282.5, DEEP)}[stage]
        for ta in np.arange(a0, 1509, w):
            tm = ta + w / 2; e = np.interp(-tm, -ET[:, 1], ET[:, 0])
            lam = 1.05 * float(np.interp(e, [0, 2500], [.122, .0855]))      # local slope dT/dDV of the cruise
            J.append(dict(name=f'{stage}_{ta:.1f}', ta=float(ta), tb=float(ta + w), lam=lam, cfg=cfg, stage=stage))
        J = J[::3] + J[1::3] + J[2::3]
    if stage == 'lowdv':
        for lam in (1., .4, .2, 4., .3, .15):
            for ta in np.arange(1485, 1506, w):
                J.append(dict(name=f'lowdv{lam}_{ta:.1f}', ta=float(ta), tb=float(ta + w), lam=lam, cfg=FOCUS, stage=stage))
    return J

def work(job):
    from beam import run2, Cfg2
    global LG
    try: LG
    except NameError: LG = Logger('beam')
    fn = os.path.join(HERE, 'runs', job['name'] + '.npz')
    if os.path.exists(fn): return job['name'], 'already done'
    t = time.time()
    R = run2(job['ta'], job['tb'], job['lam'], type('C', (Cfg2,), job['cfg']))
    rows = []
    if R is not None:
        X, S = R[0], R[1]
        for x, s in zip(X, S):
            d, tt, ok = LG.evaluate(x, s, job['stage'])
            if ok: rows.append((x, s, d, tt))
    LG.flush()
    from refine import save
    save(job['name'] + '.npz', rows)
    if not rows: return job['name'], 'nothing feasible'
    j = min(r[3] + job['lam'] * r[2] for r in rows)
    return job['name'], f'{len(rows)} tours, best J {j:.2f}, {time.time()-t:.0f}s'

def export():
    """merge the per-process logs, write the submission and the front"""
    out = os.path.join(HERE, 'results'); os.makedirs(out, exist_ok=True)
    X, S, D, T = load_runs(); i = best_subset(D, T, 100)
    dec = [[float(v) for v in X[k]] + [float(v) for v in S[k]] for k in i]
    pts = [tuple(OFF.udp.fitness(x)) for x in dec]
    assert all(p[2] == 0 and p[3] <= 0 for p in pts)
    score = float(OFF.combine_scores([np.array(p[:2]) for p in pts]))
    json.dump([dict(decisionVector=dec, problem='trappist-tour', challenge='spoc-trappist-tour')],
              open(os.path.join(out, 'submission.json'), 'w'))
    with open(os.path.join(out, 'front.csv'), 'w') as f:
        f.write('point,sequence,dv_m_s,time_days,star_constraint_m\n')
        for n, (x, p) in enumerate(zip(dec, pts)):
            f.write(f"{n+1},{''.join('bcdefgh'[int(q)] for q in x[27:])},{float(p[0])!r},{float(p[1])!r},{float(p[3])!r}\n")
    rows = []; cut = 0
    for fn in glob.glob(os.path.join(HERE, 'log', 'part_*.csv')):
        for l in open(fn):
            # a stopped process can leave one incomplete last line: drop it
            good = l.endswith('\n') and l.count(',') == 8 and len(l.rsplit(',', 1)[1].split()) == 34
            if good: rows.append((float(l.split(',', 1)[0]), l.rstrip('\n')))
            else: cut += 1
    if cut: print(cut, 'incomplete log line(s) dropped')
    rows.sort(key=lambda r: r[0])
    import bisect
    fd = []; ft = []; h = 0.                      # running archive front and hypervolume
    with open(os.path.join(out, 'evaluation_log.csv'), 'w') as f:
        f.write('evaluation,elapsed_s,stage,dv_m_s,time_days,eq_constraint,star_constraint_m,feasible,'
                'single_solution_score,archive_score,decision_vector\n')
        for n, (_, l) in enumerate(rows):
            el, st, dv, tt, eq, iq, ok, sc, x = l.split(',')
            d, t = float(dv), float(tt)
            if ok == '1' and d < 2500 and t < 4000:
                k = bisect.bisect_right(fd, d)
                if k == 0 or ft[k - 1] > t:
                    if k > 0 and fd[k - 1] == d: k -= 1
                    # area gained: walk over points dominated by (d,t)
                    prevT = ft[k - 1] if k > 0 else 4000.; e = k; cur = d; gain = 0.; lev = prevT
                    while e < len(fd) and ft[e] >= t:
                        gain += (fd[e] - cur) * (lev - t); cur = fd[e]; lev = ft[e]; e += 1
                    gain += ((fd[e] if e < len(fd) else 2500.) - cur) * (lev - t)
                    fd[k:e] = [d]; ft[k:e] = [t]; h += gain
            f.write(f'{n+1},{el},{st},{dv},{tt},{eq},{iq},{ok},{sc},{-h:.3f},{x}\n')
    print(f'official score {score:.3f} with {len(dec)} solutions; {len(rows)} logged evaluations (archive {-h:.1f})')
    return score

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--procs', type=int, default=os.cpu_count())
    ap.add_argument('--stages', default='broad,focus,lowdv,deep,refine,evolve,refine,export')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args()
    for d in ('runs', 'log', 'results'): os.makedirs(os.path.join(HERE, d), exist_ok=True)
    opt_start()
    import refine
    with mp.get_context('spawn').Pool(a.procs) as pool:
        for st in a.stages.split(','):
            if st in ('broad', 'focus', 'lowdv', 'deep'):
                J = jobs_for(st)
                if a.smoke: J = [j for j in J if st == 'focus'][10:12]
                for r in pool.imap_unordered(work, J, chunksize=1): print(time.strftime('%H:%M:%S'), *r, flush=True)
            elif st == 'refine':
                refine.spread(f'spread_{int(time.time())}', 5., pool=pool)
                refine.hvopt(f'hvopt_{int(time.time())}', 2 if a.smoke else 6, pool=pool)
            elif st == 'evolve':
                import mbh, cross
                sd = a.seed; tag = int(time.time())
                if a.smoke: mbh.stage(f'mbh_{tag}', 20, pool, sd, limit=5); continue
                mbh.wide(f'wide_{tag}', 4., 80, pool, sd, 1300)
                cross.stage(f'cross_{tag}', 3., pool, 400, seed=sd)
                mbh.stage(f'mbh_{tag}', 300, pool, sd)
            elif st == 'export': export()
