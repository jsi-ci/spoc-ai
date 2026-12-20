"""Reinforced max-sum and exact flow recombination, run entirely offline."""
import argparse
import base64
import csv
import gzip
import json
from pathlib import Path
import random
import time

import numpy as np
from pool import Evolution, compile_so
from run import HOME, Run

CHALLENGE = 'spoc-4-luna-tomato-logistics'


def write_match(path, problem, x):
    payload = [{'challenge': CHALLENGE, 'problem': 'matching-' + problem,
                'decisionVector': x.tolist()}]
    Path(path).write_text(json.dumps(payload, separators=(',', ':')) + '\n')


def archive(problem):
    """Each row contains one full packed bit vector, most significant bit first."""
    m = 25000 if problem == 'i' else 92103
    with gzip.open(HOME / f'matching-{problem}.csv.gz', 'rt') as f:
        for row in csv.DictReader(f):
            data = base64.b64decode(row['decision_vector_packbits_base64'], validate=True)
            assert len(data) == (m + 7) // 8
            yield row, np.unpackbits(np.frombuffer(data, np.uint8), count=m)


def search(s, trials, seed, warm):
    """Construct a population and evolve on its frequently visited edges."""
    rng = random.Random(seed)
    pop = []
    bp_kernel = s.kernel

    def add(params, prior=None, **kw):
        v, x, _ = s.bp(*params, prior=prior, **kw)
        pop.append((v, f'{s.tag}#{s.number}', x))

    if warm:
        seen = set()
        for row, x in archive(s.prob):
            v = float(row['score'])
            if round(v, 3) not in seen:
                pop.append((v, 'archive#'+row['evaluation'], x))
                seen.add(round(v, 3))
        pop.sort(key=lambda t: t[0])
        s.evaluate(pop[0][2], kind='incumbent', origin=pop[0][1])
    else:
        # Particularly productive settings discovered during the calibration.
        if s.prob == 'i':
            add((7794706, 18000, 10, .49, .20, 1200, 2))
        else:
            s.kernel = compile_so('base')
            add((367, 8000, 5, .47, .35, 850, 8))
            s.kernel = bp_kernel

    for j in range(trials):
        prior = None
        mode = rng.choice([2, 3, 5, 8, 10, 11, 12])
        noise = rng.choice([0, 2, 5, 8])
        scale = rng.choice([600, 800, 1000])
        rounds = rng.choice([3000, 8000, 12000, 18000])
        damp = rng.choice([.44, .47, .49])
        strength = rng.choice([.20, .26, .33])
        s.kernel = bp_kernel
        meta = {}
        if len(pop) >= 20 and j % 4:
            pop.sort(key=lambda t: t[0])
            group = pop[:rng.choice([30, 50, 80, 120])]
            freq = np.mean([p[2] for p in group], axis=0)
            bias = rng.choice([-30, -10, 0, 5, 15])
            prior = np.where(freq > 0, bias*freq, -1e9)
            meta.update(group=[p[1] for p in group], bias=bias)
            if s.prob == 'i' and rng.random() < .75:
                s.kernel = compile_so('thermal')
                temperature = rng.choice([25, 50, 80, 150])
                mode += 256*temperature + rng.choice([0, 16])
                meta['temperature'] = temperature
        add((rng.randrange(10**7), rounds, noise, damp, strength, scale, mode),
            prior=prior, **meta)

    pop.sort(key=lambda t: t[0])
    champion = pop[0]
    for parent in pop[1:45]:
        champion = s.merge(champion, parent)
    for mode, budget in [(0, 5000), (1, 15000)]:
        champion = s.improve(champion, rng.randrange(10**7), budget, mode)
    return champion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('problem', choices=['i', 'ii'])
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--check', action='store_true', help='verify the stored winner')
    modes.add_argument('--evaluation', type=int, help='extract and re-evaluate one historical candidate')
    modes.add_argument('--extend', action='store_true', help='start from the included archive')
    modes.add_argument('--recipe', action='store_true', help='rerun the strongest search schedule for this problem')
    parser.add_argument('--trials', type=int, default=24, help='additional randomized schedules')
    parser.add_argument('--seed', type=int, default=20261218)
    parser.add_argument('--tag', default=None, help='new run ID, used for logs in results/')
    args = parser.parse_args()
    tag = args.tag or 'trial' + str(time.time_ns())
    if not tag.replace('_','').isalnum() or args.trials < 0:
        parser.error('Use a new alphanumeric tag and a nonnegative trial count')
    problem = args.problem
    if args.check or args.evaluation is not None:
        s = Run(problem, tag, build=False)
        if args.check:
            p = json.loads((HOME/f'matching-{problem}.json').read_text())[0]
            assert p['problem'] == 'matching-'+problem and p['challenge'] == CHALLENGE
            x = np.asarray(p['decisionVector'])
            assert x.shape == (s.m,) and np.all((x==0)|(x==1))
            s.evaluate(x.astype(np.uint8), kind='verify_winner')
        else:
            for row, x in archive(problem):
                if int(row['evaluation']) == args.evaluation:
                    score = s.evaluate(x, kind='archive', evaluation=args.evaluation)
                    assert score == float(row['score'])
                    break
            else:
                parser.error('Invalid evaluation number')
    else:
        s = Evolution(problem, tag)
        if args.recipe:
            import recipe
            (recipe.first if problem == 'i' else recipe.second)(s)
        else:
            search(s, args.trials, args.seed, args.extend)
    s.file.close()
    write_match(str(s.base)+'.json', problem, s.best)
    print(f'{s.number} official evaluations. Best score {s.high!r}. Saved {s.base}.json')


if __name__ == '__main__':
    main()
