#include "timing.hpp"
using namespace kt_fast;
extern "C" void sm_init(int n, double *x) { setdata(n, x, .001); }
extern "C" void sm_leg(int i, int j, double t, int level, double *r) {
    const auto &a = orb[i];
    const auto &b = orb[j];
    int q = level % 10;
    bool extra = level >= 10;
    auto out = leg(i, j, t, level);
    if (std::abs(a.a - b.a) < 5e6) {
        double lim = extra ? 599.99992 : 99.99996, n = b.n, diff = b.n - a.n;
        auto g = ktt::wrap(b.phase - a.phase + diff * t);
        double maxf = std::min((out.end() - t) * n, extra ? 30. : 45.);
        double minf = std::max(.001 * n, (std::abs(g) - .04) / (lim / a.speed * 2. + .035) - 1.5);
        double step = q == 0 ? .09 : q == 1 ? .058 : .032;
        double best = maxf, dep = 0;
        int count = std::max(0, 1 + int((maxf - minf) / step));
        std::vector<State> st(count + 2);
        for (int k = 0; k < count; k++)
            st[k] = a.eph(t + k * step / n);
        for (double u = minf; u < best; u += step) {
            State into = b.eph(t + u / n);
            int m = std::min(count, int((u - minf + 1e-8) / step) + 1);
            for (int k = 0; k < m; k++) {
                double w = k * step, f = (u - w) / n;
                if (w < 2.8 && q == 0)
                    continue;
                auto &from = st[k];
                auto h = from.r.cross(into.r);
                double p = std::abs(from.v.dot(h)) + std::abs(into.v.dot(h));
                if (p * p > lim * lim * h.dot(h))
                    continue;
                bool lng = h.dot(from.r.cross(from.v)) < 0;
                Transfer tr(from, into, f);
                double angle = g + diff * w / n + n * f;
                int z0 = std::max(0, int(angle / (2 * pi)));
                for (int z = std::max(0, z0 - 1); z <= z0 + 1 && z * pi < tr.time; z++) {
                    auto cost = tr.accept(z, lng, lim);
                    if (cost <= lim) {
                        best = u;
                        dep = w;
                        break;
                    }
                }
                if (best == u)
                    break;
            }
        }
        if (best < maxf) {
            for (double h = step / 2.; h > 1e-10; h *= .5) {
                for (int iter = 0; iter < 10; iter++) {
                    bool improved = false;
                    for (double dw : {0., -h, h, -2 * h, 2 * h, -.3 * sqrt(h), .3 * sqrt(h),
                                      -.1 * sqrt(h), .1 * sqrt(h)}) {
                        double d = std::max(0., dep + dw), f = (best - h - d) / n;
                        if (f < .001)
                            continue;
                        double t1 = t + d / n;
                        if (ktt::trcost(a.eph(t1), b.eph(t1 + f), f, g + diff * d / n + n * f,
                                        lim) <= lim) {
                            best -= h;
                            dep = d;
                            improved = true;
                            break;
                        }
                    }
                    if (!improved)
                        break;
                }
            }
            out = {t + dep / n, (best - dep) / n};
        }
    }
    r[0] = out.dep;
    r[1] = out.tof;
}
