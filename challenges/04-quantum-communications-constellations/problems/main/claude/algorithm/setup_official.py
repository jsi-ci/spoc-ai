"""Fetches ESA's official evaluation code and rover data (github.com/esa/SpOC2), checks them, and stores the mothership
positions computed by the official constructor.  The ESA files are used unmodified.  Run once, from this folder."""
import hashlib, os, subprocess, sys, urllib.request
import numpy as np
BASE = "https://raw.githubusercontent.com/esa/SpOC2/main/Quantum%20Communications%20Constellations/"
FILES = {"constellations_udp.py": ("official/constellations_udp.py", "88637e1f28009364f4bdfba3f0e4334162d281353cbb6b6a8863017d03c69131"),
         "data/rovers.txt": ("official/data/spoc2/constellations/rovers.txt", "aeab692283f60b9d0fcd2db7af480f2572176811d0c3cfceabac5bd94c17cd08")}
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
for src, (dst, sha) in FILES.items():
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        urllib.request.urlretrieve(BASE + src, dst)
    got = hashlib.sha256(open(dst, "rb").read()).hexdigest()
    print(dst, "checksum ok" if got == sha else f"WARNING: differs from the version used in the report ({got})")
os.chdir("official"); sys.path.insert(0, ".")
import constellations_udp as C
np.save(os.path.join(here, "pos_m.npy"), C.udp.pos_m)
print("mothership positions stored; official example fitness:", [float(v) for v in C.udp.fitness(C.udp.example())])
