// Planner library: randomized greedy construction with reachability invariants and deadlock recovery.
#ifndef PL_H
#define PL_H
#include "plan.h"
#include "assign.h"
#include <math.h>

typedef struct {
    double w_nbr;      // bonus per occupied face-neighbour of goal cell
    int slack;         // candidates up to best+slack
    double temp;       // gumbel noise scale on candidate score
    double w_unlock;   // bonus if moving the cube makes a misplaced neighbour mobile
    double w_far;      // penalty per unit of (distance of goal from target centroid) -> negative = inside-out
    int check_trap;    // keep misplaced cubes escapable
    int park_depth;    // BFS depth for parking moves in recovery
    double lam;        // weight of assignment reduced cost in candidate score (0 = pure greedy)
    double alpha;      // proxy cost = alpha*d* + (1-alpha)*L1
    int reassign;      // recompute assignment every this many steps
    int window;        // extra BFS depth beyond best+slack for candidate collection
} Params;

typedef struct {
    Problem *P; BFS *B;
    unsigned char isap[MAXN];
    int est[MAXN];
    int *reach_stamp, reach_cur, *rq, seed_cell;
    int *mv_c, *mv_m, nm, maxm;
    uint64_t rng;
    int recov, forced;
    double cx, cy, cz; // target centroid
    int fail;
    double au[MAXN], av[MAXN];   // duals: au per cube, av per target index
    int asg[MAXN];               // assigned target index per misplaced cube (-1 none)
    int steps_since_asg, asg_valid;
} Ctx;

static int *layer_of; static void compute_layers(Problem *P); static void compute_dag(Problem *P, uint64_t seed); static int onion_allows(const Problem *P, int q); static void setup_onion(const Problem *P, int rad);
static int onion_filter(const Problem *P, int q) { return onion_allows(P, q); }
static Ctx *ctx_new(Problem *P, int maxm) {
    Ctx *C = calloc(1, sizeof(Ctx));
    if (!layer_of) { compute_layers(P); setup_onion(P, 1); compute_dag(P, 1); }
    goal_filter = onion_filter;
    C->P = P; C->B = bfs_new(P);
    int V = P->X * P->Y * P->Z;
    C->reach_stamp = calloc(V, sizeof(int)); C->rq = malloc(sizeof(int) * V);
    C->maxm = maxm; C->mv_c = malloc(sizeof(int) * maxm); C->mv_m = malloc(sizeof(int) * maxm);
    double sx = 0, sy = 0, sz = 0;
    for (int i = 0; i < P->N; i++) { int x, y, z; xyz_of(P, P->tcell[i], &x, &y, &z); sx += x; sy += y; sz += z; }
    C->cx = sx / P->N; C->cy = sy / P->N; C->cz = sz / P->N;
    return C;
}

static inline int misplaced(const Problem *P, int i) { return P->tgt[P->pos[i]] != P->type[i]; }
static inline int filled_ok(const Problem *P, int q) { int g = P->grid[q]; return g >= 0 && P->type[g] == P->tgt[q]; }
static inline uint64_t zmix(uint64_t x) { x += 0x9E3779B97F4A7C15ULL; x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL; x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL; return x ^ (x >> 31); }
static inline uint64_t zkey(int cube, int cell) { return zmix(((uint64_t)cube << 32) | (uint32_t)cell); }
#define VS_BITS 21
static uint64_t *vset = 0;
static void vset_clear(void) { if (!vset) vset = calloc(1u << VS_BITS, 8); else memset(vset, 0, sizeof(uint64_t) << VS_BITS); }
static int vset_has(uint64_t h) { if (!h) h = 1; uint32_t i = (uint32_t)(h & ((1u << VS_BITS) - 1)); while (vset[i]) { if (vset[i] == h) return 1; i = (i + 1) & ((1u << VS_BITS) - 1); } return 0; }
static void vset_add(uint64_t h) { if (!h) h = 1; uint32_t i = (uint32_t)(h & ((1u << VS_BITS) - 1)); while (vset[i]) { if (vset[i] == h) return; i = (i + 1) & ((1u << VS_BITS) - 1); } vset[i] = h; }
static uint64_t state_hash(const Problem *P) { uint64_t h = 0; for (int i = 0; i < P->N; i++) h ^= zkey(i, P->pos[i]); return h; }

// ---- onion layers of the target shape (peeling with the real move rules) ----
static int max_layer = 0; static int onion_nb = 0;
static void compute_layers(Problem *P) {
    int V = P->X * P->Y * P->Z;
    layer_of = malloc(sizeof(int) * V); for (int c = 0; c < V; c++) layer_of[c] = -1;
    // build target configuration in a scratch problem copy
    int *g0 = P->grid; int savepos[MAXN]; memcpy(savepos, P->pos, sizeof(int) * P->N);
    int *gt = malloc(sizeof(int) * V); for (int c = 0; c < V; c++) gt[c] = -1;
    for (int i = 0; i < P->N; i++) { gt[P->tcell[i]] = i; P->pos[i] = P->tcell[i]; }
    P->grid = gt;
    int *rs = calloc(V, sizeof(int)), *qq = malloc(sizeof(int) * V); int stamp = 0;
    unsigned char alive[MAXN]; for (int i = 0; i < P->N; i++) alive[i] = 1;
    int remaining = P->N, L = 0;
    while (remaining > 0) {
        // reach from outside: seed above highest alive cube
        int best = -1, bz = -1;
        for (int i = 0; i < P->N; i++) if (alive[i]) { int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); if (z > bz) { bz = z; best = i; } }
        stamp++; int qh = 0, qt = 0; int sd = P->pos[best] + P->stride_z; qq[qt++] = sd; rs[sd] = stamp;
        while (qh < qt) { int p = qq[qh++]; for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, p, cmd); if (q < 0 || rs[q] == stamp || !inner(P, q)) continue; rs[q] = stamp; qq[qt++] = q; } }
        int removed = 0;
        int ord[MAXN], no = 0; for (int i = 0; i < P->N; i++) if (alive[i]) ord[no++] = i;
        for (int k = 0; k < no; k++) {
            int i = ord[k]; if (remaining == 1) { alive[i] = 0; gt[P->pos[i]] = -1; layer_of[P->pos[i]] = L; remaining--; removed++; break; }
            int ex = 0;
            for (int cmd = 0; cmd < 6 && !ex; cmd++) { int q = move_dest(P, gt, P->pos[i], cmd); if (q >= 0 && rs[q] == stamp) ex = 1; }
            if (!ex) continue;
            if (!is_removable(P, i)) continue;
            alive[i] = 0; gt[P->pos[i]] = -1; layer_of[P->pos[i]] = L; remaining--; removed++;
        }
        if (removed == 0) { // stuck: peel the alive cube with fewest neighbours that is removable
            for (int k = 0; k < no; k++) { int i = ord[k]; if (alive[i] && is_removable(P, i)) { alive[i] = 0; gt[P->pos[i]] = -1; layer_of[P->pos[i]] = L; remaining--; break; } }
        }
        L++;
    }
    max_layer = L - 1;
    P->grid = g0; memcpy(P->pos, savepos, sizeof(int) * P->N);
    free(gt); free(rs); free(qq);
}

// ---- assembly dependency DAG from an offline disassembly of the target ----
// pred lists: for target cell q (index in tcell order), cells that must be filled before q.
static int *dag_pred_start = 0, *dag_pred = 0, *tidx_of = 0; // tidx_of[cell] -> target index
static int dag_on = 1, dag_support = 0, dag_key = 0, dd_every = 20, dd_support = 1;
static void compute_dag(Problem *P, uint64_t seed) {
    int V = P->X * P->Y * P->Z, N = P->N;
    tidx_of = malloc(sizeof(int) * V); for (int c = 0; c < V; c++) tidx_of[c] = -1;
    for (int i = 0; i < N; i++) tidx_of[P->tcell[i]] = i;
    int *g0 = P->grid; int savepos[MAXN]; memcpy(savepos, P->pos, sizeof(int) * N);
    int *gt = malloc(sizeof(int) * V); for (int c = 0; c < V; c++) gt[c] = -1;
    for (int i = 0; i < N; i++) { gt[P->tcell[i]] = i; P->pos[i] = P->tcell[i]; }
    // C0 cells: target cells initially holding correct type
    unsigned char isc0[MAXN] = {0};
    for (int i = 0; i < N; i++) { int g = g0[P->tcell[i]]; if (g >= 0 && P->type[g] == P->ttype[i]) isc0[i] = 1; }
    P->grid = gt;
    int *os = calloc(V, sizeof(int)), *qq = malloc(sizeof(int) * V); int ost = 0;
    int *bst = calloc(V, sizeof(int)), *bpar = malloc(sizeof(int) * V), *bcmd = malloc(sizeof(int) * V); int bcur = 0;
    unsigned char alive[MAXN]; for (int i = 0; i < N; i++) alive[i] = 1;
    // edges collected as (r, q): r before q
    int cap = 1 << 20, ne = 0; int *er = malloc(sizeof(int) * cap), *eq = malloc(sizeof(int) * cap);
    int remaining = N; uint64_t rs = seed;
    int *corr = malloc(sizeof(int) * V); int *cmark = calloc(V, sizeof(int)); int cst = 0;
    while (remaining > 0) {
        int best = -1, bz = -1;
        for (int i = 0; i < N; i++) if (alive[i]) { int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); if (z > bz) { bz = z; best = i; } }
        ost++; int qh = 0, qt = 0; int sd = P->pos[best] + P->stride_z; qq[qt++] = sd; os[sd] = ost;
        while (qh < qt) { int p = qq[qh++]; for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, p, cmd); if (q < 0 || os[q] == ost || !inner(P, q)) continue; os[q] = ost; qq[qt++] = q; } }
        // candidates: alive, removable, with exit path to O. choose min (c0, pathlen, random)
        int bi = -1, bkey = 1 << 30, bend = -1;
        for (int i = 0; i < N; i++) {
            if (!alive[i]) continue;
            if (remaining > 1 && !is_removable(P, i)) continue;
            int p0 = P->pos[i]; gt[p0] = -1; bcur++;
            int h = 0, t = 0; qq[t++] = p0; bst[p0] = bcur; bpar[p0] = -1; int end = -1, L = 0;
            static int dd[1 << 22];
            dd[p0] = 0;
            if (os[p0] == ost) end = p0;
            while (h < t && end < 0) {
                int u = qq[h++];
                for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, u, cmd); if (q < 0 || bst[q] == bcur || !inner(P, q)) continue; bst[q] = bcur; bpar[q] = u; bcmd[q] = cmd; dd[q] = dd[u] + 1; qq[t++] = q; if (os[q] == ost) { end = q; break; } }
            }
            gt[p0] = i;
            if (end < 0) continue;
            L = dd[end];
            int key;
            { int x, y, z; xyz_of(P, p0, &x, &y, &z);
              if (dag_key == 1) key = (isc0[i] ? 1000000 : 0) + (1000 - z) * 640 + L * 64 + (int)(rng_next(&rs) % 64);
              else if (dag_key == 2) key = (isc0[i] ? 1000000 : 0) + (1000 - z) * 640 + (int)(rng_next(&rs) % 64);
              else key = (isc0[i] ? 100000 : 0) + L * 64 + (int)(rng_next(&rs) % 64); }
            if (key < bkey) { bkey = key; bi = i; bend = end; }
            // keep the path of the best: recompute below
        }
        if (bi < 0) { // stuck: remove any alive cube
            for (int i = 0; i < N; i++) if (alive[i]) { bi = i; break; }
            alive[bi] = 0; gt[P->pos[bi]] = -1; remaining--; continue;
        }
        // recompute path for bi and collect corridor target cells
        int p0 = P->pos[bi]; gt[p0] = -1; bcur++;
        int h = 0, t = 0; qq[t++] = p0; bst[p0] = bcur; bpar[p0] = -1; int end = (os[p0] == ost) ? p0 : -1;
        while (h < t && end < 0) { int u = qq[h++]; for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, u, cmd); if (q < 0 || bst[q] == bcur || !inner(P, q)) continue; bst[q] = bcur; bpar[q] = u; bcmd[q] = cmd; qq[t++] = q; if (os[q] == ost) { end = q; break; } } }
        cst++; int nc = 0;
        for (int v = end; v >= 0 && bpar[v] >= 0; v = bpar[v]) {
            int u = bpar[v], cmd = bcmd[v]; int a = cmd >> 1;
            // swept cells: destination v and all pattern-empty cells of the matched pattern
            int d = cmd & 1; const int *sc = P->scan[a];
            for (int tt = 0; tt < 8; tt++) { int m = PAT_MAP[d][tt]; if (u + P->disp[a][m] != v) continue;
                for (int k = 0; k < PAT_EMP_N[m]; k++) { int cc = u + sc[PAT_EMP[m][k]]; if (cmark[cc] != cst) { cmark[cc] = cst; corr[nc++] = cc; } }
                if (dag_support) for (int k = 0; k < PAT_OCC_N[m]; k++) { int cc = u + sc[PAT_OCC[m][k]]; int qi = tidx_of[cc]; if (qi >= 0 && qi != bi && gt[cc] >= 0 && ne < cap) { er[ne] = qi; eq[ne] = bi; ne++; } }
                break; }
            if (cmark[v] != cst) { cmark[v] = cst; corr[nc++] = v; }
        }
        for (int k = 0; k < nc; k++) { int q = tidx_of[corr[k]]; if (q >= 0 && q != bi && ne < cap) { er[ne] = bi; eq[ne] = q; ne++; } }
        alive[bi] = 0; remaining--;
    }
    // build pred lists: for q, preds r
    dag_pred_start = calloc(N + 1, sizeof(int)); dag_pred = malloc(sizeof(int) * (ne + 1));
    for (int e = 0; e < ne; e++) dag_pred_start[eq[e] + 1]++;
    for (int i = 0; i < N; i++) dag_pred_start[i + 1] += dag_pred_start[i];
    int *fill = calloc(N, sizeof(int));
    for (int e = 0; e < ne; e++) { int q = eq[e]; dag_pred[dag_pred_start[q] + fill[q]++] = er[e]; }
    free(fill);
    P->grid = g0; memcpy(P->pos, savepos, sizeof(int) * N);
    free(gt); free(os); free(qq); free(bst); free(bpar); free(bcmd); free(er); free(eq); free(corr); free(cmark);
    fprintf(stderr, "DAG: %d edges\n", ne);
}
static int *dag_rr_stamp = 0; static int dag_rr_cur = -1;  // relaxed-reach snapshot used to drop dead dependencies

// ---- dynamic DAG: disassemble only the currently unfilled target cells, placed cells fixed ----
static int *dd_pred_start = 0, *dd_pred = 0; static int dd_valid = 0, dd_steps = 0;
static int *dd_cor_start = 0, *dd_cor = 0; static int dd_ncor = 0; // corridor cells per target index
static int *dd_gt = 0, *dd_os = 0, *dd_qq = 0, *dd_bst = 0, *dd_bpar = 0, *dd_bcmd = 0, *dd_cmark = 0, *dd_corr = 0, *dd_er = 0, *dd_eq = 0;
static void compute_dag_dynamic(Ctx *C) {
    Problem *P = C->P; int V = P->X * P->Y * P->Z, N = P->N;
    if (!dd_gt) { dd_gt = malloc(sizeof(int) * V); dd_os = calloc(V, sizeof(int)); dd_qq = malloc(sizeof(int) * V); dd_bst = calloc(V, sizeof(int));
        dd_bpar = malloc(sizeof(int) * V); dd_bcmd = malloc(sizeof(int) * V); dd_cmark = calloc(V, sizeof(int)); dd_corr = malloc(sizeof(int) * V);
        dd_er = malloc(sizeof(int) * (1 << 21)); dd_eq = malloc(sizeof(int) * (1 << 21));
        dd_pred_start = calloc(N + 1, sizeof(int)); dd_pred = malloc(sizeof(int) * (1 << 21)); }
    static int ost = 0, bcur = 0, cst = 0;
    int *gt = dd_gt; for (int c = 0; c < V; c++) gt[c] = -1;
    unsigned char alive[MAXN]; int remaining = 0;
    int savepos[MAXN]; memcpy(savepos, P->pos, sizeof(int) * N); int *g0 = P->grid;
    for (int i = 0; i < N; i++) { int t = P->tcell[i]; gt[t] = i; P->pos[i] = t; alive[i] = !filled_ok(P, t); remaining += alive[i]; }
    // filled_ok reads P->grid (real grid) -> evaluated before swapping grid
    P->grid = gt;
    int ne = 0, cap = 1 << 21;
    if (!dd_cor_start) { dd_cor_start = malloc(sizeof(int) * (N + 1) * 2); dd_cor = malloc(sizeof(int) * (1 << 21)); }
    for (int i = 0; i < 2 * N + 2; i++) dd_cor_start[i] = -1;
    dd_ncor = 0;
    while (remaining > 0) {
        int best = -1, bz = -1;
        for (int i = 0; i < N; i++) if (gt[P->tcell[i]] >= 0) { int x, y, z; xyz_of(P, P->tcell[i], &x, &y, &z); if (z > bz) { bz = z; best = i; } }
        ost++; int qh = 0, qt = 0; int sd = P->tcell[best] + P->stride_z; dd_qq[qt++] = sd; dd_os[sd] = ost;
        while (qh < qt) { int p = dd_qq[qh++]; for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, p, cmd); if (q < 0 || dd_os[q] == ost || !inner(P, q)) continue; dd_os[q] = ost; dd_qq[qt++] = q; } }
        // removable alive cells with a direct exit move into O first; else BFS
        int bi = -1, bend = -1, bL = 1 << 30; uint64_t br = 0;
        for (int i = 0; i < N; i++) {
            if (!alive[i]) continue; int p0 = P->tcell[i];
            for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, p0, cmd); if (q >= 0 && dd_os[q] == ost) { uint64_t r = zmix(i * 7919 + remaining); if (bL > 1 || r < br) { bL = 1; bi = i; br = r; } break; } }
        }
        if (bi < 0) {
            for (int i = 0; i < N && bL > 1; i++) {
                if (!alive[i]) continue; int p0 = P->tcell[i]; gt[p0] = -1; bcur++;
                int h = 0, t = 0; dd_qq[t++] = p0; dd_bst[p0] = bcur; int found = 0; static int dist[1 << 22]; dist[p0] = 0;
                while (h < t && !found) { int u = dd_qq[h++]; if (dist[u] >= 12) break; for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, u, cmd); if (q < 0 || dd_bst[q] == bcur || !inner(P, q)) continue; dd_bst[q] = bcur; dist[q] = dist[u] + 1; dd_qq[t++] = q; if (dd_os[q] == ost) { found = 1; if (dist[q] < bL) { bL = dist[q]; bi = i; } break; } } }
                gt[p0] = i;
            }
        }
        if (bi < 0) { // sealed: remove any alive cell without edges
            for (int i = 0; i < N; i++) if (alive[i]) { bi = i; break; }
            alive[bi] = 0; gt[P->tcell[bi]] = -1; remaining--; continue;
        }
        // path for bi -> corridor
        int p0 = P->tcell[bi]; gt[p0] = -1; bcur++;
        int h = 0, t = 0; dd_qq[t++] = p0; dd_bst[p0] = bcur; dd_bpar[p0] = -1; int end = -1;
        while (h < t && end < 0) { int u = dd_qq[h++]; for (int cmd = 0; cmd < 6; cmd++) { int q = move_dest(P, gt, u, cmd); if (q < 0 || dd_bst[q] == bcur || !inner(P, q)) continue; dd_bst[q] = bcur; dd_bpar[q] = u; dd_bcmd[q] = cmd; dd_qq[t++] = q; if (dd_os[q] == ost) { end = q; break; } } }
        cst++; int nc = 0;
        for (int v = end; v >= 0 && dd_bpar[v] >= 0; v = dd_bpar[v]) {
            int u = dd_bpar[v], cmd = dd_bcmd[v]; int a = cmd >> 1, d = cmd & 1; const int *sc = P->scan[a];
            for (int tt = 0; tt < 8; tt++) { int m = PAT_MAP[d][tt]; if (u + P->disp[a][m] != v) continue;
                for (int k = 0; k < PAT_EMP_N[m]; k++) { int cc = u + sc[PAT_EMP[m][k]]; if (dd_cmark[cc] != cst) { dd_cmark[cc] = cst; dd_corr[nc++] = cc; } }
                if (dd_support) for (int k = 0; k < PAT_OCC_N[m]; k++) { int cc = u + sc[PAT_OCC[m][k]]; int qi = tidx_of[cc]; if (qi >= 0 && qi != bi && gt[cc] >= 0 && alive[qi] && ne < cap) { dd_er[ne] = qi; dd_eq[ne] = bi; ne++; } }
                break; }
            if (dd_cmark[v] != cst) { dd_cmark[v] = cst; dd_corr[nc++] = v; }
        }
        for (int k = 0; k < nc; k++) { int q = tidx_of[dd_corr[k]]; if (q >= 0 && q != bi && ne < cap) { dd_er[ne] = bi; dd_eq[ne] = q; ne++; } }
        dd_cor_start[2 * bi] = dd_ncor; for (int k = 0; k < nc && dd_ncor < (1 << 21); k++) dd_cor[dd_ncor++] = dd_corr[k]; dd_cor_start[2 * bi + 1] = dd_ncor;
        alive[bi] = 0; remaining--;
    }
    memset(dd_pred_start, 0, sizeof(int) * (N + 1));
    for (int e = 0; e < ne; e++) dd_pred_start[dd_eq[e] + 1]++;
    for (int i = 0; i < N; i++) dd_pred_start[i + 1] += dd_pred_start[i];
    static int fill[MAXN]; memset(fill, 0, sizeof(int) * N);
    for (int e = 0; e < ne; e++) { int q = dd_eq[e]; dd_pred[dd_pred_start[q] + fill[q]++] = dd_er[e]; }
    P->grid = g0; memcpy(P->pos, savepos, sizeof(int) * N);
    dd_valid = 1; dd_steps = 0;
}
static int ddag_allows(const Problem *P, int qcell) {
    int q = tidx_of[qcell]; if (q < 0) return 1;
    for (int k = dd_pred_start[q]; k < dd_pred_start[q + 1]; k++) { int r = dd_pred[k]; if (!filled_ok(P, P->tcell[r])) return 0; }
    return 1;
}
static int dyn_dag = 1;
static int dag_allows(const Problem *P, int qcell) {
    if (!dag_on) return 1;
    if (dyn_dag) return ddag_allows(P, qcell);
    int q = tidx_of[qcell]; if (q < 0) return 1;
    for (int k = dag_pred_start[q]; k < dag_pred_start[q + 1]; k++) { int r = dag_pred[k]; int c = P->tcell[r]; int g = P->grid[c];
        if (g >= 0 && P->type[g] == P->ttype[r]) continue;
        if (dag_rr_stamp && g < 0 && dag_rr_stamp[c] != dag_rr_cur) continue;  // predecessor sealed: dependency is moot
        return 0; }
    return 1;
}
// target cell q may be filled only when deeper target neighbours are filled

static int onion_off[124], n_onion_off = 0;
static void setup_onion(const Problem *P, int rad) {
    n_onion_off = 0;
    for (int dz = -rad; dz <= rad; dz++) for (int dy = -rad; dy <= rad; dy++) for (int dx = -rad; dx <= rad; dx++) {
        if (!dx && !dy && !dz) continue;
        if (rad == 0) continue;
        onion_off[n_onion_off++] = dx + dy * P->stride_y + dz * P->stride_z;
    }
}
static int onion_allows(const Problem *P, int q) {
    if (!dag_allows(P, q)) return 0;
    if (!onion_nb) return 1;
    int lq = layer_of[q];
    for (int h = 0; h < n_onion_off; h++) { int n = q + onion_off[h]; if (P->tgt[n] >= 0 && layer_of[n] > lq && !filled_ok(P, n)) return 0; }
    return 1;
}

static void choose_seed(Ctx *C) {
    Problem *P = C->P; int best = -1, bz = -1;
    for (int i = 0; i < P->N; i++) { int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); if (z > bz) { bz = z; best = i; } }
    C->seed_cell = P->pos[best] + P->stride_z;
}
static void compute_reach(Ctx *C) {
    Problem *P = C->P; C->reach_cur++;
    int qh = 0, qt = 0; C->rq[qt++] = C->seed_cell; C->reach_stamp[C->seed_cell] = C->reach_cur;
    while (qh < qt) {
        int p = C->rq[qh++];
        for (int cmd = 0; cmd < 6; cmd++) {
            int q = move_dest(P, P->grid, p, cmd);
            if (q < 0 || C->reach_stamp[q] == C->reach_cur || !inner(P, q)) continue;
            C->reach_stamp[q] = C->reach_cur; C->rq[qt++] = q;
        }
    }
}
static BFS *EB = 0;
static int escapable(Ctx *C, int m) {
    Problem *P = C->P; int p = P->pos[m];
    for (int k = 0; k < 6; k++) { int n = p + P->nb6[k]; if (P->grid[n] < 0 && C->reach_stamp[n] == C->reach_cur) return 1; }
    if (!EB) EB = bfs_new(P);
    // BFS with m removed, up to 40 cells deep, until reaching the outside region
    P->grid[p] = -1; EB->cur++;
    int qh = 0, qt = 0, ok = 0; EB->queue[qt++] = p; EB->stamp[p] = EB->cur;
    while (qh < qt && !ok && qt < 4000) {
        int u = EB->queue[qh++];
        for (int cmd = 0; cmd < 6; cmd++) {
            int q = move_dest(P, P->grid, u, cmd);
            if (q < 0 || EB->stamp[q] == EB->cur || !inner(P, q)) continue;
            if (C->reach_stamp[q] == C->reach_cur) { ok = 1; break; }
            EB->stamp[q] = EB->cur; EB->queue[qt++] = q;
        }
    }
    P->grid[p] = m;
    return ok;
}

static void push_move(Ctx *C, int c, int m) {
    if (C->nm >= C->maxm) { C->fail = 1; return; }
    if (!apply_cmd(C->P, c, m)) { fprintf(stderr, "BUG illegal move\n"); exit(5); }
    C->mv_c[C->nm] = c; C->mv_m[C->nm] = m; C->nm++;
}
static int trace_on = 0;
static void exec_path(Ctx *C, int c, int goal, int lim) {
    static int cmds[8192], posv[8192];
    if (trace_on) { int a,b,d,x,y,z; xyz_of(C->P,C->P->pos[c],&a,&b,&d); xyz_of(C->P,goal,&x,&y,&z); fprintf(stderr,"   exec cube %d type %d (%d,%d,%d)->(%d,%d,%d) mis_before %d goal_tgt %d corr %d\n",c,C->P->type[c],a+C->P->ox,b+C->P->oy,d+C->P->oz,x+C->P->ox,y+C->P->oy,z+C->P->oz,misplaced(C->P,c),C->P->tgt[goal],count_correct(C->P)); }
    bfs_cube_full(C->P, C->B, c, lim);
    if (reverse_mode) {
        int n = bfs_path_pos(C->B, goal, posv, cmds);
        Problem *P = C->P;
        if (n > 0 && !is_removable(P, c)) { fprintf(stderr, "BUG rev AP\n"); exit(5); }
        for (int i = 0; i < n && !C->fail; i++) {
            if (C->nm >= C->maxm) { C->fail = 1; break; }
            P->grid[P->pos[c]] = -1; P->grid[posv[i]] = c; P->pos[c] = posv[i];
            C->mv_c[C->nm] = c; C->mv_m[C->nm] = cmds[i]; C->nm++;
        }
        if (vset) vset_add(state_hash(C->P));
        return;
    }
    int n = bfs_path(C->B, goal, cmds);
    for (int i = 0; i < n && !C->fail; i++) push_move(C, c, cmds[i]);
    if (vset) vset_add(state_hash(C->P));
}

typedef struct { int c, g, d; double s; } Cand;
static int cmp_cand(const void *a, const void *b) { double x = ((Cand *)a)->s, y = ((Cand *)b)->s; return x < y ? -1 : x > y; }
static int g_keys[MAXN];
static int cmp_key(const void *a, const void *b) { int x = g_keys[*(int *)a], y = g_keys[*(int *)b]; return x - y; }

// Relaxed local accessibility of an empty target cell q: exists an in-plane pivot from a neighbour p into q
// where pattern-empty cells are free (empty or holding a misplaced cube) and pattern-occupied cells are
// occupied or target cells (support will exist).
static inline int is_free(const Problem *P, int cell) { int g = P->grid[cell]; return g < 0 || misplaced(P, g); }
static inline int is_support(const Problem *P, int cell) { return P->grid[cell] >= 0 || P->tgt[cell] >= 0; }
static int has_entry(const Problem *P, int q) {
    for (int a = 0; a < 3; a++) for (int m = 0; m < 16; m++) {
        int p = q - P->disp[a][m];
        if (!inner(P, p) || !is_free(P, p)) continue;
        const int *sc = P->scan[a]; int ok = 1;
        for (int t = 0; t < PAT_OCC_N[m] && ok; t++) if (!is_support(P, p + sc[PAT_OCC[m][t]])) ok = 0;
        for (int t = 0; t < PAT_EMP_N[m] && ok; t++) { int cc = p + sc[PAT_EMP[m][t]]; if (cc != q && !is_free(P, cc)) ok = 0; }
        if (ok) return 1;
    }
    return 0;
}
static int ent_cells[MAXN], nent; static int use_vreach = 0, use_support = 1, no_force = 0, use_entry = 1;
// relaxed reachability: obstacles = correctly placed cubes, support = any cube or target cell
static int *rr_stamp = 0, rr_cur = 0, *rr_q = 0, rr_qt = 0; static int rr_free_support = 0;
static void relaxed_reach(Ctx *C) {
    Problem *P = C->P; int V = P->X * P->Y * P->Z;
    if (!rr_stamp) { rr_stamp = calloc(V, sizeof(int)); rr_q = malloc(sizeof(int) * V); }
    rr_cur++;
    // seed: above highest cube
    int best = -1, bz = -1;
    for (int i = 0; i < P->N; i++) { int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); if (z > bz) { bz = z; best = i; } }
    int sd = P->pos[best] + P->stride_z;
    int qh = 0, qt = 0; rr_q[qt++] = sd; rr_stamp[sd] = rr_cur;
    while (qh < qt) {
        int p = rr_q[qh++];
        for (int a = 0; a < 3; a++) {
            const int *sc = P->scan[a]; int occ[24], obs[24];
            for (int k = 0; k < 24; k++) { int cc = p + sc[k]; int g = P->grid[cc]; occ[k] = rr_free_support || (g >= 0) || (P->tgt[cc] >= 0); obs[k] = (g >= 0) && !misplaced(P, g); }
            for (int m = 0; m < 16; m++) {
                int ok = 1;
                for (int t = 0; t < PAT_OCC_N[m] && ok; t++) if (!occ[PAT_OCC[m][t]]) ok = 0;
                for (int t = 0; t < PAT_EMP_N[m] && ok; t++) if (obs[PAT_EMP[m][t]]) ok = 0;
                if (!ok) continue;
                int q = p + P->disp[a][m];
                if (rr_stamp[q] == rr_cur || !inner(P, q)) continue;
                rr_stamp[q] = rr_cur; rr_q[qt++] = q;
            }
        }
    }
    rr_qt = qt;
}
static int rr_req[2 * MAXN], nrr;
// state snapshot for invariant checks
static int req_cells[MAXN], nreq; static int esc_cubes[MAXN], nesc;
static void snapshot_invariants(Ctx *C, const Params *pr) {
    Problem *P = C->P;
    choose_seed(C); compute_reach(C);
    nreq = 0;
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && C->reach_stamp[t] == C->reach_cur) req_cells[nreq++] = t; }
    nent = 0;
    if (use_entry) for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && has_entry(P, t)) ent_cells[nent++] = t; }
    if (pr->check_trap == 2) {
        relaxed_reach(C); nrr = 0;
        for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && rr_stamp[t] == rr_cur) rr_req[nrr++] = t; }
        for (int i = 0; i < P->N; i++) if (misplaced(P, i) && rr_stamp[P->pos[i]] == rr_cur) rr_req[nrr++] = P->pos[i];
    } else
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && has_entry(P, t)) ent_cells[nent++] = t; }
    nesc = 0;
    if (pr->check_trap == 1) for (int i = 0; i < P->N; i++) if (misplaced(P, i) && escapable(C, i)) esc_cubes[nesc++] = i;
}
// hypothetically move cube c to g, check invariants, undo
static int st_clear = 0, st_dagoff = 0, st_first_dagoff = -1, st_prerec = 0, pre_recover = 1, recov_cap = 400, use_holemig = 1, st_holemig = 0, st_lar = 0; static double w_int = 0, w_sweep = 0; static int sweep_dir[3] = {0, 0, 1};
static int move_damage(Ctx *C, const Params *pr, int c, int g);
static int check_move(Ctx *C, const Params *pr, int c, int g) { return move_damage(C, pr, c, g) == 0; }
static int move_damage(Ctx *C, const Params *pr, int c, int g) {
    Problem *P = C->P; int st = P->pos[c]; int dmg = 0;
    P->grid[st] = -1; P->grid[g] = c; P->pos[c] = g;
    int ss = C->seed_cell; choose_seed(C); compute_reach(C);
    int ok = 1;
    if (use_vreach) for (int i = 0; i < nreq; i++) { int t = req_cells[i]; if (t != g && P->grid[t] < 0 && C->reach_stamp[t] != C->reach_cur) { ok = 0; dmg++; } }
    { int gx, gy, gz; xyz_of(P, g, &gx, &gy, &gz);
        for (int i = 0; i < nent; i++) { int t = ent_cells[i]; if (t == g || P->grid[t] >= 0) continue;
            int x, y, z; xyz_of(P, t, &x, &y, &z); if (abs(x - gx) > 3 || abs(y - gy) > 3 || abs(z - gz) > 3) continue;
            if (!has_entry(P, t)) { ok = 0; dmg += 2; } } }
    if (ok && pr->check_trap == 2) {
        relaxed_reach(C);
        for (int i = 0; i < nrr; i++) { int t = rr_req[i]; if (t == g || t == st) continue; if (rr_stamp[t] != rr_cur) { ok = 0; dmg += 3; } }
    }
    if (ok && pr->check_trap == 1) { int gx, gy, gz, sx, sy, sz; xyz_of(P, g, &gx, &gy, &gz); xyz_of(P, st, &sx, &sy, &sz);
        for (int i = 0; i < nesc && ok; i++) { int m = esc_cubes[i]; if (m == c || !misplaced(P, m)) continue;
            int x, y, z; xyz_of(P, P->pos[m], &x, &y, &z);
            int near = (abs(x - gx) <= 4 && abs(y - gy) <= 4 && abs(z - gz) <= 4) || (abs(x - sx) <= 4 && abs(y - sy) <= 4 && abs(z - sz) <= 4);
            if (near && !escapable(C, m)) ok = 0; } }
    P->grid[g] = -1; P->grid[st] = c; P->pos[c] = st; C->seed_cell = ss;
    return ok ? 0 : (dmg > 0 ? dmg : 1);
}

static int excl_c = -1, excl_goal = -1;   // forbid cube excl_c to go to excl_goal (undo of a parking move)
// does any productive move exist? (misplaced non-AP cube with reachable goal), ignoring cube `skip`
static int any_productive_skip(Ctx *C, int skip) {
    Problem *P = C->P; compute_ap(P, C->isap);
    for (int i = 0; i < P->N; i++) {
        if (i == skip || !misplaced(P, i) || C->isap[i]) continue;
        int d; if (bfs_cube(P, C->B, i, 1 << 29, &d) >= 0) return 1;
    }
    return 0;
}
static int any_productive(Ctx *C) { return any_productive_skip(C, -1); }
static int count_mobile_misplaced(Ctx *C) {
    Problem *P = C->P; compute_ap(P, C->isap); int n = 0;
    for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !C->isap[i]) n++;
    return n;
}

// Deadlock recovery: cheapest relocation of a mobile cube that re-enables a productive move;
// otherwise relocation maximizing #mobile misplaced cubes.
typedef struct { int c, p, d; double cost; } Opt;
static int cmp_opt(const void *a, const void *b) { double x = ((Opt *)a)->cost, y = ((Opt *)b)->cost; return x < y ? -1 : x > y; }
static int park_tabu_c[64], park_tabu_p[64], ntabu = 0, ntabu_tot = 0; static int recover_prod_only = 0;
static int recover(Ctx *C, const Params *pr) {
    Problem *P = C->P; BFS *B = C->B;
    uint64_t cur_hash = state_hash(P);
    compute_ap(P, C->isap);
    static unsigned char ap0[MAXN]; memcpy(ap0, C->isap, P->N);
    // types that have a mobile misplaced cube
    int mobtype[16] = {0};
    for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !ap0[i]) mobtype[P->type[i]] = 1;
    // empty target cells currently not virtually reachable
    choose_seed(C); compute_reach(C);
    static int holes[MAXN]; int nh = 0;
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && C->reach_stamp[t] != C->reach_cur && mobtype[P->ttype[i]]) holes[nh++] = t; }
    static Opt opts[1 << 18]; int no = 0;
    for (int i = 0; i < P->N; i++) {
        if (ap0[i]) continue;
        int mis = misplaced(P, i);
        int r = bfs_cube_full(P, B, i, pr->park_depth);
        int taken = 0;
        for (int j = 1; j < r && no < (1 << 18) && taken < 40; j++) {
            int q = B->queue[j];
            int tabu = 0; for (int t = 0; t < 64 && t < ntabu_tot; t++) if (park_tabu_c[t] == i && park_tabu_p[t] == q) tabu = 1;
            if (tabu) continue;
            if (P->tgt[q] == P->type[i] && mis) continue;
            double cost = B->dist[q] + (mis ? 0 : 3.0) + ((P->tgt[q] >= 0) ? 2.0 : 0);
            opts[no].c = i; opts[no].p = q; opts[no].d = B->dist[q]; opts[no].cost = cost + 1e-3 * rng_unif(&C->rng); no++; taken++;
        }
    }
    qsort(opts, no, sizeof(Opt), cmp_opt);
    int best_k = -1; double best_val = 0; int evals = 0, prod_k = -1;
    for (int k = 0; k < no && evals < 2000; k++) {
        int c = opts[k].c, q = opts[k].p, st = P->pos[c];
        if (vset_has(cur_hash ^ zkey(c, st) ^ zkey(c, q))) continue;
        P->grid[st] = -1; P->grid[q] = c; P->pos[c] = q;
        evals++;
        compute_ap(P, C->isap);
        int prod = 0, newmob = 0;
        int sx, sy, sz, qx, qy, qz; xyz_of(P, st, &sx, &sy, &sz); xyz_of(P, q, &qx, &qy, &qz);
        for (int i = 0; i < P->N && !prod; i++) {
            if (i == c || !misplaced(P, i) || C->isap[i]) continue;
            int changed = ap0[i];
            if (changed) newmob++;
            int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z);
            int near = (abs(x - sx) <= 4 && abs(y - sy) <= 4 && abs(z - sz) <= 4) || (abs(x - qx) <= 4 && abs(y - qy) <= 4 && abs(z - qz) <= 4);
            if (!changed && !near) continue;
            int d; if (bfs_cube(P, B, i, 60, &d) >= 0) prod = 1;
        }
        if (!prod && nh > 0) { // did a sealed hole open up?
            int ss = C->seed_cell; choose_seed(C); compute_reach(C);
            for (int h = 0; h < nh && !prod; h++) if (holes[h] != q && P->grid[holes[h]] < 0 && C->reach_stamp[holes[h]] == C->reach_cur) prod = 1;
            C->seed_cell = ss;
        }
        int lost = 0; for (int i = 0; i < P->N; i++) if (i != c && misplaced(P, i) && !ap0[i] && C->isap[i]) lost++;
        P->grid[q] = -1; P->grid[st] = c; P->pos[c] = st;
        if (prod) { prod_k = k; break; }
        double val = (newmob - lost) * 10.0 - opts[k].cost;
        if (val > best_val) { best_val = val; best_k = k; }
    }
    if (prod_k >= 0) best_k = prod_k;
    if (best_k < 0) return 0;
    if (recover_prod_only && prod_k < 0) return 0;
    int c = opts[best_k].c, st = P->pos[c];
    park_tabu_c[ntabu % 64] = c; park_tabu_p[ntabu % 64] = st; ntabu = (ntabu + 1) % 64; ntabu_tot++;
    exec_path(C, c, opts[best_k].p, opts[best_k].d);
    excl_c = c; excl_goal = st;
    C->recov++; C->asg_valid = 0; dd_valid = 0;
    return 1;
}


// ---- sealed-hole repair macro: unfill 1-2 nearby placed cubes, fill the hole, refill ----
static BFS *RB2 = 0;
// can some mobile misplaced cube of type ty reach cell h? returns cube or -1 (cube must not be in excl list)
static int find_filler(Ctx *C, int h, int ty, int ex1, int ex2) {
    Problem *P = C->P; if (!RB2) RB2 = bfs_new(P);
    compute_ap(P, C->isap);
    int hx, hy, hz; xyz_of(P, h, &hx, &hy, &hz);
    int bc[6], bd[6]; for (int b = 0; b < 6; b++) { bc[b] = -1; bd[b] = 1 << 30; }
    for (int i = 0; i < P->N; i++) {
        if (i == ex1 || i == ex2 || !misplaced(P, i) || C->isap[i] || P->type[i] != ty) continue;
        int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); int dd = abs(x - hx) + abs(y - hy) + abs(z - hz);
        for (int b = 0; b < 6; b++) if (dd < bd[b]) { for (int b2 = 5; b2 > b; b2--) { bd[b2] = bd[b2 - 1]; bc[b2] = bc[b2 - 1]; } bd[b] = dd; bc[b] = i; break; }
    }
    for (int b = 0; b < 6; b++) { if (bc[b] < 0) break; int r = bfs_cube_full(P, RB2, bc[b], 80); for (int j = 1; j < r; j++) if (RB2->queue[j] == h) return bc[b]; }
    return -1;
}
// parking spot for cube n: nearest reachable non-target cell not adjacent to h's... returns cell or -1
static int park_spot(Ctx *C, int n, int avoid) {
    Problem *P = C->P; if (!RB2) RB2 = bfs_new(P);
    int r = bfs_cube_full(P, RB2, n, 30);
    for (int j = 1; j < r; j++) { int q = RB2->queue[j]; if (P->tgt[q] >= 0 || q == avoid) continue; return q; }
    return -1;
}
static int path_to(Ctx *C, int c, int goal) { // returns dist or -1
    Problem *P = C->P; int r = bfs_cube_full(P, C->B, c, 200);
    for (int j = 1; j < r; j++) if (C->B->queue[j] == goal) return C->B->dist[goal];
    return -1;
}
static int repair_holes(Ctx *C, const Params *pr) {
    Problem *P = C->P;
    compute_ap(P, C->isap);
    int mobtype[16] = {0};
    for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !C->isap[i]) mobtype[P->type[i]] = 1;
    choose_seed(C); compute_reach(C);
    static int holes[MAXN]; int nh = 0;
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && C->reach_stamp[t] != C->reach_cur && mobtype[P->ttype[i]]) holes[nh++] = t; }
    for (int hi = 0; hi < nh; hi++) {
        int h = holes[hi], ty = P->tgt[h];
        // candidate unfill cubes: placed cubes within L_inf 2 of h
        int cand[128], ncd = 0;
        for (int dz = -2; dz <= 2; dz++) for (int dy = -2; dy <= 2; dy++) for (int dx = -2; dx <= 2; dx++) {
            int cc = h + dx + dy * P->stride_y + dz * P->stride_z; int g = P->grid[cc];
            if (g >= 0 && !misplaced(P, g) && ncd < 128) cand[ncd++] = g;
        }
        for (int a = 0; a < ncd; a++) {
            int n = cand[a]; compute_ap(P, C->isap); if (C->isap[n]) continue;
            int npos = P->pos[n]; int pk = park_spot(C, n, h); if (pk < 0) continue;
            // hypothetically park n
            P->grid[npos] = -1; P->grid[pk] = n; P->pos[n] = pk;
            int m = find_filler(C, h, ty, n, -1);
            int ok = 0;
            if (m >= 0) {
                int mpos = P->pos[m]; P->grid[mpos] = -1; P->grid[h] = m; P->pos[m] = h;
                // can n return to npos (or another empty target of its type)?
                compute_ap(P, C->isap);
                if (!C->isap[n] && path_to(C, n, npos) >= 0) ok = 1;
                P->grid[h] = -1; P->grid[mpos] = m; P->pos[m] = mpos;
            }
            P->grid[pk] = -1; P->grid[npos] = n; P->pos[n] = npos;
            if (!ok) continue;
            // execute: park n, fill h with m, return n
            int d1 = path_to(C, n, pk); exec_path(C, n, pk, d1);
            int d2 = path_to(C, m, h); if (d2 < 0) return 1; exec_path(C, m, h, d2);
            compute_ap(P, C->isap);
            int d3 = C->isap[n] ? -1 : path_to(C, n, npos); if (d3 >= 0) exec_path(C, n, npos, d3);
            C->recov++; C->asg_valid = 0;
            return C->fail ? -1 : 1;
        }
    }
    return 0;
}
static int do_recovery(Ctx *C, const Params *pr) {
    { int r = repair_holes(C, pr); if (r != 0) return r; }
    for (int it = 0; it < 30; it++) {
        if (C->recov > recov_cap || C->fail) return -1;
        if (!recover(C, pr)) return -1;
        if (any_productive_skip(C, excl_c)) return 1;
    }
    return -1;
}
static inline double proxy_cost(const Problem *P, const Params *pr, int pa, int pb) {
    int ax, ay, az, bx, by, bz; xyz_of(P, pa, &ax, &ay, &az); xyz_of(P, pb, &bx, &by, &bz);
    int dx = abs(ax - bx), dy = abs(ay - by), dz = abs(az - bz);
    int L1 = dx + dy + dz, mx = dx > dy ? dx : dy; if (dz > mx) mx = dz;
    int ds = mx > (L1 + 1) / 2 ? mx : (L1 + 1) / 2;
    return pr->alpha * ds + (1 - pr->alpha) * L1;
}
static void compute_assignment(Ctx *C, const Params *pr) {
    Problem *P = C->P;
    for (int i = 0; i < P->N; i++) C->asg[i] = -1;
    static int cs[MAXN], ts[MAXN];
    for (int ty = 0; ty < P->ntypes; ty++) {
        int nc = 0, nt = 0;
        for (int i = 0; i < P->N; i++) if (P->type[i] == ty && misplaced(P, i)) cs[nc++] = i;
        for (int i = 0; i < P->N; i++) if (P->ttype[i] == ty && !filled_ok(P, P->tcell[i])) ts[nt++] = i;
        if (nc == 0) continue;
        if (nc != nt) { fprintf(stderr, "assignment size mismatch %d %d\n", nc, nt); exit(7); }
        double *a = malloc(sizeof(double) * nc * nc), *u = malloc(sizeof(double) * nc), *v = malloc(sizeof(double) * nc); int *as = malloc(sizeof(int) * nc);
        for (int r = 0; r < nc; r++) for (int k = 0; k < nc; k++) a[r * nc + k] = proxy_cost(P, pr, P->pos[cs[r]], P->tcell[ts[k]]);
        hungarian(nc, a, as, u, v);
        for (int r = 0; r < nc; r++) { C->asg[cs[r]] = ts[as[r]]; C->au[cs[r]] = u[r]; }
        for (int k = 0; k < nc; k++) C->av[ts[k]] = v[k];
        free(a); free(u); free(v); free(as);
    }
    C->steps_since_asg = 0; C->asg_valid = 1;
}
static inline double reduced_cost(Ctx *C, const Params *pr, int c, int gcell) {
    int t = tidx_of[gcell];
    double rc = proxy_cost(C->P, pr, C->P->pos[c], gcell) - C->au[c] - C->av[t];
    return rc < 0 ? 0 : rc;
}

// When every productive move would seal a pocket: try a relocation (misplaced cubes first, then placed)
// that makes one of the endangered empty target cells reachable from outside; mark it as priority goal.
static int prio_cell = -1; static int sup_attempts[MAXN];
static int support_relocate(Ctx *C, const Params *pr, int *urg, int nu) {
    Problem *P = C->P; BFS *B = C->B;
    uint64_t cur_hash = state_hash(P);
    compute_ap(P, C->isap);
    static unsigned char ap0[MAXN]; memcpy(ap0, C->isap, P->N);
    static Opt opts[1 << 17]; int no = 0;
    for (int i = 0; i < P->N; i++) {
        if (ap0[i]) continue;
        int mis = misplaced(P, i);
        int r = bfs_cube_full(P, B, i, pr->park_depth);
        int taken = 0;
        for (int j = 1; j < r && no < (1 << 17) && taken < 30; j++) {
            int q = B->queue[j];
            if (P->tgt[q] >= 0 && !(mis && P->tgt[q] == P->type[i])) continue; // don't park on target cells
            double cost = B->dist[q] + (mis ? 0 : 4.0);
            opts[no].c = i; opts[no].p = q; opts[no].d = B->dist[q]; opts[no].cost = cost + 1e-3 * rng_unif(&C->rng); no++; taken++;
        }
    }
    qsort(opts, no, sizeof(Opt), cmp_opt);
    for (int k = 0, ev = 0; k < no && ev < 1200; k++) {
        int c = opts[k].c, q = opts[k].p, st = P->pos[c];
        if (vset_has(cur_hash ^ zkey(c, st) ^ zkey(c, q))) continue;
        ev++;
        P->grid[st] = -1; P->grid[q] = c; P->pos[c] = q;
        int ss = C->seed_cell; choose_seed(C); compute_reach(C);
        int hit = -1;
        for (int u = 0; u < nu && hit < 0; u++) {
            int uc = urg[u];
            if (P->grid[uc] >= 0 || C->reach_stamp[uc] != C->reach_cur) continue;
            if (sup_attempts[tidx_of[uc]] >= 2) continue;
            // verify with a real mobile cube of the right type (nearest few by L1)
            compute_ap(P, C->isap);
            int ux, uy, uz; xyz_of(P, uc, &ux, &uy, &uz);
            int bestc[4] = {-1, -1, -1, -1}, bestd[4] = {1 << 30, 1 << 30, 1 << 30, 1 << 30};
            for (int i = 0; i < P->N; i++) {
                if (!misplaced(P, i) || C->isap[i] || P->type[i] != P->tgt[uc]) continue;
                int x, y, z; xyz_of(P, P->pos[i], &x, &y, &z); int dd = abs(x - ux) + abs(y - uy) + abs(z - uz);
                for (int b = 0; b < 4; b++) if (dd < bestd[b]) { for (int b2 = 3; b2 > b; b2--) { bestd[b2] = bestd[b2 - 1]; bestc[b2] = bestc[b2 - 1]; } bestd[b] = dd; bestc[b] = i; break; }
            }
            for (int b = 0; b < 4 && hit < 0; b++) {
                if (bestc[b] < 0) break;
                int r = bfs_cube_full(P, B, bestc[b], 60);
                for (int j = 1; j < r; j++) if (B->queue[j] == uc) { hit = uc; break; }
            }
        }
        P->grid[q] = -1; P->grid[st] = c; P->pos[c] = st; C->seed_cell = ss;
        if (hit >= 0) {
            exec_path(C, c, q, opts[k].d);
            sup_attempts[tidx_of[hit]]++;
            prio_cell = hit; C->recov++; C->asg_valid = 0;
            return 1;
        }
    }
    return 0;
}

// Move a misplaced cube that blocks the corridor (or occupies) a DAG-allowed empty target cell.
static int clear_blockers(Ctx *C, const Params *pr) {
    Problem *P = C->P; BFS *B = C->B;
    if (!dag_on || !dyn_dag || !dd_valid) return 0;
    compute_ap(P, C->isap);
    uint64_t cur_hash = state_hash(P);
    static unsigned char isblk[MAXN]; memset(isblk, 0, P->N);
    static unsigned char oncor[1 << 22]; static int cor_list[1 << 16]; int ncl = 0;
    int nblk = 0;
    for (int i = 0; i < P->N; i++) {
        int t = P->tcell[i]; if (filled_ok(P, t) || !ddag_allows(P, t)) continue;
        int g = P->grid[t]; if (g >= 0 && misplaced(P, g)) { if (!isblk[g]) { isblk[g] = 1; nblk++; } }
        if (dd_cor_start[2 * i] < 0) continue;
        for (int k = dd_cor_start[2 * i]; k < dd_cor_start[2 * i + 1]; k++) {
            int cc = dd_cor[k]; if (!oncor[cc] && ncl < (1 << 16)) { oncor[cc] = 1; cor_list[ncl++] = cc; }
            int gg = P->grid[cc]; if (gg >= 0 && misplaced(P, gg) && !isblk[gg]) { isblk[gg] = 1; nblk++; }
        }
    }
    int best_c = -1, best_q = -1, best_d = 1 << 30;
    for (int i = 0; i < P->N; i++) {
        if (!isblk[i] || C->isap[i]) continue;
        int r = bfs_cube_full(P, B, i, 20);
        for (int j = 1; j < r; j++) {
            int q = B->queue[j]; int d = B->dist[q];
            if (d >= best_d) break;
            if (oncor[q]) continue;
            int prod = (P->tgt[q] == P->type[i]) && ddag_allows(P, q);
            if (P->tgt[q] >= 0 && !prod) continue;   // don't park on target cells
            if (vset_has(cur_hash ^ zkey(i, P->pos[i]) ^ zkey(i, q))) continue;
            best_c = i; best_q = q; best_d = d; break;
        }
    }
    for (int k = 0; k < ncl; k++) oncor[cor_list[k]] = 0;
    if (best_c < 0) return 0;
    exec_path(C, best_c, best_q, best_d);
    C->recov++; C->asg_valid = 0;
    return C->fail ? -1 : 1;
}

// ---- hole migration: relay chain of same-type placed cubes moving a hole to where a free cube can fill it ----
static BFS *HB = 0;
static int hm_reach(Ctx *C, int cube, int x, int lim) {   // dist from cube to x or -1 (current grid)
    Problem *P = C->P; if (!HB) HB = bfs_new(P);
    int r = bfs_cube_full(P, HB, cube, lim);
    for (int j = 1; j < r; j++) if (HB->queue[j] == x) return HB->dist[x];
    return -1;
}
// temporarily set "hole at x" relative to base hole h: move cube at x to h
static inline void hm_set(Problem *P, int h, int x, int *moved) {
    if (x == h) { *moved = -1; return; }
    int q = P->grid[x]; *moved = q; P->grid[h] = q; P->pos[q] = h; P->grid[x] = -1;
}
static inline void hm_unset(Problem *P, int h, int x, int moved) {
    if (moved < 0) return;
    P->grid[x] = moved; P->pos[moved] = x; P->grid[h] = -1;
}
static int hole_migrate(Ctx *C, const Params *pr) {
    Problem *P = C->P;
    compute_ap(P, C->isap);
    int mobtype[16] = {0};
    for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !C->isap[i]) mobtype[P->type[i]] = 1;
    static int hl[MAXN]; int nh = 0;
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && mobtype[P->ttype[i]]) hl[nh++] = t; }
    for (int hi = 0; hi < nh && hi < 40; hi++) {
        int h = hl[hi], ty = P->tgt[h];
        // Dijkstra over hole positions
        enum { MAXH = 256 };
        int node[MAXH], par[MAXH], cost[MAXH], done[MAXH]; int nn = 0;
        node[nn] = h; par[nn] = -1; cost[nn] = 0; done[nn] = 0; nn++;
        int goal = -1, filler = -1, expansions = 0;
        while (expansions < 50) {
            int bi = -1; for (int k = 0; k < nn; k++) if (!done[k] && (bi < 0 || cost[k] < cost[bi])) bi = k;
            if (bi < 0) break;
            done[bi] = 1; expansions++;
            int x = node[bi], mv;
            hm_set(P, h, x, &mv);
            compute_ap(P, C->isap);
            // goal test: nearest mobile misplaced cubes of type ty
            int xx, xy, xz; xyz_of(P, x, &xx, &xy, &xz);
            int bc[4] = {-1, -1, -1, -1}, bd[4] = {1 << 30, 1 << 30, 1 << 30, 1 << 30};
            for (int i = 0; i < P->N; i++) {
                if (!misplaced(P, i) || C->isap[i] || P->type[i] != ty) continue;
                int a, b, c; xyz_of(P, P->pos[i], &a, &b, &c); int dd = abs(a - xx) + abs(b - xy) + abs(c - xz);
                for (int k = 0; k < 4; k++) if (dd < bd[k]) { for (int k2 = 3; k2 > k; k2--) { bd[k2] = bd[k2 - 1]; bc[k2] = bc[k2 - 1]; } bd[k] = dd; bc[k] = i; break; }
            }
            for (int k = 0; k < 4 && goal < 0; k++) { if (bc[k] < 0) break; if (bi > 0 && hm_reach(C, bc[k], x, 60) >= 0) { goal = bi; filler = bc[k]; } }
            if (goal >= 0) { hm_unset(P, h, x, mv); break; }
            // expand: placed same-type cubes within Linf 3 that can move into x
            for (int dz = -3; dz <= 3; dz++) for (int dy = -3; dy <= 3; dy++) for (int dx = -3; dx <= 3; dx++) {
                int y = x + dx + dy * P->stride_y + dz * P->stride_z; int q = P->grid[y];
                if (q < 0 || misplaced(P, q) || P->type[q] != ty || C->isap[q]) continue;
                int seen = 0; for (int k = 0; k < nn; k++) if (node[k] == y) { seen = 1; break; }
                if (seen || nn >= MAXH) continue;
                int d = hm_reach(C, q, x, 8); if (d < 0) continue;
                node[nn] = y; par[nn] = bi; cost[nn] = cost[bi] + d; done[nn] = 0; nn++;
            }
            hm_unset(P, h, x, mv);
        }
        if (goal < 0) continue;
        // reconstruct chain h=x0 <- x1 <- ... <- xk(goal)
        int chain[MAXH], nc = 0; for (int k = goal; k >= 0; k = par[k]) chain[nc++] = node[k];
        // chain[nc-1] = h ... chain[0] = goal. execute relays from h outward
        for (int k = nc - 1; k >= 1; k--) {
            int dst = chain[k], src = chain[k - 1]; int q = P->grid[src];
            if (q < 0) return 1;
            compute_ap(P, C->isap); if (C->isap[q]) return 1;
            int d = hm_reach(C, q, dst, 12); if (d < 0) return 1;
            exec_path(C, q, dst, d);
        }
        int d = hm_reach(C, filler, chain[0], 80);
        compute_ap(P, C->isap);
        if (d >= 0 && !C->isap[filler]) exec_path(C, filler, chain[0], d);
        C->recov++; C->asg_valid = 0; dd_valid = 0; st_holemig++;
        return C->fail ? -1 : 1;
    }
    return 0;
}

// Verified 3-step macro: park a placed cube n, fill hole h with a free cube m, return n to an empty target of its type.
static int lookahead_repair(Ctx *C, const Params *pr) {
    Problem *P = C->P;
    compute_ap(P, C->isap);
    int mobtype[16] = {0};
    static int mob[MAXN]; int nmob = 0;
    for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !C->isap[i]) { mobtype[P->type[i]] = 1; mob[nmob++] = i; }
    static int hl[MAXN]; int nh = 0;
    for (int i = 0; i < P->N; i++) { int t = P->tcell[i]; if (P->grid[t] < 0 && mobtype[P->ttype[i]]) hl[nh++] = t; }
    static unsigned char candmark[MAXN]; static int cand[MAXN];
    int tries = 0;
    for (int hi = 0; hi < nh; hi++) {
        int h = hl[hi], ty = P->tgt[h];
        int ncd = 0; memset(candmark, 0, P->N);
        // placed cubes near h, and near mobile misplaced cubes of type ty
        for (int pass = 0; pass < 2; pass++) {
            int centers[64], ncen = 0;
            if (pass == 0) centers[ncen++] = h;
            else for (int k = 0; k < nmob && ncen < 64; k++) if (P->type[mob[k]] == ty) centers[ncen++] = P->pos[mob[k]];
            int R = pass == 0 ? 3 : 2;
            for (int ci = 0; ci < ncen; ci++) for (int dz = -R; dz <= R; dz++) for (int dy = -R; dy <= R; dy++) for (int dx = -R; dx <= R; dx++) {
                int cc = centers[ci] + dx + dy * P->stride_y + dz * P->stride_z; int g = P->grid[cc];
                if (g >= 0 && !misplaced(P, g) && !candmark[g]) { candmark[g] = 1; cand[ncd++] = g; }
            }
        }
        for (int a = 0; a < ncd; a++) {
            int n = cand[a]; compute_ap(P, C->isap); if (C->isap[n]) continue;
            if (++tries > 600) return 0;
            int npos = P->pos[n];
            if (!RB2) RB2 = bfs_new(P);
            int r = bfs_cube_full(P, RB2, n, 12);
            int spots[3], nsp = 0;
            for (int j = 1; j < r && nsp < 3; j++) { int q = RB2->queue[j]; if (P->tgt[q] >= 0 || q == h) continue; spots[nsp++] = q; }
            for (int si = 0; si < nsp; si++) {
                int pk = spots[si];
                P->grid[npos] = -1; P->grid[pk] = n; P->pos[n] = pk;
                int m = find_filler(C, h, ty, n, -1);
                int ok = 0, ret = -1;
                if (m >= 0) {
                    int mpos = P->pos[m]; P->grid[mpos] = -1; P->grid[h] = m; P->pos[m] = h;
                    compute_ap(P, C->isap);
                    if (!C->isap[n]) {
                        int rr = bfs_cube_full(P, RB2, n, 40);
                        for (int j = 1; j < rr; j++) { int q = RB2->queue[j]; if (P->tgt[q] == P->type[n] && dag_allows(P, q)) { ret = q; break; } }
                        if (ret >= 0) ok = 1;
                    }
                    P->grid[h] = -1; P->grid[mpos] = m; P->pos[m] = mpos;
                }
                P->grid[pk] = -1; P->grid[npos] = n; P->pos[n] = npos;
                if (!ok) continue;
                int d1 = path_to(C, n, pk); if (d1 < 0) continue;
                exec_path(C, n, pk, d1);
                int d2 = path_to(C, m, h); if (d2 >= 0) exec_path(C, m, h, d2);
                compute_ap(P, C->isap);
                int d3 = C->isap[n] ? -1 : path_to(C, n, ret); if (d3 >= 0) exec_path(C, n, ret, d3);
                C->recov++; C->asg_valid = 0; dd_valid = 0;
                return C->fail ? -1 : 1;
            }
        }
    }
    return 0;
}
static int greedy_collect_and_move(Ctx *C, const Params *pr, int *order, int no, int best);
// One greedy step. returns 1 if progress, 0 if finished, -1 if failure
static int greedy_step(Ctx *C, const Params *pr) {
    Problem *P = C->P; BFS *B = C->B;
    static int order[MAXN];
    if (count_correct(P) == P->N) return 0;
    if (pr->lam > 0 && (!C->asg_valid || C->steps_since_asg >= pr->reassign)) compute_assignment(C, pr);
    if (dag_on && dyn_dag && (!dd_valid || dd_steps >= dd_every)) compute_dag_dynamic(C);
    dd_steps++;
    relaxed_reach(C);
    { static int *dm = 0; static int dcur = 0; if (!dm) dm = calloc(P->X * P->Y * P->Z, sizeof(int)); dcur++;
      for (int k = 0; k < rr_qt; k++) dm[rr_q[k]] = dcur; dag_rr_stamp = dm; dag_rr_cur = dcur; }
    compute_ap(P, C->isap);
    int no = 0;
    for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !C->isap[i] && i != excl_c) order[no++] = i;
    for (int i = no - 1; i > 0; i--) { int j = rng_next(&C->rng) % (i + 1); int t = order[i]; order[i] = order[j]; order[j] = t; }
    for (int i = 0; i < no; i++) g_keys[order[i]] = C->est[order[i]];
    qsort(order, no, sizeof(int), cmp_key);
    int best = 1 << 29;
    for (int k = 0; k < no; k++) {
        int c = order[k], d;
        int lim = best >= (1 << 29) ? best : best + pr->slack;
        int g = bfs_cube(P, B, c, lim, &d);
        if (g < 0) { C->est[c] = (lim >= (1 << 29) ? 1000 : lim + 1); continue; }
        C->est[c] = d; if (d < best) best = d;
    }
    if (best >= (1 << 29) && (excl_c >= 0 || excl_goal >= 0)) {   // exclusions blocked everything: drop them
        excl_c = -1; excl_goal = -1;
        no = 0; for (int i = 0; i < P->N; i++) if (misplaced(P, i) && !C->isap[i]) order[no++] = i;
        for (int k = 0; k < no; k++) { int c = order[k], d; int g = bfs_cube(P, B, c, best >= (1 << 29) ? best : best + pr->slack, &d); if (g >= 0) { C->est[c] = d; if (d < best) best = d; } }
    }
    if (best >= (1 << 29) && dag_on && dyn_dag && dd_steps > 1) {  // stale dynamic DAG: recompute and retry
        compute_dag_dynamic(C);
        for (int k = 0; k < no; k++) { int c = order[k], d; int g = bfs_cube(P, B, c, best >= (1 << 29) ? best : best + pr->slack, &d); if (g >= 0) { C->est[c] = d; if (d < best) best = d; } }
    }
    if (best >= (1 << 29) && dag_on && dyn_dag) { int r = clear_blockers(C, pr); if (r != 0) { st_clear++; return r; } }
    if (best >= (1 << 29) && C->recov > recov_cap) return -1;
    if (best >= (1 << 29)) { int r = lookahead_repair(C, pr); if (r != 0) { st_lar++; return r; } }
    if (best >= (1 << 29) && use_holemig) { int r = hole_migrate(C, pr); if (r != 0) return r; }
    if (best >= (1 << 29) && dag_on && pre_recover) { recover_prod_only = 1; int r = recover(C, pr); recover_prod_only = 0; if (r != 0) { st_prerec++; return C->fail ? -1 : 1; } }
    if (best >= (1 << 29) && dag_on) {   // soft DAG: retry without it
        st_dagoff++; if (st_first_dagoff < 0) st_first_dagoff = count_correct(P);
        dag_on = 0;
        for (int k = 0; k < no; k++) { int c = order[k], d; int g = bfs_cube(P, B, c, best >= (1 << 29) ? best : best + pr->slack, &d); if (g >= 0) { C->est[c] = d; if (d < best) best = d; } }
        if (best >= (1 << 29)) { dag_on = 1; return do_recovery(C, pr); }
        int r = greedy_collect_and_move(C, pr, order, no, best);
        dag_on = 1; return r;
    }
    if (best >= (1 << 29)) return do_recovery(C, pr);
    return greedy_collect_and_move(C, pr, order, no, best);
}
static int greedy_collect_and_move(Ctx *C, const Params *pr, int *order, int no, int best) {
    Problem *P = C->P; BFS *B = C->B; static Cand cands[1 << 17];
    snapshot_invariants(C, pr);
    compute_ap(P, C->isap);
    int chosen = -1, nc = 0, min_dmg = 1 << 30, have_forced = 0; Cand forced_c;
    int lims[4] = {best + pr->slack + pr->window, best + pr->slack + pr->window + 4, best + pr->slack + pr->window + 10, 1 << 20};
    int prevlim = -1;
    for (int li = 0; li < 4 && chosen < 0; li++) {
    int lim = lims[li];
    nc = 0;
    for (int k = 0; k < no; k++) {
        int c = order[k]; if (C->est[c] > lim && li < 3) continue;
        double ub = 0;
        if (pr->w_unlock != 0) {
            int p = P->pos[c], nn = 0, nbm = -1;
            for (int h = 0; h < 6; h++) { int v = P->grid[p + P->nb6[h]]; if (v >= 0) { nn++; nbm = v; } }
            if (nn == 1 && misplaced(P, nbm) && C->isap[nbm]) ub = pr->w_unlock;
        }
        int r = bfs_cube_full(P, B, c, lim);
        for (int j = 1; j < r; j++) {
            int q = B->queue[j];
            if (P->tgt[q] != P->type[c]) continue;
            if (B->dist[q] <= prevlim) continue;
            if (q == excl_goal) continue;
            if (!onion_allows(P, q)) continue;
            int nbr = 0; for (int h = 0; h < 6; h++) { int v = P->grid[q + P->nb6[h]]; if (v >= 0 && v != c) nbr++; }
            int x, y, z; xyz_of(P, q, &x, &y, &z);
            double far = sqrt((x - C->cx) * (x - C->cx) + (y - C->cy) * (y - C->cy) + (z - C->cz) * (z - C->cz));
            double s = B->dist[q] - pr->w_nbr * nbr - ub + pr->w_far * far;
            if (pr->lam > 0) s += pr->lam * reduced_cost(C, pr, c, q);
            if (q == prio_cell) s -= 1000;
            if (w_sweep != 0) { int sx_, sy_, sz_; xyz_of(P, q, &sx_, &sy_, &sz_); s += w_sweep * (sweep_dir[0] * sx_ + sweep_dir[1] * sy_ + sweep_dir[2] * sz_); }
            if (w_int != 0) { int tn = 0; for (int h = 0; h < 6; h++) if (P->tgt[q + P->nb6[h]] >= 0) tn++; s -= w_int * tn; }
            if (pr->temp > 0) s += -pr->temp * log(rng_unif(&C->rng) + 1e-12); else s += 1e-6 * rng_unif(&C->rng);
            if (nc < (1 << 17)) { cands[nc].c = c; cands[nc].g = q; cands[nc].d = B->dist[q]; cands[nc].s = s; nc++; }
        }
    }
    qsort(cands, nc, sizeof(Cand), cmp_cand);
    for (int k = 0; k < nc && k < 600; k++) {
        int dm = move_damage(C, pr, cands[k].c, cands[k].g);
        if (getenv("DBG_CANDS") && C->forced == atoi(getenv("DBG_CANDS")) && k < 30) {
            int x,y,z; xyz_of(P,cands[k].g,&x,&y,&z); fprintf(stderr,"  li%d cand %d: cube %d type %d -> (%d,%d,%d) d=%d dmg=%d\n",li,k,cands[k].c,P->type[cands[k].c],x+P->ox,y+P->oy,z+P->oz,cands[k].d,dm);
            if (dm) { int c=cands[k].c,g=cands[k].g,st=P->pos[c]; P->grid[st]=-1; P->grid[g]=c; P->pos[c]=g; relaxed_reach(C);
              for (int i=0;i<nrr;i++){int t=rr_req[i]; if(t==g||t==st) continue; if(rr_stamp[t]!=rr_cur){int xx,yy,zz; xyz_of(P,t,&xx,&yy,&zz); fprintf(stderr,"      lost (%d,%d,%d) %s\n",xx+P->ox,yy+P->oy,zz+P->oz,P->grid[t]>=0?"cube":"tgt");}}
              P->grid[g]=-1; P->grid[st]=c; P->pos[c]=st; } }
        if (dm == 0) { chosen = k; break; }
        if (k < 64 && dm < min_dmg) { min_dmg = dm; forced_c = cands[k]; have_forced = 1; }
    }
    prevlim = lim;
    }
    if (chosen < 0 && have_forced && use_support) {
        // endangered cells of the least-damaging candidate
        int c = forced_c.c, g = forced_c.g, st = P->pos[c]; static int urg[MAXN]; int nu = 0;
        P->grid[st] = -1; P->grid[g] = c; P->pos[c] = g; relaxed_reach(C);
        for (int i = 0; i < nrr; i++) { int t = rr_req[i]; if (t == g || t == st) continue; if (rr_stamp[t] != rr_cur && P->grid[t] < 0 && P->tgt[t] >= 0) urg[nu++] = t; }
        P->grid[g] = -1; P->grid[st] = c; P->pos[c] = st;
        if (nu > 0 && support_relocate(C, pr, urg, nu)) return C->fail ? -1 : 1;
    }
    if (chosen < 0 && !have_forced && (excl_c >= 0 || excl_goal >= 0)) {   // exclusions removed all candidates: retry without
        excl_c = -1; excl_goal = -1;
        return greedy_collect_and_move(C, pr, order, no, best);
    }
    if (chosen < 0) {
        if (!have_forced || no_force) return do_recovery(C, pr);
        C->forced++; cands[0] = forced_c; chosen = 0;
        if (getenv("DBG_NBHD") && C->forced == 1) {
          int c = forced_c.c, g = forced_c.g, st = P->pos[c]; P->grid[st] = -1; P->grid[g] = c; P->pos[c] = g; relaxed_reach(C);
          int lostc = -1; for (int i = 0; i < nrr; i++) { int t = rr_req[i]; if (t == g || t == st) continue; if (rr_stamp[t] != rr_cur) { lostc = t; break; } }
          P->grid[g] = -1; P->grid[st] = c; P->pos[c] = st;
          if (lostc >= 0) { int lx,ly,lz; xyz_of(P,lostc,&lx,&ly,&lz); int gx,gy,gz; xyz_of(P,g,&gx,&gy,&gz);
            fprintf(stderr,"NBHD around lost (%d,%d,%d); fill target (%d,%d,%d). legend: P placed, m misplaced, o empty target, . empty, X=lost, G=fill\n",lx+P->ox,ly+P->oy,lz+P->oz,gx+P->ox,gy+P->oy,gz+P->oz);
            for (int dz=-2; dz<=2; dz++){ fprintf(stderr," z=%d\n",lz+dz+P->oz); for(int dy=2;dy>=-2;dy--){ fprintf(stderr,"   "); for(int dx=-2;dx<=2;dx++){ int cc=lostc+dx+dy*P->stride_y+dz*P->stride_z; char ch='.'; int gg=P->grid[cc]; if(cc==lostc) ch='X'; else if(cc==g) ch='G'; else if(gg>=0) ch = misplaced(P,gg)?'m':'P'; else if(P->tgt[cc]>=0) ch='o'; fputc(ch,stderr);} fputc('\n',stderr);} } } }
        if (getenv("DBG_FORCED")) { int x,y,z; xyz_of(P, forced_c.g, &x,&y,&z); fprintf(stderr, "FORCED #%d at nm %d: cube %d -> (%d,%d,%d) d=%d dmg=%d ncands=%d nrr=%d\n", C->forced, C->nm, forced_c.c, x+P->ox,y+P->oy,z+P->oz, forced_c.d, min_dmg, nc, nrr);
          // detail damage
          int c = forced_c.c, g = forced_c.g, st = P->pos[c]; P->grid[st] = -1; P->grid[g] = c; P->pos[c] = g; relaxed_reach(C);
          for (int i = 0; i < nrr; i++) { int t = rr_req[i]; if (t == g || t == st) continue; if (rr_stamp[t] != rr_cur) { int xx,yy,zz; xyz_of(P,t,&xx,&yy,&zz); int gg = P->grid[t]; fprintf(stderr, "   lost (%d,%d,%d) %s\n", xx+P->ox,yy+P->oy,zz+P->oz, gg>=0 ? "misplaced-cube" : "empty-target"); } }
          P->grid[g] = -1; P->grid[st] = c; P->pos[c] = st; }
    }
    if (cands[chosen].g == prio_cell) prio_cell = -1;
    if (pr->lam > 0 && C->asg[cands[chosen].c] != tidx_of[cands[chosen].g]) C->asg_valid = 0;
    exec_path(C, cands[chosen].c, cands[chosen].g, cands[chosen].d);
    C->steps_since_asg++;
    excl_c = -1; excl_goal = -1;
    return C->fail ? -1 : 1;
}

// run greedy until done; returns 1 if complete
static int prio_cell; static int sup_attempts[MAXN];
static int run_greedy(Ctx *C, const Params *pr) {
    prio_cell = -1; dd_valid = 0; memset(sup_attempts, 0, sizeof(sup_attempts));
    vset_clear(); vset_add(state_hash(C->P));
    C->asg_valid = 0; C->steps_since_asg = 0;
    ntabu = 0; ntabu_tot = 0; excl_c = -1; excl_goal = -1;
    while (1) {
        int r = greedy_step(C, pr);
        if (r == 0) return 1;
        if (r < 0) return 0;
    }
}
#endif
