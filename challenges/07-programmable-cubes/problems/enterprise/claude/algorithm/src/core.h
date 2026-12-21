// Exact re-implementation of the SpOC-3 "Programmable Cubes" move rules
// (programmable_cubes_UDP.py + CubeMoveset.py), on an occupancy grid.
#ifndef CORE_H
#define CORE_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define MAXN 1600

// ---- moveset tables (copied from CubeMoveset.py) ----
static const int PAT_OCC_N[16] = {2,2,2,2, 2,2,2,2, 1,1,1,1, 1,1,1,1};
static const int PAT_OCC[16][2] = {{7,8},{6,11},{15,16},{12,17},
                                   {6,7},{11,15},{16,17},{8,12},
                                   {16,0},{7,0},{11,0},{12,0},
                                   {12,0},{11,0},{16,0},{7,0}};
static const int PAT_EMP_N[16] = {3,3,3,3, 3,3,3,3, 6,6,6,6, 6,6,6,6};
static const int PAT_EMP[16][6] = {{12,16,17},{7,8,12},{6,7,11},{11,15,16},
                                   {11,15,16},{12,16,17},{7,8,12},{6,7,11},
                                   {14,15,10,11,6,7},{8,9,12,13,16,17},{12,6,7,8,1,2},{11,15,16,17,21,22},
                                   {11,6,7,8,2,3},{12,15,16,17,20,21},{17,18,12,13,7,8},{5,6,10,11,15,16}};
static const int PAT_MAP[2][8] = {{0,1,2,3,8,9,10,11},{4,5,6,7,12,13,14,15}};
static const int DIFFS[16][2] = {{1,0},{0,1},{-1,0},{0,-1},{-1,0},{0,-1},{1,0},{0,1},
                                 {-1,-1},{1,1},{-1,1},{1,-1},{1,1},{-1,-1},{1,-1},{-1,1}};

typedef struct {
    int N;              // cubes
    int X, Y, Z;        // grid dims
    int ox, oy, oz;     // offset: grid = world - o
    int *grid;          // cube id or -1
    int *tgt;           // target type at cell or -1
    int pos[MAXN];      // cell index of each cube
    int type[MAXN];
    int ntypes;
    int init_pos[MAXN];
    int tcell[MAXN];    // target cells (index)
    int ttype[MAXN];
    // precomputed: for each axis, 24 scan offsets (as cell-index deltas), and 16 displacement deltas
    int scan[3][24];
    int disp[3][16];
    int nb6[6];
    int stride_y, stride_z;
} Problem;

static inline int cell_of(const Problem *P, int x, int y, int z) { return (z * P->Y + y) * P->X + x; }
static inline void xyz_of(const Problem *P, int c, int *x, int *y, int *z) {
    *x = c % P->X; int r = c / P->X; *y = r % P->Y; *z = r / P->Y;
}
static inline int inner(const Problem *P, int c) {
    int x, y, z; xyz_of(P, c, &x, &y, &z);
    return x >= 2 && y >= 2 && z >= 2 && x < P->X - 2 && y < P->Y - 2 && z < P->Z - 2;
}

static void setup_tables(Problem *P) {
    int sx = 1, sy = P->X, sz = P->X * P->Y;
    P->stride_y = sy; P->stride_z = sz;
    // scan index k -> (right j, up i)
    int k = 0; int R[24], U[24];
    for (int i = 2; i >= -2; i--) for (int j = -2; j <= 2; j++) { if (i == 0 && j == 0) continue; R[k] = j; U[k] = i; k++; }
    for (int a = 0; a < 3; a++) {
        for (k = 0; k < 24; k++) {
            int dx, dy, dz;
            if (a == 0) { dx = R[k]; dy = U[k]; dz = 0; }
            else if (a == 1) { dx = 0; dy = R[k]; dz = U[k]; }
            else { dx = R[k]; dy = 0; dz = U[k]; }
            P->scan[a][k] = dx * sx + dy * sy + dz * sz;
        }
        for (int m = 0; m < 16; m++) {
            int r = DIFFS[m][0], u = DIFFS[m][1], dx, dy, dz;
            if (a == 0) { dx = r; dy = u; dz = 0; }
            else if (a == 1) { dx = 0; dy = r; dz = u; }
            else { dx = r; dy = 0; dz = u; }
            P->disp[a][m] = dx * sx + dy * sy + dz * sz;
        }
    }
    P->nb6[0] = 1; P->nb6[1] = -1; P->nb6[2] = sy; P->nb6[3] = -sy; P->nb6[4] = sz; P->nb6[5] = -sz;
}

// load problem file; margin = free cells around bbox
static Problem *load_problem(const char *fn, int margin) {
    FILE *f = fopen(fn, "r"); if (!f) { perror(fn); exit(1); }
    Problem *P = calloc(1, sizeof(Problem));
    int N; if (fscanf(f, "%d", &N) != 1) exit(2); P->N = N;
    static int ix[MAXN][3], tx[MAXN][3];
    int it[MAXN], tt[MAXN];
    for (int i = 0; i < N; i++) if (fscanf(f, "%d %d %d %d", &ix[i][0], &ix[i][1], &ix[i][2], &it[i]) != 4) exit(3);
    for (int i = 0; i < N; i++) if (fscanf(f, "%d %d %d %d", &tx[i][0], &tx[i][1], &tx[i][2], &tt[i]) != 4) exit(3);
    fclose(f);
    int mn[3] = {1 << 30, 1 << 30, 1 << 30}, mx[3] = {-(1 << 30), -(1 << 30), -(1 << 30)};
    for (int i = 0; i < N; i++) for (int d = 0; d < 3; d++) {
        if (ix[i][d] < mn[d]) mn[d] = ix[i][d]; if (ix[i][d] > mx[d]) mx[d] = ix[i][d];
        if (tx[i][d] < mn[d]) mn[d] = tx[i][d]; if (tx[i][d] > mx[d]) mx[d] = tx[i][d];
    }
    P->ox = mn[0] - margin; P->oy = mn[1] - margin; P->oz = mn[2] - margin;
    P->X = mx[0] - mn[0] + 1 + 2 * margin; P->Y = mx[1] - mn[1] + 1 + 2 * margin; P->Z = mx[2] - mn[2] + 1 + 2 * margin;
    int V = P->X * P->Y * P->Z;
    P->grid = malloc(sizeof(int) * V); P->tgt = malloc(sizeof(int) * V);
    for (int c = 0; c < V; c++) { P->grid[c] = -1; P->tgt[c] = -1; }
    P->ntypes = 0;
    for (int i = 0; i < N; i++) {
        int c = cell_of(P, ix[i][0] - P->ox, ix[i][1] - P->oy, ix[i][2] - P->oz);
        P->pos[i] = c; P->init_pos[i] = c; P->type[i] = it[i]; P->grid[c] = i;
        if (it[i] + 1 > P->ntypes) P->ntypes = it[i] + 1;
        int t = cell_of(P, tx[i][0] - P->ox, tx[i][1] - P->oy, tx[i][2] - P->oz);
        P->tcell[i] = t; P->ttype[i] = tt[i]; P->tgt[t] = tt[i];
    }
    setup_tables(P);
    return P;
}

static void reset_state(Problem *P) {
    int V = P->X * P->Y * P->Z;
    for (int c = 0; c < V; c++) P->grid[c] = -1;
    for (int i = 0; i < P->N; i++) { P->pos[i] = P->init_pos[i]; P->grid[P->pos[i]] = i; }
}

// Destination of moving the cube at cell p with command cmd, given grid (center ignored).
// Returns destination cell or -1 if illegal (pattern-wise). Exact "first match wins" semantics.
static inline int move_dest(const Problem *P, const int *grid, int p, int cmd) {
    int a = cmd >> 1, d = cmd & 1;
    const int *sc = P->scan[a];
    int occ[24];
    for (int k = 0; k < 24; k++) occ[k] = grid[p + sc[k]] >= 0;
    for (int t = 0; t < 8; t++) {
        int m = PAT_MAP[d][t];
        int ok = 1;
        for (int q = 0; q < PAT_OCC_N[m]; q++) if (!occ[PAT_OCC[m][q]]) { ok = 0; break; }
        if (!ok) continue;
        for (int q = 0; q < PAT_EMP_N[m]; q++) if (occ[PAT_EMP[m][q]]) { ok = 0; break; }
        if (ok) return p + P->disp[a][m];
    }
    return -1;
}

// ---- articulation points (iterative Tarjan) over face-adjacency ----
static int ap_disc[MAXN], ap_low[MAXN], ap_par[MAXN], ap_it[MAXN], ap_stack[MAXN];
static void compute_ap(const Problem *P, unsigned char *isap) {
    int N = P->N;
    for (int i = 0; i < N; i++) { ap_disc[i] = -1; isap[i] = 0; }
    int timer = 0;
    int root = 0;
    int sp = 0; ap_stack[sp++] = root; ap_disc[root] = ap_low[root] = timer++; ap_par[root] = -1; ap_it[root] = 0;
    int rootch = 0;
    while (sp) {
        int u = ap_stack[sp - 1];
        if (ap_it[u] < 6) {
            int k = ap_it[u]++;
            int v = P->grid[P->pos[u] + P->nb6[k]];
            if (v < 0) continue;
            if (ap_disc[v] < 0) {
                ap_par[v] = u; ap_disc[v] = ap_low[v] = timer++; ap_it[v] = 0; ap_stack[sp++] = v;
                if (u == root) rootch++;
            } else if (v != ap_par[u]) {
                if (ap_disc[v] < ap_low[u]) ap_low[u] = ap_disc[v];
            }
        } else {
            sp--;
            int p = ap_par[u];
            if (p >= 0) {
                if (ap_low[u] < ap_low[p]) ap_low[p] = ap_low[u];
                if (p != root && ap_low[u] >= ap_disc[p]) isap[p] = 1;
            }
        }
    }
    if (rootch > 1) isap[root] = 1;
}

// Official connectivity test for a single cube (BFS from one neighbour avoiding the cube).
static int bfs_mark[1 << 22]; static int bfs_stampv = 0; static int q_buf[MAXN];
static int is_removable(const Problem *P, int cube) {
    int p = P->pos[cube];
    int nbs[6], nn = 0;
    for (int k = 0; k < 6; k++) { int v = P->grid[p + P->nb6[k]]; if (v >= 0) nbs[nn++] = v; }
    if (nn <= 1) return 1;
    static int seen[MAXN]; static int st = 0; st++;
    if (st == 0x7fffffff) { memset(seen, 0, sizeof(seen)); st = 1; }
    int qh = 0, qt = 0; q_buf[qt++] = nbs[0]; seen[nbs[0]] = st; seen[cube] = st;
    int found = 1;
    while (qh < qt) {
        int u = q_buf[qh++];
        for (int k = 0; k < 6; k++) {
            int v = P->grid[P->pos[u] + P->nb6[k]];
            if (v < 0 || seen[v] == st) continue;
            seen[v] = st; q_buf[qt++] = v;
            for (int j = 1; j < nn; j++) if (nbs[j] == v) { found++; break; }
            if (found == nn) return 1;
        }
    }
    return 0;
}

// Apply a command exactly like ProgrammableCubes.apply_single_update_step. Returns 1 if applied.
static int apply_cmd(Problem *P, int cube, int cmd) {
    if (!is_removable(P, cube)) return 0;
    int p = P->pos[cube];
    int q = move_dest(P, P->grid, p, cmd);
    if (q < 0) return 0;
    P->grid[p] = -1; P->grid[q] = cube; P->pos[cube] = q;
    return 1;
}

static int count_correct(const Problem *P) {
    int c = 0;
    for (int i = 0; i < P->N; i++) { int g = P->grid[P->tcell[i]]; if (g >= 0 && P->type[g] == P->ttype[i]) c++; }
    return c;
}
#endif
