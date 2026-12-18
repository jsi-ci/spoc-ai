"""Generate routes with a weighted, fuel-aware search over arrival labels."""

import ctypes as ct

import numpy as np

from edges import build, data


class Graph:
    def __init__(self, path="net.bin"):
        self.edges = np.memmap(path, mode="r", dtype="V12")
        self.x = data()
        self.f = build("_dp", ["dp.cpp"]).search
        self.f.argtypes = [
            ct.c_void_p,
            ct.c_void_p,
            ct.c_longlong,
            ct.c_void_p,
            ct.c_int,
            ct.c_void_p,
        ]
        self.f.restype = ct.c_int

    def routes(
        self,
        w0=1,
        w1=1.35,
        w2=0.98,
        price=0.73,
        cap=325,
        beta=0.23,
        bias=30,
        tilt=0,
        flex=4,
        end=1827,
        start=0,
        p2=0.57,
        fuelpen=0.45,
        delay=8,
        nout=8,
        mode=0,
    ):
        p = np.array(
            [
                w0,
                w1,
                w2,
                price,
                cap,
                beta,
                bias,
                tilt,
                flex,
                end,
                start,
                p2,
                fuelpen,
                delay,
                mode,
            ],
            float,
        )
        assert 0 <= flex < 29
        out = np.full((nout, 3, 128), -1.0)
        n = self.f(
            self.x.ctypes.data,
            self.edges.ctypes.data,
            len(self.edges),
            p.ctypes.data,
            nout,
            out.ctypes.data,
        )
        for x in out[:n]:
            ids, arr, stay = x[:, x[0] >= 0][:, ::-1].copy()
            if mode & 1:
                last = 1827 - arr[0] - stay[0]
                ids = ids[::-1].copy()
                arr = (1827 - arr[::-1] - stay[::-1]).copy()
                stay = stay[::-1].copy()
                stay[0] = arr[0]
                arr[0] = 0
                arr[-1] = last
                stay[-1] = self.x[int(ids[-1]), 7] * 30
            yield ids.astype(int), arr, stay
