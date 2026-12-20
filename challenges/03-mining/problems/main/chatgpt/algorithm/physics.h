#pragma once
#include <algorithm>
#include <cmath>

// SI position, velocity and central gravitational parameter. All public time
// arguments use days from the reference date, as in the ESA chromosome.
constexpr double BELT_MU = 6.67430e-11 * (8.98266512e-2 * 1.989e30);
struct BeltVector {
    double x, y, z;
    BeltVector operator+(BeltVector a) const { return {x + a.x, y + a.y, z + a.z}; }
    BeltVector operator-(BeltVector a) const { return {x - a.x, y - a.y, z - a.z}; }
    BeltVector operator*(double k) const { return {k * x, k * y, k * z}; }
    BeltVector cross(BeltVector a) const {
        return {y * a.z - z * a.y, z * a.x - x * a.z, x * a.y - y * a.x};
    }
    double dot(BeltVector a) const { return x * a.x + y * a.y + z * a.z; }
    double norm() const { return std::sqrt(dot(*this)); }
};
struct BeltState {
    BeltVector r, v;
    double R;
};
struct Orbit {
    double a, e, M, n;
    BeltVector P, Q;
    Orbit() = default;
    explicit Orbit(const double *r) {
        a = r[1];
        e = r[2];
        M = r[6];
        n = std::sqrt(BELT_MU / (a * a * a));
        const double ci = std::cos(r[3]), si = std::sin(r[3]);
        const double co = std::cos(r[4]), so = std::sin(r[4]);
        const double cw = std::cos(r[5]), sw = std::sin(r[5]);
        P = BeltVector{co * cw - so * sw * ci, so * cw + co * sw * ci, sw * si} * a;
        Q = BeltVector{-co * sw - so * cw * ci, -so * sw + co * cw * ci, cw * si} *
            (a * std::sqrt(1 - e * e));
    }
    BeltState state(double t) const {
        const double m = M + n * (86400. * t), sm = std::sin(m), cm = std::cos(m);
        // Newton on E - M. Eccentricities are all below 0.01, so the
        // small-angle rotations below avoid extra trig range reductions.
        double d = e * sm / (1 - e * cm), u = d * d;
        double sd = d * (1 - u * (1. / 6 - u / 120)), cd = 1 - u * (0.5 - u / 24);
        double se = sm * cd + cm * sd, ce = cm * cd - sm * sd;
        d += (e * se - d) / (1 - e * ce);
        u = d * d;
        sd = d * (1 - u * (1. / 6 - u * (1. / 120 - u / 5040)));
        cd = 1 - u * (0.5 - u * (1. / 24 - u / 720));
        se = sm * cd + cm * sd;
        ce = cm * cd - sm * sd;
        const double k = 1 - e * ce;
        return {P * (ce - e) + Q * se, (Q * ce - P * se) * (n / k), a * k};
    }
};

namespace belt_lambert {
// Dimensionless time of flight, Izzo's zero-revolution parameterization.
// Near the parabolic limit the hypergeometric form avoids cancellation.
inline double time_of_flight(double x, double y, double l) {
    double a = 1 - x * x;
    if (std::abs(x - 1) < 0.04) {
        double eta = y - l * x, z = (1 - l - x * eta) * .5;
        double term = 1, q = 1;
        for (int i = 0; i < 24; i++) {
            term *= z * (3 + i) / (2.5 + i);
            q += term;
            if (std::abs(term) < 1e-16)
                break;
        }
        return eta * (2 * l + 2. / 3 * q * eta * eta);
    }
    double v = std::sqrt(std::abs(a));
    double psi =
        a > 0 ? std::acos(std::clamp(x * y + l * a, -1., 1.)) : std::asinh((y - x * l) * v);
    return (psi / v - x + l * y) / a;
}
inline double solve(double l, double T) {
    double l2 = l * l, l3 = l * l2;
    double x = l / std::sqrt(1 + l2);
    // Initial value for very short hyperbolic transfers.
    double T1 = (2. / 3) * (1. - l3);
    if (T < T1)
        x = 1. + 2.5 * T1 * (T1 - T) / ((1. - l3 * l2) * T);
    double lo = -1., hi = 1. + 3. / T;
    for (int k = 0; k < 12; k++) {
        const double a = 1 - x * x, y = std::sqrt(1 - l2 * a);
        double t = time_of_flight(x, y, l), f = t - T;
        if (std::abs(f) <= 1e-14 * T)
            return x;
        if (f > 0)
            lo = x;
        else
            hi = x;
        double next;
        if (std::abs(a) < 1.e-5) {
            double b = 1 - l3 * l2;
            next = x + f / (.4 * b);
        } else {
            const double p = (3 * t * x - 2 + 2 * l3 * x / y) / a;
            const double c = 2 * (1 - l2) * l3 / (y * y * y);
            const double q = (3 * t + 5 * x * p + c) / a;
            const double r = (7 * x * q + 8 * p - 3 * c * l2 * x / (y * y)) / a;
            const double w = p * p - .5 * f * q;
            next = x - f * w / (p * (w - .5 * f * q) + r * f * f / 6);
        }
        if (std::abs(next - x) < 3.e-14 * (1 + std::abs(x)))
            return next;
        x = (next > lo && next < hi) ? next : .5 * (lo + hi);
    }
    for (int k = 0; k < 55; k++) {
        if (time_of_flight(x, std::sqrt(1 - l2 * (1 - x * x)), l) > T)
            lo = x;
        else
            hi = x;
        x = .5 * (lo + hi);
    }
    return x;
}
} // namespace belt_lambert
inline double belt_transfer(const BeltState &a, const BeltState &b, double days) {
    if (days <= 0)
        return 1e30;
    const double c = (b.r - a.r).norm(), s = .5 * (a.R + b.R + c);
    auto h = a.r.cross(b.r);
    const double hn = h.norm();
    if (hn == 0 || c == 0)
        return 1e30;
    double l = std::sqrt(std::max(0., 1. - c / s));
    if (h.z < 0)
        l = -l;
    h = h * ((h.z < 0 ? -1. : 1.) / hn);
    const double T = days * 86400 * std::sqrt(2 * BELT_MU / (s * s * s));
    const double x = belt_lambert::solve(l, T), y = std::sqrt(1 - l * l * (1 - x * x));
    const double rho = (a.R - b.R) / c, sigma = std::sqrt(std::max(0., 1 - rho * rho));
    const double g = std::sqrt(BELT_MU * s * .5);
    const double d = l * y - x, e = rho * (l * y + x), vt = sigma * (y + l * x);
    auto v1 = (a.r * (d - e) + h.cross(a.r) * vt) * (g / (a.R * a.R));
    auto v2 = (b.r * (-d - e) + h.cross(b.r) * vt) * (g / (b.R * b.R));
    return (v1 - a.v).norm() + (v2 - b.v).norm();
}
inline double transfer(const Orbit &a, const Orbit &b, double dep, double arr) {
    return belt_transfer(a.state(dep), b.state(arr), arr - dep);
}
