// Hungarian algorithm (minimization, square n x n) with dual potentials (e-maxx formulation).
#ifndef ASSIGN_H
#define ASSIGN_H
#include <stdlib.h>
#include <float.h>
// a: n*n costs (row-major, rows = workers, cols = jobs). returns assignment row->col in asg, duals u (rows), v (cols)
static void hungarian(int n, const double *a, int *asg, double *uo, double *vo) {
    double *u = calloc(n + 1, sizeof(double)), *v = calloc(n + 1, sizeof(double)), *minv = malloc(sizeof(double) * (n + 1));
    int *p = calloc(n + 1, sizeof(int)), *way = calloc(n + 1, sizeof(int)); char *used = malloc(n + 1);
    for (int i = 1; i <= n; i++) {
        p[0] = i; int j0 = 0;
        for (int j = 0; j <= n; j++) { minv[j] = DBL_MAX; used[j] = 0; }
        do {
            used[j0] = 1; int i0 = p[j0], j1 = 0; double delta = DBL_MAX;
            const double *row = a + (size_t)(i0 - 1) * n;
            for (int j = 1; j <= n; j++) if (!used[j]) {
                double cur = row[j - 1] - u[i0] - v[j];
                if (cur < minv[j]) { minv[j] = cur; way[j] = j0; }
                if (minv[j] < delta) { delta = minv[j]; j1 = j; }
            }
            for (int j = 0; j <= n; j++) { if (used[j]) { u[p[j]] += delta; v[j] -= delta; } else minv[j] -= delta; }
            j0 = j1;
        } while (p[j0] != 0);
        do { int j1 = way[j0]; p[j0] = p[j1]; j0 = j1; } while (j0);
    }
    for (int j = 1; j <= n; j++) if (p[j]) asg[p[j] - 1] = j - 1;
    for (int i = 1; i <= n; i++) uo[i - 1] = u[i];
    for (int j = 1; j <= n; j++) vo[j - 1] = v[j];
    free(u); free(v); free(minv); free(p); free(way); free(used);
}
#endif
