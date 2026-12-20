#include <bits/stdc++.h>
using namespace std;
constexpr int MAXN = 1600, SIDE = 64, SZ = SIDE * SIDE * SIDE;
constexpr int dirs[] = {1, -1, 64, -64, 4096, -4096};
int pack(int x, int y, int z) { return ((z + 17) * 64 + y + 10) * 64 + x + 14; }
int xx(int p) { return p & 63; }
int yy(int p) { return p / 64 & 63; }
int zz(int p) { return p >> 12; }
int man(int p, int q) { return abs(xx(p) - xx(q)) + abs(yy(p) - yy(q)) + abs(zz(p) - zz(q)); }
int cheb(int p, int q) { return max({abs(xx(p) - xx(q)), abs(yy(p) - yy(q)), abs(zz(p) - zz(q))}); }
int n;
mt19937 gen;
inline double rnd() { return gen() * (1.0 / 4294967296.0); }
int verbose = 0;
struct Cmd {
    int i, d;
};
struct Board {
    int at[SZ], pos[MAXN], typ[MAXN], num[MAXN], low[MAXN], tm;
    bool cut[MAXN];
    vector<Cmd> path;
    // The four directions are defined in the same orientation as ESA's plane coordinates.
    // A moving cube touches support at a. Its tangential direction is b.
    template <int X, int Y> inline int movement(int p) {
        int *s = at + p;
        if (s[Y] && s[Y + X] && !s[X] && !s[-Y] && !s[X - Y])
            return p + X;
        if (s[-X] && s[Y - X] && !s[Y] && !s[Y + X] && !s[X])
            return p + Y;
        if (s[-Y] && s[-Y - X] && !s[-X] && !s[Y - X] && !s[Y])
            return p - X;
        if (s[X] && s[X - Y] && !s[-Y] && !s[-X] && !s[-Y - X])
            return p - Y;
        if (s[-Y] && !s[-2 * X - Y] && !s[-X - Y] && !s[-2 * X] && !s[-X] && !s[-X + Y] && !s[Y])
            return p - X - Y;
        if (s[Y] && !s[X + Y] && !s[2 * X + Y] && !s[X] && !s[2 * X] && !s[-Y] && !s[X - Y])
            return p + X + Y;
        if (s[-X] && !s[X] && !s[-X + Y] && !s[Y] && !s[X + Y] && !s[2 * Y - X] && !s[2 * Y])
            return p - X + Y;
        if (s[X] && !s[-X] && !s[-X - Y] && !s[-Y] && !s[X - Y] && !s[-2 * Y] && !s[-2 * Y + X])
            return p + X - Y;
        return 0;
    }
    inline int move(int p, int d) {
        switch (d) {
        case 0:
            return movement<1, 64>(p);
        case 1:
            return movement<-1, 64>(p);
        case 2:
            return movement<64, 4096>(p);
        case 3:
            return movement<-64, 4096>(p);
        case 4:
            return movement<1, 4096>(p);
        default:
            return movement<-1, 4096>(p);
        }
    }
    inline int neigh(int p) {
        int k = 0;
        for (int u : dirs)
            k += !!at[p + u];
        return k;
    }
    void dfs(int i, int parent) {
        num[i] = low[i] = ++tm;
        int kids = 0;
        for (int d : dirs) {
            int j = at[pos[i] + d];
            if (!j || j == parent)
                continue;
            if (num[j])
                low[i] = min(low[i], num[j]);
            else {
                dfs(j, i);
                kids++;
                low[i] = min(low[i], low[j]);
                if (parent && low[j] >= num[i])
                    cut[i] = true;
            }
        }
        if (!parent && kids >= 2)
            cut[i] = true;
    }
    void cuts() {
        tm = 0;
        memset(num, 0, (n + 1) * sizeof(int));
        memset(cut, 0, n + 1);
        dfs(1, 0);
        if (tm < n) {
            cerr << "disconnected\n";
            abort();
        }
    }
    inline void relocate(int i, int p) {
        at[pos[i]] = 0;
        at[p] = i;
        pos[i] = p;
    }
    inline bool vacant(int p) { return !at[p]; }
    void load() {
        for (int i = 1; i <= n; i++) {
            int x, y, z;
            cin >> x >> y >> z >> typ[i];
            pos[i] = pack(x, y, z);
            at[pos[i]] = i;
        }
        cuts();
    }
} b[2];
int seen[SZ], previous_pos[SZ], how[SZ], dist0[SZ], q[SZ], stamp;
template <typename Fun> inline int explore(Board &a, int p, int depth, int maxcount, Fun visit) {
    int i = a.at[p];
    if (i && a.cut[i])
        return 1;
    int h = 0, t = 0;
    q[t++] = p;
    seen[p] = ++stamp;
    dist0[p] = 0;
    a.at[p] = 0;
    while (h < t && t < maxcount) {
        int v = q[h++];
        if (dist0[v] >= depth)
            break;
        for (int d = 0; d < 6; d++) {
            int w = a.move(v, d);
            if (!w || seen[w] == stamp)
                continue;
            if (xx(w) < 3 || xx(w) > 60 || yy(w) < 3 || yy(w) > 60 || zz(w) < 3 || zz(w) > 60)
                continue;
            seen[w] = stamp;
            previous_pos[w] = v;
            how[w] = d;
            dist0[w] = dist0[v] + 1;
            q[t++] = w;
            if (visit(w, dist0[w])) {
                a.at[p] = i;
                return t;
            }
        }
    }
    a.at[p] = i;
    return t;
}
void take(Board &a, int i, int p) {
    int old = a.pos[i];
    if (p == old)
        return;
    explore(a, old, 10000, SZ, [&](int w, int) { return w == p; });
    if (seen[p] != stamp) {
        cerr << "unreachable\n";
        abort();
    }
    int from = a.path.size();
    for (int v = p; v != old; v = previous_pos[v])
        a.path.push_back({i, how[v]});
    reverse(a.path.begin() + from, a.path.end());
    a.relocate(i, p);
}
bool equalcell(int p) { return b[0].at[p] && b[1].at[p] && b[0].typ[b[0].at[p]] == b[1].typ[b[1].at[p]]; }
// A reduced-cost assignment heuristic over all unmatched positions.
double euclid(int p, int q) {
    int x = xx(p) - xx(q), y = yy(p) - yy(q), z = zz(p) - zz(q);
    return sqrt(x * x + y * y + z * z);
}
int scale[MAXN][MAXN], ua[MAXN], ub[MAXN], mate[MAXN], inv[MAXN];
vector<int> freeids[2];
const int INF = 100000000;
void hungarian(int source) {
    static int prev[MAXN], md[MAXN], use[MAXN];
    auto &f = freeids[1];
    for (int j : f) {
        md[j] = INF;
        use[j] = 0;
    }
    inv[0] = source;
    int j0 = 0;
    static int visited[MAXN];
    int nv = 0;
    do {
        use[j0] = 1;
        visited[nv++] = j0;
        int i = inv[j0], delta = INF, j1 = -1;
        for (int j : f)
            if (!use[j]) {
                int value = scale[i][j] - ua[i] - ub[j];
                if (value < md[j])
                    md[j] = value, prev[j] = j0;
                if (md[j] < delta)
                    delta = md[j], j1 = j;
            }
        for (int k = 0; k < nv; k++) {
            int j = visited[k];
            ua[inv[j]] += delta;
            ub[j] -= delta;
        }
        for (int j : f)
            if (!use[j])
                md[j] -= delta;
        j0 = j1;
    } while (inv[j0]);
    do {
        int j = prev[j0];
        int i = inv[j];
        inv[j0] = i;
        mate[i] = j0;
        j0 = j;
    } while (j0);
}
void freeall() {
    for (int s = 0; s < 2; s++) {
        freeids[s].clear();
        for (int i = 1; i <= n; i++)
            if (!equalcell(b[s].pos[i]))
                freeids[s].push_back(i);
    }
}
void assign() {
    freeall();
    for (int i : freeids[0]) {
        ua[i] = 0;
        mate[i] = 0;
        for (int j : freeids[1]) {
            ub[j] = inv[j] = 0;
            if (b[0].typ[i] != b[1].typ[j])
                scale[i][j] = 100000;
            else
                scale[i][j] = round(100 * euclid(b[0].pos[i], b[1].pos[j]));
        }
    }
    for (int i : freeids[0])
        hungarian(i);
}
void pair_off(int i, int j) {
    int a = inv[j], k = mate[i];
    for (int s = 0; s < 2; s++) {
        auto &f = freeids[s];
        auto it = find(f.begin(), f.end(), s ? j : i);
        *it = f.back();
        f.pop_back();
    }
    mate[i] = inv[j] = 0;
    if (a != i) {
        mate[a] = inv[k] = 0;
        hungarian(a);
    }
}
struct Option {
    int i, j, p, len;
    double cost;
};
double bias = 0.6, price = 1.0, noise = .7, density = .5;
int limit = 96;
struct Found {
    int id, d, next;
};
int top[SZ];
vector<int> touched;
vector<Found> reach;
vector<Option> options;
int danger[2][MAXN];
int weakness(int s, int i) {
    Board &a = b[s], &o = b[1 - s];
    int p = a.pos[i];
    if (equalcell(p))
        return 0;
    int r = explore(a, p, 9, 10, [](int, int) { return false; });
    if (r >= 10)
        return 0;
    int u = o.at[p] ? 1 : explore(o, p, 9, 10, [](int, int) { return false; });
    if (u >= 10)
        return 0;
    return max(1, 11 - max(r, u));
}
int deg_f[2][MAXN];
void init_danger() {
    for (int s = 0; s < 2; s++) {
        for (int i : freeids[s]) {
            danger[s][i] = weakness(s, i);
            int p = b[s].pos[i];
            deg_f[s][i] = b[s].neigh(p) + b[1 - s].neigh(p);
        }
    }
}
void propose(int depth, int howmany) {
    options.clear();
    for (int p : touched)
        top[p] = 0;
    touched.clear();
    reach.clear();
    reach.push_back({});
    auto put = [&](int i, int p, int d) {
        if (!top[p])
            touched.push_back(p);
        reach.push_back({i, d, top[p]});
        top[p] = reach.size() - 1;
    };
    auto match = [&](int j, int p, int d) {
        for (int k = top[p]; k; k = reach[k].next) {
            auto [i, l, t] = reach[k];
            if (b[0].typ[i] != b[1].typ[j])
                continue;
            if (d + l > depth)
                continue;
            double reduced = (ua[i] + ub[j]) * .01;
            double score = (d + l) - price * reduced + noise * rnd();
            if (d)
                score += bias * (l ? 1 : .6);
            score -= density * .25 * (deg_f[0][i] + deg_f[1][j]);
            options.push_back({i, j, p, d + l, score});
        }
    };
    for (int i : freeids[0])
        put(i, b[0].pos[i], 0);
    for (int s = 0; s < 2; s++) {
        auto &f = freeids[s];
        int steps = min(howmany, (int)f.size());
        for (int t = 0; t < steps; t++) {
            int u = t + gen() % (f.size() - t);
            swap(f[t], f[u]);
            int i = f[t];
            explore(b[s], b[s].pos[i], depth, SZ, [&](int p, int d) {
                if (s == 0)
                    put(i, p, d);
                else
                    match(i, p, d);
                return false;
            });
        }
        if (!s)
            for (int j : freeids[1])
                match(j, b[1].pos[j], 0);
    }
}
int delta_danger(int i, int j, int p) {
    int old[] = {b[0].pos[i], b[1].pos[j]};
    b[0].relocate(i, p);
    b[1].relocate(j, p);
    b[0].cuts();
    b[1].cuts();
    int z = 0;
    for (int s = 0; s < 2; s++)
        for (int k : freeids[s]) {
            int x = b[s].pos[k];
            if (x == p || man(x, p) <= 3 || man(x, old[0]) <= 3 || man(x, old[1]) <= 3)
                z += weakness(s, k) - danger[s][k];
        }
    b[0].relocate(i, old[0]);
    b[1].relocate(j, old[1]);
    return z;
}
int moves() { return b[0].path.size() + b[1].path.size(); }
void report() {
    int bad = 0, stuck = 0, mobile = 0;
    for (int s = 0; s < 2; s++)
        for (int i : freeids[s]) {
            bad += danger[s][i];
            stuck += danger[s][i] > 0;
            mobile += !b[s].cut[i];
        }
    cerr << "remaining " << freeids[0].size() << " steps " << moves() << " weak " << bad << " stuck " << stuck
         << " mobile " << mobile << endl;
}
struct Relief {
    int s, i, p, d, j;
    double worth;
};
int clockstep, until[2][MAXN], used[SZ], fallback = 0;
double bonus = 0.4;
void inspect() {
    for (int s = 0; s < 2; s++) {
        cerr << "SIDE " << s << "\n";
        for (int i : freeids[s]) {
            Board &a = b[s], &o = b[1 - s];
            int p = a.pos[i];
            cerr << "id " << i << " @" << xx(p) - 14 << "," << yy(p) - 10 << "," << zz(p) - 17 << " typ"
                 << a.typ[i] << " adj " << a.neigh(p) << "/" << o.neigh(p) << " blocked " << !!o.at[p]
                 << " cut " << a.cut[i] << " danger " << danger[s][i] << "\n";
        }
    }
}
bool rescue() {
    // Select a neighborhood of a trapped mismatch and open a surface passage.
    struct Trapped {
        int s, i;
        double rank;
    };
    vector<Trapped> trapped;
    for (int s = 0; s < 2; s++)
        for (int i : freeids[s]) {
            trapped.push_back({s, i, rnd() + danger[s][i] - .25 * int(until[s][i] > clockstep)});
        }
    if (trapped.empty())
        return false;
    sort(trapped.begin(), trapped.end(), [](auto &a, auto &b) { return a.rank > b.rank; });
    vector<Relief> choices;
    for (int t = 0; t < min(5, (int)trapped.size()); t++) {
        auto [z, k, r] = trapped[t];
        int x = b[z].pos[k];
        for (int s = 0; s < 2; s++) {
            Board &a = b[s], &o = b[1 - s];
            for (int i = 1; i <= n; i++) {
                int p = a.pos[i];
                if (a.cut[i] || man(p, x) > 3)
                    continue;
                int j = equalcell(p) ? o.at[p] : 0;
                bool same = j && !o.cut[j];
                int seen2[2] = {}, counter = 0;
                int reach_n = explore(a, p, 3, 64, [](int, int) { return false; });
                for (int u = 1; u < reach_n; u++) {
                    int y = q[u], d = dist0[y];
                    bool both = false;
                    if (same && d == 1)
                        for (int e = 0; e < 6; e++)
                            if (o.move(p, e) == y) {
                                both = true;
                                break;
                            }
                    bool direct = o.at[y] && o.typ[o.at[y]] == a.typ[i];
                    int vac = man(y, x) - man(p, x);
                    if (!direct && vac <= 0 && i != k && rnd() > .2)
                        continue;
                    double h =
                        -1.05 * man(p, x) + .4 * vac - .8 * d - 2 * (until[s][i] > clockstep) + .5 * rnd();
                    h += direct ? 2.5 : (both ? .8 : (j ? -1. : .2));
                    if (s == z)
                        h += .3;
                    if (p == x)
                        h += .2;
                    if (used[y] > clockstep)
                        h -= 1;
                    choices.push_back({s, i, y, d, both ? j : 0, h});
                    if (++counter >= 12)
                        break;
                }
            }
        }
    }
    if (choices.empty())
        return false;
    int keep = min((int)choices.size(), 60);
    partial_sort(choices.begin(), choices.begin() + keep, choices.end(),
                 [](auto &a, auto &b) { return a.worth > b.worth; });
    double best = -1e100;
    Relief winner{};
    set<tuple<int, int, int>> dupe;
    for (int z = 0; z < keep; z++) {
        auto o = choices[z];
        int s = o.s, i = o.i, p = o.p, j = o.j;
        if (!dupe.emplace(s, i, p).second)
            continue;
        Board &a = b[s], &e = b[1 - s];
        int old = a.pos[i];
        bool was = equalcell(old);
        a.relocate(i, p);
        if (j)
            e.relocate(j, p);
        a.cuts();
        e.cuts();
        int gain = 0;
        for (int t = 0; t < 2; t++)
            for (int k : freeids[t]) {
                int v = b[t].pos[k];
                if (man(v, p) <= 4 || man(v, old) <= 4 || danger[t][k] > 0 && t == s && b[t].cut[k])
                    gain += danger[t][k] - weakness(t, k);
            }
        if (was && !j) {
            gain -= weakness(s, i);
            gain -= weakness(1 - s, e.at[old]);
        }
        double quality = o.worth + gain * .67 + rnd() * .65;
        if (quality > best)
            best = quality, winner = o;
        a.relocate(i, old);
        if (j)
            e.relocate(j, old);
    }
    auto [s, i, p, d, j, h] = winner;
    int old = b[s].pos[i];
    int was = equalcell(old);
    b[0].cuts();
    b[1].cuts();
    take(b[s], i, p);
    if (j)
        take(b[1 - s], j, p);
    until[s][i] = clockstep + 6;
    if (j)
        until[1 - s][j] = clockstep + 6;
    used[old] = clockstep + 6;
    if (verbose >= 2)
        cerr << "rescue " << s << ' ' << i << " +" << j << " from " << old << " to " << p << " was " << was
             << " turn " << clockstep << " quality " << best << " base " << h << endl;
    assign();
    return true;
}

bool try_good(int d, int count) {
    propose(d, count);
    if (options.empty())
        return false;
    int keep = min((int)options.size(), 16);
    partial_sort(options.begin(), options.begin() + keep, options.end(),
                 [](auto &a, auto &b) { return a.cost < b.cost; });
    double best = 1e100;
    Option opt{};
    for (int k = 0; k < keep; k++) {
        auto o = options[k];
        int diff = delta_danger(o.i, o.j, o.p);
        double c = o.cost + bonus * diff;
        if (used[o.p] > clockstep)
            c += 4;
        if (c < best)
            best = c, opt = o;
        if (diff <= -5 && k > 2)
            break;
    }
    b[0].cuts();
    b[1].cuts();
    if (best > 4 && freeids[0].size() > 6 && rnd() < .85)
        return false;
    if (verbose >= 2)
        cerr << opt.i << ' ' << opt.j << " len " << opt.len << " best " << best << " base " << opt.cost
             << endl;
    take(b[0], opt.i, opt.p);
    take(b[1], opt.j, opt.p);
    pair_off(opt.i, opt.j);
    return true;
}
void solve() {
    assign();
    int k = 0;
    while (!freeids[0].empty()) {
        b[0].cuts();
        b[1].cuts();
        init_danger();
        int r = freeids[0].size();
        clockstep++;
        if (verbose && (r % 50 == 0 || r <= 10))
            report();
        if (try_good(r > 120 ? 4 : 6, limit))
            continue;
        if (try_good(10, MAXN))
            continue;
        if (try_good(28, MAXN))
            continue;
        if (r <= 12 && try_good(100, MAXN))
            continue;
        if (++fallback > n || moves() > n * 9 || !rescue()) {
            report();
            if (verbose)
                inspect();
            break;
        }
    }
}
struct Block {
    int p, q, len;
};
int polish_passes = 0, split = 0;
bool removable(Board &a, int p) {
    // Check whether all face neighbors have a path to each other without p.
    int l = 0, r = 0, target = 0;
    for (int d : dirs)
        if (a.at[p + d])
            q[0] = p + d, target++;
    if (target <= 1)
        return true;
    seen[p] = seen[q[0]] = ++stamp;
    r = 1;
    target--;
    while (l < r) {
        int from = q[l++];
        for (int d : dirs) {
            int v = from + d;
            if (!a.at[v] || seen[v] == stamp)
                continue;
            seen[v] = stamp;
            q[r++] = v;
            if (man(p, v) == 1 && !--target)
                return true;
        }
    }
    return false;
}
int shortest(Board &a, int p, int y, int bound) {
    if (p == y)
        return 0;
    if (a.at[y] || !a.at[p] || cheb(p, y) > bound || !removable(a, p))
        return INF;
    a.cut[a.at[p]] = false;
    explore(a, p, bound, SZ, [&](int w, int) { return w == y; });
    return seen[y] == stamp ? dist0[y] : INF;
}
void polish(Board &a) {
    // Reorder consecutive transit blocks while keeping the two-block endpoint
    // occupancy and types invariant. The interior commands are rebuilt by BFS.
    vector<Block> blocks;
    int origin[MAXN];
    memcpy(origin, a.pos, sizeof(origin));
    auto reset = [&]() {
        for (int i = 1; i <= n; i++)
            a.at[a.pos[i]] = 0;
        for (int i = 1; i <= n; i++)
            a.at[a.pos[i] = origin[i]] = i;
    };
    int prev = -1;
    for (auto [i, d] : a.path) {
        int p = a.pos[i], y = a.move(p, d);
        if (!y)
            abort();
        if (i == prev) {
            blocks.back().q = y;
            blocks.back().len++;
        } else
            blocks.push_back({p, y, 1});
        prev = i;
        a.relocate(i, y);
    }
    for (int z = 0; z < polish_passes; z++) {
        reset();
        if (z % 2) {
            for (auto &m : blocks)
                a.relocate(a.at[m.p], m.q);
            reverse(blocks.begin(), blocks.end());
            for (auto &m : blocks)
                swap(m.p, m.q);
        }
        // Expose interior cells of some transits as new block endpoints.
        if (split && (z % split) == 0) {
            vector<Block> pieces;
            for (auto m : blocks) {
                int i = a.at[m.p];
                if (m.len >= 2 && rnd() < .7) {
                    int d = shortest(a, m.p, m.q, m.len);
                    if (d > m.len || d < 1)
                        abort();
                    int start = m.q, last = m.q, len = 0;
                    vector<Block> sub;
                    for (int p = m.q; p != m.p;) {
                        p = previous_pos[p];
                        len++;
                        if (p == m.p || rnd() < .5) {
                            sub.push_back({p, last, len});
                            len = 0;
                            last = p;
                        }
                    }
                    pieces.insert(pieces.end(), sub.rbegin(), sub.rend());
                } else
                    pieces.push_back(m);
                a.relocate(i, m.q);
            }
            for (auto it = blocks.rbegin(); it != blocks.rend(); it++)
                a.relocate(a.at[it->q], it->p);
            blocks.swap(pieces);
        }
        for (int t = 0; t + 1 < (int)blocks.size(); t++) {
            auto l = blocks[t], r = blocks[t + 1];
            int i = a.at[l.p], j = a.at[r.p], budget = l.len + r.len;
            if (!i)
                abort();
            if (l.q == r.p) {
                if (split && rnd() < .55) {
                    a.relocate(i, l.q);
                    continue;
                }
                int len = shortest(a, l.p, r.q, budget);
                if (len > budget)
                    abort();
                blocks[t] = {l.p, r.q, len};
                blocks.erase(blocks.begin() + t + 1);
                if (len == 0)
                    blocks.erase(blocks.begin() + t);
                t--;
                continue;
            }
            if (!j)
                abort();
            bool same = a.typ[i] == a.typ[j];
            Block first = l, next = r;
            auto attempt = [&](int p, int y, int u, int v, bool tie) {
                int len = shortest(a, p, y, budget - cheb(u, v));
                if (len > budget)
                    return;
                int k = a.at[p];
                a.relocate(k, y);
                int d = shortest(a, u, v, budget - len);
                a.relocate(k, p);
                if (d + len < budget || (tie && d + len == budget)) {
                    first = {p, y, len};
                    next = {u, v, d};
                    budget = d + len;
                }
            };
            if (same && (cheb(l.p, r.q) + cheb(r.p, l.q) <= budget)) {
                attempt(l.p, r.q, r.p, l.q, split && rnd() < .2);
                attempt(r.p, l.q, l.p, r.q, split && rnd() < .2);
            }
            attempt(r.p, r.q, l.p, l.q, rnd() < .8);
            blocks[t] = first;
            blocks[t + 1] = next;
            if (!first.len) {
                blocks.erase(blocks.begin() + t);
                t--;
                continue;
            }
            if (!next.len) {
                blocks.erase(blocks.begin() + t + 1);
                t--;
                continue;
            }
            a.relocate(a.at[first.p], first.q);
        }
        if (z % 2) {
            reverse(blocks.begin(), blocks.end());
            for (auto &m : blocks)
                swap(m.p, m.q);
        }
    }
    reset();
    a.path.clear();
    for (auto &m : blocks) {
        a.cuts();
        if (!a.at[m.p] || a.cut[a.at[m.p]])
            abort();
        take(a, a.at[m.p], m.q);
    }
    reset();
}

void output() {
    Board &a = b[0], &o = b[1];
    // When the two searches do not meet we return only the forward route.
    if (freeids[0].empty()) {
        vector<int> mapping(n + 1);
        for (int i = 1; i <= n; i++)
            mapping[i] = a.at[o.pos[i]];
        for (auto it = o.path.rbegin(); it != o.path.rend(); it++)
            a.path.push_back({mapping[it->i], it->d ^ 1});
    }
    Board &start = b[0];
    for (auto it = o.path.rbegin(); it != o.path.rend(); it++) {
        int p = o.move(o.pos[it->i], it->d ^ 1);
        if (!p)
            abort();
        o.relocate(it->i, p);
    }
    // Reconstruct from the original grid to verify movement and count typed overlap.
    extern int original[MAXN];
    memset(a.at, 0, sizeof(a.at));
    for (int i = 1; i <= n; i++) {
        a.pos[i] = original[i];
        a.at[original[i]] = i;
    }
    if (polish_passes)
        polish(a);
    for (auto [i, d] : a.path) {
        int q = a.move(a.pos[i], d);
        if (!q)
            abort();
        a.relocate(i, q);
    }
    int good = 0;
    for (int i = 1; i <= n; i++)
        good += equalcell(a.pos[i]);
    cout << good;
    for (auto [i, d] : a.path)
        cout << ' ' << i - 1 << ' ' << d;
    cout << endl;
}
int original[MAXN];
int main(int argc, char **argv) {
    gen.seed(atoi(argv[1]));
    if (argc > 2)
        verbose = atoi(argv[2]);
    if (argc > 3)
        limit = atoi(argv[3]);
    if (argc > 4)
        bias = atof(argv[4]);
    if (argc > 5)
        price = atof(argv[5]);
    if (argc > 6)
        noise = atof(argv[6]);
    if (argc > 7)
        density = atof(argv[7]);
    if (argc > 8)
        bonus = atof(argv[8]);
    if (argc > 9)
        polish_passes = atoi(argv[9]);
    if (argc > 11)
        split = atoi(argv[11]);
    cin >> n;
    b[0].load();
    b[1].load();
    memcpy(original, b[0].pos, sizeof(original));
    if (argc > 10 && atoi(argv[10])) {
        freeall();
        int i, d;
        while (cin >> i >> d && i != -1)
            b[0].path.push_back({i + 1, d});
    } else
        solve();
    output();
}
