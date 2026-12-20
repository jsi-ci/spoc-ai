"""Install the two original ESA resources in the layout expected by the UDP."""

import os
import shutil
import tempfile
import time
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

RESOURCES = {
    "official.py": (
        "https://api.optimize.esa.int/media/problems/spoc-2-wormhole-transportation-network-wormhole-transportation-network-1681920301841.py",
        "2fbe1dd506a3d5989c97c05bc8533f5390b356820d158ce69927412d94ead098",
    ),
    "data/spoc2/wormholes/database.npz": (
        "https://api.optimize.esa.int/data/spoc2/wormholes/database.npz",
        "e256666a761b0f76234d43170196ab32901083382dbacdb4f8ea82b8e875f900",
    ),
}


def digest(p):
    h = sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def prepare():
    for name, (url, expected) in RESOURCES.items():
        p = Path(name)
        if p.exists():
            if digest(p) != expected:
                raise RuntimeError(
                    f"{p} differs from the verified ESA input. Move it aside to fetch the original."
                )
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        for retry in range(3):
            temp = None
            try:
                print("Fetching", url, flush=True)
                with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
                    temp = Path(f.name)
                    with urlopen(url, timeout=120) as r:
                        shutil.copyfileobj(r, f)
                if digest(temp) != expected:
                    raise RuntimeError(
                        f"Checksum failed for {url}. Refusing the changed file."
                    )
                temp.replace(p)
                break
            except OSError:
                if retry == 2:
                    raise
                time.sleep(2**retry)
            finally:
                if temp:
                    temp.unlink(missing_ok=True)
        print("Verified", p, flush=True)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    prepare()
