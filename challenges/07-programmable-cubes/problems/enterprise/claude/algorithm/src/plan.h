// Single-cube BFS path planning on the current configuration.
#ifndef PLAN_H
#define PLAN_H
#include "core.h"

typedef struct {
    int V;
    int *stamp, *dist, *par; signed char *pcmd;
    int *queue;
    int cur;
} BFS;

static BFS *bfs_new(const Problem *P) {
    BFS *B = calloc(1, sizeof(BFS));
    B->V = P->X * P->Y * P->Z;
    B->stamp = calloc(B->V, sizeof(int)); B->dist = calloc(B->V, sizeof(int));
    B->par = calloc(B->V, sizeof(int)); B->pcmd = calloc(B->V, 1);
    B->queue = calloc(B->V, sizeof(int)); B->cur = 0;
    return B;
}

static inline uint64_t rng_next(uint64_t *s) { // xorshift64*
    uint64_t x = *s; x ^= x >> 12; x ^= x << 25; x ^= x >> 27; *s = x; return x * 2685821657736338717ULL;
}
static inline double rng_unif(uint64_t *s) { return (rng_next(s) >> 11) * (1.0 / 9007199254740992.0); }

static int (*goal_filter)(const Problem *, int) = 0;
static int reverse_mode = 0;
// successors of position p for a cube moving over grid (cube itself removed).
// forward: destination of each command. reverse: predecessors q with forward move q --cmd--> p.
static inline int succ_list(const Problem *P, const int *grid, int p, int *out, int *ocmd) {
    int n = 0;
    if (!reverse_mode) {
        for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, grid, p, cmd); if (q >= 0) { out[n] = q; ocmd[n] = cmd; n++; } }
        return n;
    }
    for (int a = 0; a < 3; a++) for (int m = 0; m < 16; m++) {
        int q = p - P->disp[a][m];
        if (grid[q] >= 0) continue;
        int x, y, z; int c = q; x = c % P->X; c /= P->X; y = c % P->Y; z = c / P->Y;
        if (x < 2 || y < 2 || z < 2 || x >= P->X - 2 || y >= P->Y - 2 || z >= P->Z - 2) continue;
        int dir = (m < 4 || (m >= 8 && m < 12)) ? 0 : 1;
        int cmd = 2 * a + dir;
        if (move_dest(P, grid, q, cmd) != p) continue;
        int dup = 0; for (int k = 0; k < n; k++) if (out[k] == q) { dup = 1; break; }
        if (dup) continue;
        out[n] = q; ocmd[n] = cmd; n++;
    }
    return n;
}
// BFS for cube `cube` over grid with the cube removed. Stops at first goal cell
// (empty cell whose target type == cube type, and goalmask allows) or when dist >= limit.
// Returns goal cell or -1. If all_goals != NULL, collects all goals at the minimal distance.
static int bfs_cube(Problem *P, BFS *B, int cube, int limit, int *outd) {
    int start = P->pos[cube], ty = P->type[cube];
    P->grid[start] = -1;
    B->cur++;
    int qh = 0, qt = 0;
    B->queue[qt++] = start; B->stamp[start] = B->cur; B->dist[start] = 0; B->par[start] = -1;
    int found = -1;
    while (qh < qt) {
        int p = B->queue[qh++];
        int d = B->dist[p];
        if (d + 1 > limit) break;
        int sl[64], sc_[64]; int ns = succ_list(P, P->grid, p, sl, sc_);
        for (int k = 0; k < ns; k++) {
            int q = sl[k], cmd = sc_[k];
            if (B->stamp[q] == B->cur) continue;
            if (!inner(P, q)) continue;
            B->stamp[q] = B->cur; B->dist[q] = d + 1; B->par[q] = p; B->pcmd[q] = cmd;
            B->queue[qt++] = q;
            if (P->tgt[q] == ty && (!goal_filter || goal_filter(P, q))) { found = q; goto done; }
        }
    }
done:
    P->grid[start] = cube;
    if (found >= 0) *outd = B->dist[found];
    return found;
}

// full BFS (no early stop) from cube: fills dist for all reachable cells within limit.
static int bfs_cube_full(Problem *P, BFS *B, int cube, int limit) {
    int start = P->pos[cube];
    P->grid[start] = -1;
    B->cur++;
    int qh = 0, qt = 0;
    B->queue[qt++] = start; B->stamp[start] = B->cur; B->dist[start] = 0; B->par[start] = -1;
    while (qh < qt) {
        int p = B->queue[qh++];
        int d = B->dist[p];
        if (d + 1 > limit) continue;
        int sl[64], sc_[64]; int ns = succ_list(P, P->grid, p, sl, sc_);
        for (int k = 0; k < ns; k++) {
            int q = sl[k], cmd = sc_[k];
            if (B->stamp[q] == B->cur) continue;
            if (!inner(P, q)) continue;
            B->stamp[q] = B->cur; B->dist[q] = d + 1; B->par[q] = p; B->pcmd[q] = cmd;
            B->queue[qt++] = q;
        }
    }
    P->grid[start] = cube;
    return qt;
}

// reconstruct path positions (excluding start) in order
static int bfs_path_pos(BFS *B, int goal, int *posv, int *cmds) {
    int n = 0; int p = goal;
    while (B->par[p] >= 0) { posv[n] = p; cmds[n] = B->pcmd[p]; n++; p = B->par[p]; }
    for (int i = 0; i < n / 2; i++) { int t = posv[i]; posv[i] = posv[n - 1 - i]; posv[n - 1 - i] = t; t = cmds[i]; cmds[i] = cmds[n - 1 - i]; cmds[n - 1 - i] = t; }
    return n;
}
// reconstruct path to goal into cmds (reverse order fixed). returns length
static int bfs_path(BFS *B, int goal, int *cmds) {
    int n = 0; int p = goal;
    while (B->par[p] >= 0) { cmds[n++] = B->pcmd[p]; p = B->par[p]; }
    for (int i = 0; i < n / 2; i++) { int t = cmds[i]; cmds[i] = cmds[n - 1 - i]; cmds[n - 1 - i] = t; }
    return n;
}
#endif
