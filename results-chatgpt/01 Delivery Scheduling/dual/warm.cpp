#include <bits/stdc++.h>
using namespace std;
constexpr int N = 340, S = 12, H = 80000;
struct E {
    int a, t;
    float x, y, z;
};
vector<E> db[S];
int index0[S][H + 2];
struct Window {
    array<int, S> ids, ends;
    bool operator<(const Window &o) const { return ids < o.ids || (ids == o.ids && ends < o.ends); }
};
mt19937 rng;
int ri(int n) { return (uint64_t(rng()) * n) >> 32; }
struct Price {
    float p[S], q[S];
    Price() {
        fill_n(p, S, 1.f);
        fill_n(q, S, .02f);
        q[0] = .6f;
        q[1] = .5f;
        q[2] = .3f;
        q[3] = .25f;
    }
};
struct Node {
    Window w;
    Price u;
    float f;
    bool operator<(const Node &o) const { return f > o.f; }
};
struct Bid {
    int a, j;
    float z, d;
};
// Price p is the total importance of this station. Price q goes to
// material A and p-q to C, allowing early stations to value A more.
// Any fixed prices summing to S give a fractional upper estimate equal
// to the sum of maximum bids per asteroid divided by S. We tighten it
// with projected subgradient updates, stopping as soon as the Metropolis
// move must fail. Material B is restored in the external LP/MILP.
float proxy(Window &w, Price &u, int iters, float cutoff) {
    Bid b[13920];
    int n = 1;
    b[0] = {0, 0, 0.f, 0.f};
    float cap = 50.f;
    for (int j = 0; j < S; j++) {
        int id = w.ids[j], lo = j ? w.ends[j - 1] + 1000 : 0, hi = w.ends[j];
        if (lo > hi)
            return -1.f;
        float x = 0, z = 0;
        for (int i = index0[id][lo]; i < index0[id][hi + 1]; i++) {
            auto &e = db[id][i];
            x += e.x;
            z += e.z;
            b[n++] = {e.a, j, e.z, e.x - e.z};
        }
        cap = min(cap, min(x, z));
        if (cap < cutoff)
            return -1.f;
    }
    Price price = u;
    float best = 1e5f;
    for (int h = 0; h < iters; ++h) {
        float mv[N] = {}, cz[S] = {}, cd[S] = {};
        int who[N] = {};
        for (int i = 1; i < n; i++) {
            auto &e = b[i];
            float v = price.p[e.j] * e.z + price.q[e.j] * e.d;
            if (v > mv[e.a])
                mv[e.a] = v, who[e.a] = i;
        }
        for (int a = 0; a < N; a++) {
            auto &e = b[who[a]];
            cz[e.j] += e.z;
            cd[e.j] += e.d;
        }
        float val = 0;
        for (int j = 0; j < S; j++)
            val += price.p[j] * cz[j] + price.q[j] * cd[j];
        val /= S;
        if (val < cutoff)
            return -1.f;
        if (val < best)
            best = val, u = price;
        float step = .022f / (1 + .17f * h), step2 = step * 11.f;
        float sum = 0;
        for (int j = 0; j < S; j++) {
            float z = cz[j], d = cd[j];
            float q = price.q[j] - step2 * d;
            float p = price.p[j] - step * (z - val + min(0.f, (price.p[j] - q) / step2));
            p = max(.03f, p);
            sum += p;
            price.q[j] = clamp(q, 0.f, p);
            price.p[j] = p;
        }
        for (int j = 0; j < S; j++)
            price.p[j] *= S / sum, price.q[j] *= S / sum;
    }
    return min(best, cap);
}
void display(Node &q) {
    for (auto x : q.w.ids)
        cout << x + 1 << " ";
    for (int k = 0; k < 11; k++)
        cout << q.w.ends[k] << " ";
    cout << fixed << setprecision(7) << q.f << endl;
}
void canon(Window &w) {
    // Shift each cut left to the last arrival, then right if that extends
    // opportunities without loss to the next station.
    for (int j = 10; j >= 0; --j) {
        int i = w.ids[j], n = w.ids[j + 1], &t = w.ends[j];
        int b = index0[i][t + 1] - 1;
        if (b < 0)
            continue;
        int next = index0[n][db[i][b].t + 1000];
        if (next >= (int)db[n].size())
            continue;
        t = db[i][index0[i][db[n][next].t - 999] - 1].t;
    }
}
int main(int argc, char **argv) {
    if (argc != 7)
        return 2;
    int s;
    E e;
    ifstream in(argv[1]);
    while (in >> e.a >> s >> e.t >> e.x >> e.y >> e.z)
        db[s].push_back(e);
    for (int j = 0; j < S; j++) {
        auto &d = db[j];
        sort(d.begin(), d.end(), [](auto &x, auto &y) { return x.t < y.t; });
        for (int t = 0, k = 0; t < H + 2; t++) {
            while (k < (int)d.size() && d[k].t < t)
                ++k;
            index0[j][t] = k;
        }
    }
    // Read a pool of warm starts. Recompute the proxy since seed rows
    // may carry heterogeneous bounds or fractional objectives.
    int seed = atoi(argv[2]), keep = atoi(argv[3]), steps = atoi(argv[4]);
    rng.seed(seed);
    vector<Node> v;
    Node a;
    while (cin >> a.w.ids[0]) {
        for (int j = 1; j < S; j++)
            cin >> a.w.ids[j];
        for (auto &x : a.w.ids)
            --x;
        for (int j = 0; j < 11; j++)
            cin >> a.w.ends[j];
        cin >> a.f;
        a.w.ends[11] = H;
        a.u = Price();
        a.f = proxy(a.w, a.u, 60, -100);
        v.push_back(a);
        if (steps == 0)
            display(a);
    }
    if (steps == 0 || v.empty())
        return 0;
    sort(v.begin(), v.end());
    vector<Node> seeds = v;
    double start = atof(argv[5]);
    int nrounds = atoi(argv[6]);
    for (int r = 0; r < nrounds; r++) {
        sort(v.begin(), v.end());
        Node q;
        float T;
        // Restrict some runs to a prefix. Later station identifiers are
// conserved while cuts at and before the prefix can still move.
#ifdef PREFIX
        int free = r % 4 == 0 ? 8 : r % 4 == 1 ? 7 : r % 4 == 2 ? 9 : 10;
        int ncuts = free, elite = 6;
#else
        int free = S, ncuts = S - 1, elite = 12;
#endif
        if (r % 5 == 0 || r % 5 == 1) {
            q = seeds[ri(seeds.size())];
            T = .10f;
            shuffle(q.w.ids.begin(), q.w.ids.begin() + free, rng);
            q.u = Price();
            q.f = proxy(q.w, q.u, 30, -100);
        } else {
            q = v[ri(min(elite, (int)v.size()))];
            T = start * (.8f + .1f * ri(6));
        }
        Node top = q;
#ifdef PREFIX
        top.f = -100;
#endif
        float rate = pow(.001f / T, 1.f / steps);
        int itr = keep + ri(4);
        for (int i = 0; i < steps; i++, T *= rate) {
            Node z = q;
            auto &w = z.w;
            int k = ri(100), j = ri(ncuts), l = j;
            // Combine swaps, rotations, reversals and cycles with single
            // or block translations of the window boundaries.
            if (k < 30) {
                int a = ri(free), b = (a + 1 + ri(free - 1)) % free;
                if (a > b)
                    swap(a, b);
                if (k < 4)
                    reverse(w.ids.begin() + a, w.ids.begin() + b + 1);
                else if (k < 9)
                    rotate(w.ids.begin() + a, w.ids.begin() + a + 1, w.ids.begin() + b + 1);
                else if (k < 11) {
                    int c = ri(free);
                    swap(w.ids[c], w.ids[b]);
                    swap(w.ids[a], w.ids[b]);
                } else
                    swap(w.ids[a], w.ids[b]);
                j = ri(2) ? a : min(b, 10);
                l = j;
            }
            if (k >= 17) {
                if (k >= 78)
                    l = min(j + 1 + ri(6), ncuts - 1);
                int mag = ri(5);
                int size = mag < 1 ? 2400 : mag < 3 ? 1100 : mag < 4 ? 600 : 200;
                if (j < 3)
                    size *= 2;
                int low = (j ? w.ends[j - 1] + 1600 : 7000) - w.ends[j],
                    high = w.ends[l + 1] - 1600 - w.ends[l];
                if (low > high)
                    continue;
                int delta = clamp(ri(2 * size + 1) - size, low, high);
                for (int h = j; h <= l; h++)
                    w.ends[h] += delta;
            }
            if (ri(3) == 0)
                canon(w);
            if (w.ids == q.w.ids && w.ends == q.w.ends)
                continue;
            // Reuse the current prices as a warm start for a nearby move.
            float threshold = q.f + T * logf((rng() + 1.) / 4294967297.);
            z.f = proxy(w, z.u, itr, threshold);
            if (z.f >= threshold) {
                q = z;
                if (q.f > top.f - .002f || i % 120 == 0)
                    q.f = proxy(q.w, q.u, 48, -100);
                if (q.f > top.f)
                    top = q;
            }
        }
        display(top);
        if (none_of(v.begin(), v.end(),
                    [&](Node &x) { return x.w.ids == top.w.ids && x.f > top.f; })) {
            v.erase(remove_if(v.begin(), v.end(), [&](Node &x) { return x.w.ids == top.w.ids; }),
                    v.end());
            v.push_back(top);
        }
        if (r % 10 == 0)
            cerr << r << " best=" << v[0].f << " sec=" << (double)clock() / CLOCKS_PER_SEC << "\n";
    }
}
