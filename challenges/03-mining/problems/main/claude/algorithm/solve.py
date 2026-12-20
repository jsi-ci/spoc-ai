"""Mine the Belt (ESA SpOC) - full pipeline. Runs every stage and writes the results to ./out.

    python solve.py                 # full run, about 2.1 h (estimated) on 2 cores (13 min of it is the transfer table)
    python solve.py --quick         # about 10 min smoke run (asteroids of mass >= 0.75 only, short stages)
"""
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))


def sh(*a):
    print(">>", " ".join(a), flush=True); t = time.time()
    subprocess.run([sys.executable, *a], cwd=HERE, check=True)
    print(f"<< {a[0]} {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--quick", action="store_true"); p.add_argument("--nproc", type=int, default=os.cpu_count()); p.add_argument("--seed", type=int, default=7)
    a = p.parse_args(); t0 = time.time(); q = a.quick
    if q: os.environ.setdefault("MTB_MMIN", "0.75")
    sh("test_astro.py")                                                        # fast model vs pykep
    sh("table.py")                                                             # transfer table
    sh("init_routes.py", "6" if q else "14")                                   # price tuning + first beams
    ps = [subprocess.Popen([sys.executable, "explore_beams.py", str(k), "60" if q else "540", str(a.seed + 10 + k)], cwd=HERE) for k in range(a.nproc)]
    for x in ps:
        if x.wait(): raise SystemExit("explore_beams failed")
    C = os.environ.get("MTB_CACHE", HERE + "/cache")
    O = os.environ.get("MTB_OUT", HERE + "/out"); pools = [f"{C}/pool_{k}.pkl" for k in range(a.nproc)]; n = ["--nproc", str(a.nproc), "--seed", str(a.seed)]
    # one annealed local search per distinct starting route
    sh("campaign.py", "--pools", *pools, "--tA", "60" if q else "720", "--nB", "0", "--tC", "0", "--starts", "2" if q else "4", *n)
    # crossover / tail rebuild / mutation on a shared population
    sh("memetic.py", "--init", f"{O}/elite.pkl", *pools, "--time", "90" if q else "4200", "--tl", "20" if q else "50", "--size", "20", "--share", "0.85", *n)
    sh("finish.py", "4" if q else "16", "30" if q else "420", str(a.nproc), str(a.seed + 2000))   # start scan + low-temperature finish
    sh("package.py")
    print(f"total wall-clock {time.time() - t0:.0f}s")
