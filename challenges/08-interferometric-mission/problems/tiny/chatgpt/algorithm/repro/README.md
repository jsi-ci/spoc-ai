# Local evaluation environment

Run `bash repro/install.sh` from the directory containing `repro/`. This creates a fresh `.venv` in the current directory. Use `.venv/bin/python` for the evaluation and optimization scripts. To use an alternate Python executable or a new destination, run `PYTHON=/path/to/python3.12 bash repro/install.sh my-venv`.

This recipe targets **CPython 3.12, Linux x86-64** and used Debian 13 with CPython 3.12.16 and uv 0.13.15. Install uv or enable Python's venv and pip modules. It needs Bash, curl, unzip, zstd, GNU tar, bzip2, sha256sum and the standard shared libraries. On Debian 13 the relevant runtime packages are `libstdc++6 libgcc-s1 libquadmath0 libtbb12 libmpfr6 libgmp10 libmpc3 zlib1g libzstd1`. Installation requires internet access to PyPI and conda-forge. The installed environment uses roughly 1 GB of disk space. Evaluation runs locally without network access.

The PyPI package list is in `requirements.txt`. ESA requires heyoka **3.2.0**. Its exact Python binding, C++ implementation and additional native libraries are pinned separately in `conda-sha256.txt`. The installer verifies the conda-forge package hashes before extracting their library directories into the virtual environment. This avoids changing system packages. No patches to heyoka or to ESA's evaluators are required.

Use `MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1` for headless execution. The initial import of an evaluator compiles its Taylor integrator and can take several seconds.
