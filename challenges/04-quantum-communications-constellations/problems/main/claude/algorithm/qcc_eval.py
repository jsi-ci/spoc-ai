"""Python front-end of the fast evaluation kernel (kernel.c, compiled on first import)."""
import ctypes as ct
import hashlib
import os
import subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NE, NM, MAXR = 10, 7, 112
REP = 6378137.0
RP = REP / 1e6
BIG = 1e33
TMIN = np.arange(1, NE + 1) * 365.25 * 1440.0
TWOPI = 2 * np.pi
LB = np.array([1.06, 0, 0, 0, 1, 2.0, 0, 0, 0, 1, 4, 2, 0, 4, 2, 0], float)
UB = np.array([1.8, .02, np.pi, TWOPI, 1000, 3.5, .1, np.pi, TWOPI, 1000, 10, 10, 9, 10, 10, 9], float)


def _build():
    src = os.path.join(HERE, "kernel.c")
    tag = hashlib.sha1(open(src, "rb").read()).hexdigest()[:12]
    so = os.path.join(HERE, f"_kernel_{tag}.so")
    if not os.path.exists(so):
        flags = ("-O3 -march=native -fopenmp -fPIC -shared -fno-math-errno -fno-trapping-math -fno-signed-zeros "
                 "-fassociative-math -freciprocal-math -ffp-contract=fast -mprefer-vector-width=512").split()
        subprocess.check_call([os.environ.get("CC", "gcc"), *flags, src, "-o", so + ".tmp", "-lm"])
        os.replace(so + ".tmp", so)
    return ct.CDLL(so)


LIB = _build()


class _Data(ct.Structure):
    _fields_ = [("tmin", ct.c_double * NE), ("lun", ct.c_double * 6), ("per", ct.c_double * 60),
                ("M", ct.c_float * (3 * NE * 16)), ("nr", ct.c_int), ("RU", ct.c_float * (NE * 3 * MAXR)),
                ("MB", ct.c_float * (NE * NM * MAXR)), ("compat", ct.c_ubyte * (MAXR * MAXR)), ("un", ct.c_float * (NE * NM * MAXR))]


assert LIB.data_size() == ct.sizeof(_Data)
_dp, _ip, _fp = ct.POINTER(ct.c_double), ct.POINTER(ct.c_int), ct.POINTER(ct.c_float)
LIB.eval_batch.argtypes = [ct.POINTER(_Data), ct.c_int, _dp, ct.c_int, ct.c_int, _dp, _dp, _ip, ct.c_int]
LIB.eval_costs.argtypes = [ct.POINTER(_Data), _dp, ct.c_int, _dp, _fp, _fp]

LIB.dmin_batch.argtypes = [ct.POINTER(_Data), ct.c_int, _dp, _dp, ct.c_int]

TROWS = 70
_up = ct.POINTER(ct.c_ushort)
LIB.half_tables.argtypes = [ct.POINTER(_Data), ct.c_int, _dp, ct.c_int, ct.c_double, _up, ct.c_int]
LIB.screen.argtypes = [ct.POINTER(_Data), ct.c_int, _dp, ct.c_int, ct.c_double, ct.c_int, _up, _ip, _dp, ct.c_int, _ip, _dp, _ip, ct.c_int]
LIB.eval_fixed.argtypes = [ct.POINTER(_Data), ct.c_int, _dp, _ip, ct.c_int, _dp, ct.c_int]


def lunisolar_constants():
    """Constants of the SDP4 lunar-solar terms that depend only on the (fixed) epochs."""
    day = 28263.0 + 18261.5
    xn = np.fmod(4.5236020 - 9.2422029e-4 * day, TWOPI)
    stem, ctem = np.sin(xn), np.cos(xn)
    zcosil = 0.91375164 - 0.03568096 * ctem
    zsinil = np.sqrt(1.0 - zcosil ** 2)
    zsinhl = 0.089683511 * stem / zsinil
    zcoshl = np.sqrt(1.0 - zsinhl ** 2)
    gam = 5.8351514 + 0.0019443680 * day
    zx = gam + np.arctan2(0.39785416 * stem / zsinil, zcoshl * ctem + 0.91744867 * zsinhl * stem) - xn
    zmol = np.fmod(4.7199672 + 0.22997150 * day - gam, TWOPI)
    zmos = np.fmod(6.2565837 + 0.017201977 * day, TWOPI)
    per = np.zeros((NE, 6))
    for k, t in enumerate(TMIN):
        for q, (z0, zn, ze) in enumerate(((zmos, 1.19459e-5, 0.01675), (zmol, 1.5835218e-4, 0.05490))):
            zm = z0 + zn * t
            zf = zm + 2.0 * ze * np.sin(zm)
            s = np.sin(zf)
            per[k, 3 * q:3 * q + 3] = 0.5 * s * s - 0.25, -0.5 * s * np.cos(zf), s
    return np.array([zcosil, zsinil, zsinhl, zcoshl, np.cos(zx), np.sin(zx)]), per


def rover_compat(db):
    """Pairwise rover constraint, with the official formula (which swaps the roles of lat and lon)."""
    lat, lon = db[:, 0], db[:, 1]
    p = np.stack([np.sin(lat) * np.cos(lon), np.cos(lat) * np.cos(lon), np.sin(lon)], 1)
    c = REP / 1000 * np.arccos(np.clip(p @ p.T, -1, 1)) > 3000.0 + 1e-6
    np.fill_diagonal(c, False)
    return c


class Evaluator:
    def __init__(self, subset=None, threads=1, pos_m=None, db=None):
        pos_m = np.load(os.path.join(HERE, "pos_m.npy")) if pos_m is None else pos_m
        self.db = np.loadtxt(os.path.join(HERE, "official/data/spoc2/constellations/rovers.txt")) if db is None else db
        self.threads = threads
        idx = np.arange(len(self.db)) if subset is None else np.asarray(subset, int)
        nr = (len(idx) + 15) // 16 * 16
        self.ids = np.concatenate([idx, np.full(nr - len(idx), idx[0])])
        full = rover_compat(self.db)
        comp = full[np.ix_(self.ids, self.ids)].copy()
        comp[len(idx):] = False
        comp[:, len(idx):] = False
        lat, lon = self.db[self.ids].T
        M = np.asarray(pos_m)[:, 1:, :].transpose(1, 0, 2) / 1000.0
        RU = np.zeros((NE, 3, MAXR), np.float32)
        MB = np.full((NE, NM, MAXR), BIG, np.float32)
        for k in range(NE):
            th = lon + 7.29e-5 * (TMIN[k] * 60.0)
            u = np.stack([np.cos(lat) * np.cos(th), np.cos(lat) * np.sin(th), np.sin(lat)])
            RU[k, :, :nr] = u
            for m in range(NM):
                d = M[k, m][:, None] - RP * u
                dd = np.sqrt((d ** 2).sum(0))
                c = (d * u).sum(0) / dd
                MB[k, m, :nr] = np.where(c >= 0.5 + 1e-6, (dd * 1e3) ** 2 * np.exp(1 / np.maximum(c, .4)), BIG)
        lun, per = lunisolar_constants()
        D = _Data()
        M16 = np.zeros((3, NE, 16), np.float32)
        M16[:, :, :NM] = M.transpose(2, 0, 1)
        C = np.zeros((MAXR, MAXR), np.uint8)
        C[:nr, :nr] = comp
        for name, arr in (("tmin", TMIN), ("lun", lun), ("per", per), ("M", M16), ("RU", RU), ("MB", MB), ("compat", C), ("un", np.full((NE, NM, MAXR), 34.4))):
            f = getattr(D, name)
            a = np.ascontiguousarray(arr, dtype=np.ctypeslib.as_array(f).dtype)
            assert a.nbytes == ct.sizeof(f), name
            ct.memmove(f, a.ctypes.data, a.nbytes)
        D.nr = nr
        self.D, self.nr, self.n_eval = D, nr, 0

    def __call__(self, X, nrelax=1, dmin=True, quads=False):
        X = np.ascontiguousarray(np.atleast_2d(X)[:, :16], dtype=np.float64)
        n = len(X)
        J, d, q = np.empty(n), np.empty(n), np.zeros((n, 4), np.int32)
        LIB.eval_batch(ct.byref(self.D), n, X.ctypes.data_as(_dp), nrelax, int(dmin), J.ctypes.data_as(_dp),
                       d.ctypes.data_as(_dp), q.ctypes.data_as(_ip), self.threads)
        self.n_eval += n
        return (J, d, self.ids[q], q) if quads == 'local' else (J, d, self.ids[q]) if quads else (J, d)

    def fixed(self, X, Q, nrelax=1):
        """exact J1 for given rover quadruples (local indices)"""
        X = np.ascontiguousarray(np.atleast_2d(X)[:, :16], dtype=np.float64)
        Q = np.ascontiguousarray(Q, dtype=np.int32)
        J = np.empty(len(X))
        LIB.eval_fixed(ct.byref(self.D), len(X), X.ctypes.data_as(_dp), Q.ctypes.data_as(_ip), nrelax, J.ctypes.data_as(_dp), self.threads)
        self.n_eval += len(X)
        return J

    def dmin(self, X):
        X = np.ascontiguousarray(np.atleast_2d(X)[:, :16], dtype=np.float64)
        d = np.empty(len(X))
        LIB.dmin_batch(ct.byref(self.D), len(X), X.ctypes.data_as(_dp), d.ctypes.data_as(_dp), self.threads)
        return d

    def half_tables(self, H, deep, eta=1000.0):
        assert self.nr % 32 == 0 and self.nr <= 96
        H = np.ascontiguousarray(np.atleast_2d(H), dtype=np.float64)
        raw = np.empty(len(H) * TROWS * self.nr + 32, np.uint16)
        off = (-raw.ctypes.data // 2) % 32                      # 64-byte alignment
        L = raw[off:off + len(H) * TROWS * self.nr].reshape(len(H), TROWS, self.nr)
        LIB.half_tables(ct.byref(self.D), len(H), H.ctypes.data_as(_dp), int(deep), eta, L.ctypes.data_as(_up), self.threads)
        return L

    def screen(self, H, deep, LBs, Nb, thr, eta=1000.0, maxhits=200000, quads=False):
        H = np.ascontiguousarray(H, dtype=np.float64)
        Nb = np.ascontiguousarray(Nb, dtype=np.int32)
        thr = np.ascontiguousarray(thr, dtype=np.float64)
        hits, hj, hq = np.empty((maxhits, 2), np.int32), np.empty(maxhits), np.empty((maxhits, 4), np.int32)
        n = LIB.screen(ct.byref(self.D), len(H), H.ctypes.data_as(_dp), int(deep), eta, len(Nb), LBs.ctypes.data_as(_up),
                       Nb.ctypes.data_as(_ip), thr.ctypes.data_as(_dp), maxhits, hits.ctypes.data_as(_ip),
                       hj.ctypes.data_as(_dp), hq.ctypes.data_as(_ip), self.threads)
        return (hits[:n], hj[:n], hq[:n]) if quads else (hits[:n], hj[:n])

    def costs(self, x, nrelax=1):
        """summed path cost per rover, satellite positions [Mm] and the full (epoch, mothership, rover) cost table"""
        x = np.ascontiguousarray(x[:16], dtype=np.float64)
        N = int(x[10] * x[11] + x[13] * x[14])
        c = np.zeros(self.nr)
        p = np.zeros((N, NE, 3), np.float32)
        t = np.zeros((NE, NM, self.nr), np.float32)
        LIB.eval_costs(ct.byref(self.D), x.ctypes.data_as(_dp), nrelax, c.ctypes.data_as(_dp), p.ctypes.data_as(_fp), t.ctypes.data_as(_fp))
        return c, p, t

    def set_unreached(self, U):
        a = np.full((NE, NM, MAXR), 34.4, np.float32)
        a[:, :, :self.nr] = U
        ct.memmove(self.D.un, a.ctypes.data, a.nbytes)


def J2(X):
    X = np.atleast_2d(X)
    return (X[:, 4] * X[:, 10] * X[:, 11] + X[:, 9] * X[:, 13] * X[:, 14]) / 1e5
