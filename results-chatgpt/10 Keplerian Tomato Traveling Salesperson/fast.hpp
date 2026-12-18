#pragma once
// Two-body propagator and Lambert cost for the inner loop of the search.
// Units sent to dv and bestdv are days and SI. All branches use the Izzo
// x parameter. The official ESA UDP is called separately on full missions.
#include <algorithm>
#include <cmath>
#include <limits>
namespace kt_fast {
constexpr double mu = 4.904869500000000e12, pi = 3.14159265358979323846;
constexpr double bad = 1e100;
struct V {
    double x, y, z;
    V operator+(V v) const { return {x + v.x, y + v.y, z + v.z}; }
    V operator-(V v) const { return {x - v.x, y - v.y, z - v.z}; }
    V operator*(double k) const { return {x * k, y * k, z * k}; }
    V cross(V v) const { return {y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x}; }
    double dot(V v) const { return x * v.x + y * v.y + z * v.z; }
    double norm() const { return std::sqrt(dot(*this)); }
};
struct State {
    V r, v;
    double radius, inv_r, v2, radial;
    State() = default;
    State(V p, V vel)
        : r(p), v(vel), radius(p.norm()), inv_r(1. / radius), v2(vel.dot(vel)), radial(p.dot(vel)) {
    }
};
} // namespace kt_fast
struct Orbit {
    double n, phase, inc, a, e, M, fac, speed;
    kt_fast::V P, Q;
    Orbit() = default;
    Orbit(const double *row) {
        a = row[0];
        e = row[1];
        inc = row[2];
        M = row[5];
        phase = row[4] + M;
        speed = std::sqrt(kt_fast::mu / a);
        n = 86400. * speed / a;
        fac = std::sqrt(1 - e * e);
        double co = std::cos(row[3]), so = std::sin(row[3]);
        double cw = std::cos(row[4]), sw = std::sin(row[4]);
        double ci = std::cos(inc), si = std::sin(inc);
        P = {co * cw - so * sw * ci, so * cw + co * sw * ci, sw * si};
        Q = {(-co * sw - so * cw * ci) * fac, (-so * sw + co * cw * ci) * fac, cw * si * fac};
    }
    kt_fast::State eph(double t) const {
        // For e <= .01, solve for d=E-M using one Newton step from
        // a cubic approximation and small-angle sin/cos polynomials.
        double m = M + n * t, sm = std::sin(m), cm = std::cos(m), u = sm * e, v = cm * e;
        double r = u / (1. - v), d = r * (1. - .5 * r * r), z = d * d;
        double sd = d * (1. + z * (-1. / 6. + z / 120.)), cd = 1. + z * (-.5 + z / 24.);
        d += (u * cd + v * sd - d) / (1. - v * cd + u * sd);
        z = d * d;
        sd = d * (1. + z * (-1. / 6. + z * (1. / 120. - z / 5040.)));
        cd = 1. + z * (-.5 + z * (1. / 24. - z / 720.));
        double c = cm * cd - sm * sd, s = sm * cd + cm * sd;
        return {(P * (c - e) + Q * s) * a, (Q * c - P * s) * (speed / (1 - e * c))};
    }
};

namespace kt_fast {
struct TimeEq {
    double l, ls, q, mp;
    TimeEq(double lambda, int rev) : l(lambda), ls(l * l), q(1 - ls), mp(rev * pi) {}
    double value(double x, double y) const {
        double u = 1. - x * x;
        // The hypergeometric form avoids 0/0 at parabolic escape.
        if (mp == 0 && std::abs(u) < 0.025 && x > 0) {
            double eta = y - l * x, S = 0.5 * (1. - l - x * eta), term = 1., f = 1.;
            for (int i = 0; i < 16; ++i) {
                term *= S * ((3. + i) / (2.5 + i));
                f += term;
                if (std::abs(term) < 1e-16)
                    break;
            }
            return 2. * eta * (eta * eta * f / 3. + l);
        }
        double z = std::sqrt(std::abs(u)), h = z * (y - l * x);
        double angle = u > 0 ? std::atan2(h, x * y + l * u) : std::asinh(h);
        return ((mp + angle) / z - x + l * y) / u;
    }
    // Degree-nine Chebyshev interpolation of 2*atan(sqrt(z))/sqrt(z)
    // on [0, tan(pi/8)^2] after octant and half-angle reduction.
    static double angle(double h, double c) {
        double a = std::abs(c), t = std::min(h, a) / (1. + std::max(h, a)), z = t * t, zz = z * z;
        double p0 = 2.0000000000000004 - .6666666666659657 * z;
        double p1 = .39999999973810163 - .2857142607545431 * z;
        double p2 = .2222211458528878 - .18179271490479654 * z;
        double p3 = .15348586747612628 - .1301792439215731 * z;
        double p4 = .10060602262086578 - .050691523100248416 * z;
        double psi = t * ((p0 + zz * p1) + zz * zz * (p2 + zz * p3 + zz * zz * p4));
        psi = (h > a ? pi * .5 - psi : psi);
        return (c < 0 ? pi - psi : psi);
    }
    double operator()(double x) const { return value(x, std::sqrt(q + ls * x * x)); }
    double minimum_x() const {
        // A start exactly at zero can trap an unguarded Newton solve
        // when lambda approaches -1. The derivative has opposite signs
        // at x=0 and x=.5 for every positive revolution count.
        double lo = 0., hi = .5, x = std::min(.28, .65 / mp);
        for (int i = 0; i < 42; ++i) {
            double y = std::sqrt(q + ls * x * x), u = 1. - x * x, T = value(x, y);
            double K = ls * l / y, d = (3 * x * T - 2 + 2 * K * x) / u;
            double dd = (3 * T + 5 * x * d + 2 * q * K / (y * y)) / u;
            if (std::abs(d) < 2e-13)
                break;
            if (d > 0.)
                hi = x;
            else
                lo = x;
            double nx = x - d / dd;
            if (!(nx > lo && nx < hi))
                nx = .5 * (lo + hi);
            if (nx == x)
                break;
            x = nx;
        }
        return x;
    }
    // Bracketed Householder iterations on one monotone arc.
    double root(double time, double x, double lo, double hi, bool up) const {
        if (!(x > lo && x < hi))
            x = (lo + hi) * .5;
        for (int it = 0; it < 55; ++it) {
            double y = std::sqrt(q + ls * x * x), u = 1 - x * x, T = value(x, y), f = T - time;
            if (std::abs(f) < 2.e-14 * time)
                return x;
            if ((f > 0) == up)
                hi = x;
            else
                lo = x;
            double K = ls * l / y, d = (3 * x * T - 2 + 2 * K * x) / u;
            double A = 2 * q * K / (y * y), dd = (3 * T + 5 * x * d + A) / u;
            double ddd = (7 * x * dd + 8 * d - 3 * A * ls * x / (y * y)) / u;
            double nx = x - f * (d * d - .5 * f * dd) / (d * (d * d - f * dd) + ddd * f * f / 6.);
            if (std::abs(u) < 1.e-4 && mp == 0 && x > 0)
                nx = x - f * 2.e-5 / ((*this)(x + 1.e-5) - (*this)(x - 1.e-5));
            if (std::abs(f) < 2.e-14 * (1 + std::abs(x)) * std::abs(d))
                return x;
            if (!(nx > lo && nx < hi))
                nx = .5 * (lo + hi);
            if (nx == x)
                return x;
            x = nx;
        }
        return x;
    }
};
struct Transfer {
    State a, b;
    V er1, er2, t1, t2;
    double R, S, lambda, gamma, rho, sigma, time;
    Transfer(const State &from, const State &to, double days) : a(from), b(to) {
        R = a.radius;
        S = b.radius;
        er1 = a.r * a.inv_r;
        er2 = b.r * b.inv_r;
        V h = er1.cross(er2);
        double hn = h.norm(), c = (a.r - b.r).norm(), s = .5 * (R + S + c);
        time = 86400. * days * std::sqrt(2 * mu / (s * s * s));
        if (hn == 0 || c == 0) {
            time = 0;
            return;
        }
        h = h * (1 / hn);
        t1 = h.cross(er1);
        t2 = h.cross(er2);
        // Algebraically equivalent to sqrt(1-c/s), stable at opposition.
        lambda = .5 * std::sqrt(R * S) * (er1 + er2).norm() / s;
        gamma = std::sqrt(mu * s * .5);
        rho = (R - S) / c;
        sigma = std::sqrt(R * S) * (er1 - er2).norm() / c;
    }
    double cost(double x, double l, double sign) const {
        double y = std::sqrt(1 - l * l * (1 - x * x));
        double z = l * y - x, k = rho * (l * y + x), v = sign * sigma * (y + l * x);
        V v1 = (er1 * (z - k) + t1 * v) * (gamma * a.inv_r);
        V v2 = (er2 * (-z - k) + t2 * v) * (gamma * b.inv_r);
        return (a.v - v1).norm() + (b.v - v2).norm();
    }
    // Decision-oriented version. Reject roots that cannot reach the cost
    // limit using the radial components and vis viva. For the few remaining
    // ambiguous cases use the full two-root solver.
    double accept(int m, bool lng, double lim) const {
        if (time <= m * pi || m < 0 || m > 20)
            return bad;
        if (lim > 180)
            return solve(m, lng);
        const double sign = lng ? -1. : 1., l = sign * lambda;
        TimeEq eq(l, m);
        const double v1 = a.v2, v2 = b.v2, z = gamma / mu;
        // x^2 = 1 - s/(2*a_transfer). Bound the sum of changes
        // in squared speeds by (2 vmax + limit) * limit.
        const double h = .5 * z * z;
        const double a2 = 1. - h * (2 * mu * (a.inv_r + b.inv_r) - (v1 + v2));
        const double w = h * lim * (2 * std::sqrt(std::max(v1, v2)) + lim) + 1e-10;
        if (a2 + w >= .98 || eq.q < 1e-8)
            return solve(m, lng);
        if (a2 + w < 0)
            return bad;
        // Bound T by the two consecutive multiples of the orbital period.
        const double arg = time * time, top = 1. - a2 - w, bot = 1. - std::max(0., a2 - w);
        if (arg * top * top * top > (eq.mp + pi) * (eq.mp + pi) ||
            arg * bot * bot * bot < eq.mp * eq.mp)
            return bad;
        // R*vr1 - S*vr2 = 2*gamma*(lambda*y-x). The expression in
        // parentheses is monotone and has a closed-form inverse.
        const double u = 1. / (2 * gamma), p = (b.radial - a.radial) * u;
        const double r = std::max(R, S) * lim * u + 1e-9, q = eq.q * (1 + eq.ls);
        auto inv = [&](double k) { return (k + l * std::sqrt(eq.ls * k * k + q * eq.q)) / q; };
        const double xmax = std::sqrt(a2 + w), xmin = std::sqrt(std::max(0., a2 - w));
        double lo = std::max(-xmax, inv(p - r)), hi = std::min(xmax, inv(p + r));
        bool up = false;
        if (lo > -xmin)
            lo = std::max(lo, xmin);
        if (hi < xmin)
            hi = std::min(hi, -xmin);
        if (hi < lo)
            return bad;
        if (m && hi > 0.) {
            if (lo * eq.mp * 3. < (l > 0. ? 2. : 4.))
                return solve(m, lng);
            up = true;
        }
        double x = (lo + hi) * .5;
        for (int it = 0; it < 7; ++it) {
            double y = std::sqrt(eq.q + eq.ls * x * x), u = 1 - x * x, rt = std::sqrt(u);
            double psi = TimeEq::angle(rt * (y - l * x), x * y + l * u);
            double T = ((eq.mp + psi) / rt - x + l * y) / u, f = T - time;
            if (std::abs(f) < 2.e-13 * time)
                return cost(x, l, sign);
            if ((f > 0) == up) {
                if (x == lo)
                    return bad;
                hi = x;
            } else {
                if (x == hi)
                    return bad;
                lo = x;
            }
            double K = eq.ls * l / y, d = (3 * x * T - 2 + 2 * K * x) / u;
            double A = 2 * eq.q * K / (y * y), dd = (3 * T + 5 * x * d + A) / u;
            double ddd = (7 * x * dd + 8 * d - 3 * A * eq.ls * x / (y * y)) / u;
            double nx = x - f * (d * d - .5 * f * dd) / (d * (d * d - f * dd) + ddd * f * f / 6.);
            if (std::abs(f) < 1.e-5 * std::abs(d) && std::abs(d) * 40 > std::abs(dd) &&
                std::abs(d) * 1000 > std::abs(ddd))
                return cost(nx, l, sign);
            x = std::clamp(nx, lo, hi);
        }
        return solve(m, lng);
    }
    double solve(int m, bool lng) const {
        if (time <= m * pi || m < 0 || m > 20)
            return bad;
        double sign = lng ? -1. : 1., l = sign * lambda;
        TimeEq eq(l, m);
        double T0 = std::acos(l) + l * std::sqrt(eq.q) + eq.mp;
        if (!m) {
            double T1 = (2. / 3.) * (1 - l * eq.ls), x;
            if (time >= T0) {
                double k = std::cbrt(T0 / time);
                x = k * k - 1;
            } else if (time < T1)
                x = 1 + 2.5 * T1 * (T1 - time) / (time * (1. - l * eq.ls * eq.ls));
            else
                x = std::exp(std::log(2.) * std::log(T0 / time) / std::log(T0 / T1)) - 1;
            double hi = std::max(1., x * 1.1 + .05);
            if (time < T1)
                while (eq(hi) > time && hi < 1e10)
                    hi *= 2;
            return cost(eq.root(time, x, -1., hi, false), l, sign);
        }
        double split = 0.;
        if (time < T0) {
            // A minimum may sit just below the zero-x flight time.
            if (time < T0 - 2.7 / eq.mp)
                return bad;
            split = eq.minimum_x();
            if (time < eq(split))
                return bad;
        }
        double left = std::cbrt(8 * time / (eq.mp + pi)), right = std::cbrt(8 * time / eq.mp);
        left = (1 - left * left) / (1 + left * left);
        right = (right * right - 1) / (right * right + 1);
        double x1 = eq.root(time, left, -1., split, false);
        double x2 = eq.root(time, right, split, 1., true);
        return std::min(cost(x1, l, sign), cost(x2, l, sign));
    }
};
} // namespace kt_fast
inline double dv(const Orbit &a, const Orbit &b, double t, double tof, int m, bool longway) {
    return kt_fast::Transfer(a.eph(t), b.eph(t + tof), tof).solve(m, longway);
}
inline double bestdv(const Orbit &a, const Orbit &b, double t, double tof) {
    kt_fast::Transfer w(a.eph(t), b.eph(t + tof), tof);
    double best = kt_fast::bad;
    for (int m = 0; m <= 20 && m * kt_fast::pi < w.time; ++m)
        best = std::min({best, w.solve(m, false), w.solve(m, true)});
    return best;
}
