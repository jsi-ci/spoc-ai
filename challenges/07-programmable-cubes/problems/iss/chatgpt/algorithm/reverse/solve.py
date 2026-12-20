"""Generate and refine typed cube routes. Run this file from its own directory."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import time
import zlib

import numpy as np


def load(name):
    prefix = Path('../official/data/spoc3/cubes')
    setup = json.loads((prefix / 'problems' / f'{name}.json').read_text())
    lines = [str(setup['num_cubes'])]
    for stage in ['Initial', 'Target']:
        points = np.load(prefix / 'data' / name / (stage + '_Config.npy'))
        colors = np.load(prefix / 'data' / name / (stage + '_Cube_Types.npy'))
        for p, c in zip(points, colors):
            lines.append('%d %d %d %d' % (*p, c))
    return setup, '\n'.join(lines) + '\n'


def compile_cpp(kernel):
    code = Path(kernel + '.cpp')
    binary = Path(kernel)
    if not binary.exists() or binary.stat().st_mtime < code.stat().st_mtime:
        args = ['g++', '-std=c++17', '-DNDEBUG', '-O3', '-march=native',
                str(code), '-o', kernel]
        env = os.environ.copy()
        env.setdefault('TMPDIR', str(Path.cwd()))
        subprocess.run(args, env=env, check=True)


def decode(directory, number):
    """Read one 1-indexed candidate from its row and compressed trace."""
    path = Path(directory)
    with (path / 'evaluations.csv').open() as source:
        row = next(r for r in csv.DictReader(source) if int(r['evaluation']) == number)
    with (path / 'sequences.bin').open('rb') as binary:
        binary.seek(int(row['offset']))
        data = zlib.decompress(binary.read(int(row['bytes'])))
    sequence = np.frombuffer(data, dtype='<u2').tolist()
    assert len(sequence) == 2 * int(row['commands'])
    return sequence + [-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('problem', choices=['ISS', 'JWST', 'Enterprise'])
    parser.add_argument('directory', help='A new output directory')
    parser.add_argument('--kernel', default='route', choices=['base', 'v1', 'route'])
    parser.add_argument('--input', help='Compact, valid JSON vector to refine')
    parser.add_argument('--passes', type=int, help='Number of block reorder sweeps')
    parser.add_argument('--split', type=int, default=0, help='Split blocks every N sweeps')
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--runs', type=int, default=1)
    parser.add_argument('--args', nargs='*', default=[], help='Raw planner parameters')
    options = parser.parse_args()
    args = options.args.copy()
    if options.input or options.split or options.passes:
        if options.kernel != 'route':
            parser.error('Only the current kernel supports route refinement.')
        if len(args) > 8:
            parser.error('Too many planner parameters.')
        defaults = ['0', '96', '.6', '1', '.7', '.5', '.4', '1200']
        args += defaults[len(args):]
        if options.passes is not None:
            args[7] = str(options.passes)
        args += [str(int(bool(options.input))), str(options.split)]
    compile_cpp(options.kernel)
    setup, data = load(options.problem)
    if options.input:
        vector = json.loads(Path(options.input).read_text())
        end = vector.index(-1)
        if end % 2 or end > 2 * setup['max_cmds']:
            parser.error('Invalid vector length.')
        if any(not 0 <= i < setup['num_cubes'] for i in vector[:end:2]) or any(
                not 0 <= d < 6 for d in vector[1:end:2]):
            parser.error('Invalid cube or command ID.')
        data += ' '.join(map(str, vector[:end + 1])) + '\n'
    out = Path(options.directory)
    out.mkdir(exist_ok=False)
    t0 = time.time()
    tmono = time.monotonic()
    (out / 'run.json').write_text(json.dumps(dict(start_time=t0, **vars(options)), indent=2))
    best = float('inf')
    with (out / 'evaluations.csv').open('w', newline='') as csvfile, (
            out / 'sequences.bin').open('wb') as archive:
        log = csv.writer(csvfile)
        log.writerow(['evaluation', 'elapsed_seconds', 'seed', 'offset', 'bytes',
                      'commands', 'matched', 'score'])
        for index in range(options.runs):
            seed = options.seed + index
            command = ['./' + options.kernel, str(seed), *args]
            result = subprocess.run(command, input=data, text=True,
                                    stdout=subprocess.PIPE, check=True)
            numbers = np.fromstring(result.stdout, dtype=np.int32, sep=' ')
            correct = int(numbers[0])
            sequence = numbers[1:]
            assert 0 <= correct <= setup['num_cubes'] and len(sequence) % 2 == 0
            commands = len(sequence) // 2
            assert commands <= setup['max_cmds']
            offset = setup['fitness_offset']
            raw = 0.9 * (correct / setup['num_cubes']) + 0.1 * (1 - commands / setup['max_cmds'])
            score = -(raw - offset) / (1 - offset)
            payload = zlib.compress(sequence.astype('<u2').tobytes())
            start = archive.tell()
            archive.write(payload)
            archive.flush()
            elapsed = time.monotonic() - tmono
            log.writerow([index + 1, round(elapsed, 6), seed, start, len(payload),
                          commands, correct, score])
            csvfile.flush()
            print(options.problem, seed, correct, commands, score, round(elapsed, 3), flush=True)
            if score < best:
                (out / 'best.json').write_text(json.dumps(sequence.tolist() + [-1]))
                best = score


if __name__ == '__main__':
    main()
