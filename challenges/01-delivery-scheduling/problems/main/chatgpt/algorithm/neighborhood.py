"""Cross over handover times observed in high-ranking prefixes."""

import itertools
from finish import relaxation
from refine import top


def crossover(templates, output):
    rows = [r for r, f in top(templates, 150, 150)]
    order = rows[0][:12]
    rows = [r for r in rows if r[:12] == order]
    slots = [sorted(set(r[k] for r in rows[:15])) for k in range(12, 23)]
    positions = [3, 4, 5, 6, 10]
    # Adjacent handovers which differ by at most 50 millidays are often
    # equivalent. Preserve one representative per observed cluster.
    sets = []
    for j in positions:
        vals = []
        for c in slots[j]:
            if not vals or c - vals[-1] > 50:
                vals.append(c)
            else:
                vals[-1] = c
        sets.append(vals)
    print(sets, flush=True)
    with open(output, "w", buffering=1) as f:
        for cuts in itertools.product(*sets):
            c = list(rows[0][12:])
            for k, t in zip(positions, cuts):
                c[k] = t
            lp = relaxation(order, c)
            print(*order, *c, lp, file=f)


if __name__ == "__main__":
    import sys

    crossover(sys.argv[2:], sys.argv[1])
