"""Optimize the permitted order of summation of a short list of positive terms.

For each subset keep its largest float32 sum. Adding a nonnegative float32
term is monotone, so one value per subset suffices. No reassociation or
extended precision is used. Only the order of the existing triples changes.
"""

from pathlib import Path
import numpy as np
from scoring import udp


def maximize_sum(weights):
    w = np.asarray(weights, dtype=np.float32)
    n = len(w)
    if n > 25 or np.any(w < 0):
        raise ValueError("This subset DP is intended for at most 25 nonnegative terms")
    # Fill equal-cardinality layers. Within one layer every predecessor is
    # already final, so each possible last element can be tried in bulk.
    size = 1 << n
    dp = np.zeros(size, dtype=np.float32)
    last = np.empty(size, dtype=np.uint8)
    cardinality = np.empty(size, dtype=np.uint8)
    cardinality[0] = 0
    for j in range(n):
        k = 1 << j
        cardinality[k : 2 * k] = cardinality[:k] + 1
    for cnt in range(1, n + 1):
        ids = np.flatnonzero(cardinality == cnt).astype(np.int32)
        # Process in blocks for smaller temporary buffers.
        for start in range(0, len(ids), 131072):
            subset = ids[start : start + 131072]
            for j in range(n):
                bit = 1 << j
                dst = subset[(subset & bit) != 0]
                value = dp[dst - bit] + w[j]
                keep = value >= dp[dst]
                dp[dst[keep]] = value[keep]
                last[dst[keep]] = j
    mask = size - 1
    reverse = []
    while mask:
        j = int(last[mask])
        reverse.append(j)
        mask ^= 1 << j
    return reverse[::-1], float(dp[-1])


def order_vector(x, station=7, material=2):
    assignments = list(zip(x[24::3], x[25::3], x[26::3]))
    local = [(a, s, k) for a, s, k in assignments if s == station]
    perm, value = maximize_sum(
        [udp.flat_db[a, s, k - 1][1 + material] for a, s, k in local]
    )
    group = iter(local[j] for j in perm)
    ids = [next(group)[0] if s == station else a for a, s, k in assignments]
    print("Best float32 sum for this station and material", value, flush=True)
    return ids


if __name__ == "__main__":
    import sys, json
    from scoring import Log

    vector = json.loads(Path(sys.argv[1]).read_text())
    log = Log(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else None)
    log.stage = "subset_dp_station7_C"
    ids = order_vector(vector)
    triples = [t for t in zip(vector[24::3], vector[25::3], vector[26::3]) if t[1]]
    log(triples, ids)
