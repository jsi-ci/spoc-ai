"""Wrapper around the official SpOC-3 UDP (unchanged code from github.com/esa/SpOC3,
identical to the platform's evaluation code apart from the data path)."""
import os, sys
import numpy as np
OFFICIAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'official')
OFFICIAL_DIR = os.path.abspath(OFFICIAL_DIR)
sys.path.insert(0, OFFICIAL_DIR)
_cwd = os.getcwd()
os.chdir(OFFICIAL_DIR)
from programmable_cubes_UDP import programmable_cubes_UDP, ProgrammableCubes
_udps = {}
def get_udp(problem):
    if problem not in _udps:
        old = os.getcwd(); os.chdir(OFFICIAL_DIR)
        _udps[problem] = programmable_cubes_UDP(problem)
        os.chdir(old)
    return _udps[problem]
def official_fitness(problem, chromosome):
    """chromosome: list/array of ints (cube, cmd pairs ...), will be padded with -1 to full length."""
    udp = get_udp(problem)
    L = udp.setup['max_cmds'] * 2 + 1
    x = np.full(L, -1, dtype=np.int64)
    c = np.asarray(chromosome, dtype=np.int64)
    assert len(c) <= L
    x[:len(c)] = c
    old = os.getcwd(); os.chdir(OFFICIAL_DIR)
    f = udp.fitness(x)[0]
    os.chdir(old)
    return f, udp.final_cube_positions.copy()
os.chdir(_cwd)
