// Fast search kernel. Each label carries distances from all seven ships.
// Rovers are treated as terminals here. ESA's full graph is used for
// validation.
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
using namespace std;
constexpr int MAXN = 208, K = 100;
constexpr double R = 6378.137, L2 = 1.05 * 1.05 * R * R;
struct Vec {
  double x, y, z;
  double dot(Vec a) const { return x * a.x + y * a.y + z * a.z; }
};
struct alignas(32) Costs {
  float v[8];
};
inline bool relax(Costs &dst, const Costs &src, float w) {
  int changed = 0;
#pragma omp simd reduction(| : changed)
  for (int j = 0; j < 8; j++) {
    float a = dst.v[j], b = src.v[j] + w;
    changed |= int(b < a);
    dst.v[j] = min(a, b);
  }
  return changed;
}
struct Edge {
  int to;
  float w;
};
extern "C" double evaluate(int n1, int n2, const Vec *pos, const Vec *rov,
                           const double *sep, double eta1, double eta2,
                           double *out, const int *ids, int count) {
  const int ns = n1 + n2, n = ns + 7;
  const double le1 = log(eta1), le2 = log(eta2);
  double dmin2 = 1e15, totals[K] = {}, rmin2[K];
  fill_n(rmin2, K, 1e15);
  Edge adj[MAXN][MAXN];
  int deg[MAXN];
  for (int t = 0; t < 10; t++, pos += n, rov += K) {
    double r2[MAXN];
    Costs cost[MAXN];
    bool active[MAXN];
    for (int i = 0; i < n; i++) {
      r2[i] = pos[i].dot(pos[i]);
      fill_n(cost[i].v, 8, 10000.0f);
      if (i >= ns)
        cost[i].v[i - ns] = 0.f;
      deg[i] = 0;
      active[i] = false;
    }
    // Exactly the order-sensitive LOS rule of the UDP, using squared distances.
    for (int i = 1; i < n; i++) {
      for (int j = 0; j < i; j++) {
        double p = pos[i].dot(pos[j]), a = p - r2[i];
        double d2 = r2[j] - r2[i] - 2 * a;
        if (a > 0 || (r2[i] - L2) * d2 >= a * a) {
          dmin2 = min(dmin2, d2);
          float w = log(max(d2, 1e-18)) - (j < n1 ? le1 : le2);
          if (w < 0)
            w = 1000;
          adj[i][deg[i]++] = {j, w};
          adj[j][deg[j]++] = {i, w};
          if (i >= ns) {
            cost[j].v[i - ns] = w;
            active[j] = true;
          }
          if (j >= ns) {
            cost[i].v[j - ns] = w;
            active[i] = true;
          }
        }
      }
    }
    // Label correction until convergence, propagating only improved rows.
    bool again = true;
    while (again) {
      again = false;
      for (int i = 0; i < n; i++)
        if (active[i]) {
          active[i] = false;
          for (int l = 0; l < deg[i]; l++) {
            auto [j, w] = adj[i][l];
            if (relax(cost[j], cost[i], w)) {
              active[j] = true;
              again |= j < i;
            }
          }
        }
    }
    for (int l = 0; l < count; l++) {
      int k = ids[l];
      Costs final;
      fill_n(final.v, 8, 10000.0f);
      for (int j = 0; j < n; j++) {
        double p = rov[k].dot(pos[j]) - R * R;
        if (p <= 0)
          continue;
        double d2 = r2[j] - R * R - 2 * p;
        rmin2[k] = min(rmin2[k], d2);
        if (p * p < .25 * R * R * d2)
          continue;
        double w = log(max(d2, 1e-18)) - (j < n1 ? le1 : le2);
        relax(final, cost[j], (w < 0 ? 1000 : w) + R * sqrt(d2) / p);
      }
      for (int m = 0; m < 7; m++)
        totals[k] += final.v[m];
    }
  }
  int order[K];
  copy_n(ids, count, order);
  sort(order, order + count,
       [&](int a, int b) { return totals[a] < totals[b]; });
  double best = 1.e30;
  int group[4] = {};
  // Branch and bound over four mutually compatible rover sites.
  for (int i = 0; i < count && 4 * totals[order[i]] < best; i++) {
    int a = order[i];
    for (int j = i + 1; j < count && totals[a] + 3 * totals[order[j]] < best;
         j++) {
      int b = order[j];
      if (sep[a * K + b] < 3000)
        continue;
      double part = totals[a] + totals[b];
      for (int l = j + 1; l < count && part + 2 * totals[order[l]] < best;
           l++) {
        int c = order[l];
        if (min(sep[a * K + c], sep[b * K + c]) < 3000)
          continue;
        double partial = part + totals[c];
        for (int m = l + 1; m < count && partial + totals[order[m]] < best;
             m++) {
          int d = order[m];
          if (min({sep[a * K + d], sep[b * K + d], sep[c * K + d]}) < 3000)
            continue;
          best = partial + totals[d];
          group[0] = a;
          group[1] = b;
          group[2] = c;
          group[3] = d;
          break;
        }
      }
    }
  }
  out[0] = best / (34. * 280);
  out[1] = (eta1 * n1 + eta2 * n2) / 1e5;
  double mr = 1e10;
  for (int i = 0; i < 4; i++) {
    int k = group[i];
    out[4 + i] = k;
    dmin2 = min(dmin2, rmin2[k]);
    for (int j = 0; j < i; j++)
      mr = min(mr, sep[group[j] * K + k]);
  }
  out[2] = 3000 - mr;
  out[3] = 50 - sqrt(max(0., dmin2));
  return out[0];
}
