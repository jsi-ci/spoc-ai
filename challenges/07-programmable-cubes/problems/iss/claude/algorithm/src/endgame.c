// Replay a solution, analyse remaining defects, then try to continue with the end-game machinery.
#include <time.h>
#include "pl.h"
int main(int argc, char **argv) {
    Problem *P = load_problem(argv[1], 6); int Lmax = atoi(argv[3]);
    Ctx *C = ctx_new(P, Lmax);
    FILE *f = fopen(argv[2], "r"); int a, b; C->nm = 0;
    while (fscanf(f, "%d", &a) == 1 && a >= 0) { if (fscanf(f, "%d", &b) != 1) break; apply_cmd(P, a, b); C->mv_c[C->nm] = a; C->mv_m[C->nm] = b; C->nm++; }
    fclose(f);
    compute_ap(P, C->isap); choose_seed(C); compute_reach(C); relaxed_reach(C);
    printf("replayed %d moves, correct %d/%d\n", C->nm, count_correct(P), P->N);
    for (int i = 0; i < P->N; i++) if (misplaced(P, i)) { int x,y,z; xyz_of(P,P->pos[i],&x,&y,&z); int nb=0; for(int k=0;k<6;k++) if(P->grid[P->pos[i]+P->nb6[k]]>=0) nb++; printf("  misplaced cube %d type %d at (%d,%d,%d) on-tgt %d ap %d nbrs %d reach %d\n",i,P->type[i],x+P->ox,y+P->oy,z+P->oz,P->tgt[P->pos[i]],C->isap[i],nb,C->isap[i]?-1:bfs_cube_full(P,C->B,i,1<<20)); }
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (filled_ok(P, t)) continue; int x,y,z; xyz_of(P,t,&x,&y,&z); int nb=0; for(int k=0;k<6;k++) if(P->grid[t+P->nb6[k]]>=0) nb++; printf("  unfilled type %d at (%d,%d,%d) occ %d nbrs %d vreach %d relaxed %d\n",P->ttype[i],x+P->ox,y+P->oy,z+P->oz,P->grid[t]>=0,nb,C->reach_stamp[t]==C->reach_cur,rr_stamp[t]==rr_cur); }
    if (argc > 4) {
        Params pr = {0.3, 2, 0, 0.5, 0, 2, 12, 1.0, 0.5, 10, 2};
        C->rng = atoi(argv[4]); recov_cap = C->recov + 150; no_force = 1;
        vset_clear(); dd_valid = 0; prio_cell = -1; memset(sup_attempts, 0, sizeof(sup_attempts)); C->asg_valid = 0;
        int n0 = C->nm, c0 = count_correct(P);
        clock_t t0 = clock();
        while ((double)(clock()-t0)/CLOCKS_PER_SEC < atof(argv[5])) { int r = greedy_step(C, &pr); if (r != 1) break; }
        if (argc > 6) { FILE *g = fopen(argv[6], "w"); for (int i = 0; i < C->nm; i++) fprintf(g, "%d %d ", C->mv_c[i], C->mv_m[i]); fprintf(g, "-1\n"); fclose(g); }
        printf("continued: moves %d (+%d) correct %d (+%d) lar %d holemig %d prerec %d clear %d recov %d\n", C->nm, C->nm - n0, count_correct(P), count_correct(P) - c0, st_lar, st_holemig, st_prerec, st_clear, C->recov);
    }
}
