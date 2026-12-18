import argparse
import ctypes as ct
import os

from edges import build, data


def reduce_arcs(file, output, limits=(16.0, 21.0, 18.0), slack=1.0):
    x = data()
    f = build("_reduce", ["fastshrink.cpp"]).reduce_arcs
    f.argtypes = [ct.c_char_p, ct.c_char_p, ct.c_void_p] + [ct.c_float] * 4
    f.restype = ct.c_int
    n = f(os.fsencode(file), os.fsencode(output), x.ctypes.data, *limits, slack)
    if n <= 0:
        raise ValueError(n)
    print(n, "arcs retained")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limits", type=float, nargs=3, default=[16.0, 21.0, 18.0])
    p.add_argument("--slack", type=float, default=1.0)
    p.add_argument("--file", default="edges.bin")
    p.add_argument("--output", default="net.bin")
    reduce_arcs(**vars(p.parse_args()))
