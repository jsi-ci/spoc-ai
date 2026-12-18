"""One log for all optimization stages, including surrogate and ESA checks."""

import csv
import json
import time
from pathlib import Path


def start():
    Path("runs").mkdir(exist_ok=True)
    file = Path("runs/start")
    if not file.exists():
        file.write_text(str(time.time_ns()))
    return int(file.read_text())


class Log:
    def __init__(self, name):
        self.t0 = start()
        self.file = open("runs/" + name + ".csv", "x", newline="")
        self.out = csv.writer(self.file)
        self.out.writerow(
            ["elapsed_s", "stage", "method", "scenario", "parameters", "score"]
        )
        self.stage = name

    def add(self, method, scenario, parameters, score, ts=None):
        t = ((ts or time.time_ns()) - self.t0) * 1e-9
        s = (
            parameters
            if isinstance(parameters, str)
            else json.dumps(parameters, separators=(",", ":"), allow_nan=False)
        )
        self.out.writerow([f"{t:.9f}", self.stage, method, scenario, s, float(score)])

    def flush(self):
        self.file.flush()
