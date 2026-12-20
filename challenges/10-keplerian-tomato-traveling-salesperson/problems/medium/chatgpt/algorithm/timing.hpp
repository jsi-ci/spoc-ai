#pragma once
#include "fast.hpp"
#include <vector>
#include <array>
#include <utility>
#include "cross.hpp"
struct Leg {
    double dep, tof;
    double end() const { return dep + tof; }
};
inline std::vector<Orbit> orb;
inline double min_tof;
inline void setdata(int N, const double *six_element_rows, double mint) {
    orb.clear();
    for (int i = 0; i < N; i++)
        orb.emplace_back(six_element_rows + 6 * i);
    min_tof = mint;
}
namespace ktt {
using namespace kt_fast;
// Work in units of orbital radians. A single instantaneous normal defines
// the only possible transfer plane, so many Lambert calls can be skipped.
inline double trcost(const State &a, const State &b, double f, double angle, double lim) {
    V h = a.r.cross(b.r);
    double p = std::abs(a.v.dot(h)) + std::abs(b.v.dot(h));
    if (p * p > lim * lim * h.dot(h))
        return bad;
    bool lng = h.dot(a.r.cross(a.v)) < 0;
    Transfer w(a, b, f);
    int m = std::max(0, int(angle / (2 * pi)));
    if (lng && angle - (2 * m + 1) * pi < -1.60 && m > 0)
        --m;
    else if (!lng && angle - (2 * m + 1) * pi > 1.60)
        ++m;
    double v = w.accept(m, lng, lim);
    if (v <= lim)
        return v;
    if (m > 0 && angle > 3.5)
        v = std::min(v, w.accept(m - 1, lng, lim));
    if (angle > 1.8 && w.time > (m + 1) * pi)
        v = std::min(v, w.accept(m + 1, lng, lim));
    return v;
}
inline double wrap(double x) { return x - 2 * pi * std::floor(x / (2 * pi) + .5); }
inline Leg solve(const Orbit &a, const Orbit &b, double t, int level, double lim,
                 double cap = 1e5) {
    const double n = b.n, lo = min_tof * n, g = wrap(b.phase - a.phase + (b.n - a.n) * t),
                 d = std::abs(g), s = lim / a.speed;
    const double di = std::abs(a.inc - b.inc);
    if (di > s * 1.07 + .002 && lim < 200)
        return {1e6, 1e6};
    const int q = std::max(0, level);
    double F = std::min(cap * n, (lim < 200 ? std::min(130., (d + 1.15) / (1.35 * s) + 13. +
                                                                 (di > .8 * s ? 35. : 0))
                                            : 18.));
    double start = std::max(lo, (d - .05) / (s * (lim > 200 ? 2.45 : 1.9) + .035) - 1.65);
    double step = q == 0 ? .255 : q == 1 ? .118 : q == 2 ? .048 : .023;
    if (level < 0)
        step = .37;
    double best = 1e6, bw = 0;
    auto check = [&](double w, double u) {
        if (w < 0 || u - w < lo - 1e-14 || u > F)
            return false;
        double dep = t + w / n, f = std::max(min_tof, (u - w) / n);
        if (trcost(a.eph(dep), b.eph(dep + f), f, g + (b.n - a.n) * w / n + f * n, lim) <= lim) {
            if (u < best) {
                best = u;
                bw = w;
            }
            return true;
        }
        return false;
    };
    // Sweep arrival time. Grid epochs for the departure can be reused.
    constexpr int L = 540;
    State from[L];
    int nf = 0;
    int nw = std::min(L, 1 + int((q >= 2 ? 4.7 : 3.34) / step));
    const auto frozen = a.eph(t);
    for (double u = start; u <= F && best > F; u += (u < .6 ? step * .45 : step)) {
        State into = b.eph(t + u / n);
        int kmax = std::min(nw - 1, int((u - start + .00001) / step));
        for (int k = 0; k <= kmax; k++) {
            if (nf <= k) {
                from[k] = (k == 0 ? frozen : a.eph(t + k * step / n));
                nf++;
            }
            double w = k * step, f = (u - w) / n;
            if (trcost(from[k], into, f, g + (b.n - a.n) * w / n + f * n, lim) <= lim) {
                best = u;
                bw = w;
                break;
            }
        }
    }
    if (best > F)
        return {1e6, 1e6};
    // Refine a boundary solution along several directions. A positive
    // wait is a separate variable, which can disappear at an active bound.
    double h = step * .5;
    int iters = level < 0 ? 3 : q == 0 ? 7 : q == 1 ? 21 : 28;
    for (int k = 0; k < iters; k++, h *= .5) {
        int mx = q == 0 ? 2 : 6;
        for (int j = 0; j < mx; j++) {
            if (check(bw, std::max(lo, best - h)))
                continue;
            if ((bw > 0 || q > 0) && check(std::max(0., bw - h), best - h))
                continue;
            if ((q > 0 || bw > 0) && check(bw + h, best - h))
                continue;
            if (q > 0) {
                bool ok = false;
                double x = std::sqrt(h) * (q >= 2 ? .4 : .23);
                for (double dw : {-x, x, -x * .35, x * .35, -2 * h, 2 * h})
                    if (check(std::max(0., bw + dw), best - h)) {
                        ok = true;
                        break;
                    }
                if (ok)
                    continue;
            }
            break;
        }
    }
    return {t + bw / n, std::max(min_tof, (best - bw) / n)};
}
} // namespace ktt
inline Leg leg(int i, int j, double t, int level = 1) {
    const auto &a = orb[i], &b = orb[j];
    bool extra = level >= 10;
    if (extra)
        level -= 10;
    if (std::abs(a.a - b.a) > 5e6) {
        auto r = crossleg(a, b, t, level);
        return {r.first, r.second};
    }
    return ktt::solve(a, b, t, level, extra ? 599.99992 : 99.99996);
}
