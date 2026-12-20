// Precompute short, low-cost Lambert arcs for a time-expanded graph.
#include <algorithm>
#include <vector>
#include <cstdint>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <omp.h>
#include "physics.h"
using namespace std;
struct Edge {
    int16_t from, to;
    uint16_t day;
    uint16_t flight;
    float dv;
};
struct Obj {
    int id, k;
    double dur;
    Orbit o;
    Obj(double *x) : id(x[0]), k(x[8]), dur(30 * x[7]), o(x) {}
};
static inline double dist2(const BeltVector &a, const BeltVector &b) {
    double x = a.x - b.x, y = a.y - b.y, z = a.z - b.z;
    return x * x + y * y + z * z;
}
static inline double sqr(double x) { return x * x; }
extern "C" long long make_edges(const double *data, const char *file, int jobs, int days,
                                double common, double rare, double fuel, double inc, double mass) {
    vector<Obj> objs;
    for (int i = 0; i < 10000; i++) {
        const double *x = data + 9 * i;
        int k = x[8];
        if (k == 1 ? x[7] < .22 : k == 3 ? (x[7] < .36 || x[3] > .14) : (x[7] < mass || x[3] > inc))
            continue;
        objs.emplace_back(const_cast<double *>(x));
    }
    int n = objs.size();
    printf("%d bodies, %d days, %d threads\n", n, days, jobs);
    fflush(stdout);
    FILE *f = fopen(file, "wb");
    if (!f)
        return -1;
    long long count = 0, ntry = 0;
    double tic = omp_get_wtime();
    const int block = 32;
#pragma omp parallel for num_threads(jobs) schedule(dynamic) ordered
    for (int begin = 0; begin < days; begin += block) {
        vector<Edge> edges;
        int end = min(days, begin + block);
        int radius = int(rare / 2 + 2);
        vector<BeltState> eph((end - begin + 2 * radius + 1) * n);
        for (int t = begin - radius; t <= end + radius; t++)
            for (int i = 0; i < n; i++)
                eph[(t - begin + radius) * n + i] = objs[i].o.state(t);
        vector<pair<double, int>> keys(2 * n);
        long long tried = 0;
        for (int mid = begin; mid < end; mid++) {
            auto *now = eph.data() + (mid - begin + radius) * n;
            for (int i = 0; i < n; i++)
                keys[i] = {atan2(now[i].r.y, now[i].r.x), i};
            sort(keys.begin(), keys.begin() + n);
            for (int i = 0; i < n; i++)
                keys[n + i] = {keys[i].first + 2 * M_PI, keys[i].second};
            for (int ii = 0; ii < n; ii++) {
                int i = keys[ii].second;
                double da = 1.35 * sqr(rare) * 86400 / (.024 * now[i].R);
                for (int jj = ii + 1; jj < n + ii && keys[jj].first - keys[ii].first < da; jj++) {
                    int j = keys[jj].second;
                    double limit = (objs[i].k == 1 || objs[j].k == 1)   ? rare
                                   : (objs[i].k == 3 || objs[j].k == 3) ? fuel
                                                                        : common;
                    double d2 = dist2(now[i].r, now[j].r);
                    if (d2 > sqr(1.25 * sqr(limit) * 86400 / .024))
                        continue;
                    double d = sqrt(d2);
                    for (int h = 1; h <= mid && h <= 1827 - mid && 2 * h < limit; h++) {
                        int dt = 2 * h;
                        double maxv = min(9999.95, (limit - dt) / .003);
                        double range = maxv * 86400 * dt;
                        if (d > .63 * range)
                            continue;
                        auto *a = now - h * n, *b = now + h * n;
                        double d1 = sqrt(dist2(a[i].r, a[j].r));
                        double d2 = sqrt(dist2(b[i].r, b[j].r));
                        if (d1 + d2 > range * (1.028 + 0.0012 * dt * dt))
                            continue;
                        for (int flip = 0; flip < 2; flip++) {
                            int u = flip ? j : i, v = flip ? i : j;
                            ++tried;
                            double dv = belt_transfer(a[u], b[v], dt);
                            if (dv > 0 && dv <= maxv)
                                edges.push_back({(int16_t)objs[u].id, (int16_t)objs[v].id,
                                                 (uint16_t)(mid - h), (uint16_t)dt, (float)dv});
                        }
                    }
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
