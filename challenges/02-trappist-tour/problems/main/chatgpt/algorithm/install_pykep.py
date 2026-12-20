"""Install the exact PyKEP 2 build and Boost runtimes locally on Linux x86-64.
The other Python dependencies are listed in requirements.txt.
"""

import hashlib
import io
import platform
import sys
import tarfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

import zstandard as zstd

packages = {
    "pykep-2.6.4-py312h5da171a_5.conda": "980a3dacecc99e1221079a128c0ad5001412c7b1e91208a2aa35acc5cd0f0fb3",
    "libboost-1.88.0-h7e4b7b8_9.conda": "7b5ca99e68f83e9edcdcea0df8b80e237f13a91a08d0a8fcfa8d9ee957eb634c",
    "libboost-python-1.88.0-py312h4bd2ff9_9.conda": "64da97ec599c76e75d52cfac838f961daf596fa485e759e27de2ab57318a9c8d",
}


def main():
    if (sys.platform, platform.machine(), sys.version_info[:2]) != (
        "linux",
        "x86_64",
        (3, 12),
    ):
        raise SystemExit("This installer targets CPython 3.12 on Linux x86-64.")
    dest = Path(__file__).resolve().parent / "deps"
    for name, digest in packages.items():
        print("Checking", name, flush=True)
        with urlopen(
            "https://conda.anaconda.org/conda-forge/linux-64/" + name, timeout=90
        ) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Checksum failed for {name}")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            part = next(s for s in archive.namelist() if s.startswith("pkg-"))
            with (
                archive.open(part) as raw,
                zstd.ZstdDecompressor().stream_reader(raw) as stream,
            ):
                with tarfile.open(fileobj=stream, mode="r|") as tf:
                    tf.extractall(dest, filter="data")
    print("Local PyKEP and Boost packages ready.")


if __name__ == "__main__":
    main()
