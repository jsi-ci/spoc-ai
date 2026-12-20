#!/usr/bin/env bash
# Rebuild the isolated Linux x86_64 environment used for ESA's unmodified UDPs.
# Runs from any directory. The default destination is .venv in the current directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
prefix="${1:-.venv}"
py="${PYTHON:-python3.12}"
if [[ -e "$prefix" ]]; then
    echo "Select a new environment directory. $prefix already exists." >&2
    exit 1
fi
"$py" -c 'import platform,sys; assert sys.version_info[:2]==(3,12) and platform.system()=="Linux" and platform.machine()=="x86_64", "Requires CPython 3.12 on Linux x86_64"'
if command -v uv >/dev/null; then
    uv venv --python "$py" "$prefix"
    uv pip install --python "$prefix/bin/python" --no-cache -r "$here/requirements.txt"
else
    "$py" -m venv "$prefix"
    "$prefix/bin/python" -m pip install --no-cache-dir -r "$here/requirements.txt"
fi
# The Python 3.12 binding and its matching C++ binary are from conda-forge.
# The shared objects are relocatable relative to $prefix/lib.
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
while read -r hash file; do
    url="https://conda.anaconda.org/conda-forge/linux-64/$file"
    curl -fsSL --retry 3 "$url" -o "$tmp/$file"
    (cd "$tmp" && printf '%s  %s\n' "$hash" "$file" | sha256sum -c -)
    case "$file" in
        *.conda)
            unzip -p "$tmp/$file" 'pkg-*.tar.zst' | zstd -qd | tar x --wildcards -C "$prefix" 'lib/*' ;;
        *.tar.bz2)
            tar xjf "$tmp/$file" -C "$prefix" --wildcards 'lib/*' ;;
        *) exit 1 ;;
    esac
    rm -f -- "$tmp/$file"
done < "$here/conda-sha256.txt"
MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 "$prefix/bin/python" - <<'PY'
import heyoka, pygmo, numpy, scipy.signal, matplotlib.pyplot, PIL
assert heyoka.__version__ == '3.2.0'
for module in (heyoka, pygmo, numpy, scipy, matplotlib, PIL):
    print(module.__name__, module.__version__)
PY
