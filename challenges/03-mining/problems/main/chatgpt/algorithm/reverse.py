"""Reverse time and arcs for a backward search over required fuel."""

import sys

import numpy as np


def reverse(src, dst):
    dt = np.dtype("i2,i2,u2,u2,f4")
    h = np.memmap(src, dtype=dt, mode="r")
    e = np.empty(len(h), dtype=dt)
    e["f0"] = h["f1"]
    e["f1"] = h["f0"]
    e["f2"] = 1827 - h["f2"] - h["f3"]
    e["f3"] = h["f3"]
    e["f4"] = h["f4"]
    key = e["f2"].astype("i4") * 10000 + e["f0"]
    e[np.argsort(key, kind="stable")].tofile(dst)


if __name__ == "__main__":
    reverse(*sys.argv[1:])
