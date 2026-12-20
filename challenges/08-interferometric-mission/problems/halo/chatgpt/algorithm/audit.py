"""Reconstruct float states from complete grid codes and replay ESA's UDP.

Example from the project directory (Linux, configured virtual environment):
  OPENBLAS_NUM_THREADS=1 python audit.py --jobs 6 --out audit runs/halo_*.csv
Pass --witness-only to check all states without any objective evaluations.
Each input must have a grid and a score. Use --key halo or --key dro for
input files whose name does not start with the problem key.
"""
import argparse
import csv
from itertools import combinations, islice
from pathlib import Path
import multiprocessing as mp
import time
import numpy as np
from problem import cells, model, official


def systems(D):
    """Eliminate basis offsets one at a time using 3D zonotope facets."""
    for i, d in enumerate(D.T):
        G = np.column_stack((D[:, i+1:], np.eye(3)))
        normals = np.array([np.cross(u, v) for u, v in combinations(G.T, 2)])
        norms = np.linalg.norm(normals, axis=1)
        normals = normals[norms > 1e-14] / norms[norms > 1e-14, None]
        proj = normals @ d
        # A facet parallel to the next offset places no bound on it.
        keep = np.abs(proj) > 1e-12
        normals = normals[keep] / proj[keep, None]
        yield normals.T, np.abs(normals @ G).T


class Reconstruct:
    """Map one row per distinct satellite history to bounded 6D states."""
    def __init__(self, udp):
        A, self.B, C, self.b = model(udp)
        self.udp = udp
        self.dep = np.setdiff1d(np.arange(9), self.b)
        self.D = C[self.dep]
        self.inv = np.linalg.inv(A[:6])
        self.steps = list(systems(self.D))
        assert np.abs(self.B[3:]).sum(axis=1).max() < 10
        assert udp.grid_size == 21 and udp.n_sat == 40
        self.lo, self.hi = [np.array(a).reshape(6, -1)[:, 0] for a in udp.get_bounds()]

    def __call__(self, grid, margin=5e-6):
        grid = np.asarray(grid, dtype=int).reshape(-1, 9)
        out = np.empty((len(grid), 6))
        dropped = grid[:, 6] == 21
        lo = np.where(grid == 0, -1., (grid-10)/10.5)
        hi = np.minimum(1., (grid-9)/10.5)
        mid = (lo + hi)/2
        # An intentionally cropped satellite has no third position target.
        out[dropped] = mid[dropped, :6] @ self.inv.T
        active = ~dropped
        h = ((hi-lo)/2 - margin)[active][:, np.r_[self.b, self.dep]]
        y = mid[active][:, self.b]
        residual = mid[active][:, self.dep] - y @ self.D.T
        for i, (n, widths) in enumerate(self.steps):
            # The remaining offsets must absorb residual - D[:,i]*offset.
            c = residual @ n
            r = h[:, i+1:] @ widths
            left = np.maximum(-h[:, i], (c-r).max(axis=1))
            right = np.minimum(h[:, i], (c+r).min(axis=1))
            if (left > right+1e-9).any():
                raise ValueError(f'Infeasible history {grid[active][(left-right).argmax()]}')
            offset = (left+right)*0.5
            y[:, i] += offset
            residual -= offset[:, None] * self.D[:, i]
        out[active] = y @ self.B.T
        if not ((self.lo <= out) & (out <= self.hi)).all():
            raise ValueError('Out of bounds')
        reproduced = cells(self.udp, out.T.ravel())
        if not np.array_equal(grid, reproduced):
            i = np.flatnonzero((grid != reproduced).any(axis=1))[0]
            raise ValueError(f'Reconstructed {reproduced[i]} for {grid[i]}')
        return out

    def vectors(self, rows):
        """Reconstruct once per distinct history within this batch."""
        raw = b''.join(r['grid'].encode('ascii') for r in rows)
        if len(raw) != 360*len(rows):
            raise ValueError('Each large constellation needs 360 grid letters')
        patterns, ids = np.unique(np.frombuffer(raw, 'S9'), return_inverse=True)
        grid = patterns.view(np.uint8).reshape(-1, 9).astype(int)-65
        states = self(grid)
        return states[ids.reshape(-1, 40)].transpose(0, 2, 1).reshape(len(rows), 240)


def audit(job):
    path, key, out = job
    begin = time.perf_counter_ns()
    rec = reconstructors[key]
    total, errors, largest = 0, 0, 0.
    dest = None
    if out is not None:
        dest = (out / path.name).open('x')
        writer = csv.writer(dest, lineterminator='\n')
        writer.writerow(['evaluation', 'elapsed_ns', 'score', 'audit_start_ns'])
    try:
        with path.open() as file:
            reader = csv.DictReader(file)
            while rows := list(islice(reader, 4096)):
                vectors = rec.vectors(rows)
                if dest is not None:
                    for j, (row, x) in enumerate(zip(rows, vectors), total+1):
                        score = float(rec.udp.fitness(x)[0])
                        elapsed = time.perf_counter_ns()-start
                        writer.writerow([row.get('evaluation', j), elapsed, score, stamp])
                        delta = abs(score-float(row['score']))
                        errors += not (delta < 1e-14)
                        largest = max(largest, delta)
                total += len(rows)
    finally:
        if dest is not None:
            dest.close()
    print(f'{path.name}  rows={total}  errors={errors}  max_diff={largest:g}  '
          f'seconds={(time.perf_counter_ns()-begin)*1e-9:.3f}', flush=True)
    return total, errors, largest


def main():
    global start, stamp, reconstructors
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--key', choices=['dro', 'halo'])
    ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--out', type=Path, default=Path('audit'))
    ap.add_argument('--witness-only', action='store_true')
    ap.add_argument('paths', type=Path, nargs='+')
    args = ap.parse_args()
    out = None if args.witness_only else args.out
    jobs = [(p, args.key or p.stem.split('_')[0], out) for p in args.paths]
    keys = sorted(set(k for _, k, _ in jobs))
    if any(k not in ('dro', 'halo') for k in keys):
        ap.error('Use --key with a single problem or name files dro_*.csv and halo_*.csv')
    if out is not None:
        out.mkdir(exist_ok=True, parents=True)
        if len(set(p.name for p in args.paths)) != len(args.paths):
            ap.error('Duplicate output file names')
        if any((out/p.name).exists() for p in args.paths):
            ap.error('Output already exists. Choose a new directory.')
    # On Linux fork after initializing the expensive shared ESA integrators.
    reconstructors = {k: Reconstruct(official(k)) for k in keys}
    stamp = time.time_ns()
    start = time.perf_counter_ns()
    jobs.sort(key=lambda job: -job[0].stat().st_size)
    if args.jobs == 1:
        results = list(map(audit, jobs))
    else:
        with mp.get_context('fork').Pool(args.jobs) as pool:
            results = pool.map(audit, jobs, chunksize=1)
    total = sum(r[0] for r in results)
    errors = sum(r[1] for r in results)
    print(f'rows={total}  errors={errors}  max_diff={max(r[2] for r in results):g}  '
          f'start_ns={stamp}  end_ns={time.time_ns()}  witness_only={args.witness_only}')
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
