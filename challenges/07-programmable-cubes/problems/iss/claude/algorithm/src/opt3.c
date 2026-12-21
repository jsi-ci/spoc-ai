// SpOC-3 Programmable Cubes optimizer driver.
// Randomized greedy construction (pl.h) + large-neighbourhood search (keep a random prefix of the
// incumbent, re-plan the remainder with new random parameters/seed). Every evaluated complete
// chromosome is logged to CSV; each candidate is truncated at its best-scoring prefix.
//
// usage: opt problem.txt Lmax seconds seed log.csv best_out.txt t_origin [p_lns] [init_best.txt]
#include "pl.h"
#include <sys/time.h>

static double now(void) { struct timeval tv; gettimeofday(&tv, 0); return tv.tv_sec + tv.tv_usec * 1e-6; }
static double score_of(int N, int C0, int corr, int L, int Lmax) {
    double F0 = 0.9 * C0 / N + 0.1;
    double F = 0.9 * corr / N + 0.1 * (1.0 - (double)L / Lmax);
    return -(F - F0) / (1 - F0);
}
static uint64_t fnv(const int *c, const int *m, int n) {
    uint64_t h = 1469598103934665603ULL;
    for (int i = 0; i < n; i++) { h ^= (uint64_t)(c[i] * 8 + m[i]); h *= 1099511628211ULL; }
    return h;
}

int main(int argc, char **argv) {
    Problem *P = load_problem(argv[1], 6);
    int Lmax = atoi(argv[2]); double tlim = atof(argv[3]); uint64_t seed0 = strtoull(argv[4], 0, 10);
    const char *logfn = argv[5], *bestfn = argv[6];
    double t_origin = atof(argv[7]);
    double p_lns = argc > 8 ? atof(argv[8]) : 0.7;
    double cut_bias = argc > 11 ? atof(argv[11]) : 0;
    if (argc > 12) no_force = atoi(argv[12]);
    int C0 = count_correct(P);
    Ctx *C = ctx_new(P, Lmax);
    recov_cap = argc > 10 ? atoi(argv[10]) : (P->N < 300 ? 80 : (P->N < 1000 ? 400 : 600));
    int *best_c = malloc(sizeof(int) * Lmax), *best_m = malloc(sizeof(int) * Lmax); int best_n = 0; double best_sc = 1e9; int best_corr = C0;
    // optional initial incumbent
    if (argc > 9) {
        FILE *f = fopen(argv[9], "r");
        if (f) { int c, m; while (fscanf(f, "%d", &c) == 1 && c >= 0) { if (fscanf(f, "%d", &m) != 1) break; best_c[best_n] = c; best_m[best_n] = m; best_n++; } fclose(f);
            reset_state(P); for (int i = 0; i < best_n; i++) apply_cmd(P, best_c[i], best_m[i]);
            best_corr = count_correct(P); best_sc = score_of(P->N, C0, best_corr, best_n, Lmax);
            fprintf(stderr, "loaded incumbent: moves %d corr %d score %.6f\n", best_n, best_corr, best_sc); }
    }
    FILE *lg = fopen(logfn, "a");
    uint64_t prng = seed0 * 0x9E3779B97F4A7C15ULL + 99991;
    double t0 = now(); long it = 0;
    static int corr_at[200001];
    while (now() - t0 < tlim) {
        Params pr;
        pr.w_nbr = rng_unif(&prng) * 0.6;
        pr.slack = rng_next(&prng) % 4;
        pr.temp = rng_unif(&prng) < 0.3 ? 0 : rng_unif(&prng) * 1.0;
        pr.w_unlock = rng_unif(&prng) * 1.5;
        pr.w_far = (rng_unif(&prng) - 0.5) * 0.4;
        pr.check_trap = 2;
        pr.park_depth = 12;
        pr.lam = rng_unif(&prng) < 0.4 ? 0 : rng_unif(&prng) * 1.2;
        pr.alpha = 0.4 + 0.6 * rng_unif(&prng);
        pr.reassign = P->N > 300 ? 10 : 1;
        pr.window = rng_next(&prng) % 6;
        use_entry = rng_unif(&prng) < 0.5;
        uint64_t s = rng_next(&prng);
        int mode = 0, cut = 0;
        reset_state(P); C->nm = 0; C->fail = 0; C->recov = 0; C->forced = 0; C->rng = s;
        for (int i = 0; i < P->N; i++) C->est[i] = 0;
        if (best_n > 0 && rng_unif(&prng) < p_lns) {   // LNS: replay a random prefix of the incumbent
            mode = 1;
            { double u = rng_unif(&prng); if (cut_bias > 0 && rng_unif(&prng) < 0.6) u = pow(u, 1.0 / (1.0 + cut_bias)); cut = (int)(u * best_n); }
            for (int i = 0; i < cut; i++) { apply_cmd(P, best_c[i], best_m[i]); C->mv_c[i] = best_c[i]; C->mv_m[i] = best_m[i]; }
            C->nm = cut;
        }
        st_clear = st_dagoff = st_prerec = 0; st_first_dagoff = -1;
        int ok = run_greedy(C, &pr);
        // best prefix truncation
        reset_state(P);
        double bsc = 0; int bL = 0, bcorr = C0;   // empty chromosome scores 0
        int corr = C0;
        for (int i = 0; i < C->nm; i++) {
            int c = C->mv_c[i];
            int was = P->tgt[P->pos[c]] == P->type[c];
            apply_cmd(P, c, C->mv_m[i]);
            int is = P->tgt[P->pos[c]] == P->type[c];
            corr += is - was;
            double sc = score_of(P->N, C0, corr, i + 1, Lmax);
            if (sc < bsc) { bsc = sc; bL = i + 1; bcorr = corr; }
        }
        it++;
        uint64_t h = fnv(C->mv_c, C->mv_m, bL);
        fprintf(lg, "%.3f,%s,%llu,%d,%.4f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%d,%d,%d,%d,%d,%d,%016llx,%.8f\n", now() - t_origin, mode ? "lns" : "restart",
                (unsigned long long)s, cut, pr.w_nbr, pr.slack, pr.temp, pr.w_unlock, pr.w_far, pr.lam, pr.alpha, pr.window, use_entry,
                ok, C->recov, C->nm, bL, bcorr, (unsigned long long)h, bsc);
        fflush(lg);
        if (bsc < best_sc - 1e-12 || (bsc <= best_sc + 1e-12 && bL < best_n)) {
            int improved = bsc < best_sc - 1e-12;
            best_sc = bsc; best_n = bL; best_corr = bcorr;
            memcpy(best_c, C->mv_c, sizeof(int) * bL); memcpy(best_m, C->mv_m, sizeof(int) * bL);
            FILE *f = fopen(bestfn, "w");
            for (int i = 0; i < best_n; i++) fprintf(f, "%d %d ", best_c[i], best_m[i]);
            fprintf(f, "-1\n"); fclose(f);
            if (improved) fprintf(stderr, "[%.0fs] it %ld %s cut %d: moves %d correct %d/%d score %.6f\n", now() - t0, it, mode ? "lns" : "restart", cut, best_n, best_corr, P->N, best_sc);
        }
    }
    fprintf(stderr, "done %ld evaluations; best moves %d correct %d score %.6f\n", it, best_n, best_corr, best_sc);
    fclose(lg);
    return 0;
}
