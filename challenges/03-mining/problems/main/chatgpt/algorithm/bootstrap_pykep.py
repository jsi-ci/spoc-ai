"""Install exact conda-forge building blocks used for local evaluation on Linux x86_64.

This is an optional alternative to managing the whole environment with conda.
Run in a fresh directory using CPython 3.12 with NumPy 2.3.5, SciPy 1.17.0,
Matplotlib 3.10.8, GNU tar, curl and zstd available. It writes the unpacked
environment to ./kep-env without touching the Python installation.
"""

import hashlib
import platform
import subprocess
import sys
import zipfile
from pathlib import Path

PACKAGES = {
    "pykep-2.6.4-py312hed46fbb_6": "e10dbcd2e8ca93848e462d0dbf58781cd2d7ba70907ca23e702a8d386fbc67f6",
    "libboost-python-1.90.0-py312h4bd2ff9_6": "f3e7dddf5dc9e6547488ab9f5d0f33e525f67e7069c2f46e9959195440f825c1",
    "libboost-1.90.0-h7e4b7b8_6": "5a9fb7bbca32c38835341e4c488f4aeef5e417475b0dd38cd81013655a4323d6",
    "libstdcxx-15.3.0-h934c35e_8": "e546a3e062696e7376fb7c16aede6169a1e0a4aefbce0f4164c1bc83d89dbb7e",
    "libgcc-15.3.0-h3363355_8": "47aeeeed31b42cd8c8c41c4b5feb14a4bf616c228e4f287f44d405c4d129c9b8",
}
BASE_URL = "https://conda.anaconda.org/conda-forge/linux-64/"
ROOT = Path("kep-env")


def install(name, sha):
    package = ROOT / (name + ".conda")
    if not package.exists():
        subprocess.run(
            [
                "curl",
                "--fail",
                "--location",
                "--retry",
                "3",
                BASE_URL + package.name,
                "-o",
                str(package),
            ],
            check=True,
        )
    if hashlib.sha256(package.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Checksum failed for {package}. Remove it and retry.")
    with zipfile.ZipFile(package) as archive:
        (payload,) = [name for name in archive.namelist() if name.startswith("pkg-")]
        subprocess.run(
            ["tar", "--zstd", "-xf", "-", "-C", str(ROOT)],
            input=archive.read(payload),
            check=True,
        )


if __name__ == "__main__":
    if (
        sys.version_info[:2] != (3, 12)
        or sys.platform != "linux"
        or platform.machine() != "x86_64"
        or sys.implementation.name != "cpython"
    ):
        sys.exit("This optional bootstrap requires Linux x86_64 with CPython 3.12.")
    ROOT.mkdir(exist_ok=True)
    for name, sha in PACKAGES.items():
        install(name, sha)
    wrapper = ROOT / "py"
    wrapper.write_text("""#!/bin/bash
dir="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$dir/lib/python3.12/site-packages${PYTHONPATH:+:$PYTHONPATH}"
export LD_LIBRARY_PATH="$dir/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export MPLBACKEND=Agg
export MPLCONFIGDIR="$dir/cache"
exec python "$@"
""")
    wrapper.chmod(0o755)
    subprocess.run(
        [
            str(wrapper),
            "-c",
            "import pykep, scipy, matplotlib, numpy; print(pykep.__version__)",
        ],
        check=True,
    )
    print(f"Use ./{wrapper} in place of python.")
