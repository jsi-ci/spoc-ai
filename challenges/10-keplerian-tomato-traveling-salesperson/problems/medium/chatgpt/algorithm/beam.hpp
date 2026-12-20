#pragma once
#include "timing.hpp"
#include <algorithm>
#include <bitset>
#include <unordered_map>
#include <random>
#include <cstdio>
namespace beam {
using std::abs;
using std::max;
using std::min;
using std::vector;
using Mask = std::bitset<256>;
struct Node {
    Mask used;
    int last, parent, origin;
    double t;
    Leg via;
    bool spare;
    double rank;
};
struct Hash {
    size_t operator()(const Node &n) const {
        return std::hash<Mask>()(n.used) * 1315423911u + 2 * n.last + n.spare;
    }
};
struct Equal {
    bool operator()(const Node &a, const Node &b) const {
        return a.last == b.last && a.spare == b.spare && a.used == b.used;
    }
};
inline double phase(int i, int j, double t) {
    const auto &a = orb[i];
    const auto &b = orb[j];
    return ktt::wrap(b.phase - a.phase + (b.n - a.n) * t);
}
// Cache feasible launch opportunities. Quantising a query upwards keeps it feasible.
struct Key {
    int i, j;
    long t;
    bool operator==(const Key &k) const { return i == k.i && j == k.j && t == k.t; }
};
struct KeyHash {
    size_t operator()(const Key &k) const { return (k.i * 123456791UL + k.j) * 402107UL + k.t; }
};
struct Cache {
    std::unordered_map<Key, Leg, KeyHash> table;
    int level;
    Leg get(int i, int j, double t, bool ex) {
        if (i < 0)
            return {t, 0};
        double n = orb[i].n, res = (level < 0 ? .069 : level == 0 ? .019 : .003) / n;
        long tm = long(std::ceil(t / res));
        Key k{i + (ex ? 2000 : 0), j, tm};
        auto it = table.find(k);
        if (it != table.end() && it->second.dep >= t)
            return it->second;
        auto r = leg(i, j, max(t, tm * res), ex ? 10 + max(level, 0) : level);
        if (table.size() > 500000)
            table.clear();
        table[k] = r;
        return r;
    }
};
// Preview the difficulty of the next link and of leaving gaps in an
// inclination sweep. Values only order states, never certify feasibility.
inline double link(int i, int j, double t) {
    double p = abs(phase(i, j, t)), di = abs(orb[i].inc - orb[j].inc);
    if (di > .175)
        return 12;
    return (p * 1.03 + .7 * std::sqrt(p) + 2.5 * di) / std::sqrt(max(.06, 1. - 30 * di * di));
}
struct Engine {
    int n, *id, width, branch, chain, level, seed;
    double weight, noise;
    Cache C;
    std::mt19937 gen;
    vector<Node> nodes;
    vector<int> front;
    double extra(const Node &s, int rem) {
        if (!rem)
            return 0;
        int i = s.last, first = 0;
        double r = 0;
        if (chain) {
            while (first < n && s.used[first])
                ++first;
            double near = 7, price = 0;
            int past = 0, high = n - 1;
            while (high >= 0 && !s.used[high])
                --high;
            int top = min(n, max(high, first) + 10);
            for (int j = first; j < top; j++)
                if (!s.used[j]) {
                    double d = link(i, id[j], s.t);
                    near = min(near, d);
                    if (j <= high) {
                        ++past;
                        double a = d, b = 8.;
                        for (int l = max(first, j - 9); l < min(n, j + 10); l++)
                            if (l != j && !s.used[l]) {
                                double v = link(id[l], id[j], s.t + 2.);
                                if (v < a)
                                    b = a, a = v;
                                else if (v < b)
                                    b = v;
                            }
                        price += max(-.6, .5 * (a + b) - 1.48);
                    }
                }
            r = weight * (.67 * near + .63 * price + .084 * past);
        } else if (n >= 8) {
            double best = 1e5;
            for (int j = 0; j < n; j++)
                if (!s.used[j]) {
                    int b = id[j];
                    double f = abs(phase(i, b, s.t));
                    best = min(best, f + .33 * abs(orb[i].inc - orb[b].inc));
                }
            r = weight * min(.8, best) * 7. / orb[i].n;
        }
        if (noise)
            r += std::generate_canonical<double, 32>(gen) * noise * 3.3 / orb[i].n;
        return r;
    }
    void run(int nfrom, double *input, int depth, bool special) {
        C.level = level;
        gen.seed(seed);
        for (int p = 0; p < nfrom; p++) {
            Node s{};
            s.last = int(input[3 * p]);
            s.origin = p;
            s.parent = -1;
            s.t = input[3 * p + 1];
            s.spare = bool(input[3 * p + 2]);
            front.push_back(nodes.size());
            nodes.push_back(s);
        }
        for (int depth0 = 0; depth0 < depth; depth0++) {
            vector<Node> candidates;
            std::unordered_map<Node, int, Hash, Equal> loc;
            int rem = n - depth0 - 1;
            for (int p : front) {
                const Node &s = nodes[p];
                int i = s.last;
                int first = 0;
                while (first < n && s.used[first])
                    first++;
                int top = chain ? min(n, first + chain) : n;
                std::pair<double, int> opts[256];
                int count = 0;
                for (int l = first; l < top; l++)
                    if (!s.used[l]) {
                        int j = id[l];
                        bool mix = i >= 0 && abs(orb[i].a - orb[j].a) > 5e6;
                        double di = i < 0 ? 0 : abs(orb[i].inc - orb[j].inc);
                        if (!mix && di > .177 && !(s.spare && special && di < .75))
                            continue;
                        if (chain && rem) {
                            // No unvisited low-index vertex can be stranded.
                            int z = first + (l == first);
                            while (z < n && s.used[z])
                                ++z;
                            if (z < n && abs(orb[j].inc - orb[id[z]].inc) > .174 && !s.spare) {
                                int y = z + 1;
                                while (y < n && (s.used[y] || y == l))
                                    ++y;
                                if (y < n && abs(orb[id[z]].inc - orb[id[y]].inc) > .174)
                                    continue;
                            }
                        }
                        double key = (i < 0 || mix) ? 0 : abs(phase(i, j, s.t)) + .8 * di;
                        opts[count++] = {key, l};
                    }
                int take = (i < 0 || (count && abs(orb[i].a - orb[id[opts[0].second]].a) > 5e6))
                               ? count
                               : min(count, branch);
                if (take < count)
                    std::nth_element(opts, opts + take, opts + count);
                for (int r = 0; r < take; r++) {
                    int l = opts[r].second, j = id[l];
                    bool same = i >= 0 && abs(orb[i].a - orb[j].a) < 5e6;
                    bool optional = same && s.spare && special;
                    for (int ex = 0; ex <= optional; ex++) {
                        if (!ex && same && abs(orb[i].inc - orb[j].inc) > .177)
                            continue;
                        Leg v = C.get(i, j, s.t, ex);
                        if (v.dep >= 1e5)
                            continue;
                        Node a = s;
                        a.used.set(l);
                        a.parent = p;
                        a.last = j;
                        a.t = v.end();
                        a.via = v;
                        a.spare = s.spare && !ex;
                        auto [it, ok] = loc.emplace(a, candidates.size());
                        if (ok)
                            candidates.push_back(a);
                        else if (a.t < candidates[it->second].t)
                            candidates[it->second] = a;
                    }
                }
            }
            front.clear();
            if (candidates.empty())
                return;
            for (auto &a : candidates)
                a.rank = a.t + extra(a, rem);
            auto compare = [](const Node &a, const Node &b) { return a.rank < b.rank; };
            std::sort(candidates.begin(), candidates.end(), compare);
            int k[2] = {0, 0};
            for (auto &a : candidates)
                if (++k[a.spare] <= width) {
                    front.push_back(nodes.size());
                    nodes.push_back(a);
                }
        }
        std::sort(front.begin(), front.end(),
                  [&](int a, int b) { return nodes[a].t < nodes[b].t; });
    }
};
} // namespace beam
// Output lists of partial routes. The final block stops one vertex early.
extern "C" int block(int n, int *id, int nfrom, double *input, int *par, double *options,
                     double *out) {
    using namespace beam;
    int depth = par[5] ? n - 1 : n;
    Engine B{n, id, par[0], par[1], par[2], par[3], par[4], options[0], options[1]};
    B.run(nfrom, input, depth, par[6]);
    int count = 0;
    for (int p : B.front) {
        const auto &a = B.nodes[p];
        out[0] = a.origin;
        out[1] = a.spare;
        out[2] = a.t;
        if (depth < n)
            for (int j = 0; j < n; j++)
                if (!a.used[j])
                    out[3 + 3 * depth] = id[j];
        for (int i = depth - 1; i >= 0; i--) {
            const auto &z = B.nodes[p];
            out[3 + 3 * i] = z.last;
            out[4 + 3 * i] = z.via.dep;
            out[5 + 3 * i] = z.via.tof;
            p = z.parent;
        }
        ++count;
        out += 3 + 3 * n;
    }
    return count;
}
