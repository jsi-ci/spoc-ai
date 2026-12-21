// Simulate a chromosome with the exact C rules and print final positions (world coords).
// usage: sim problem.txt chromosome.txt   (chromosome: whitespace separated ints, ends at first -1)
#include "core.h"
int main(int argc, char **argv) {
    Problem *P = load_problem(argv[1], 30);
    FILE *f = fopen(argv[2], "r");
    int c, m, n = 0, applied = 0;
    while (fscanf(f, "%d", &c) == 1) {
        if (c == -1) break;
        if (fscanf(f, "%d", &m) != 1) break;
        if (!inner(P, P->pos[c])) { fprintf(stderr, "out of grid\n"); return 3; }
        applied += apply_cmd(P, c, m); n++;
    }
    fclose(f);
    printf("%d %d %d\n", n, applied, count_correct(P));
    for (int i = 0; i < P->N; i++) { int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); printf("%d %d %d\n", x + P->ox, y + P->oy, z + P->oz); }
    return 0;
}
