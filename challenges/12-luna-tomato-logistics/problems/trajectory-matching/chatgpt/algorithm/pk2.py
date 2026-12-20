"""Install conda-forge's x86_64 CPython 3.12 PyKEP 2.6.4 and boost under .pk2."""

import concurrent.futures
import hashlib
import io
import tarfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

import zstandard

out = Path(__file__).resolve().parent / ".pk2"
out.mkdir(parents=True, exist_ok=True)
packages = {
    "pykep-2.6.4-py312h35787e9_3.conda": "d75cc76f39468e1236cffad65b29d78c80347cac834615c1a4019567697cb58a",
    "libboost-1.86.0-h6c02f8c_3.conda": "bad622863b3e4c8f0d107d8efd5b808e52d79cb502a20d700d05357b59a51e8f",
    "libboost-python-1.86.0-py312hc39e661_3.conda": "55e95db9dff3de283f135003954767b651e747377cd159752171e589bd4c697b",
}


def fetch(pkg):
    for i in range(3):
        try:
            with urlopen(
                "https://conda.anaconda.org/conda-forge/linux-64/" + pkg, timeout=50
            ) as r:
                body = r.read()
            if hashlib.sha256(body).hexdigest() != packages[pkg]:
                raise ValueError(f"Checksum failed for {pkg}")
            return body
        except Exception as exc:
            print(pkg, exc, flush=True)
            if i == 2:
                raise


with concurrent.futures.ThreadPoolExecutor(3) as pool:
    for body in pool.map(fetch, packages):
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            fn = next(
                x
                for x in z.namelist()
                if x.startswith("pkg-") and x.endswith(".tar.zst")
            )
            with (
                z.open(fn) as raw,
                zstandard.ZstdDecompressor().stream_reader(raw) as stream,
            ):
                with tarfile.open(fileobj=stream, mode="r|") as t:
                    for m in t:
                        if m.name.startswith("lib/"):
                            t.extract(m, out, filter="data")
