// SA engine v3 for SpOC-3 Interferometric Mission (orbital Golomb arrays).
// Same model/moves as v2, faster incremental evaluation:
//  * a 2-D cell (a,b) is encoded as e = a*2G + b, so the canonical (half-plane)
//    difference of two cells is simply |e_i - e_j| (no branches/negations);
//  * a rejected move is undone from the stored difference indices (no recomputation).
// Optional cyclic re-annealing: the schedule T0 -> T1 is repeated NCYC times,
// each cycle restarting from the best solution found so far (cycle 1 from init).
//
// Usage: sa3 <config> <init_or_-> <out_best> <trace_csv> <seed> <seconds> <T0> <T1> <lam> [ncycles] [cycleT0]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <time.h>

#define MAXN 64
#define MAXC (2 * 32 * 32 + 64)

static int N, G, G2;
static double L[3][3][6];
static double Qinv[3][6][6];
static const int PJ[3] = {0, 0, 1}, PK[3] = {1, 2, 2};
static const int PA[3] = {0, 0, 1}, PB[3] = {1, 2, 2};
static double lo[6], hi[6];
static int NDIR; static double DIR[2048][6];
static double PRAND = 0.03, PPAIR2 = 0.30, PPAIR1 = 0.30, PDIR = 0.37;

static double S[MAXN][6];
static int inG[3][MAXN];
static int CODE[3][MAXN][3];   // per epoch, satellite, plane: 2-D cell code
static int cnt[3][3][MAXC];
static int D[3][3];
static int nin[3];

// ---------------- RNG (xoshiro256**) ----------------
static uint64_t rs[4];
static inline uint64_t rotl(const uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rnext(void) {
    const uint64_t r = rotl(rs[1] * 5, 7) * 9, t = rs[1] << 17;
    rs[2] ^= rs[0]; rs[3] ^= rs[1]; rs[1] ^= rs[2]; rs[0] ^= rs[3]; rs[2] ^= t; rs[3] = rotl(rs[3], 45);
    return r;
}
static inline double urand(void) { return (rnext() >> 11) * 0x1.0p-53; }
static inline int irand(int n) { return (int)(urand() * n); }
static double gauss(void) {
    double u1 = urand(), u2 = urand();
    if (u1 < 1e-300) u1 = 1e-300;
    return sqrt(-2 * log(u1)) * cos(6.283185307179586 * u2);
}
static void seed_rng(uint64_t s) {
    for (int i = 0; i < 4; i++) { s += 0x9E3779B97F4A7C15ULL; uint64_t z = s; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL; rs[i] = z ^ (z >> 31); }
}
static double now_s(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

// ---------------- geometry ----------------
static inline void positions(const double *s, int k, double *p) {
    for (int r = 0; r < 3; r++) { double v = 0; for (int j = 0; j < 6; j++) v += L[k][r][j] * s[j]; p[r] = v; }
}
// official rule: keep if max<1 and min>-1 ; cell = (int)((p*G)/2 + G/2)
static inline int codes_of(const double *s, int k, int *code) {
    double p[3]; int c[3]; positions(s, k, p);
    for (int r = 0; r < 3; r++) if (!(p[r] < 1.0) || !(p[r] > -1.0)) return 0;
    for (int r = 0; r < 3; r++) c[r] = (int)(p[r] * G / 2.0 + (G / 2));
    for (int pl = 0; pl < 3; pl++) code[pl] = c[PA[pl]] * G2 + c[PB[pl]];
    return 1;
}
static int remidx[3][3][MAXN], addidx[3][3][MAXN], nrem[3], nadd[3];
// remove satellite i (with codes oc) from epoch k, recording indices
static inline void rem_rec(int k, int i, const int *oc) {
    int n = 0;
    for (int j = 0; j < N; j++) {
        if (j == i || !inG[k][j]) continue;
        for (int pl = 0; pl < 3; pl++) {
            int d = abs(oc[pl] - CODE[k][j][pl]);
            remidx[k][pl][n] = d;
            if (d && --cnt[k][pl][d] == 0) D[k][pl]--;
        }
        n++;
    }
    nrem[k] = n; nin[k]--;
}
static inline void add_rec(int k, int i, const int *nc) {
    int n = 0;
    for (int j = 0; j < N; j++) {
        if (j == i || !inG[k][j]) continue;
        for (int pl = 0; pl < 3; pl++) {
            int d = abs(nc[pl] - CODE[k][j][pl]);
            addidx[k][pl][n] = d;
            if (d && cnt[k][pl][d]++ == 0) D[k][pl]++;
        }
        n++;
    }
    nadd[k] = n; nin[k]++;
}
static inline int epoch_score(int k) {
    if (nin[k] <= 0) return 0;
    return 2 * (D[k][0] + D[k][1] + D[k][2]) + 3;
}
static double LAM;
static inline double objective(int *mn) {
    int s0 = epoch_score(0), s1 = epoch_score(1), s2 = epoch_score(2);
    int m = s0 < s1 ? s0 : s1; if (s2 < m) m = s2;
    *mn = m;
    if (LAM >= 0) return m + LAM * (s0 + s1 + s2);
    double tau = -LAM;
    return m - tau * log(exp(-(s0 - m) / tau) + exp(-(s1 - m) / tau) + exp(-(s2 - m) / tau));
}
static void rebuild(void) {
    memset(cnt, 0, sizeof(cnt)); memset(D, 0, sizeof(D)); memset(nin, 0, sizeof(nin));
    for (int k = 0; k < 3; k++) {
        int tin[MAXN];
        for (int i = 0; i < N; i++) { tin[i] = codes_of(S[i], k, CODE[k][i]); inG[k][i] = 0; }
        for (int i = 0; i < N; i++) if (tin[i]) { add_rec(k, i, CODE[k][i]); inG[k][i] = 1; }
    }
}
static inline int in_bounds(const double *s) {
    for (int j = 0; j < 6; j++) if (!(s[j] > lo[j] && s[j] < hi[j])) return 0;
    return 1;
}
static inline void pair_coords(const double *s, int pr, double *q) { positions(s, PJ[pr], q); positions(s, PK[pr], q + 3); }
static inline void from_pair(const double *q, int pr, double *s) {
    for (int a = 0; a < 6; a++) { double v = 0; for (int b = 0; b < 6; b++) v += Qinv[pr][a][b] * q[b]; s[a] = v; }
}
static void random_state(double *s) {
    for (int tries = 0; tries < 1000; tries++) {
        int pr = irand(3); double q[6];
        for (int a = 0; a < 6; a++) q[a] = (2 * urand() - 1) * 0.98;
        from_pair(q, pr, s);
        if (in_bounds(s)) return;
    }
    for (int a = 0; a < 6; a++) s[a] = 0.5 * (lo[a] + hi[a]) + 1e-3 * gauss();
}
static double CELLW;
static void propose(const double *s, double *ns) {
    double u = urand();
    if (u < PRAND) { random_state(ns); return; }
    u -= PRAND;
    if (u < PDIR) {
        const double *d = DIR[irand(NDIR)];
        double step = CELLW * (urand() < 0.7 ? (0.5 + urand()) : exp(log(0.1) + urand() * (log(4.0) - log(0.1))));
        if (urand() < 0.5) step = -step;
        for (int a = 0; a < 6; a++) ns[a] = s[a] + step * d[a];
        return;
    }
    u -= PDIR;
    int pr = irand(3); double q[6]; pair_coords(s, pr, q);
    double sc = CELLW * exp(log(0.25) + urand() * (log(6.0) - log(0.25)));
    if (u < PPAIR2) { for (int a = 0; a < 6; a++) q[a] += sc * gauss(); }
    else { int h = irand(2) * 3; for (int a = 0; a < 3; a++) q[h + a] += sc * gauss(); }
    from_pair(q, pr, ns);
}

int main(int argc, char **argv) {
    if (argc < 10) { fprintf(stderr, "usage\n"); return 1; }
    FILE *f = fopen(argv[1], "r");
    if (!f || fscanf(f, "%d %d", &N, &G) != 2) return 2;
    G2 = 2 * G; CELLW = 2.0 / G;
    for (int k = 0; k < 3; k++) for (int r = 0; r < 3; r++) for (int j = 0; j < 6; j++) if (fscanf(f, "%lf", &L[k][r][j]) != 1) return 3;
    for (int p = 0; p < 3; p++) for (int a = 0; a < 6; a++) for (int b = 0; b < 6; b++) if (fscanf(f, "%lf", &Qinv[p][a][b]) != 1) return 4;
    for (int j = 0; j < 6; j++) if (fscanf(f, "%lf", &lo[j]) != 1) return 5;
    for (int j = 0; j < 6; j++) if (fscanf(f, "%lf", &hi[j]) != 1) return 6;
    if (fscanf(f, "%d", &NDIR) != 1) NDIR = 0;
    for (int d = 0; d < NDIR; d++) for (int j = 0; j < 6; j++) if (fscanf(f, "%lf", &DIR[d][j]) != 1) return 8;
    fclose(f);
    if (getenv("SA_PROBS")) sscanf(getenv("SA_PROBS"), "%lf,%lf,%lf,%lf", &PRAND, &PPAIR2, &PPAIR1, &PDIR);
    if (NDIR == 0) PDIR = 0;
    { double z = PRAND + PPAIR2 + PPAIR1 + PDIR; PRAND /= z; PPAIR2 /= z; PPAIR1 /= z; PDIR /= z; }
    uint64_t seed = strtoull(argv[5], 0, 10); seed_rng(seed);
    double secs = atof(argv[6]), T0 = atof(argv[7]), T1 = atof(argv[8]); LAM = atof(argv[9]);
    int ncyc = argc > 10 ? atoi(argv[10]) : 1; if (ncyc < 1) ncyc = 1;
    double cycT0 = argc > 11 ? atof(argv[11]) : T0;
    if (strcmp(argv[2], "-") != 0) {
        FILE *fi = fopen(argv[2], "r");
        for (int i = 0; i < N; i++) for (int j = 0; j < 6; j++) if (fscanf(fi, "%lf", &S[i][j]) != 1) return 7;
        fclose(fi);
    } else {
        for (int i = 0; i < N; i++) random_state(S[i]);
    }
    rebuild();
    int curmin; double cur = objective(&curmin);
    int bestmin = curmin; static double bestS[MAXN][6]; memcpy(bestS, S, sizeof(S));
    FILE *tr = fopen(argv[4], "w");
    fprintf(tr, "eval,elapsed_s,temperature,current_min,best_min,event,state\n");
    fprintf(tr, "0,0.000,%.5f,%d,%d,init,", T0, curmin, bestmin);
    for (int c = 0; c < 6; c++) for (int a = 0; a < N; a++) fprintf(tr, "%s%.17g", (c || a) ? " " : "", S[a][c]);
    fprintf(tr, "\n");
    double t0 = now_s(), T = T0, el = 0, lastlogt = 0;
    uint64_t it = 0, acc = 0;
    int cyc = 0;
    double cyclen = secs / ncyc;
    int newin[3], newcode[3][3], oldin[3], oldcode[3][3], oldD[3][3];
    for (;;) {
        it++;
        if ((it & 1023) == 0) {
            el = now_s() - t0;
            if (el >= secs) break;
            int c = (int)(el / cyclen); if (c >= ncyc) c = ncyc - 1;
            if (c != cyc) {  // new cycle: restart from best
                cyc = c; memcpy(S, bestS, sizeof(S)); rebuild(); cur = objective(&curmin);
                fprintf(tr, "%llu,%.3f,%.5f,%d,%d,cycle_restart,\n", (unsigned long long)it, el, cycT0, curmin, bestmin);
            }
            double ta = cyc == 0 ? T0 : cycT0;
            T = ta * pow(T1 / ta, (el - cyc * cyclen) / cyclen);
            if (el - lastlogt > 2.0) {
                fprintf(tr, "%llu,%.3f,%.5f,%d,%d,sample,\n", (unsigned long long)it, el, T, curmin, bestmin);
                lastlogt = el;
            }
        }
        int i = irand(N);
        double ns[6]; propose(S[i], ns);
        if (!in_bounds(ns)) continue;
        int changed = 0;
        for (int k = 0; k < 3; k++) {
            newin[k] = codes_of(ns, k, newcode[k]);
            oldin[k] = inG[k][i];
            if (newin[k] != oldin[k] || (newin[k] && (newcode[k][0] != CODE[k][i][0] || newcode[k][1] != CODE[k][i][1] || newcode[k][2] != CODE[k][i][2]))) changed |= 1 << k;
        }
        if (!changed) { memcpy(S[i], ns, sizeof(ns)); continue; }
        for (int k = 0; k < 3; k++) if (changed >> k & 1) {
            memcpy(oldD[k], D[k], sizeof(oldD[k]));
            memcpy(oldcode[k], CODE[k][i], sizeof(oldcode[k]));
            nrem[k] = nadd[k] = -1;
            if (oldin[k]) rem_rec(k, i, oldcode[k]);
            if (newin[k]) add_rec(k, i, newcode[k]);
            inG[k][i] = newin[k]; memcpy(CODE[k][i], newcode[k], sizeof(newcode[k]));
        }
        int nmin; double nv = objective(&nmin);
        if (nv >= cur || urand() < exp((nv - cur) / T)) {
            memcpy(S[i], ns, sizeof(ns)); cur = nv; curmin = nmin; acc++;
            if (curmin > bestmin) {
                bestmin = curmin; memcpy(bestS, S, sizeof(S));
                el = now_s() - t0;
                fprintf(tr, "%llu,%.3f,%.5f,%d,%d,new_best,", (unsigned long long)it, el, T, curmin, bestmin);
                for (int c = 0; c < 6; c++) for (int a = 0; a < N; a++) fprintf(tr, "%s%.17g", (c || a) ? " " : "", S[a][c]);
                fprintf(tr, "\n");
            }
        } else {  // undo from recorded indices
            for (int k = 0; k < 3; k++) if (changed >> k & 1) {
                for (int pl = 0; pl < 3; pl++) {
                    int *c = cnt[k][pl];
                    for (int t = 0; t < nadd[k]; t++) c[addidx[k][pl][t]]--;
                    for (int t = 0; t < nrem[k]; t++) c[remidx[k][pl][t]]++;
                }
                if (oldin[k]) nin[k]++;
                if (newin[k]) nin[k]--;
                memcpy(D[k], oldD[k], sizeof(oldD[k]));
                inG[k][i] = oldin[k]; memcpy(CODE[k][i], oldcode[k], sizeof(oldcode[k]));
            }
        }
    }
    el = now_s() - t0;
    fprintf(tr, "%llu,%.3f,%.5f,%d,%d,end,\n", (unsigned long long)it, el, T, curmin, bestmin);
    fclose(tr);
    FILE *fo = fopen(argv[3], "w");
    for (int i = 0; i < N; i++) { for (int j = 0; j < 6; j++) fprintf(fo, "%.17g ", bestS[i][j]); fprintf(fo, "\n"); }
    fclose(fo);
    fprintf(stderr, "seed %llu iters %llu acc %llu best_min %d (%.6f) time %.1f\n", (unsigned long long)seed, (unsigned long long)it, (unsigned long long)acc, bestmin, bestmin / (double)((2 * G - 1) * (2 * G - 1)), el);
    printf("%d\n", bestmin);
    return 0;
}
