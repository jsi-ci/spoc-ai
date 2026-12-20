/* Evaluation kernel for the SpOC-2 "Quantum Communications Constellations" problem.
 * Built and called from qcc_eval.py (ctypes).  Same model as the official python code:
 * SGP4/SDP4 (WGS72, bstar = 0, no resonance) + line-of-sight graph + shortest paths.
 *
 * A design is x[16] = a1,e1,i1,w1,eta1, a2,e2,i2,w2,eta2, S1,P1,F1, S2,P2,F2 ; the four rovers are
 * chosen exactly inside the kernel because J1 is a plain average over rovers.
 */
#include <math.h>
#include <string.h>
#include <stdlib.h>
#ifdef _OPENMP
#include <omp.h>
#endif

#define NE 10
#define NM 7
#define MAXS 208                 /* sats + motherships, padded to 16 */
#define MAXR 112
#define BIG 1e33f
#define TINIT 1e30f
#define ALN __attribute__((aligned(64)))
static const double TWOPI = 6.283185307179586476925286766559, PI = 3.14159265358979323846;
static const double RE72 = 6378.135, J2 = 0.001082616, J3 = -0.00000253881, J4 = -0.00000165597;
static const double MU = 398600441800000.0, REP = 6378137.0;

typedef struct {                 /* epoch constants prepared by python */
    double tmin[NE];
    double lun[6];
    double per[NE][6];
    float M[3][NE][16];          /* motherships, Mm */
    int nr;                      /* rovers, multiple of 16 */
    float RU[NE][3][MAXR];
    float MB[NE][NM][MAXR];      /* d^2(km^2) * exp(1/cos z) of mothership->rover links */
    unsigned char compat[MAXR][MAXR];
    float un[NE][NM][MAXR];      /* stand-in cost for pairs without a two-link path (a three-link path may exist) */
} Data;

typedef struct { double ax[100], ay[100], am, si[100], ci[100], sn[100], cn[100], su[100], cu[100]; } Planes;

static inline void sincosp(double x, double *so, double *co) {
    double k = rint(x * 0.6366197723675814);
    double r = (x - k * 1.5707963267341256) - k * 6.077100506506192e-11, z = r * r;
    double s = r + r * z * (-1.66666666666666324348e-01 + z * (8.33333333332248946124e-03 + z * (-1.98412698298579493134e-04
        + z * (2.75573137070700676789e-06 + z * (-2.50507602534068634195e-08 + z * 1.58969099521155010221e-10)))));
    double c = 1.0 - 0.5 * z + z * z * (4.16666666666666019037e-02 + z * (-1.38888888888741095749e-03 + z * (2.48015872894767294178e-05
        + z * (-2.75573143513906633035e-07 + z * (2.08757232129817482790e-09 + z * -1.13596475577881948265e-11)))));
    double q = k - 4.0 * floor(k * 0.25);
    int odd = (q == 1.0) | (q == 3.0);
    double ss = odd ? c : s, cc = odd ? s : c;
    *so = q >= 2.0 ? -ss : ss;
    *co = ((q == 1.0) | (q == 2.0)) ? -cc : cc;
}
static inline void rot(double *s, double *c, double d) {      /* (s,c) <- angle + d, |d| small */
    double z = d * d;
    double sd = d * (1.0 - z * (1 / 6. - z * (1 / 120. - z * (1 / 5040. - z * (1 / 362880. - z / 39916800.)))));
    double cd = 1.0 - z * (0.5 - z * (1 / 24. - z * (1 / 720. - z * (1 / 40320. - z * (1 / 3628800. - z / 479001600.)))));
    double t = *s * cd + *c * sd;
    *c = *c * cd - *s * sd;
    *s = t;
}

static void secular(double a, double e, double inc, double *no_, double *ao_, double *si, double *ci,
                    double *mdot, double *argpdot, double *nodedot) {
    const double XKE = 60.0 / sqrt(RE72 * RE72 * RE72 / 398600.8), x2o3 = 2.0 / 3.0;
    double nk = sqrt(MU / (a * a * a) / (REP * REP * REP)) * 60.0;
    double c = cos(inc), c2 = c * c, omeosq = 1.0 - e * e, rt = sqrt(omeosq);
    double ak = pow(XKE / nk, x2o3), d1 = 0.75 * J2 * (3.0 * c2 - 1.0) / (rt * omeosq), de = d1 / (ak * ak);
    double adel = ak * (1.0 - de * de - de * (1.0 / 3.0 + 134.0 * de * de / 81.0));
    de = d1 / (adel * adel);
    double no = nk / (1.0 + de), ao = pow(XKE / no, x2o3), po = ao * omeosq, pin = 1.0 / (po * po);
    double con42 = 1.0 - 5.0 * c2, con41 = 3.0 * c2 - 1.0, c4 = c2 * c2;
    double t1 = 1.5 * J2 * pin * no, t2 = 0.5 * t1 * J2 * pin, t3 = -0.46875 * J4 * pin * pin * no;
    *mdot = no + 0.5 * t1 * rt * con41 + 0.0625 * t2 * rt * (13.0 - 78.0 * c2 + 137.0 * c4);
    *argpdot = -0.5 * t1 * con42 + 0.0625 * t2 * (7.0 - 114.0 * c2 + 395.0 * c4) + t3 * (3.0 - 36.0 * c2 + 49.0 * c4);
    *nodedot = -t1 * c + (0.5 * t2 * (4.0 - 19.0 * c2) + 2.0 * t3 * (3.0 - 7.0 * c2)) * c;
    *no_ = no; *ao_ = ao; *si = sin(inc); *ci = c;
}

typedef struct { double s1, s2, s3, s4, s5, s6, s7, z1, z2, z3, z11, z12, z13, z21, z22, z23, z31, z32, z33; } Half;
static inline Half dscom_half(double zcosg, double zsing, double zcosi, double zsini, double zcosh, double zsinh, double cc,
                              double no, double em, double emsq, double rtemsq, double si, double ci, double so, double co) {
    double a1 = zcosg * zcosh + zsing * zcosi * zsinh, a3 = -zsing * zcosh + zcosg * zcosi * zsinh;
    double a7 = -zcosg * zsinh + zsing * zcosi * zcosh, a8 = zsing * zsini, a9 = zsing * zsinh + zcosg * zcosi * zcosh;
    double a10 = zcosg * zsini, a2 = ci * a7 + si * a8, a4 = ci * a9 + si * a10, a5 = -si * a7 + ci * a8, a6 = -si * a9 + ci * a10;
    double x1 = a1 * co + a2 * so, x2 = a3 * co + a4 * so, x3 = -a1 * so + a2 * co, x4 = -a3 * so + a4 * co;
    double x5 = a5 * so, x6 = a6 * so, x7 = a5 * co, x8 = a6 * co, betasq = 1.0 - emsq;
    Half h;
    h.z31 = 12.0 * x1 * x1 - 3.0 * x3 * x3;
    h.z32 = 24.0 * x1 * x2 - 6.0 * x3 * x4;
    h.z33 = 12.0 * x2 * x2 - 3.0 * x4 * x4;
    double z1 = 3.0 * (a1 * a1 + a2 * a2) + h.z31 * emsq, z2 = 6.0 * (a1 * a3 + a2 * a4) + h.z32 * emsq;
    double z3 = 3.0 * (a3 * a3 + a4 * a4) + h.z33 * emsq;
    h.z11 = -6.0 * a1 * a5 + emsq * (-24.0 * x1 * x7 - 6.0 * x3 * x5);
    h.z12 = -6.0 * (a1 * a6 + a3 * a5) + emsq * (-24.0 * (x2 * x7 + x1 * x8) - 6.0 * (x3 * x6 + x4 * x5));
    h.z13 = -6.0 * a3 * a6 + emsq * (-24.0 * x2 * x8 - 6.0 * x4 * x6);
    h.z21 = 6.0 * a2 * a5 + emsq * (24.0 * x1 * x5 - 6.0 * x3 * x7);
    h.z22 = 6.0 * (a4 * a5 + a2 * a6) + emsq * (24.0 * (x2 * x5 + x1 * x6) - 6.0 * (x4 * x7 + x3 * x8));
    h.z23 = 6.0 * a4 * a6 + emsq * (24.0 * x2 * x6 - 6.0 * x4 * x8);
    h.z1 = z1 + z1 + betasq * h.z31;
    h.z2 = z2 + z2 + betasq * h.z32;
    h.z3 = z3 + z3 + betasq * h.z33;
    h.s3 = cc / no;
    h.s2 = -0.5 * h.s3 / rtemsq;
    h.s4 = h.s3 * rtemsq;
    h.s1 = -15.0 * em * h.s4;
    h.s5 = x1 * x3 + x2 * x4;
    h.s6 = x2 * x3 + x1 * x4;
    h.s7 = x2 * x4 - x1 * x3;
    return h;
}

/* long-period elements of every plane at every epoch (index p*NE+k) */
static int planes_deep(const Data *D, double a, double e, double inc, double w, int P, Planes *pc) {
    const double J3OJ2 = J3 / J2, zns = 1.19459e-5, znl = 1.5835218e-4, zes = 0.01675, zel = 0.05490;
    double no, ao, si0, ci0, mdot, argpdot, nodedot;
    secular(a, e, inc, &no, &ao, &si0, &ci0, &mdot, &argpdot, &nodedot);
    double emsq = e * e, rt = sqrt(1.0 - emsq), so = sin(w), co = cos(w);
    const double *L = D->lun;
    int polar = (inc < 5.2359877e-2) || (inc > PI - 5.2359877e-2);
    pc->am = ao;
    for (int p = 0; p < P; p++) {
        double node0 = TWOPI / P * p, sn = sin(node0), cn = cos(node0);
        Half s = dscom_half(0.1945905, -0.98088458, 0.91744867, 0.39785416, cn, sn, 2.9864797e-6, no, e, emsq, rt, si0, ci0, so, co);
        Half l = dscom_half(L[4], L[5], L[0], L[1], L[3] * cn + L[2] * sn, sn * L[3] - cn * L[2], 4.7968065e-7, no, e, emsq, rt, si0, ci0, so, co);
        double shs = polar ? 0.0 : -zns * s.s2 * (s.z21 + s.z23) / si0, shll = polar ? 0.0 : -znl * l.s2 * (l.z21 + l.z23);
        double sgs = s.s4 * zns * (s.z31 + s.z33 - 6.0) - ci0 * shs;
        double dedt = s.s1 * zns * s.s5 + l.s1 * znl * l.s5;
        double didt = s.s2 * zns * (s.z11 + s.z13) + l.s2 * znl * (l.z11 + l.z13);
        double dmdt = -zns * s.s3 * (s.z1 + s.z3 - 14.0 - 6.0 * emsq) - znl * l.s3 * (l.z1 + l.z3 - 14.0 - 6.0 * emsq);
        double domdt = sgs + l.s4 * znl * (l.z31 + l.z33 - 6.0) - ci0 / si0 * shll, dnodt = shs + shll / si0;
        int bad = 0;
        double XI[NE], SI[NE], CI[NE], EP[NE], AR[NE], NO[NE], MP[NE];
        for (int k = 0; k < NE; k++) {
            double t = D->tmin[k];
            const double *f = D->per[k];
            double em = e + dedt * t;
            em = em < 1e-6 ? 1e-6 : em;
            double pe = 2.0 * s.s1 * (s.s6 * f[0] + s.s7 * f[1]) + 2.0 * l.s1 * (l.s6 * f[3] + l.s7 * f[4]);
            double pinc = 2.0 * s.s2 * (s.z12 * f[0] + (s.z13 - s.z11) * f[1]) + 2.0 * l.s2 * (l.z12 * f[3] + (l.z13 - l.z11) * f[4]);
            double pl = -2.0 * s.s3 * (s.z2 * f[0] + (s.z3 - s.z1) * f[1] + (-21.0 - 9.0 * emsq) * zes * f[2])
                        - 2.0 * l.s3 * (l.z2 * f[3] + (l.z3 - l.z1) * f[4] + (-21.0 - 9.0 * emsq) * zel * f[5]);
            double pgh = s.s4 * (2.0 * s.z32 * f[0] + 2.0 * (s.z33 - s.z31) * f[1] - 18.0 * zes * f[2])
                         + l.s4 * (2.0 * l.z32 * f[3] + 2.0 * (l.z33 - l.z31) * f[4] - 18.0 * zel * f[5]);
            double ph = -2.0 * s.s2 * (s.z22 * f[0] + (s.z23 - s.z21) * f[1]) - 2.0 * l.s2 * (l.z22 * f[3] + (l.z23 - l.z21) * f[4]);
            double xi = inc + didt * t + pinc, sx, cx;
            sincosp(xi, &sx, &cx);
            double argp = w + (argpdot + domdt) * t, node = node0 + (nodedot + dnodt) * t, mp = (mdot + dmdt) * t + pl;
            if (xi >= 0.2) {
                double q = ph / sx;
                argp += pgh - cx * q;
                node += q;
            } else {
                double sno, cno, mm = mp - pl;
                argp = fmod(argp, TWOPI); node = fmod(node, TWOPI);
                sincosp(node, &sno, &cno);
                double al = sx * sno + ph * cno + pinc * cx * sno, be = sx * cno - ph * sno + pinc * cx * cno;
                double xls = mm + argp + cx * node + pl + pgh - pinc * node * sx, xn = node;
                node = atan2(al, be);
                if (fabs(xn - node) > PI) node = node < xn ? node + TWOPI : node - TWOPI;
                argp = xls - mp - cx * node;
            }
            if (xi < 0.0) { xi = -xi; node += PI; argp -= PI; sx = -sx; }
            EP[k] = em + pe; bad |= EP[k] < 0.0;
            XI[k] = xi; SI[k] = sx; CI[k] = cx; AR[k] = argp; NO[k] = node; MP[k] = mp;
        }
        if (bad) return 0;
        #pragma omp simd
        for (int k = 0; k < NE; k++) {
            int q = p * NE + k;
            double op = 1.0 + CI[k]; op = op > 1.5e-12 ? op : 1.5e-12;
            double xl = -0.25 * J3OJ2 * SI[k] * (3.0 + 5.0 * CI[k]) / op, sa, ca, a1, b1;
            sincosp(AR[k], &sa, &ca);
            double ax = EP[k] * ca, tmp = 1.0 / (ao * (1.0 - EP[k] * EP[k]));
            pc->ax[q] = ax;
            pc->ay[q] = EP[k] * sa + tmp * (-0.5 * J3OJ2 * SI[k]);
            pc->si[q] = SI[k]; pc->ci[q] = CI[k];
            sincosp(NO[k], &a1, &b1); pc->sn[q] = a1; pc->cn[q] = b1;
            sincosp(MP[k] + AR[k] + tmp * xl * ax, &a1, &b1); pc->su[q] = a1; pc->cu[q] = b1;
        }
    }
    return 1;
}

static void planes_near(const Data *D, double a, double e, double inc, double w, int P, Planes *pc) {
    const double J3OJ2 = J3 / J2;
    double no, ao, si, ci, mdot, argpdot, nodedot, ep = e > 1e-6 ? e : 1e-6;
    secular(a, e, inc, &no, &ao, &si, &ci, &mdot, &argpdot, &nodedot);
    double tmp = 1.0 / (ao * (1.0 - ep * ep)), op = 1.0 + ci > 1.5e-12 ? 1.0 + ci : 1.5e-12;
    double xl = -0.25 * J3OJ2 * si * (3.0 + 5.0 * ci) / op;
    pc->am = ao;
    for (int p = 0; p < P; p++) {
        #pragma omp simd
        for (int k = 0; k < NE; k++) {
            int q = p * NE + k;
            double t = D->tmin[k], sa, ca, a1, b1, argp = w + argpdot * t;
            sincosp(argp, &sa, &ca);
            pc->ax[q] = ep * ca;
            pc->ay[q] = ep * sa + tmp * (-0.5 * J3OJ2 * si);
            pc->si[q] = si; pc->ci[q] = ci;
            sincosp(mdot * t + argp + tmp * xl * ep * ca, &a1, &b1); pc->su[q] = a1; pc->cu[q] = b1;
            sincosp(TWOPI / P * p + nodedot * t, &a1, &b1); pc->sn[q] = a1; pc->cn[q] = b1;
        }
    }
}

/* Kepler + short periodics; positions in Mm */
static void emit(Planes *pc, int S, int P, int F, float X[3][NE][MAXS], int off) {
    int nq = P * NE;
    double tx[112] ALN, ty[112] ALN, tz[112] ALN;
    for (int p = 0; p < P; p++) {
        double mo = TWOPI / P / S * F * p, sm = sin(mo), cm = cos(mo);
        for (int q = p * NE; q < p * NE + NE; q++) {
            double s0 = pc->su[q], c0 = pc->cu[q];
            pc->su[q] = s0 * cm + c0 * sm;
            pc->cu[q] = c0 * cm - s0 * sm;
        }
    }
    const double am = pc->am;
    for (int j = 0; j < S; j++) {
        double sj = sin(TWOPI / S * j), cj = cos(TWOPI / S * j);
        #pragma omp simd
        for (int q = 0; q < nq; q++) {
            double ax = pc->ax[q], ay = pc->ay[q], si = pc->si[q], ci = pc->ci[q];
            double s = pc->su[q] * cj + pc->cu[q] * sj, c = pc->cu[q] * cj - pc->su[q] * sj;
            double acc = (ax * s - ay * c) / (1.0 - c * ax - s * ay), dl;
            rot(&s, &c, acc);
            dl = (ax * s - ay * c - acc) / (1.0 - c * ax - s * ay); acc += dl; rot(&s, &c, dl);
            dl = (ax * s - ay * c - acc) / (1.0 - c * ax - s * ay); acc += dl; rot(&s, &c, dl);
            dl = (ax * s - ay * c - acc) / (1.0 - c * ax - s * ay); rot(&s, &c, dl);
            double ecose = ax * c + ay * s, esine = ax * s - ay * c, el2 = ax * ax + ay * ay, pl = am * (1.0 - el2);
            double rl = am * (1.0 - ecose), betal = sqrt(1.0 - el2), tt = esine / (1.0 + betal);
            double su = am / rl * (s - ay - ax * tt), cu = am / rl * (c - ax + ay * tt);
            double s2u = 2.0 * cu * su, c2u = 1.0 - 2.0 * su * su, t1 = 0.5 * J2 / pl, t2 = t1 / pl, c2 = ci * ci;
            double mrt = (rl * (1.0 - 1.5 * t2 * betal * (3.0 * c2 - 1.0)) + 0.5 * t1 * (1.0 - c2) * c2u) * RE72 * 1e-3;
            double sn = pc->sn[q], cn = pc->cn[q], sii = si, cii = ci;
            rot(&su, &cu, -0.25 * t2 * (7.0 * c2 - 1.0) * s2u);
            rot(&sn, &cn, 1.5 * t2 * ci * s2u);
            rot(&sii, &cii, 1.5 * t2 * ci * si * c2u);
            tx[q] = mrt * (-sn * cii * su + cn * cu);
            ty[q] = mrt * (cn * cii * su + sn * cu);
            tz[q] = mrt * (sii * su);
        }
        for (int p = 0; p < P; p++)
            for (int k = 0; k < NE; k++) {
                int v = off + p * S + j;
                X[0][k][v] = (float)tx[p * NE + k];
                X[1][k][v] = (float)ty[p * NE + k];
                X[2][k][v] = (float)tz[p * NE + k];
            }
    }
}

static const float LOS2 = (float)((1.05 * 6.378137 + 3e-5) * (1.05 * 6.378137 + 3e-5));
static const float RPF = 6.378137f;

/* weights d^2/eta of all links of node u */
static inline void link_row(const float *X, const float *Y, const float *Z, const float *ie, int u, int VP, float *out) {
    float xu = X[u], yu = Y[u], zu = Z[u], ru2 = xu * xu + yu * yu + zu * zu, iu = ie[u], rl = ru2 - LOS2;
    #pragma omp simd aligned(X, Y, Z, ie, out : 64)
    for (int v = 0; v < VP; v++) {
        float dx = X[v] - xu, dy = Y[v] - yu, dz = Z[v] - zu;
        float d2 = dx * dx + dy * dy + dz * dz, du = dx * xu + dy * yu + dz * zu;
        float up = v < u ? du : -(du + d2);                /* larger index = reference of the zenith test */
        int ok = ((rl * d2 >= du * du) | (up > 2e-5f)) & (d2 > 1e-9f);
        float w = d2 * (v < u ? ie[v] : iu);
        out[v] = ok ? w : BIG;
    }
}

typedef struct {
    float *tab;
    float X[3][NE][MAXS] ALN;
    float A[NM][MAXS] ALN, A2[NM][MAXS] ALN, row[MAXS] ALN, ie[MAXS] ALN;
    float T[NM][MAXR] ALN, BM[MAXR] ALN, needy[MAXR] ALN, B[MAXS][MAXR] ALN;
    double prod[MAXR] ALN, cost[MAXR] ALN, unre[MAXR] ALN;
} Work;

static void rover_costs(const Data *D, Work *W, int N1, int N, double eta1, double eta2, int nrelax) {
    const int nr = D->nr, V = N + NM, VP = (V + 15) / 16 * 16;
    const float i1 = (float)(1e6 / eta1), i2 = (float)(1e6 / eta2), ie2 = (float)(1.0 / eta2);
    const float wlow = (float)(1e6 / (eta1 > eta2 ? eta1 : eta2));     /* shortest useful relay-relay link: 1000 km */
    float *ie = W->ie;
    for (int v = 0; v < VP; v++) ie[v] = v < N1 ? i1 : i2;
    for (int r = 0; r < nr; r++) { W->cost[r] = 0; W->unre[r] = 0; W->prod[r] = 1; }
    int vis[MAXS], need[NM];
    for (int k = 0; k < NE; k++) {
        float *X = W->X[0][k], *Y = W->X[1][k], *Z = W->X[2][k];
        for (int m = 0; m < NM; m++) { X[N + m] = D->M[0][k][m]; Y[N + m] = D->M[1][k][m]; Z[N + m] = D->M[2][k][m]; }
        for (int v = V; v < VP; v++) { X[v] = 1e-3f; Y[v] = 0; Z[v] = 0; }      /* padding: planet centre, never visible */
        for (int m = 0; m < NM; m++) { link_row(X, Y, Z, ie, N + m, VP, W->A[m]); for (int v = V; v < VP; v++) W->A[m][v] = BIG; W->A[m][N + m] = 1.0f; }
        for (int m = 0; m < NM; m++) for (int r = 0; r < nr; r++) W->T[m][r] = TINIT;
        float *BM = W->BM;
        for (int r = 0; r < nr; r++) BM[r] = BIG;
        const float *ux = D->RU[k][0], *uy = D->RU[k][1], *uz = D->RU[k][2];
        int nvis = 0;
        for (int v = 0; v < N; v++) {
            const float sx = X[v], sy = Y[v], sz = Z[v], s2 = sx * sx + sy * sy + sz * sz + RPF * RPF, iv = ie[v];
            float *B = W->B[nvis], mb = BIG;
            #pragma omp simd reduction(min : mb)
            for (int r = 0; r < nr; r++) {
                float p = sx * ux[r] + sy * uy[r] + sz * uz[r], d2 = s2 - 2.0f * RPF * p, h = p - RPF;
                h = h > 1e-6f ? h : 1e-6f;
                float q = sqrtf(d2) / h, z = q - 1.5f;                       /* q = 1/cos(zenith) */
                float e = 4.4816890703f * (1.0f + z * (1.0f + z * (0.5f + z * (1 / 6.f + z * (1 / 24.f + z * (1 / 120.f + z * (1 / 720.f)))))));
                float w = q <= 1.99999f ? d2 * e * iv : BIG;
                B[r] = w;
                mb = w < mb ? w : mb;
            }
            if (mb >= BIG) continue;
            vis[nvis++] = v;
            for (int r = 0; r < nr; r++) BM[r] = B[r] < BM[r] ? B[r] : BM[r];
            for (int m = 0; m < NM; m++) {
                const float g = W->A[m][v];
                if (g >= BIG) continue;
                float *T = W->T[m];
                for (int r = 0; r < nr; r++) { float t = g * B[r]; T[r] = t < T[r] ? t : T[r]; }
            }
        }
        for (int c = 0; c < NM; c++) for (int m = 0; m < NM; m++) {          /* motherships as last relay / direct link */
            const float g = W->A[m][N + c] * ie2, *B = D->MB[k][c];
            if (g > 1e27f) continue;
            float *T = W->T[m];
            for (int r = 0; r < nr; r++) { float t = g * B[r]; T[r] = t < T[r] ? t : T[r]; }
        }
        if (nrelax > 0) {                                                  /* longer paths, only where they can help */
            int nneed = 0;
            for (int m = 0; m < NM; m++) {
                float am = BIG, *A = W->A[m], *T = W->T[m];
                A[N + m] = BIG;
                #pragma omp simd reduction(min : am)
                for (int v = 0; v < VP; v++) am = A[v] < am ? A[v] : am;
                A[N + m] = 1.0f;
                const float g = am * wlow;
                float cnt = 0;
                if (!nneed) for (int r = 0; r < nr; r++) W->needy[r] = 0;
                for (int r = 0; r < nr; r++) { float q = T[r] > g * BM[r] ? 1.0f : 0.0f; cnt += q; W->needy[r] += q; }
                if (cnt > 0) need[nneed++] = m;
            }
            if (nneed) {
                for (int q = 0; q < nneed; q++) memcpy(W->A2[need[q]], W->A[need[q]], sizeof(float) * VP);
                for (int it = 0; it < nrelax; it++) {
                    const int full = it + 1 < nrelax, nt = full ? V : nvis + NM;
                    for (int tt = 0; tt < nt; tt++) {
                        const int u = full ? tt : (tt < nvis ? vis[tt] : N + tt - nvis);
                        if (!full) {                       /* skip relays that no unreached rover can see */
                            const float *B = tt < nvis ? W->B[tt] : D->MB[k][tt - nvis];
                            float hit = 0;
                            for (int r = 0; r < nr; r++) hit += B[r] < BIG ? W->needy[r] : 0.0f;
                            if (hit == 0) continue;
                        }
                        link_row(X, Y, Z, ie, u, VP, W->row);
                        for (int q = 0; q < nneed; q++) {
                            const float *A = W->A[need[q]], *w = W->row;
                            float g = BIG;
                            #pragma omp simd reduction(min : g)
                            for (int v = 0; v < VP; v++) { float t = A[v] * w[v]; g = t < g ? t : g; }
                            if (g < W->A2[need[q]][u]) W->A2[need[q]][u] = g;
                        }
                    }
                    if (full) for (int q = 0; q < nneed; q++) memcpy(W->A[need[q]], W->A2[need[q]], sizeof(float) * VP);
                }
                for (int q = 0; q < nneed; q++) {
                    float *T = W->T[need[q]], *A2 = W->A2[need[q]];
                    for (int tt = 0; tt < nvis; tt++) {
                        const float g = A2[vis[tt]], *B = W->B[tt];
                        if (g < BIG) for (int r = 0; r < nr; r++) { float t = g * B[r]; T[r] = t < T[r] ? t : T[r]; }
                    }
                    for (int c = 0; c < NM; c++) {
                        const float g = A2[N + c] * ie2, *B = D->MB[k][c];
                        if (g < 1e27f) for (int r = 0; r < nr; r++) { float t = g * B[r]; T[r] = t < T[r] ? t : T[r]; }
                    }
                }
            }
        }
        if (W->tab) for (int m = 0; m < NM; m++) for (int r = 0; r < nr; r++) W->tab[(k * NM + m) * nr + r] = logf(W->T[m][r]);
        for (int m = 0; m < NM; m++) {
            const float *T = W->T[m];
            for (int r = 0; r < nr; r++) { W->prod[r] *= (double)T[r] * 1e-13; W->unre[r] += T[r] > 0.9e30f ? 1.0 : 0.0; }
        }
        if (k & 1) for (int r = 0; r < nr; r++) { W->cost[r] += log(W->prod[r]); W->prod[r] = 1.0; }
    }
    const double off = NE * NM * 13.0 * log(10.0);
    for (int r = 0; r < nr; r++) W->cost[r] += off + 300.0 * W->unre[r];
}

/* exact best quadruple of mutually compatible rovers */
static double best_quad(const Data *D, const double *cost, int *out) {
    int n = D->nr, o[MAXR];
    for (int i = 0; i < n; i++) { int j = i; while (j > 0 && cost[o[j - 1]] > cost[i]) { o[j] = o[j - 1]; j--; } o[j] = i; }
    double best = 1e30;
    out[0] = out[1] = out[2] = out[3] = 0;
    for (int a = 0; a < n - 3; a++) {
        double ca = cost[o[a]];
        if (4 * ca >= best) break;
        for (int b = a + 1; b < n - 2; b++) {
            double cb = cost[o[b]];
            if (ca + 3 * cb >= best) break;
            if (!D->compat[o[a]][o[b]]) continue;
            for (int c = b + 1; c < n - 1; c++) {
                double cc = cost[o[c]];
                if (ca + cb + 2 * cc >= best) break;
                if (!(D->compat[o[a]][o[c]] & D->compat[o[b]][o[c]])) continue;
                for (int d = c + 1; d < n; d++) {
                    double cd = cost[o[d]];
                    if (ca + cb + cc + cd >= best) break;
                    if (D->compat[o[a]][o[d]] & D->compat[o[b]][o[d]] & D->compat[o[c]][o[d]]) {
                        best = ca + cb + cc + cd; out[0] = o[a]; out[1] = o[b]; out[2] = o[c]; out[3] = o[d]; break;
                    }
                }
            }
        }
    }
    return best;
}

/* smallest satellite-satellite / satellite-mothership distance (km), ignoring visibility (conservative) */
static double min_distance(Work *W, int N) {
    float best = 1e9f;
    for (int k = 0; k < NE; k++) {
        const float *X = W->X[0][k], *Y = W->X[1][k], *Z = W->X[2][k];
        for (int u = 1; u < N + NM; u++) {
            float xu = X[u], yu = Y[u], zu = Z[u];
            #pragma omp simd reduction(min : best)
            for (int v = 0; v < u; v++) {
                float dx = X[v] - xu, dy = Y[v] - yu, dz = Z[v] - zu, d2 = dx * dx + dy * dy + dz * dz;
                best = d2 < best ? d2 : best;
            }
        }
    }
    return sqrt(best) * 1000.0;
}

static int propagate(const Data *D, const double *x, Work *W, int *N1, int *N) {
    Planes pc;
    int S1 = (int)x[10], P1 = (int)x[11], F1 = (int)x[12], S2 = (int)x[13], P2 = (int)x[14], F2 = (int)x[15];
    *N1 = S1 * P1; *N = *N1 + S2 * P2;
    planes_near(D, x[0], x[1], x[2], x[3], P1, &pc);
    emit(&pc, S1, P1, F1, W->X, 0);
    if (!planes_deep(D, x[5], x[6], x[7], x[8], P2, &pc)) return 0;
    emit(&pc, S2, P2, F2, W->X, *N1);
    return 1;
}

/* J1[i], dmin[i] (only if want_dmin), quad[4*i..] for n designs */
void eval_batch(const Data *D, int n, const double *x, int nrelax, int want_dmin, double *J1, double *dmin, int *quad, int nthreads) {
    #pragma omp parallel num_threads(nthreads)
    {
        Work *W = (Work *)aligned_alloc(64, (sizeof(Work) + 63) / 64 * 64);
        W->tab = 0;
        #pragma omp for schedule(dynamic, 8)
        for (int i = 0; i < n; i++) {
            int N1, N;
            if (!propagate(D, x + 16 * i, W, &N1, &N)) { J1[i] = 99.0; dmin[i] = 0.0; continue; }
            rover_costs(D, W, N1, N, x[16 * i + 4], x[16 * i + 9], nrelax);
            J1[i] = best_quad(D, W->cost, quad + 4 * i) / (4.0 * NM * NE * 34.0);
            dmin[i] = want_dmin ? min_distance(W, N) : 1e9;
        }
        free(W);
    }
}

void eval_costs(const Data *D, const double *x, int nrelax, double *cost, float *pos, float *tab) {
    Work *W = (Work *)aligned_alloc(64, (sizeof(Work) + 63) / 64 * 64);
    W->tab = tab;
    int N1, N;
    propagate(D, x, W, &N1, &N);
    rover_costs(D, W, N1, N, x[4], x[9], nrelax);
    memcpy(cost, W->cost, sizeof(double) * D->nr);
    for (int c = 0; c < 3; c++) for (int k = 0; k < NE; k++) for (int v = 0; v < N; v++) pos[(v * NE + k) * 3 + c] = W->X[c][k][v];
    free(W);
}
/* exact J1 for given rover quadruples only (much cheaper: few satellites matter) */
void eval_fixed(const Data *D, int n, const double *x, const int *quad, int nrelax, double *J1, int nthreads) {
    #pragma omp parallel num_threads(nthreads)
    {
        Work *W = (Work *)aligned_alloc(64, (sizeof(Work) + 63) / 64 * 64);
        W->tab = 0;
        Data *S = (Data *)malloc(sizeof(Data));
        memcpy(S, D, sizeof(Data));
        S->nr = 16;
        #pragma omp for schedule(dynamic, 8)
        for (int i = 0; i < n; i++) {
            int N1, N;
            if (!propagate(D, x + 16 * i, W, &N1, &N)) { J1[i] = 99.0; continue; }
            for (int k = 0; k < NE; k++) {
                for (int r = 0; r < 16; r++) { const int q = quad[4 * i + (r & 3)]; for (int c = 0; c < 3; c++) S->RU[k][c][r] = D->RU[k][c][q]; }
                for (int m = 0; m < NM; m++) for (int r = 0; r < 16; r++) S->MB[k][m][r] = D->MB[k][m][quad[4 * i + (r & 3)]];
            }
            rover_costs(S, W, N1, N, x[16 * i + 4], x[16 * i + 9], nrelax);
            J1[i] = (W->cost[0] + W->cost[1] + W->cost[2] + W->cost[3]) / (4.0 * NM * NE * 34.0);
        }
        free(W); free(S);
    }
}
void dmin_batch(const Data *D, int n, const double *x, double *dmin, int nthreads) {
    #pragma omp parallel num_threads(nthreads)
    {
        Work *W = (Work *)aligned_alloc(64, (sizeof(Work) + 63) / 64 * 64);
        W->tab = 0;
        #pragma omp for schedule(dynamic, 8)
        for (int i = 0; i < n; i++) {
            int N1, N;
            if (!propagate(D, x + 16 * i, W, &N1, &N)) { dmin[i] = 0.0; continue; }
            for (int k = 0; k < NE; k++) for (int m = 0; m < NM; m++) for (int c = 0; c < 3; c++) W->X[c][k][N + m] = D->M[c][k][m];
            dmin[i] = min_distance(W, N);
        }
        free(W);
    }
}
/* ---------- "half" tables: log path costs through ONE constellation (two-link paths), used for
 * block-coordinate screening: J1(W1,W2) ~ sum_{epoch,mothership} min(L1, L2) per rover ---------- */
#define TROWS 70                 /* NE * NM rows */
static inline void vlogf(float *x, int n) {           /* natural log, ~1e-6 abs. accuracy */
    int ib[MAXR] ALN, e[MAXR] ALN;
    float mb[MAXR] ALN;
    memcpy(ib, x, sizeof(float) * n);
    for (int j = 0; j < n; j++) { e[j] = (ib[j] - 0x3f3504f3) >> 23; ib[j] -= e[j] * (1 << 23); }
    memcpy(mb, ib, sizeof(float) * n);
    for (int j = 0; j < n; j++) {
        float m = mb[j] - 1.0f, z = m / (2.0f + m), w = z * z;
        x[j] = (float)e[j] * 0.69314718056f + 2.0f * z * (1.0f + w * (1 / 3.f + w * (0.2f + w * (1 / 7.f + w * (1 / 9.f)))));
    }
}
static int half_table(const Data *D, const double *y, int deep, float eta, float X[3][NE][MAXS], float *L) {
    const int nr = D->nr, S = (int)y[4], P = (int)y[5], F = (int)y[6], N = S * P;
    Planes pc;
    if (deep) { if (!planes_deep(D, y[0], y[1], y[2], y[3], P, &pc)) return 0; }
    else planes_near(D, y[0], y[1], y[2], y[3], P, &pc);
    emit(&pc, S, P, F, X, 0);
    const float iv = 1e6f / eta, ie2 = 1.0f / eta;
    float B[MAXR] ALN, g[16] ALN;
    for (int k = 0; k < NE; k++) {
        float *T = L + k * NM * nr;
        const float *MX = D->M[0][k], *MY = D->M[1][k], *MZ = D->M[2][k];
        for (int q = 0; q < NM * nr; q++) T[q] = TINIT;
        if (deep) {                                    /* direct links and links relayed by another mothership (eta2) */
            for (int m = 0; m < NM; m++) for (int c = 0; c < NM; c++) {
                float w = 1.0f;
                if (m != c) {
                    float dx = MX[c] - MX[m], dy = MY[c] - MY[m], dz = MZ[c] - MZ[m], d2 = dx * dx + dy * dy + dz * dz;
                    float du = dx * MX[m] + dy * MY[m] + dz * MZ[m], r2 = MX[m] * MX[m] + MY[m] * MY[m] + MZ[m] * MZ[m];
                    float up = c < m ? du : -(du + d2);
                    if (!((r2 - LOS2) * d2 >= du * du || up > 2e-5f)) continue;
                    w = d2 * iv;
                }
                w *= ie2;
                const float *Mr = D->MB[k][c];
                for (int r = 0; r < nr; r++) { float t = w * Mr[r]; T[m * nr + r] = t < T[m * nr + r] ? t : T[m * nr + r]; }
            }
        }
        const float *ux = D->RU[k][0], *uy = D->RU[k][1], *uz = D->RU[k][2];
        for (int v = 0; v < N; v++) {
            const float sx = X[0][k][v], sy = X[1][k][v], sz = X[2][k][v], s2 = sx * sx + sy * sy + sz * sz + RPF * RPF;
            float mb = BIG;
            #pragma omp simd reduction(min : mb)
            for (int r = 0; r < nr; r++) {
                float p = sx * ux[r] + sy * uy[r] + sz * uz[r], d2 = s2 - 2.0f * RPF * p, h = p - RPF;
                h = h > 1e-6f ? h : 1e-6f;
                float q = sqrtf(d2) / h, z = q - 1.5f;
                float e = 4.4816890703f * (1.0f + z * (1.0f + z * (0.5f + z * (1 / 6.f + z * (1 / 24.f + z * (1 / 120.f + z * (1 / 720.f)))))));
                float w = q <= 1.99999f ? d2 * e * iv : BIG;
                B[r] = w;
                mb = w < mb ? w : mb;
            }
            if (mb >= BIG) continue;
            #pragma omp simd
            for (int m = 0; m < 16; m++) {
                float dx = sx - MX[m], dy = sy - MY[m], dz = sz - MZ[m], d2 = dx * dx + dy * dy + dz * dz;
                float du = dx * MX[m] + dy * MY[m] + dz * MZ[m], r2 = MX[m] * MX[m] + MY[m] * MY[m] + MZ[m] * MZ[m];
                int ok = ((r2 - LOS2) * d2 >= du * du) | (du > 2e-5f);
                g[m] = ok ? d2 * iv : BIG;
            }
            for (int m = 0; m < NM; m++) {
                if (g[m] >= BIG) continue;
                float *Tm = T + m * nr;
                const float gm = g[m];
                for (int r = 0; r < nr; r++) { float t = gm * B[r]; Tm[r] = t < Tm[r] ? t : Tm[r]; }
            }
        }
        for (int m = 0; m < NM; m++) vlogf(T + m * nr, nr);
        for (int m = 0; m < NM; m++) for (int r = 0; r < nr; r++) T[m * nr + r] = T[m * nr + r] > 69.0f ? D->un[k][m][r] : T[m * nr + r];
    }
    return 1;
}
/* costs are stored as unsigned 16-bit integers in units of 1/16: 70 * 36 * 16 < 65536 */
static inline void quantise(const float *L, unsigned short *Q, int n) {
    for (int q = 0; q < n; q++) Q[q] = (unsigned short)(int)(L[q] * 16.0f + 0.5f);
}
void half_tables(const Data *D, int n, const double *y, int deep, double eta, unsigned short *Q, int nthreads) {
    #pragma omp parallel num_threads(nthreads)
    {
        float(*X)[NE][MAXS] = aligned_alloc(64, sizeof(float) * 3 * NE * MAXS);
        float *L = aligned_alloc(64, sizeof(float) * TROWS * MAXR);
        const int sz = TROWS * D->nr;
        #pragma omp for schedule(dynamic, 16)
        for (int i = 0; i < n; i++) {
            if (!half_table(D, y + 7 * i, deep, (float)eta, X, L)) for (int q = 0; q < sz; q++) L[q] = 40.0f;
            quantise(L, Q + (size_t)i * sz, sz);
        }
        free(X); free(L);
    }
}
/* screen n candidate halves against nb stored partner halves.
 * thr[b*141 + Ntot]: J1 that has to be beaten; hits (cand, base) + approximate J1 are returned. */
int screen(const Data *D, int n, const double *y, int deep, double eta, int nb, const unsigned short *LB, const int *Nb,
           const double *thr, int maxhits, int *hits, double *hj, int *hq, int nthreads) {
    const int nr = D->nr;
    int nh = 0;
    #pragma omp parallel num_threads(nthreads)
    {
        float(*X)[NE][MAXS] = aligned_alloc(64, sizeof(float) * 3 * NE * MAXS);
        float *L = aligned_alloc(64, sizeof(float) * TROWS * MAXR);
        unsigned short *Q = aligned_alloc(64, sizeof(short) * TROWS * 128);
        double cost[MAXR];
        #pragma omp for schedule(dynamic, 64)
        for (int i = 0; i < n; i++) {
            int N = (int)(y[7 * i + 4] * y[7 * i + 5]);
            if (!half_table(D, y + 7 * i, deep, (float)eta, X, L)) continue;
            quantise(L, Q, TROWS * nr);
            for (int b = 0; b < nb; b++) {
                int nt = N + Nb[b];
                if (nt > 140) continue;
                const double th = thr[b * 141 + nt] * (4.0 * NM * NE * 34.0);
                const unsigned short *B = LB + (size_t)b * TROWS * nr;
                unsigned short sum[MAXR + 16] ALN;
                int mn = 1 << 30;
                for (int r0 = 0; r0 < nr; r0 += 32) {
                    unsigned short a0[32] ALN = {0}, a1[32] ALN = {0};
                    for (int q = 0; q < TROWS; q += 2) {
                        const unsigned short *l = Q + q * nr + r0, *c = B + q * nr + r0;
                        for (int r = 0; r < 32; r++) a0[r] += l[r] < c[r] ? l[r] : c[r];
                        for (int r = 0; r < 32; r++) a1[r] += l[nr + r] < c[nr + r] ? l[nr + r] : c[nr + r];
                    }
                    for (int r = 0; r < 32; r++) sum[r0 + r] = a0[r] + a1[r];
                }
                #pragma omp simd reduction(min : mn)
                for (int r = 0; r < nr; r++) mn = sum[r] < mn ? sum[r] : mn;
                const int lim = (int)(th * 16.0) + 1 - 3 * mn;    /* four rovers below this are needed */
                int cnt = 0;
                for (int r = 0; r < nr; r++) cnt += sum[r] < lim;
                if (cnt < 4) continue;
                for (int r = 0; r < nr; r++) cost[r] = sum[r] * 0.0625;
                int quad[4];
                double best = best_quad(D, cost, quad);
                if (best < th) {
                    int at;
                    #pragma omp atomic capture
                    at = nh++;
                    if (at < maxhits) { hits[2 * at] = i; hits[2 * at + 1] = b; for (int c = 0; c < 4; c++) hq[4 * at + c] = quad[c]; hj[at] = best / (4.0 * NM * NE * 34.0); }
                }
            }
        }
        free(X); free(L); free(Q);
    }
    return nh < maxhits ? nh : maxhits;
}
int data_size(void) { return (int)sizeof(Data); }
