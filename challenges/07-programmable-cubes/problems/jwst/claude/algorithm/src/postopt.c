// Post-optimization of a solution: merge separated macros of the same cube into one shortest path,
// re-plan each macro as a shortest path, and drop no-op moves; every candidate is validated by
// full re-simulation (all moves legal, correct count not decreased).
// usage: postopt problem.txt solution.txt out.txt Lmax
#include "plan.h"
#include <time.h>

static Problem *P; static BFS *B;
static int simulate(const int *c, const int *m, int n, int *illegal) {
    reset_state(P); int bad = 0;
    for (int i = 0; i < n; i++) if (!apply_cmd(P, c[i], m[i])) bad++;
    if (illegal) *illegal = bad;
    return count_correct(P);
}
int main(int argc, char **argv) {
    P = load_problem(argv[1], 6); B = bfs_new(P);
    int Lmax = atoi(argv[4]);
    int *c = malloc(sizeof(int) * Lmax), *m = malloc(sizeof(int) * Lmax), n = 0;
    FILE *f = fopen(argv[2], "r"); int a, b;
    while (fscanf(f, "%d", &a) == 1 && a >= 0) { if (fscanf(f, "%d", &b) != 1) break; c[n] = a; m[n] = b; n++; }
    fclose(f);
    int ill; int corr0 = simulate(c, m, n, &ill);
    fprintf(stderr, "input: moves %d correct %d illegal %d\n", n, corr0, ill);
    int *nc = malloc(sizeof(int) * Lmax), *nmv = malloc(sizeof(int) * Lmax);
    int improved = 1, rounds = 0;
    while (improved && rounds < 20) {
        improved = 0; rounds++;
        // 0) drop illegal / no-op moves
        { int k = 0; reset_state(P); for (int i = 0; i < n; i++) if (apply_cmd(P, c[i], m[i])) { c[k] = c[i]; m[k] = m[i]; k++; } if (k < n) { n = k; improved = 1; } }
        // macro boundaries
        int *ms = malloc(sizeof(int) * (n + 1)), nmac = 0;
        for (int i = 0; i < n; i++) if (i == 0 || c[i] != c[i - 1]) ms[nmac++] = i;
        ms[nmac] = n;
        // 1) for each macro i, try to merge with the next macro j of the same cube
        for (int i = 0; i < nmac && !improved; i++) {
            int cube = c[ms[i]];
            int j = -1; for (int k = i + 1; k < nmac; k++) if (c[ms[k]] == cube) { j = k; break; }
            // state before macro i
            reset_state(P); for (int t = 0; t < ms[i]; t++) apply_cmd(P, c[t], m[t]);
            int start = P->pos[cube];
            // final position after macro j (or after macro i if no j)
            int endpos;
            { reset_state(P); int last = (j >= 0) ? ms[j + 1] : ms[i + 1]; for (int t = 0; t < last; t++) apply_cmd(P, c[t], m[t]); endpos = P->pos[cube]; }
            reset_state(P); for (int t = 0; t < ms[i]; t++) apply_cmd(P, c[t], m[t]);
            int oldlen = (ms[i + 1] - ms[i]) + (j >= 0 ? ms[j + 1] - ms[j] : 0);
            if (endpos == start) { // the cube returns: try deleting both macros
                int k = 0; for (int t = 0; t < n; t++) { if (t >= ms[i] && t < ms[i + 1]) continue; if (j >= 0 && t >= ms[j] && t < ms[j + 1]) continue; nc[k] = c[t]; nmv[k] = m[t]; k++; }
                int il; int cr = simulate(nc, nmv, k, &il);
                if (cr >= corr0 && il == 0) { memcpy(c, nc, sizeof(int) * k); memcpy(m, nmv, sizeof(int) * k); n = k; improved = 1; fprintf(stderr, "  removed round-trip of cube %d (-%d)\n", cube, oldlen); }
                continue;
            }
            if (!is_removable(P, cube)) continue;
            int r = bfs_cube_full(P, B, cube, oldlen - 1);
            int found = 0; for (int q = 1; q < r; q++) if (B->queue[q] == endpos) { found = 1; break; }
            if (!found) continue;
            static int path[8192]; int pl = bfs_path(B, endpos, path);
            if (pl >= oldlen) continue;
            int k = 0;
            for (int t = 0; t < n; t++) {
                if (t == ms[i]) { for (int u = 0; u < pl; u++) { nc[k] = cube; nmv[k] = path[u]; k++; } }
                if (t >= ms[i] && t < ms[i + 1]) continue;
                if (j >= 0 && t >= ms[j] && t < ms[j + 1]) continue;
                nc[k] = c[t]; nmv[k] = m[t]; k++;
            }
            int il; int cr = simulate(nc, nmv, k, &il);
            if (cr >= corr0 && il == 0) { fprintf(stderr, "  macro %d cube %d: %d -> %d moves\n", i, cube, oldlen, pl); memcpy(c, nc, sizeof(int) * k); memcpy(m, nmv, sizeof(int) * k); n = k; improved = 1; }
        }
        free(ms);
    }
    int corr = simulate(c, m, n, &ill);
    fprintf(stderr, "output: moves %d correct %d illegal %d\n", n, corr, ill);
    f = fopen(argv[3], "w"); for (int i = 0; i < n; i++) fprintf(f, "%d %d ", c[i], m[i]); fprintf(f, "-1\n"); fclose(f);
    printf("%d %d\n", n, corr);
    return 0;
}
