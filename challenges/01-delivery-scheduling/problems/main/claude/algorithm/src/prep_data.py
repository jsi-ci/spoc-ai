"""Convert the official candidates.txt into a flat text table for the C++ code.
Row: asteroid station opportunity(1-based) arrival_ms mA mB mC  (masses in 1e-6 units)"""
import json, sys
src, dst = sys.argv[1:3]
db = json.load(open(src))
rows = []
for a, st in db.items():
    for s, opps in st.items():
        for o, (t, m1, m2, m3) in enumerate(opps, 1):
            rows.append((int(a), int(s), o, round(t * 1000), round(m1 * 1e6), round(m2 * 1e6), round(m3 * 1e6)))
            assert abs(rows[-1][3] / 1000 - t) < 1e-9 and abs(rows[-1][4] / 1e6 - m1) < 1e-9
rows.sort()
with open(dst, "w") as f:
    f.write(f"{len(db)} {len(rows)}\n")
    f.writelines(" ".join(map(str, r)) + "\n" for r in rows)
print("wrote", len(rows), "opportunities")
