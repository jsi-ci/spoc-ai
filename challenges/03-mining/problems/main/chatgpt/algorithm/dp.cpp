// Time-expanded, resource-constrained label setting, with bounded memory.
// Each label carries continuous tank and mining amounts in equivalent days.
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
#include <memory>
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
struct Final {
    float key;
    int id;
    L l;
};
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
extern "C" int search(const double *x, const Edge *edges, long long ne, const double *params,
                      int nout, double *output) {
    const float w[] = {float(params[0]), float(params[1]), float(params[2])};
    const float price = params[3], cap = params[4], beta = params[5], bias = params[6],
                tilt = params[7], flex = params[8];
    const int endtime = params[9], start = params[10];
    const float p2 = params[11], fuelpen = params[12];
    const int delay = params[13];
    const int mode = params[14];
    bool rev = mode & 1;
    Info info[10000];
    for (int i = 0; i < 10000; i++) {
        info[i] = {(int)x[i * 9 + 8], float(x[i * 9 + 7] * 30)};
    }
    auto value = [&](const float *m) {
        float v = 0;
        for (int j = 0; j < 3; j++) {
            float excess = max(0.f, m[j] - cap);
            v += w[j] * (m[j] - .96f * excess);
        }
        float d = m[0] - m[1] + bias;
        return v - beta * (sqrtf(d * d + 900) - 30);
    };
    vector<Row> table(10000);
    for (auto &row : table)
        for (auto &u : row)
            u.t = -1000;
    vector<Step> hist;
    hist.reserve(5000000);
    vector<Final> final(10000);
    for (auto &u : final)
        u.key = -1e30;
    for (long long z = 0; z < ne;) {
        int i = edges[z].from, t = edges[z].day;
        long long next = z + 1;
        while (next < ne && edges[next].day == t && edges[next].from == i)
            next++;
        if (t < start) {
            z = next;
            continue;
        }
        if (t >= endtime)
            break;
        int k = info[i].k;
        float dur = info[i].cap;
        struct Launch {
            L l;
            float v;
            L *src;
        };
        Launch cand[64];
        int n = 0;
        if (t <= start + delay) {
            L u = {bit(i), {0, 0, 0}, 30, -1, 0, start, -1};
            if (rev && k != 3)
                u.m[k] = dur;
            if (!rev || k != 3)
                cand[n++] = {u, value(u.m), nullptr};
        }
        auto &row = table[i];
        for (int a = max(start + 1, t - int(dur + flex)); a < t; a++) {
            L &p = row[a & 63];
            if (p.t != a)
                continue;
            L u = p;
            float days = min(dur, float(t - a));
            if (k == 3)
                u.fuel = min(30.f, u.fuel + days);
            else
                u.m[k] += days;
            float v = value(u.m);
            cand[n++] = {u, v, &p};
        }
        if (!n) {
            z = next;
            continue;
        }
        for (; z < next; z++) {
            const Edge &e = edges[z];
            int j = e.to, b = t + e.flight;
            if (b > endtime)
                continue;
            int q = info[j].k;
            float use = e.dv * .003f + .0001f;
            L &out = table[j][b & 63];
            float price_now = (q == 3 ? p2 : price) * min(1.f, (endtime - b) / 32.f);
            float best = (out.t == b ? out.merit : -1.e30f);
            float adj =
                tilt * ((q == 2) ? 1.f : -.5f) * ((b - start) / float(endtime - start) - .5f);
            int pos = -1;
            for (int a = 0; a < n; a++) {
                auto &c = cand[a];
                float rem = c.l.fuel - use;
                if (rem < 0)
                    continue;
                float merit = c.v + price_now * rem + adj;
                if (q != 3)
                    merit -= fuelpen * max(0.f, 6.f - rem) * min(1.f, (endtime - b) / 30.f);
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
            if (b >= endtime - 45 && (rev || q != 3)) {
                if (!rev)
                    u.m[q] += info[j].cap;
                float v = 0;
                for (int a = 0; a < 3; a++) {
                    float r = u.m[a] - cap;
                    v += w[a] * (min(r, 0.f) * 1.0f + max(r, 0.f) * .08f) - .025f * r * r;
                }
                if (v > final[j].key)
                    final[j] = {v, j, u};
            }
        }
    }
    sort(final.begin(), final.end(), [](auto &a, auto &b) { return a.key > b.key; });
    int count = 0;
    for (auto &f : final) {
        if (count == nout || f.key <= -1.e29f)
            break;
        double *dest = output + count * 3 * 128;
        int j = 0;
        auto emit = [&](int i, int t, float s) {
            dest[j] = i;
            dest[j + 128] = t;
            dest[j + 256] = s;
            j++;
        };
        emit(f.id, f.l.t, rev ? 0 : info[f.id].cap);
        for (int idx = f.l.prev; idx != -1 && j < 127; idx = hist[idx].prev) {
            Step s = hist[idx];
            emit(s.id, s.t, s.depart - s.t);
        }
        count++;
    }
    return count;
}
