"""Small adapter between Python search and native batched rollouts."""

import ctypes as ct
import subprocess
from pathlib import Path

import numpy as np

from model import coordinates


def prepare_maps(cache):
    import torch

    import official

    torch.set_num_threads(3)
    udp = official.morphing_rover_UDP()
    for i, m in enumerate(udp.env.heightmaps):
        np.save(cache / f"m{i}.npy", m.numpy())


class Engine:
    def __init__(self, cache="cache"):
        cache = Path(cache)
        cache.mkdir(exist_ok=True)
        if not (cache / "m5.npy").exists():
            prepare_maps(cache)
        self.maps = [np.load(cache / f"m{i}.npy", mmap_mode="r") for i in range(6)]
        self.mp = np.asarray([a.ctypes.data for a in self.maps], dtype=np.uintp)
        self.sh = np.asarray([a.shape for a in self.maps], dtype="i")
        self.coord = coordinates().copy()
        if (
            not Path("sim.so").exists()
            or Path("sim.so").stat().st_mtime < Path("sim.cpp").stat().st_mtime
        ):
            subprocess.check_call(
                [
                    "g++",
                    "-std=c++17",
                    "-O3",
                    "-march=native",
                    "-fno-math-errno",
                    "-ffp-contract=off",
                    "-fopenmp",
                    "-fPIC",
                    "-shared",
                    "sim.cpp",
                    "-o",
                    "sim.so",
                ]
            )
        self.dll = ct.CDLL("./sim.so")
        self.batch = self.dll.batch
        self.batch.argtypes = [ct.c_int] + [ct.c_void_p] * 6 + [ct.c_int, ct.c_void_p]
        self.batch.restype = None

    def apply(self, ids, forms, params):
        ids = np.ascontiguousarray(ids, "i")
        n = ids.size
        forms = np.ascontiguousarray(
            np.broadcast_to(np.asarray(forms).reshape(-1, 484), (n, 484)), dtype="f"
        )
        params = np.ascontiguousarray(
            np.broadcast_to(params, (n, np.shape(params)[-1])), dtype="f"
        )
        res = np.empty((n, 4), "f")
        assert ids.min() >= 0 and ids.max() < 30 and params.shape[1] >= 3
        self.batch(
            n,
            *(
                t.ctypes.data
                for t in (ids, self.mp, self.sh, self.coord, forms, params)
            ),
            params.shape[1],
            res.ctypes.data,
        )
        return res
