"""Supply ESA's original relative data paths without changing any source lines."""

import os
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ltl = root / "data/spoc4/ltl"
ltl.mkdir(parents=True, exist_ok=True)
for f in ("Earth_orbits.txt", "Moon_orbits.txt", "LTL.txt"):
    target = ltl / f
    if not target.exists():
        shutil.copyfile(root / "official" / f, target)
previous = os.getcwd()
try:
    os.chdir(root)
    from official import trajectory_matching as udp_module  # noqa: F401
finally:
    os.chdir(previous)
