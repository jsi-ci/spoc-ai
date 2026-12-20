"""Install legacy PyKEP in a fresh Linux x86_64 CPython 3.12 virtualenv.

Run only after installing requirements.txt. Uses SHA256-pinned conda-forge
builds. Only libraries required by the UDP are extracted into the venv.
"""

import hashlib
import io
import platform
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import zstandard


packages = {
    "pykep-2.6.4-py312h35787e9_3.conda": "d75cc76f39468e1236cffad65b29d78c80347cac834615c1a4019567697cb58a",
    "libboost-1.86.0-h6c02f8c_3.conda": "bad622863b3e4c8f0d107d8efd5b808e52d79cb502a20d700d05357b59a51e8f",
    "libboost-python-1.86.0-py312hc39e661_3.conda": "55e95db9dff3de283f135003954767b651e747377cd159752171e589bd4c697b",
}


def main():
    if (
        sys.prefix == sys.base_prefix
        or sys.version_info[:2] != (3, 12)
        or platform.system() != "Linux"
        or platform.machine() != "x86_64"
        or platform.python_implementation() != "CPython"
    ):
        raise SystemExit("Use a fresh CPython 3.12 venv on x86_64 Linux.")
    prefix = Path(sys.prefix)
    for name, digest in packages.items():
        url = f"https://conda.anaconda.org/conda-forge/linux-64/{name}"
        print(f"Retrieving {name}", flush=True)
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Hash mismatch for {name}")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            pkg = next(n for n in archive.namelist() if n.startswith("pkg-"))
            with archive.open(pkg) as packed:
                with zstandard.ZstdDecompressor().stream_reader(packed) as stream:
                    with tarfile.open(fileobj=stream, mode="r|") as files:
                        for member in files:
                            if member.name.startswith(
                                (
                                    "lib/python3.12/site-packages/pykep/",
                                    "lib/libkeplerian_toolbox.so",
                                    "lib/libboost_serialization.so",
                                    "lib/libboost_python312.so",
                                    "lib/libboost_numpy312.so",
                                )
                            ):
                                files.extract(member, prefix, filter="data")
    import pykep

    print("PyKEP loaded", pykep.__version__, pykep.__file__)


if __name__ == "__main__":
    main()
