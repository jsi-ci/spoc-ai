#include "physics.h"
#include <vector>

static std::vector<Orbit> bodies;
extern "C" void belt_init(int n, const double *rows) {
    bodies.clear();
    bodies.reserve(n);
    for (int i = 0; i < n; ++i)
        bodies.emplace_back(rows + i * 9);
}
extern "C" void belt_dv(int n, const int *ids, const double *d, const double *a, double *result,
                        double *dd, double *da) {
    constexpr double h = 2e-5; // days
    for (int i = 0; i < n; ++i) {
        auto &src = bodies[ids[i]], &dst = bodies[ids[i + 1]];
        const double dt = a[i] - d[i];
        BeltState f = src.state(d[i]), t = dst.state(a[i]);
        result[i] = belt_transfer(f, t, dt);
        if (dd) {
            dd[i] = (belt_transfer(src.state(d[i] + h), t, dt - h) -
                     belt_transfer(src.state(d[i] - h), t, dt + h)) /
                    (2 * h);
            da[i] = (belt_transfer(f, dst.state(a[i] + h), dt + h) -
                     belt_transfer(f, dst.state(a[i] - h), dt - h)) /
                    (2 * h);
        }
    }
}
