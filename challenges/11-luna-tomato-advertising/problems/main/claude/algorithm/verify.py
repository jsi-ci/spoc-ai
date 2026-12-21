"""Score best_solution.json with ESA's unmodified evaluator:  python verify.py [solution.json]"""
import json, os, sys
import numpy as np
from luna_opt import load_official
here = os.path.dirname(os.path.abspath(__file__))
udp = load_official(os.path.join(here, "official"))
x = np.array(json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "best_solution.json")))["decision_vector"])
lb, ub = map(np.array, udp.get_bounds()); obj, num, mse = udp.fitness(x, postprocess=True)
print(f"score {obj[0]}  spacecraft {num}  mse {mse:.8f} (limit {udp.mse_thresh})  within bounds {bool(((x >= lb) & (x <= ub)).all())}")
