from engine import *


def check():
    log = Log("check", 0)
    ss = sorted((s for s in rows("survey") if float(s[8]) < 0), key=lambda s: float(s[5]))
    for cost in [0.17, 0.3, 0.5, 0.75, 1, 1.4]:
        s = next(s for s in ss if float(s[6]) <= cost)
        x = parse(s)
        f = log.exact(x)
        print(x[10:], f, np.array(f) - np.array(s[5:9], float), flush=True)
    log.close()


if __name__ == "__main__":
    check()
