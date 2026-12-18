#include "physics.h"
#include <vector>
#include <cstdint>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <omp.h>
using namespace std;
struct Edge {
    int16_t from, to;
    uint16_t day, flight;
    float dv;
};
struct Obj {
    int id, k;
    double dur;
    Orbit o;
    Obj(const double *x) : id(x[0]), k(x[8]), dur(30 * x[7]), o(x) {}
};
static inline double dist2(const BeltVector &a, const BeltVector &b) {
    double x = a.x - b.x, y = a.y - b.y, z = a.z - b.z;
    return x * x + y * y + z * z;
}
static inline double sqr(double x) { return x * x; }
extern "C" long long generate(const double *x, const char *file, int jobs, int days, double common,
                              double rare, double fuel, double inc, double mass, double minfuel,
                              double price, int every) {
    vector<Obj> objs;
    for (int i = 0; i < 10000; i++) {
        const double *r = x + 9 * i;
        int k = r[8];
        if (k == 1 ? r[7] < .21 : k == 3 ? r[7] < minfuel : (r[7] < mass || r[3] > inc))
            continue;
        objs.emplace_back(r);
    }
    int n = objs.size();
    printf("%d bodies, %d days, %d threads\n", n, days, jobs);
    fflush(stdout);
    FILE *f = fopen(file, "wb");
    if (!f)
        return -1;
    long long count = 0, ntry = 0;
    double tic = omp_get_wtime();
    const int block = 16;
#pragma omp parallel for num_threads(jobs) schedule(dynamic) ordered
    for (int begin = 0; begin < days; begin += block) {
        vector<Edge> edges;
        int end = min(days, begin + block);
        int radius = int(rare + 3);
        vector<BeltState> eph((end - begin + radius + 1) * n);
        for (int t = begin; t <= end + radius; t++)
            for (int i = 0; i < n; i++)
                eph[(t - begin) * n + i] = objs[i].o.state(t);
        vector<pair<double, int>> keys(3 * n);
        vector<int> loc(n);
        long long tried = 0;
        for (int t = begin; t < end; t += every) {
            auto *now = eph.data() + (t - begin) * n;
            for (int i = 0; i < n; i++)
                keys[n + i] = {atan2(now[i].r.y, now[i].r.x), i};
            sort(keys.begin() + n, keys.begin() + 2 * n);
            for (int i = 0; i < n; i++) {
                auto [a, j] = keys[n + i];
                loc[j] = n + i;
                keys[i] = {a - 2 * M_PI, j};
                keys[n * 2 + i] = {a + 2 * M_PI, j};
            }
            for (int i = 0; i < n; i++) {
                int ii = loc[i];
                double da = 1.20 * sqr(rare) * 86400 / (.012 * now[i].R);
                int h = ii;
                while (h > 0 && keys[h - 1].first > keys[ii].first - da)
                    --h;
                for (; h < ii + n && keys[h].first < keys[ii].first + da; h++) {
                    int j = keys[h].second;
                    if (i == j)
                        continue;
                    double limit = (objs[i].k == 1 || objs[j].k == 1)   ? rare
                                   : (objs[i].k == 3 || objs[j].k == 3) ? fuel
                                                                        : common;
                    // Small bodies need cheaper visits than large ones.
                    double factor = (objs[i].k == 1 || objs[j].k == 1) ? .10 : .19;
                    limit -= factor * (max(0., 22. - objs[i].dur) + max(0., 22. - objs[j].dur));
                    double d2 = dist2(now[i].r, now[j].r);
                    if (d2 > sqr(1.13 * sqr(limit) * 86400 / .012))
                        continue;
                    double d1 = sqrt(d2), best = 1.e10, dvbest = 0;
                    int opt = -1;
                    for (int dt = 1; dt < limit && t + dt <= 1827; dt++) {
                        double maxv = min(9999.95, (limit - dt) / .003);
                        double range = maxv * 86400 * dt;
                        if (d1 > range * (1.025 + .0012 * dt * dt))
                            continue;
                        auto *b = now + dt * n;
                        double d2 = sqrt(dist2(b[i].r, b[j].r));
                        if (d1 + d2 > range * (1.017 + 0.0011 * dt * dt))
                            continue;
                        ++tried;
                        double dv = belt_transfer(now[i], b[j], dt);
                        if (dv > 0 && dv <= maxv && dt + price * dv < best) {
                            best = dt + price * dv;
                            opt = dt;
                            dvbest = dv;
                        }
                        if (opt > 0 && dt >= opt + 1)
                            break;
                    }
                    if (opt > 0)
                        edges.push_back({(int16_t)objs[i].id, (int16_t)objs[j].id, (uint16_t)t,
                                         (uint16_t)opt, (float)dvbest});
                }
            }
        }
#pragma omp ordered
        {
            fwrite(edges.data(), sizeof(Edge), edges.size(), f);
            count += edges.size();
            ntry += tried;
            if (begin % 256 == 0 || end == days) {
                printf("%4d %lld arcs / %lld Lambert, %.2fs\n", end, count, ntry,
                       omp_get_wtime() - tic);
                fflush(stdout);
            }
        }
    }
    fclose(f);
    return count;
}
