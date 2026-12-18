#include <algorithm>
#include <cmath>
struct Pt {
  double x, y, z;
};
double dot(Pt x, Pt y) { return x.x * y.x + x.y * y.y + x.z * y.z; }
extern "C" double cover(int n, const Pt *sat, const Pt *m, const Pt *rv,
                        const double *coeff) {
  double val = 0;
  for (int t = 0; t < 10; t++) {
    double a[4][7] = {};
    for (int i = 0; i < n; i++) {
      Pt p = sat[10 * i + t];
      double r2 = dot(p, p);
      double w[4];
      bool active = false;
      for (int j = 0; j < 4; j++) {
        double q = dot(rv[j * 10 + t], p);
        if (q <= 1 || (q - 1) * (q - 1) < 0.25 * (r2 + 1 - 2 * q)) {
          w[j] = 0;
          continue;
        }
        active = true;
        double d = sqrt(r2 + 1 - 2 * q);
        double angularity = d / (q - 1) - 1;
        w[j] = 1. - .23 * (d - 1.25) - .2 * angularity;
      }
      if (!active)
        continue;
      for (int j = 0; j < 7; j++) {
        Pt b = m[j * 10 + t];
        double m2 = dot(b, b), q = dot(p, b);
        double e2 = m2 + r2 - 2 * q;
        if (q <= m2 && m2 * r2 - q * q < 1.1025 * e2)
          continue;
        double d = .13 * (sqrt(e2) - 2.5);
        for (int k = 0; k < 4; k++)
          if (w[k] > 0)
            a[k][j] = std::max(a[k][j], w[k] - d);
      }
    }
    for (int k = 0; k < 4; k++)
      for (int j = 0; j < 7; j++)
        val += a[k][j] * coeff[(k * 7 + j) * 10 + t];
  }
  return val;
}
