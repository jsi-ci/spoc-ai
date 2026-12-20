"""Optional, minimal local PyKEP installation for Linux x86_64 CPython 3.12.
Normally, conda install -c conda-forge pykep=2.6.4 numpy=2.3 scipy matplotlib
is sufficient. This installer saves disk space by skipping unrelated data
and packages. Requires curl, zstandard, a C++ runtime, NumPy, SciPy and
Matplotlib. Run once and set PYTHONPATH to the printed directory.
"""
import concurrent.futures
import hashlib
import io
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import zipfile

import zstandard


PREFIX = Path(__file__).resolve().parent / 'pk'
PACKAGES = {
    "linux-64/libboost-1.86.0-h6c02f8c_3.conda": "bad622863b3e4c8f0d107d8efd5b808e52d79cb502a20d700d05357b59a51e8f",
    "linux-64/libboost-python-1.86.0-py312hc39e661_3.conda": "55e95db9dff3de283f135003954767b651e747377cd159752171e589bd4c697b",
    "linux-64/pykep-2.6.4-py312h35787e9_3.conda": "d75cc76f39468e1236cffad65b29d78c80347cac834615c1a4019567697cb58a"
}
NEEDED = ('lib/libkep', 'lib/libboost_serialization', 'lib/libboost_python',
          'lib/libboost_numpy', 'lib/python3.12/site-packages/pykep/',
          'include/keplerian_toolbox/')


def fetch(name):
    url = 'https://conda.anaconda.org/conda-forge/' + name
    raw = subprocess.check_output(['curl', '-fsSL', '--retry', '2', url])
    if hashlib.sha256(raw).hexdigest() != PACKAGES[name]:
        raise ValueError(f'Checksum failed for {name}')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        pkg = next(x for x in z.namelist() if x.startswith('pkg-'))
        with z.open(pkg) as source:
            stream = zstandard.ZstdDecompressor().stream_reader(source)
            with tarfile.open(fileobj=stream, mode='r|') as tar:
                for item in tar:
                    if (item.isfile() and item.name.startswith(NEEDED)
                            and '__pycache__' not in item.name
                            and '/gravity_models/' not in item.name):
                        tar.extract(item, PREFIX, filter='data')


if __name__ == '__main__':
    if (sys.platform != 'linux' or platform.machine() != 'x86_64'
            or sys.version_info[:2] != (3, 12)):
        sys.exit('This minimal installer requires Linux x86_64 and Python 3.12')
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, PACKAGES))
    for suffix in ('', '.1'):
        link = PREFIX / 'lib' / ('libkeplerian_toolbox.so' + suffix)
        if not link.exists():
            link.symlink_to('libkeplerian_toolbox.so.1.0')
    print(PREFIX / 'lib/python3.12/site-packages')
