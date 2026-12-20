// Time-expanded beam search between two points of an existing tour.
// Both orientations use identical code. A reverse "tank" measures the
// permitted extra cost before the next refuelling, in equivalent days.
#include <cstdint>
#include <algorithm>
#include <vector>
#include <array>
#include <cmath>
#include <unordered_map>
#include <random>
using namespace std;
struct Edge {
    int16_t from, to;
    uint16_t day, flight;
    float dv;
};
constexpr int MAXD = 16;
struct Step {
    int16_t body, arr, dep;
};
struct Node {
    Step path[MAXD + 1];
    float time, fuel, merit, penalty;
    array<float, 4> mass, cap;
    uint64_t hash;
};
struct Proposal {
    float benefit;
    int l, r, depth;
    Node p;
};
struct Net {
    const Edge *edges;
    vector<int> first;
    int kind[10000];
    float size[10000];
    Net(const Edge *e, int n, const double *cat) : edges(e), first(1829 * 10000) {
        for (int j = 0; j < 10000; j++) {
            kind[j] = cat[9 * j + 8];
            size[j] = cat[9 * j + 7] * 30.;
        }
        // Structure of arrays, keyed by source and day.
        for (int j = 0; j < n; j++)
            first[e[j].from * 1829 + e[j].day] = j + 1;
    }
};
extern "C" Net *make_net(const Edge *e, int n, const double *cat) { return new Net(e, n, cat); }
extern "C" void drop_net(Net *g) { delete g; }
extern "C" int rewire(Net *g, const double *old, int n, int rev, double val, const double *params,
                      int seed, int width, int depth, int count, double *output) {
    const float wt[4] = {float(params[0]), float(params[1]), float(params[2]), 0.f};
    const float tf = params[3], pf = params[4], noise = params[5], flex = params[6];
    mt19937 gen(seed);
    auto rand = [&]() { return float(gen() / 4294967296. - .5); };
    int pos[10000];
    fill(pos, pos + 10000, -1);
    auto &k = g->kind;
    auto &C = g->size;
    auto R = [&](int i) { return old + 5 * i; }; // id,arr,stay,tank on arrival, cost
    vector<array<float, 4>> cap(n + 1), mine(n + 1);
    for (int i = 0; i < n; i++) {
        int src = R(i)[0];
        pos[src] = i;
        cap[i + 1] = cap[i];
        mine[i + 1] = mine[i];
        if (i == (rev ? n - 1 : 0))
            continue;
        cap[i + 1][k[src]] += C[src];
        mine[i + 1][k[src]] += min(C[src], float(R(i)[2]));
    }
    const int stride = 212;
    vector<int> indices(10000 * stride, -1), touched;
    vector<Node> q, next;
    unordered_map<uint64_t, Proposal> found;
    for (int l = 1; l < n - 1; l++) {
        Node root{};
        int src = R(l)[0];
        root.time = R(l)[1];
        root.fuel = R(l)[3];
        root.hash = src + 1;
        root.path[0] = {(int16_t)src, 0, 0};
        q.clear();
        q.push_back(root);
        for (int depth0 = 0; depth0 < depth && !q.empty(); depth0++) {
            next.clear();
            int dep = depth0 + 1;
            for (const auto &parent : q) {
                int i = parent.path[depth0].body;
                int lower = max(0, int(ceil(parent.time + 1. - 1.e-6)));
                int upper = min(1826, int(parent.time + C[i] + flex));
                if (depth0 == 0)
                    upper = min(1826, max(upper, int(parent.time + R(l)[2] + 4)));
                float jitter = noise * rand();
                for (int t = lower; t <= upper; t++) {
                    int z = g->first[i * 1829 + t] - 1;
                    if (z < 0)
                        continue;
                    float stay = min(C[i], t - parent.time);
                    float tank = parent.fuel;
                    if (k[i] == 3)
                        tank = min(30.f, tank + stay);
                    for (; z >= 0; --z) {
                        const auto &edge = g->edges[z];
                        if (edge.day != t || edge.from != i)
                            break;
                        int j = edge.to, r = pos[j], arr = t + edge.flight;
                        if (r <= l && r >= 0)
                            continue;
                        if (r == l + 1 && dep == 1)
                            continue;
                        if (r == n - 1)
                            continue;
                        bool duplicate = false;
                        for (int m = 0; m < depth0; m++)
                            if (parent.path[m].body == j) {
                                duplicate = true;
                                break;
                            }
                        if (duplicate)
                            continue;
                        float rem = tank - .003f * edge.dv;
                        if (rem < -6.f)
                            continue;
                        // Negative tank margins are permitted during initialization only.
                        // The continuous subproblem enforces the full chain of constraints.
                        float neg = max(0.f, -rem);
                        float penalty = parent.penalty + 1.5f * neg + .08f * neg * neg;
                        Node p = parent;
                        p.path[depth0].dep = t;
                        p.path[dep] = {(int16_t)j, (int16_t)arr, 0};
                        p.hash = parent.hash * 10007ULL + j + 1;
                        p.mass[k[i]] += stay;
                        p.cap[k[i]] += C[i];
                        p.time = arr;
                        p.penalty = penalty;
                        p.fuel = max(0.f, rem);
                        bool terminal = r < 0 && arr >= 1805 && (rev || k[j] != 3);
                        if (r > l || terminal) {
                            int b = terminal ? n : r;
                            float dt = terminal ? 1827.f - arr : arr - R(b)[1];
                            if (!terminal && (abs(dt) > 23.f || dt > R(b)[2] + 3.))
                                continue;
                            float dFuel = terminal ? 0.f : p.fuel - float(R(b)[3]);
                            float benefit = pf * dFuel - penalty;
                            if (terminal)
                                benefit -= .20f * dt;
                            else
                                benefit -= tf * dt + .023f * dt * dt + .016f * dFuel * dFuel;
                            float shortage = 0;
                            for (int a = 0; a < 3; a++) {
                                float extra = (terminal && !rev && k[j] == a) ? C[j] : 0.f;
                                float available =
                                    cap[n][a] + cap[l][a] - cap[b][a] + p.cap[a] + extra;
                                shortage = max(shortage, float(val) - available);
                                float inc = p.mass[a] + extra + mine[l][a] - mine[b][a];
                                benefit += wt[a] * inc - .065f * abs(inc);
                            }
                            if (shortage > .001f || benefit < -20.f)
                                continue;
                            auto it = found.find(p.hash);
                            if (it == found.end() || benefit > it->second.benefit)
                                found[p.hash] = {benefit, l, b, dep, p};
                        }
                        if (r >= 0 || dep == depth)
                            continue;
                        int key = j * stride + arr / 9;
                        float merit = -tf * (arr - root.time) + pf * p.fuel - penalty;
                        for (int a = 0; a < 3; a++)
                            merit += wt[a] * p.mass[a];
                        merit += .20f * wt[k[j]] * C[j] +
                                 (k[j] == 3 ? .36f * min(30.f - p.fuel, C[j]) : 0.f);
                        merit += jitter + noise * rand();
                        int slot = indices[key];
                        if (slot >= 0 && next[slot].merit >= merit)
                            continue;
                        p.merit = merit;
                        if (slot < 0) {
                            indices[key] = next.size();
                            touched.push_back(key);
                            next.push_back(p);
                        } else
                            next[slot] = p;
                    }
                }
            }
            for (int m : touched)
                indices[m] = -1;
            touched.clear();
            if (int(next.size()) > width) {
                nth_element(next.begin(), next.begin() + width, next.end(),
                            [](auto &a, auto &b) { return a.merit > b.merit; });
                next.resize(width);
            }
            swap(q, next);
        }
    }
    vector<Proposal> best;
    for (auto &u : found)
        best.push_back(u.second);
    sort(best.begin(), best.end(), [](auto &a, auto &b) { return a.benefit > b.benefit; });
    int take = min(count, int(best.size()));
    for (int i = 0; i < take; i++) {
        auto &z = best[i];
        auto a = output + i * 55;
        a[0] = z.benefit;
        a[1] = z.l;
        a[2] = z.r;
        a[3] = z.depth;
        for (int b = 0; b <= z.depth; b++) {
            a[4 + 3 * b] = z.p.path[b].body;
            a[5 + 3 * b] = z.p.path[b].arr;
            a[6 + 3 * b] = z.p.path[b].dep;
        }
    }
    return take;
}
