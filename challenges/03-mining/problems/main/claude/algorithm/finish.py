"""Start-asteroid scan on the top elites, a short low-temperature LNS from the best one, and a final scan."""
import sys, glob, pickle
import multiprocessing as mp
import final_polish
from evlog import OUT


def main(files, k, tl, nproc, seed):
    R = []
    for f in files:
        try: r = pickle.load(open(f, "rb"))
        except Exception: continue
        if isinstance(r, dict) and r["J"] > 0: R.append((r["J"], f))
    R.sort(reverse=True); dst = []
    for i, (J, f) in enumerate(R[:k]):
        final_polish.main(f, f"{OUT}/fin_{i}.pkl"); dst.append(f"{OUT}/fin_{i}.pkl")
    best = max((pickle.load(open(d, "rb")) for d in dst), key=lambda r: r["J"])
    if tl > 0:
        from campaign import task
        with mp.get_context("spawn").Pool(nproc, maxtasksperchild=1) as P:
            for name, b, last in P.imap_unordered(task, [(f"C{q}", best, tl, (0.35, 0.02, 0.006, 0.0008, 8), seed + q) for q in range(nproc)], 1):
                print(name, b["J"], flush=True)
                pickle.dump(b, open(f"{OUT}/fin_lns{q_(name)}.pkl", "wb")); dst.append(f"{OUT}/fin_lns{q_(name)}.pkl")
                final_polish.main(dst[-1], dst[-1])
    best = max((pickle.load(open(d, "rb")) for d in dst), key=lambda r: r["J"])
    pickle.dump(best, open(OUT + "/best_final.pkl", "wb")); print("FINAL", repr(best["J"]), flush=True)


def q_(name): return name[1:]


if __name__ == "__main__":
    main(glob.glob(OUT + "/pop/*.pkl") + glob.glob(OUT + "/best_*.pkl"), int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
