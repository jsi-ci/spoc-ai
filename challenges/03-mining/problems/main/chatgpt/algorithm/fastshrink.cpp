#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
using namespace std;
struct Edge {
    int16_t from, to;
    uint16_t day, flight;
    float dv;
};
extern "C" int reduce_arcs(const char *src, const char *dst, const double *x, float common,
                           float rare, float fuel, float slack) {
    FILE *f = fopen(src, "rb"), *g = fopen(dst, "wb");
    if (!f || !g)
        return -1;
    int k[10000];
    float cap[10000];
    for (int i = 0; i < 10000; i++) {
        k[i] = x[i * 9 + 8];
        cap[i] = x[i * 9 + 7] * 30;
    }
    vector<vector<Edge>> bucket(1828);
    int d = 0, total = 0;
    vector<float> cost(10000, 1.e9);
    auto finish = [&](int t) {
        static vector<vector<Edge>> lists(10000);
        auto &b = bucket[t];
        for (auto &e : b)
            lists[e.from].push_back(e);
        b.clear();
        for (auto &v : lists) {
            if (v.empty())
                continue;
            for (auto &e : v)
                cost[e.to] = min(cost[e.to], e.flight + .003f * e.dv);
            for (auto &e : v)
                if (e.flight + .003f * e.dv <= cost[e.to] + slack)
                    b.push_back(e);
            for (auto &e : v)
                cost[e.to] = 1e9;
            v.clear();
        }
        fwrite(b.data(), sizeof(Edge), b.size(), g);
        total += b.size();
        vector<Edge>().swap(b);
    };
    vector<Edge> buf(200000);
    int r;
    while ((r = fread(buf.data(), sizeof(Edge), buf.size(), f))) {
        for (int z = 0; z < r; z++) {
            auto &e = buf[z];
            int i = e.from, j = e.to;
            float lim = k[i] == 1 || k[j] == 1 ? rare : (k[i] == 3 || k[j] == 3 ? fuel : common);
            if (e.flight + e.dv * .003f > lim)
                continue;
            while (e.day > d + 45)
                finish(d++);
            bucket[e.day].push_back(e);
        }
    }
    while (d <= 1827)
        finish(d++);
    fclose(f);
    fclose(g);
    return total;
}
