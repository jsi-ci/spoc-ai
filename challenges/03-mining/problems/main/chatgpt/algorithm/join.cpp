// Bidirectional label search. Join at an asteroid occupied at day 'cut'.
// Backward tank slack = a full tank minus the minimum fuel for the suffix.
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
#include <memory>
#include <unordered_set>
using namespace std;
struct Edge {
    int16_t from, to;
    uint16_t day, flight;
    float dv;
};
struct Step {
    int16_t id, t, depart, pad;
    int prev;
};
struct L {
    uint64_t bits;
    float m[3], fuel;
    int prev;
    float merit;
    int t, idx;
};
using Row = array<L, 64>;
inline uint64_t bit(int id) { return 1ULL << ((id * 2654435761u) >> 26); }
inline bool contains(const vector<Step> &hist, int idx, int id) {
    while (idx >= 0) {
        if (hist[idx].id == id)
            return true;
        idx = hist[idx].prev;
    }
    return false;
}
struct Info {
    int k;
    float cap;
};
struct Node {
    vector<Row> table;
    vector<Step> hist;
    Node() : table(10000) {
        for (auto &row : table)
            for (auto &u : row)
                u.t = -1000;
        hist.reserve(2800000);
    }
};
struct Option {
    float merit;
    int id, a, b;
};
extern "C" int join_search(const double *x, const Edge *edges, const Edge *back, long long ne,
                           const double *params, int nout, double *output) {
    const float w[] = {1.f, float(params[0]), float(params[1])};
    const float price = params[2], cap = params[3], beta = params[4], bias = params[5],
                flex = params[6];
    const int cut = params[7], scenario = params[8];
    const float p2 = params[9], fuelpen = params[10], scale = params[11], tol = params[12],
                bonus = params[13];
    Info info[10000];
    for (int i = 0; i < 10000; i++) {
        info[i] = {(int)x[i * 9 + 8], float(x[i * 9 + 7] * 30)};
    }
    Node sides[2];
    for (int side = 0; side < 2; side++) {
        auto &table = sides[side].table;
        auto &hist = sides[side].hist;
        int end = side ? 1827 - cut : cut;
        bool outer = side == scenario;
        const Edge *ep = side ? back : edges;
        // The outer end mainly supplies type 2. Prefer scarce type 1 on the inner end.
        float wt[3] = {1.f, w[1] * (outer ? 1.f - .12f * scale : 1.f),
                       w[2] * (outer ? 1.f + .15f * scale : 1.f - .23f * scale)};
        float tank = price * (outer ? .90f : 1.f);
        auto value = [&](const float *m) {
            float v = 0;
            for (int j = 0; j < 3; j++) {
                float excess = max(0.f, m[j] - cap);
                v += wt[j] * (m[j] - .95f * excess);
            }
            float d = m[0] - m[1] + bias;
            return v - beta * (sqrtf(d * d + 900) - 30);
        };
        for (long long z = 0; z < ne;) {
            int i = ep[z].from, t = ep[z].day;
            if (t >= end)
                break;
            long long next = z + 1;
            while (next < ne && ep[next].day == t && ep[next].from == i)
                next++;
            int k = info[i].k;
            float dur = info[i].cap;
            struct Launch {
                L l;
                float v;
                L *src;
            };
            Launch cand[64];
            int n = 0;
            if (t <= 7 && (!side || k != 3)) {
                L u = {bit(i), {0, 0, 0}, 30, -1, 0, 0, -1};
                if (side)
                    u.m[k] = dur;
                cand[n++] = {u, value(u.m), nullptr};
            }
            auto &row = table[i];
            for (int a = max(1, t - int(dur + flex)); a < t; a++) {
                L &p = row[a & 63];
                if (p.t != a)
                    continue;
                L u = p;
                float days = min(dur, float(t - a));
                if (k == 3)
                    u.fuel = min(30.f, u.fuel + days);
                else
                    u.m[k] += days + bonus * min(1.0f, dur - days);
                float v = value(u.m);
                cand[n++] = {u, v, &p};
            }
            if (!n) {
                z = next;
                continue;
            }
            for (; z < next; z++) {
                const Edge &e = ep[z];
                int j = e.to, b = t + e.flight;
                if (b > end)
                    continue;
                int q = info[j].k;
                float use = e.dv * .003f + .0001f;
                L &out = table[j][b & 63];
                float price_now = (q == 3 ? p2 : tank);
                float best = (out.t == b ? out.merit : -1.e30f);
                int pos = -1;
                for (int a = 0; a < n; a++) {
                    auto &c = cand[a];
                    float rem = c.l.fuel - use;
                    if (rem < 0)
                        continue;
                    float merit = c.v + price_now * rem;
                    if (q != 3)
                        merit -= fuelpen * max(0.f, 6.f - rem);
                    if (merit <= best)
                        continue;
                    if ((c.l.bits & bit(j)) && contains(hist, c.l.prev, j))
                        continue;
                    best = merit;
                    pos = a;
                }
                if (pos < 0)
                    continue;
                auto &c = cand[pos];
                L u = c.l;
                if (c.src && c.src->idx >= 0 && hist[c.src->idx].depart == t)
                    u.prev = c.src->idx;
                else {
                    int idx = hist.size();
                    hist.push_back({(int16_t)i, (int16_t)u.t, (int16_t)t, 0, u.prev});
                    if (c.src)
                        c.src->idx = idx;
                    u.prev = idx;
                }
                u.idx = -1;
                u.t = b;
                u.fuel -= use;
                u.bits |= bit(j);
                u.merit = best;
                out = u;
            }
        }
    }
    vector<Option> candidates;
    for (int i = 0; i < 10000; i++) {
        int k = info[i].k;
        auto &A = sides[0].table[i], &B = sides[1].table[i];
        for (int a = cut - 36; a <= cut; a++) {
            auto &l = A[a & 63];
            if (l.t != a)
                continue;
            for (int b = max(cut, a + 1); b <= a + 36; b++) {
                auto &r = B[(1827 - b) & 63];
                if (r.t != 1827 - b)
                    continue;
                float harvest = min(info[i].cap, float(b - a));
                float rem = l.fuel + r.fuel - 30 + (k == 3 ? harvest : 0.f);
                if (rem < -tol)
                    continue;
                float v = 0;
                for (int q = 0; q < 3; q++) {
                    float d = l.m[q] + r.m[q] + (k == q ? harvest : 0.f) - cap;
                    v += w[q] * (d - .70f * max(0.f, d)) - .013f * d * d;
                }
                v += .54f * min(0.f, rem) + .25f * min(10.f, max(0.f, rem));
                if (v > -160)
                    candidates.push_back({v, i, a, b});
            }
        }
    }
    sort(candidates.begin(), candidates.end(), [](auto &a, auto &b) { return a.merit > b.merit; });
    int count = 0;
    unordered_set<uint64_t> seen;
    for (auto &c : candidates) {
        auto &l = sides[0].table[c.id][c.a & 63], &r = sides[1].table[c.id][(1827 - c.b) & 63];
        bool conflict = false;
        uint64_t key = c.id;
        for (int p = l.prev; p != -1; p = sides[0].hist[p].prev) {
            int i = sides[0].hist[p].id;
            if ((r.bits & bit(i)) && contains(sides[1].hist, r.prev, i)) {
                conflict = true;
                break;
            }
            key = key * 49999 + i;
        }
        if (conflict)
            continue;
        for (int p = r.prev; p != -1; p = sides[1].hist[p].prev)
            key = key * 49999 + sides[1].hist[p].id;
        if (!seen.insert(key).second)
            continue;
        double *dest = output + count * 3 * 128;
        int j = 0;
        auto emit = [&](int i, int t, float s) {
            dest[j] = i;
            dest[j + 128] = t;
            dest[j + 256] = s;
            j++;
        };
        for (int idx = l.prev; idx != -1 && j < 127; idx = sides[0].hist[idx].prev) {
            Step s = sides[0].hist[idx];
            emit(s.id, s.t, s.depart - s.t);
        }
        for (int a = 0; a < 3; a++)
            reverse(dest + a * 128, dest + a * 128 + j);
        emit(c.id, c.a, c.b - c.a);
        for (int idx = r.prev; idx != -1 && j < 127; idx = sides[1].hist[idx].prev) {
            Step s = sides[1].hist[idx];
            emit(s.id, 1827 - s.depart, s.prev < 0 ? info[s.id].cap : s.depart - s.t);
        }
        if (++count == nout)
            break;
    }
    return count;
}
