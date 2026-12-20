#pragma once
#include "fast.hpp"
#include <utility>

// Between shells, center each search at a nominal Hohmann opposition.
// The two local coordinates are the change in transfer duration and
// the offset in mean relative longitude, both measured from that center.
// This keeps the narrow launch windows aligned in both travel directions.
namespace kt_cross {
struct Point {
    double d = 0, u = 0, f = 1e20;
    bool operator<(const Point &y) const { return f < y.f; }
};
struct Search {
    const Orbit &a, &b;
    double start;
    int level;
    double best = 1.e6, dep = 1.e6, flt = 1.e6;
    double center, duration;
    int m;
    static constexpr double limit = 599.99995;
    Point eval(double d, double u) {
        const double tof = duration + d, raw = center + (u - b.n * d) / (b.n - a.n);
        const double t = std::max(start, raw), arr = t + tof;
        // Project only onto the boundary of the current window.
        if (tof < .3 || std::abs(u) > .85 || raw < start - .038 || std::abs(d) > .36 + .17 * m)
            return {d, u, 1.e5 + std::abs(d) + std::abs(u)};
        const double off = u + (t - raw) * (b.n - a.n);
        kt_fast::Transfer tr(a.eph(t), b.eph(arr), tof);
        const bool lng = tr.t1.dot(tr.a.v) < 0;
        const double val = tr.solve(m, lng);
        if (val <= limit && arr < best) {
            best = arr;
            dep = t;
            flt = tof;
        }
        // Exact exterior penalty to drive the simplex to the first
        // feasible arrival, including immediate departures.
        double w = a.a < b.a ? .008 : .002;
        return {d, off, arr + w * std::max(0., val - limit)};
    }
    void refine(Point x, int iterations) {
        Point y = eval(x.d + (x.d > 0 ? -.029 : .029), x.u),
              z = eval(x.d, x.u + (x.u > 0 ? -.09 : .09));
        for (int iter = 0; iter < iterations; ++iter) {
            if (y < x)
                std::swap(x, y);
            if (z < y)
                std::swap(y, z);
            if (y < x)
                std::swap(x, y);
            double c = (x.d + y.d) * .5, v = (x.u + y.u) * .5;
            if (std::abs(z.d - c) + std::abs(z.u - v) < 1e-10 && std::abs(x.u - y.u) < 1e-9)
                break;
            Point r = eval(2 * c - z.d, 2 * v - z.u);
            if (r < x) {
                Point e = eval(3 * c - 2 * z.d, 3 * v - 2 * z.u);
                z = std::min(e, r);
            } else if (r < y)
                z = r;
            else {
                z = std::min(z, r);
                Point q = eval(.5 * (c + z.d), .5 * (v + z.u));
                if (q < z)
                    z = q;
                else {
                    y = eval(.5 * (y.d + x.d), .5 * (y.u + x.u));
                    z = eval(.5 * (z.d + x.d), .5 * (z.u + x.u));
                }
            }
        }
    }
    // Polish the active DV boundary. Near a tangent, a small change
    // in departure has a quadratic effect on the attainable arrival.
    void polish(int rev) {
        auto cost = [&](double t, double end) {
            kt_fast::Transfer tr(a.eph(t), b.eph(end), end - t);
            return tr.solve(rev, tr.t1.dot(tr.a.v) < 0);
        };
        double t = dep, u = best;
        for (int iter = 0; iter < (level == 1 ? 6 : 11); ++iter) {
            double h = iter < 3 ? 2e-6 : 1e-7;
            double f = cost(t, u), p = cost(t + h, u), q = cost(t - h, u);
            if (f > 605.)
                break;
            double slope = (p - q) / (2 * h), curv = (p + q - 2 * f) / (h * h);
            if (curv <= 1.)
                break;
            double t1 = std::max(start, t - std::clamp(slope / curv, -.004, .004));
            double f1 = cost(t1, u);
            if (f1 > f) {
                t1 = t;
                f1 = f;
            }
            if (f1 <= limit && u < best) {
                dep = t1;
                flt = u - t1;
                best = u;
            }
            double g = (cost(t1, u + h) - cost(t1, u - h)) / (2 * h);
            if (!(g < -.1))
                break;
            double u1 = u - std::clamp((f1 - limit + 1e-8) / g, -.002, .01);
            if (std::abs(t1 - t) + std::abs(u1 - u) < 1e-13)
                break;
            t = t1;
            u = u1;
        }
    }
    void run() {
        const double pi = kt_fast::pi, two = 2 * pi;
        const double di = std::abs(a.inc - b.inc);
        if (di > .525)
            return;
        const bool up = a.a < b.a;
        const Orbit &h = up ? b : a, &l = up ? a : b;
        // Cheap optimistic Hohmann screen at the edge of the reachable
        // inclination range. Allow a buffer for small radial velocities.
        if (di > .47) {
            double L = l.a * (1. - l.e), H = h.a * (1. + h.e);
            double hl = l.a * l.speed * l.fac, hh = h.a * h.speed * h.fac;
            double h0 = std::sqrt(2 * kt_fast::mu * L * H / (L + H));
            double v = 1.e6;
            for (double angle = 0; angle < .1; angle += .004)
                v = std::min(
                    v, std::sqrt(h0 * h0 + hl * hl - 2 * h0 * hl * std::cos(angle)) / L +
                           std::sqrt(h0 * h0 + hh * hh - 2 * h0 * hh * std::cos(di - angle)) / H);
            if (v > 602.)
                return;
        }
        const double q = (a.a + b.a) * .5;
        const double hoh = pi * std::sqrt(q * q * q / kt_fast::mu) / 86400.;
        const double syn = two / (l.n - h.n);
        auto normal = l.P.cross(l.Q) * (1. / l.fac);
        int nwin = level == 0 ? 11 : level == 1 ? 17 : 35;
        for (m = 0; m <= (level == 0 ? 0 : level == 1 ? 2 : 6); ++m) {
            duration = hoh * (2 * m + 1);
            if (start + duration - .2 >= best)
                break;
            // Relative phase = pi at (center,center+duration).
            double gap = b.phase - a.phase + (b.n - a.n) * start + b.n * duration - pi;
            center = start - std::remainder(gap, two) / (b.n - a.n);
            if (!up || m > 0)
                center -= syn;
            double previous = best;
            for (int k = 0; k < nwin; ++k, center += syn) {
                if (center < start - (up ? .047 + .022 * m : .195 + .05 * m))
                    continue;
                if (center + duration - (up ? .185 + .04 * m : .052 + .025 * m) >= best)
                    break;
                Point seed[2];
                auto trypt = [&](double d, double u) {
                    Point p = eval(d, u);
                    int s = p.u > 0;
                    if (p < seed[s])
                        seed[s] = p;
                };
                if (di > .04) {
                    // Near a mutual node the low-orbit burn carries
                    // only a small fraction of the plane change.
                    auto H = h.eph(center + (up ? duration : 0.));
                    double theta = std::remainder(
                        std::atan2(-H.r.dot(normal) * h.n / 86400., H.v.dot(normal)), pi);
                    double d0 = (up ? 1 : -1) * theta / h.n;
                    for (double u : {-.35, .34, -.16, .155, -.079, .077}) {
                        if (std::abs(u) < .1 && di < .4)
                            continue;
                        double d = (d0 + u * (.065 / h.n + 1 / (l.n - h.n))) * (1 - h.n / l.n);
                        trypt(d, u);
                    }
                }
                if (m == 0) {
                    trypt(-.115, -.36);
                    trypt(-.077, -.435);
                    trypt(-.04, -.345);
                    trypt(.012, .335);
                    trypt(.108, .398);
                    trypt(.035, -.215);
                    trypt(-.045, .18);
                    trypt(.18, .36);
                    if (!up)
                        trypt(-.06, -.49);
                }
                if (level > 0) {
                    for (double d = -.115; d < .265 + .12 * m; d += level == 1 ? .067 : .027)
                        for (double u = -.475; u < .55; u += level == 1 ? .185 : .105)
                            trypt(d, u);
                }
                if (level == 0) {
                    Point p = std::min(seed[0], seed[1]);
                    if (p.f < best + .03 || (p.f < center + duration + .25 && p.f < best + .18))
                        refine(p, 14);
                } else {
                    for (auto p : seed)
                        if (p.f < std::min(best, center + duration) + .27 + .11 * m)
                            refine(p, level == 1 ? 50 : 109);
                }
            }
            if (level > 0 && best < previous)
                polish(m);
        }
    }
};
} // namespace kt_cross
inline std::pair<double, double> crossleg(const Orbit &a, const Orbit &b, double t, int level) {
    kt_cross::Search s{a, b, t, level};
    if (level > 1) {
        s.level = 1;
        s.run();
        s.level = level;
    }
    s.run();
    return {s.dep, s.flt};
}
