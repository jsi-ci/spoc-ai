#include "timing.hpp"
#include <bitset>
#include <algorithm>
namespace {
inline Leg immediate(int i, int j, double t, int level) {
    const auto &a = orb[i], &b = orb[j];
    if (level != -2)
        return leg(i, j, t, level);
    level = 0;
    auto start = a.eph(t);
    const double n = b.n, lim = 99.99996;
    auto target = b.eph(t);
    double u0 = (target.r - start.r).norm() * (2. * a.speed / (lim * a.a));
    if (u0 > 2.65)
        return leg(i, j, t, level);
    double umin = min_tof * n;
    double lo = umin, hi = 100, ufail = 0, uper = 100;
    double u = std::max(umin, 0.98 * u0);
    for (int k = 0; k < 8; ++k) {
        double flight = std::max(min_tof, u / n);
        kt_fast::Transfer tr(start, b.eph(t + flight), flight);
        double value = tr.solve(0, false);
        // F(u)=u(delta V / Vmax - 1) is essentially affine for close targets.
        double res = (value / lim - 1.) * u;
        if (value <= lim) {
            hi = u;
            uper = res;
            if (hi - lo < .001 || res > -.0007)
                return {t, flight};
        } else {
            lo = u;
            ufail = res;
            if (hi - lo < .001)
                return {t, std::max(min_tof, hi / n)};
        }
        if (hi < 90 && ufail > 0) {
            u = lo + (hi - lo) * std::min(.99, .998 * ufail / (ufail - uper) + .006);
        } else {
            u = std::max(umin, u + res + .0002);
            if (u > 2.56 || (u <= lo && hi >= 90))
                break;
            if (u >= hi - .00005)
                u = .5 * (lo + hi);
        }
    }
    if (hi < 90)
        return {t, std::max(min_tof, hi / n)};
    return leg(i, j, t, level);
}

constexpr int N = 256;
struct Path {
    std::bitset<N> visited;
    int last;
    double t;
    int trace;
};
struct Candidate {
    double score;
    double t;
    int j, parent;
    Leg edge;
    bool operator<(const Candidate &other) const {
        if (score != other.score)
            return score < other.score;
        return t < other.t;
    }
};
struct Trace {
    int j, prev;
    Leg e;
};
struct Anchor {
    int j;
    Leg e;
    double score;
    int sign;
    bool operator<(const Anchor &o) const { return score < o.score; }
};
} // namespace
extern "C" int run_dense(int ntot, const double *elems, double minimum, int n, const int *ids,
                         int prev, double t0, int width, int starts, int branches, int level,
                         double aggression, int *route, double *deps, double *tofs) {
    if (n == 0 || n > N || starts <= 0 || width <= 0 || branches <= 0 || branches > 24)
        return 0;
    setdata(ntot, elems, minimum);
    const bool high = orb[ids[0]].a > 1.e7;
    const double scale = high ? 3.5 : 1.0, period = kt_fast::pi * 2.;
    double mean = 0;
    for (int k = 0; k < n; ++k)
        mean += orb[ids[k]].n;
    mean /= n;
    // Work in a frame co-rotating at the cluster mean motion.
    double phase[N], drift[N];
    for (int k = 0; k < n; ++k) {
        auto &o = orb[ids[k]];
        drift[k] = o.n - mean;
        phase[k] = o.phase + elems[ids[k] * 6 + 3] * std::cos(o.inc) + drift[k] * t0;
    }
    // Price each possible entry and sense by predicting the last phase.
    const double expected = (high ? 24. : 6.9) * n / 150.;
    std::vector<Anchor> seeds;
    for (int j = 0; j < n; ++j) {
        Leg l = prev < 0 ? Leg{t0, 0} : leg(prev, ids[j], t0, level == -2 ? 0 : level);
        if (l.end() > 1e5)
            continue;
        for (int dir : {-1, 1}) {
            double dt = l.end() - t0;
            double end = 0, head = 1e6;
            for (int k = 0; k < n; ++k)
                if (k != j) {
                    double p = std::fmod(dir * (phase[k] - phase[j] + (drift[k] - drift[j]) * dt) +
                                             12. * period,
                                         period);
                    double final = p + dir * drift[k] * expected;
                    head = std::min(head, p);
                    end = std::max(end, final);
                }
            seeds.push_back({j, l, l.end() + scale * (end - .12 * head), dir});
        }
    }
    std::sort(seeds.begin(), seeds.end());
    double best = 1.e6;
    std::vector<Path> paths, next;
    std::vector<Trace> trace;
    std::vector<Candidate> all;
    std::vector<int> seen;
    trace.reserve(n * width);
    int tried = 0;
    for (const Anchor &anchor : seeds) {
        if (tried >= starts)
            break;
        int j0 = anchor.j, dir = anchor.sign;
        if (std::count(seen.begin(), seen.end(), j0) > 0 && tried + 1 < int(seeds.size() / 2) &&
            starts < int(seeds.size() / 2))
            continue;
        seen.push_back(j0);
        ++tried;
        // Unwrap once at entry. Later crossings update rank without
        // sending a slightly lagging body one full turn into the future.
        double ph[N], rate[N], base = anchor.e.end();
        for (int j = 0; j < n; ++j) {
            rate[j] = dir * drift[j];
            ph[j] = std::fmod(dir * (phase[j] - phase[j0] + (drift[j] - drift[j0]) * (base - t0)) +
                                  12. * period,
                              period);
        }
        ph[j0] = 0.;
        paths.clear();
        trace.clear();
        paths.push_back({{}, j0, base, 0});
        paths.back().visited.set(j0);
        trace.push_back({j0, -1, anchor.e});
        for (int k = 1; k < n && !paths.empty(); ++k) {
            all.clear();
            for (int parent = 0; parent < int(paths.size()); ++parent) {
                const auto &p = paths[parent];
                double dt = p.t - base;
                std::pair<double, int> neighbors[25];
                int found = 0;
                for (int j = 0; j < n; ++j) {
                    if (p.visited[j])
                        continue;
                    double x = ph[j] + rate[j] * dt;
                    if (found == branches && neighbors[found - 1].first < x)
                        continue;
                    int ii = found;
                    while (ii > 0 && neighbors[ii - 1].first > x) {
                        neighbors[ii] = neighbors[ii - 1];
                        --ii;
                    }
                    neighbors[ii] = {x, j};
                    found = std::min(found + 1, branches);
                }
                for (int m = 0; m < found; ++m) {
                    int j = neighbors[m].second;
                    double skip = neighbors[m].first - neighbors[0].first;
                    if (m > 0 && skip > (level == -2 ? (high ? .048 : .072) : .11))
                        break;
                    Leg edge = immediate(ids[p.last], ids[j], p.t, level);
                    double end = edge.end();
                    if (end >= best)
                        continue;
                    double progress = neighbors[m].first;
                    double frontier =
                        found >= 2 && m == 0 ? neighbors[1].first : neighbors[0].first;
                    double score =
                        end + scale * (aggression * std::max(0., progress - frontier) * 1.8 -
                                       0.64 * progress - .08 * frontier);
                    if (k + 1 == n)
                        score = end;
                    all.push_back({score, end, j, parent, edge});
                }
            }
            // Keep distinct (visited set, endpoint) states.
            std::sort(all.begin(), all.end());
            next.clear();
            for (auto &c : all) {
                Path p = paths[c.parent];
                p.visited.set(c.j);
                bool same = false;
                for (auto &q : next)
                    if (q.last == c.j && q.visited == p.visited) {
                        same = true;
                        break;
                    }
                if (same)
                    continue;
                trace.push_back({c.j, p.trace, c.edge});
                next.push_back({p.visited, c.j, c.t, int(trace.size()) - 1});
                if (int(next.size()) >= width)
                    break;
            }
            paths.swap(next);
        }
        if (!paths.empty() && paths[0].t < best) {
            best = paths[0].t;
            int id = paths[0].trace;
            for (int k = n - 1; k >= 0; --k) {
                auto &node = trace[id];
                route[k] = ids[node.j];
                deps[k] = node.e.dep;
                tofs[k] = node.e.tof;
                id = node.prev;
            }
        }
    }
    return best < 1e5;
}
