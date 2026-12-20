"""Common Python controller for ESA's two discrete matching problems."""
from pathlib import Path
import csv
import ctypes as C
import gzip
import json
import os
import runpy
import subprocess
import sys
import time

import numpy as np

HOME = Path(__file__).resolve().parent
OFF = HOME.parent / 'official'
# The official UDP opens data/spoc4/ltl/<name> relative to the process.
os.chdir(HOME)


def compile_so(filename):
    """Compile the C++17 inner loop locally and return a ctypes handle."""
    source = HOME / (filename + '.cpp')
    so = HOME / (filename + '.so')
    if not so.exists() or so.stat().st_mtime < source.stat().st_mtime:
        temp = so.with_suffix(f'.{os.getpid()}.so')
        subprocess.run(
            ['g++', '-std=c++17', '-O3', '-march=native', '-ffast-math',
             '-fPIC', '-shared', source.name, '-o', str(temp)],
            env={**os.environ, 'TMPDIR': str(HOME)}, check=True)
        temp.replace(so)
    return C.CDLL(str(so))


def ptr(a):
    return C.c_void_p(a.ctypes.data)


class Run:
    """One sequential stream of complete candidate evaluations."""

    def __init__(self, prob, tag, build=True):
        self.tag, self.prob = tag, prob
        target = Path('data/spoc4/ltl')
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                target.symlink_to('../../../official', target_is_directory=True)
            except FileExistsError:
                if not target.exists():
                    raise
        self.udp = runpy.run_path(str(OFF / f'matching_{prob}.py'))['udp']
        a = np.array(self.udp.edges)
        self.n, self.m = int(a[:, 0].max()), len(a)
        # Keep the evaluator's values untouched. All search weights are in
        # thousandths, and the kernels receive zero-based indices per axis.
        a[:, :3] -= 1
        a[:, 3] = np.rint(a[:, 3]*1000)
        self.a = a.astype(np.int32)
        self.kernel = compile_so('kernel') if build else None
        self.high = 0
        self.number = 0
        self.base = Path('results') / f'{prob}-{tag}'
        self.base.parent.mkdir(exist_ok=True)
        self.file = gzip.open(str(self.base)+'.csv.gz', 'xt', compresslevel=2)
        self.log = csv.writer(self.file)
        self.log.writerow(['run', 'evaluation', 'elapsed_seconds',
                           'utc_epoch_seconds', 'parameters_json', 'score',
                           'xor_previous_rows_0_based'])
        self.prev = np.zeros(self.m, np.uint8)
        self.start = time.time()
        print('start', self.start, self.prob, self.tag, flush=True)

    def evaluate(self, x, **params):
        """One official fitness call, one log entry, including repeats."""
        self.number += 1
        score = self.udp.fitness(x.tolist())[0]
        stamp = time.time()
        indices = np.flatnonzero(self.prev != x)
        self.log.writerow([
            self.tag, self.number, f'{stamp-self.start:.6f}', f'{stamp:.6f}',
            json.dumps(params, separators=(',', ':')), repr(score),
            ' '.join(map(str, indices.tolist()))
        ])
        self.file.flush()
        self.prev = x.copy()
        if score < self.high:
            self.high, self.best = score, x.copy()
            np.save(str(self.base)+'.npy', x)
        print(f'{self.number} {stamp-self.start:.3f} {score:.3f} best {self.high:.3f}',
              params, flush=True)
        return score

    def bp(self, seed, rounds=300, noise=0, inertia=.4, strength=.65, scale=1800,
           mode=1, prior=None, **meta):
        """Run one reinforcement schedule and round its final cavity fields."""
        x = np.zeros(self.m, np.uint8)
        if prior is None:
            prior = np.zeros(self.m, np.float32)
        prior = np.ascontiguousarray(prior, dtype=np.float32)
        if prior.shape != (self.m,):
            raise ValueError('Expected one prior per edge')
        h = np.zeros(self.m, np.float32)
        settings = map(C.c_float, (noise, inertia, strength, scale))
        steps = self.kernel.auction(self.n, self.m, ptr(self.a), ptr(prior),
                                   ptr(x), seed, rounds, *settings, mode, ptr(h))
        v = self.evaluate(x, kind='bp', seed=seed, rounds=rounds, noise=noise,
                          inertia=inertia, strength=strength, scale=scale,
                          mode=mode, steps=steps, **meta)
        return v, x, h


def calibrate(r):
    for i, mode in enumerate([1, 0, 3, 2, 5, 4, 9, 8, 11, 10]):
        for a, b in [(.4, 1), (.26, 1.5), (.45, .5)]:
            r.bp(137+i, 220, 15, a, b, 1750, mode)


if __name__ == '__main__':
    calibrate(Run(*sys.argv[1:3]))
