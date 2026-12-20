// Ballistic leg generator. Internal units: km, seconds, km/s. Epochs in days.
// All planetary constants are passed in by Python from the ESA problem.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
using namespace std;
namespace {
constexpr double pi = 3.14159265358979323846, tw = 2 * pi, day = 86400.;
double mu, R0, re;
struct V {
  double x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(double k) const { return {x * k, y * k, z * k}; }
  double dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  double sq() const { return dot(*this); }
  double mag() const { return sqrt(sq()); }
  V unit() const { return *this * (1 / mag()); }
};
const V Z = {0, 0, 1};
inline double posangle(double x) { return x < 0 ? x + tw : x; }
inline double sq(double x) { return x * x; }
inline double period(double E) {
  return tw * mu / day / ((-2 * E) * sqrt(-2 * E));
}
struct Planet {
  V X, Y, N;
  double a, e, M, n, b, p, gm;
  void init(const double *d) {
    a = d[0] / 1000;
    e = d[1];
    M = d[5];
    gm = d[6] * 1e-9;
    n = day * sqrt(mu / (a * a * a));
    b = sqrt(1 - e * e);
    p = a * b * b;
    V l{cos(d[3]), sin(d[3]), 0},
        m{-sin(d[3]) * cos(d[2]), cos(d[3]) * cos(d[2]), sin(d[2])};
    X = l * cos(d[4]) + m * sin(d[4]);
    Y = m * cos(d[4]) - l * sin(d[4]);
    N = X.cross(Y);
  }
  void eph(double t, V &r, V &v) const {
    double m = M + n * t, H = m;
    for (int j = 0; j < 3; j++)
      H -= (H - e * sin(H) - m) / (1 - e * cos(H));
    double c = cos(H), s = sin(H);
    r = (X * (c - e) + Y * (b * s)) * a;
    v = (Y * (b * c) - X * s) * (a * n / day / (1 - e * c));
  }
} pl[7];
struct State {
  int id;
  double t;
  V r, v, vp;
};
// Construct the hyperbolic arrival by *inverse* propagation back to 10 AU.
State entry(int id, double boost, double angle, double tilt, double *x) {
  const auto &p = pl[id];
  double E = sq(10 + boost) / 2 - mu / R0, a = mu / (2 * E);
  V r, vp;
  double t = 1500, rr = 0, v = 0, h = 0, e = 0, s = 0, H = 0;
  for (int k = 0; k < 9; k++) {
    p.eph(t, r, vp);
    rr = r.mag();
    v = sqrt(2 * (E + mu / rr));
    h = v * rr * cos(angle);
    e = sqrt(1 + h * h / (a * mu));
    H = acosh((1 + R0 / a) / e);
    s = rr * v * sin(angle) / sqrt(a * mu);
    double q = (e * sinh(H) - H + s - asinh(s / e)) * a * sqrt(a / mu) / day;
    if (abs(q - t) < 1.e-11)
      break;
    t = q;
  }
  V u = r * (1 / rr), l = Z.cross(u).unit(), m = u.cross(l),
    w = l * cos(tilt) + m * sin(tilt);
  V v1 = (u * sin(angle) + w * cos(angle)) * v;
  double f = -acos((h * h / (mu * R0) - 1) / e) -
             atan2(h * v * sin(angle) / mu, h * h / (mu * rr) - 1);
  V ini = u * cos(f) + w * sin(f);
  x[0] = posangle(atan2(ini.y, ini.x)) / tw;
  x[1] = .5 * (1 - ini.z);
  x[2] = t;
  x[27] = id;
  return {id, t, r, v1, vp};
}
// Resolve the flyby into an energy change along the planet velocity and
// an independent out-of-plane component w. The relative speed is conserved.
struct Fly {
  State a;
  V axis, side, norm, u;
  double E, x, y, vp, rel2, emin, limit, R, gm;
  Fly(const State &st) : a(st) {
    V d = a.v - a.vp;
    R = a.r.mag();
    u = a.r * (1 / R);
    vp = a.vp.mag();
    axis = a.vp * (1 / vp);
    x = axis.dot(d);
    side = d - axis * x;
    y = side.mag();
    side = side * (1 / y);
    norm = side.cross(axis);
    E = .5 * a.v.sq() - mu / R;
    rel2 = x * x + y * y;
    gm = pl[a.id].gm;
    double s = 1 / (1 + 1.10000005 * re * rel2 / gm);
    limit = 2 * sqrt(rel2) * s;
    emin = E - 2 * vp * s * (x * s + y * sqrt(1 - s * s));
  }
  V vel(double en, double w, double &ox, double &oy) const {
    ox = x + (en - E) / vp;
    oy = sqrt(rel2 - ox * ox - w * w);
    return axis * (vp + ox) + side * oy + norm * w;
  }
};
thread_local bool classic = false;
struct Match {
  double time, lat, dt, eta, ox, oy, start, span;
  V r, v;
};
// Evaluate an orbit's intersection with the next planet's radial shell.
// The only equations left are a time offset modulo its year, and latitude.
bool cross_orbit(const Fly &b, const Planet &p, int sign, double en, double w,
                 double burn, Match &q) {
  V out = b.vel(en, w, q.ox, q.oy);
  V H = b.a.r.cross(out);
  double h = H.mag(), par = h * h / mu;
  V N = H * (1 / h), Ev = out.cross(H) * (1 / mu) - b.u;
  double e = Ev.mag();
  V A = Ev * (1 / e), B = N.cross(A);
  double pre = 0, burn_at = 0;
  // Signed time at departure relative to current periapsis.
  double C = b.a.r.dot(out);
  if (burn > 0) {
    if (C >= 0 || en >= 0)
      return false;
    double a = -.5 * mu / en, s = C / sqrt(mu * a);
    pre = (atan2(s, 1 - b.R / a) - s) * a * sqrt(a / mu) / day;
    double rp = par / (1 + e), speed = h / rp;
    burn_at = -pre;
    double mindt = .001001 * (period(en - burn * (speed - .5 * burn)) + .3);
    if (!classic && mindt > burn_at) {
      // The nominal periapsis may fall before ESA's minimum burn time.
      double delay = mindt - burn_at + .0005;
      double M = delay * day / (a * sqrt(a / mu)), H = M / (1 - e);
      for (int i = 0; i < 5; i++)
        H -= (H - e * sin(H) - M) / (1 - e * cos(H));
      double r = a * (1 - e * cos(H)), c = (par / r - 1) / e,
             sf = sin(H) * sqrt(a * par) / r;
      V U = A * c + B * sf, v = (B * (e + c) - A * sf) * (mu / h);
      speed = v.mag();
      en -= burn * (speed - .5 * burn);
      h *= 1 - burn / speed;
      v = v * (1 - burn / speed);
      par = h * h / mu;
      V ev = v.cross(N) * (h / mu) - U;
      e = ev.mag();
      A = ev * (1 / e);
      B = N.cross(A);
      double aa = -.5 * mu / en, ss = r * U.dot(v) / sqrt(aa * mu);
      burn_at += delay;
      pre = (atan2(ss, 1 - r / aa) - ss) * aa * sqrt(aa / mu) / day - burn_at;
    } else {
      en -= burn * (speed - .5 * burn);
      h -= rp * burn;
      par = h * h / mu;
      e = par / rp - 1;
    }
  } else {
    if (en >= 0)
      return false;
    double a = -.5 * mu / en, s = C / sqrt(mu * a);
    pre = (atan2(s, 1 - b.R / a) - s) * a * sqrt(a / mu) / day;
  }
  if (!(e > 0 && par / (1 + e) > 835000))
    return false;
  double a = -.5 * mu / en, r = p.a, c = 0, s = 0;
  V U;
  double px = 0, py = 0;
  // Fixed-point iteration for eccentric (almost circular) planetary shells.
  for (int i = 0; i < 8; i++) {
    c = (par / r - 1) / e;
    if (!(abs(c) < 1))
      return false;
    s = sign * sqrt(1 - c * c);
    U = A * c + B * s;
    px = U.dot(p.X);
    py = U.dot(p.Y);
    double rn = p.p / (1 + p.e * px);
    if (abs(rn - r) < 1e-8)
      break;
    r = rn;
  }
  double S = r * e * s / sqrt(a * par);
  double post = (atan2(S, 1 - r / a) - S) * a * sqrt(a / mu) / day;
  q.dt = tw * a * sqrt(a / mu) / day - pre + post;
  q.eta = burn > 0 ? burn_at / q.dt : .5;
  q.start = pre;
  q.span = post;
  double M = atan2(p.b * py, p.e + px) - p.e * p.b * py / (1 + p.e * px);
  q.time = b.a.t + q.dt + (p.M - M) / p.n;
  q.lat = U.dot(p.N);
  q.r = U * r;
  q.v = (B * (e + c) - A * s) * (mu / h);
  return isfinite(q.time);
}
struct Leg {
  State next;
  double beta, rp, eta, dt, phase, energy, w;
  int sign;
};
// Newton shooting with secant updates to the phase and latitude Jacobian.
bool solve(const Fly &b, int j, int sign, double burn, double phase, double E,
           double w, Leg &l, bool relaxed = false) {
  const Planet &p = pl[j];
  Match m, g, k;
  double et = 0, ez = 0, wt = 0, wz = 0, dE = 0, dw = 0, lastt = 0, lastz = 0;
  for (int i = 0; i < 12; i++) {
    if (!relaxed && (E < b.emin - .8 || E > b.E + 3 || abs(w) > b.limit * 1.12))
      return false;
    if (!cross_orbit(b, p, sign, E, w, burn, m))
      return false;
    double t = m.time - phase, z = m.lat;
    if (abs(t) < 1.e-10 && abs(z) < 2.e-13) {
      double chord = sqrt(sq(m.ox - b.x) + sq(m.oy - b.y) + w * w);
      double rp = b.gm / b.rel2 / re * (2 * sqrt(b.rel2) / chord - 1);
      if (!relaxed && !(rp >= 1.100000001 && rp <= 99.99999 && m.dt >= 5 &&
                        m.dt <= 2000 && m.eta >= .001 && m.eta <= .999))
        return false;
      if (burn > 0 && sign > 0)
        return false;
      double beta =
          posangle(atan2((b.x * m.oy - b.y * m.ox) / sqrt(b.rel2), w));
      V r, vp;
      p.eph(b.a.t + m.dt, r, vp);
      l = {{j, b.a.t + m.dt, r, m.v, vp},
           beta,
           rp,
           m.eta,
           m.dt,
           phase,
           E,
           w,
           sign};
      return true;
    }
    if (i == 0 || i == 4 || i == 8) {
      if (!cross_orbit(b, p, sign, E + .0001, w, burn, g) ||
          !cross_orbit(b, p, sign, E, w + .00001, burn, k))
        return false;
      et = (g.time - m.time) * 1e4;
      ez = (g.lat - z) * 1e4;
      wt = (k.time - m.time) * 1e5;
      wz = (k.lat - z) * 1e5;
    } else {
      double inv = 1 / (sq(dE * .02) + sq(dw) + 1e-40);
      double rt = (t - lastt - et * dE - wt * dw) * inv,
             rz = (z - lastz - ez * dE - wz * dw) * inv;
      et += rt * dE * .0004;
      wt += rt * dw;
      ez += rz * dE * .0004;
      wz += rz * dw;
    }
    double D = et * wz - ez * wt;
    if (abs(D) < 1e-14)
      return false;
    dE = (wt * z - wz * t) / D;
    dw = (ez * t - et * z) / D;
    lastt = t;
    lastz = z;
    E += dE;
    w += dw;
  }
  return false;
}
struct Node {
  State st;
  double x[34], cost;
  unsigned mask;
};
inline void append(Node &o, const Node &a, int level, const Leg &l) {
  o = a;
  o.st = l.next;
  o.mask |= 1u << l.next.id;
  double *x = o.x + 4 * level - 1;
  x[0] = l.beta;
  x[1] = l.rp;
  x[2] = l.eta;
  x[3] = l.dt;
  o.x[27 + level] = l.next.id;
}
// Match a near-maximum-energy-loss first flyby to the plane of the second
// orbit.
double centertilt(int i, int j, double boost, double alpha, double burn,
                  int sign) {
  double x[34] = {}, tilt = 0;
  auto z = [&](double v) {
    Fly b(entry(i, boost, alpha, v, x));
    Match m;
    return cross_orbit(b, pl[j], sign, b.emin, 0, burn, m) ? m.lat : 1.;
  };
  double lat = z(0), d = z(.002) - lat;
  if (abs(d) < 1e-7)
    return 0;
  tilt = -.002 * lat / d;
  return std::clamp(tilt, -.08, .08);
}
} // namespace
extern "C" void setup(const double *p, double m, double radius, double start) {
  mu = m * 1e-9;
  re = radius / 1000;
  R0 = start / 1000;
  for (int i = 0; i < 7; i++)
    pl[i].init(p + 7 * i);
}
namespace {
// Optimistic duration estimate for a partial prefix. Only used for ordering.
double ranknode(const Node &c, int left) {
  if (!left)
    return c.st.t;
  Fly b(c.st);
  double E = b.emin;
  if (E >= 0)
    return 1e9;
  double t = c.st.t + period(E);
  double h = c.st.r.cross(c.st.v).mag();
  double gains[7];
  int n = 0;
  for (int k = 0; k < 7; k++)
    if (!(c.mask >> k & 1)) {
      double r = pl[k].a, v = sqrt(mu / r), v2 = 2 * (E + mu / r);
      double tang = h * .97 / r, rel2 = v2 + v * v - 2 * v * tang;
      double s = 1 / (1 + 1.1 * re * rel2 / pl[k].gm);
      double gain =
          2 * v * s *
          (sqrt(max(0., v2 - tang * tang)) * sqrt(1 - s * s) + (tang - v) * s);
      gains[n++] = gain;
    }
  sort(gains, gains + n);
  for (int i = n - 1; i >= 1; i--) {
    E -= gains[i];
    t += period(E);
  }
  return t;
}
} // namespace
// Generate a single complete candidate. The beam holds partial trajectories
// only. The first successful terminal match is returned for official scoring.
extern "C" int generate(const double *par, const int *order, int width,
                        int phases, double cutoff, double *result, int *stats) {
  classic = (cutoff >= 1e9);
  double boost = par[0], burn = par[1], angle = par[2], offset = par[3];
  int start = order[0], second = order[1], sg = (int)par[4];
  double tilt = centertilt(start, second, boost, angle, burn, sg) + offset;
  Node a{};
  a.st = entry(start, boost, angle, tilt, a.x);
  a.mask = 1u << start;
  vector<Node> cur{a}, next;
  next.reserve(8 * width);
  auto cmp = [](const Node &a, const Node &b) { return a.cost < b.cost; };
  for (int lv = 1; lv <= 6; lv++) {
    next.clear();
    for (auto &c : cur) {
      Fly b(c.st);
      if (b.emin >= -5)
        continue;
      for (int j = 0; j < 7; j++) {
        if ((c.mask >> j & 1) || (order[lv] >= 0 && order[lv] != j))
          continue;
        auto &p = pl[j];
        double year = tw / p.n;
        double d = lv == 1 ? burn : 0;
        for (int sign : {-1, 1}) {
          if (lv == 1 && sign != sg)
            continue;
          Match m;
          if (!cross_orbit(b, p, sign, b.emin, 0, d, m))
            continue;
          double phase = ceil(m.time / year - 1.e-7) * year;
          int tries = lv == 1 ? phases + 1 : (lv <= 3 ? phases : 2);
          if (lv == 6)
            tries = 3;
          for (int k = 0; k < tries; k++, phase += year) {
            if (lv == 6 && c.st.t + m.dt + phase - m.time > cutoff + .3)
              break;
            Leg l;
            double en = b.emin;
            if (k > 0 || phase - m.time > .5) {
              double P = m.dt + m.start - m.span;
              en +=
                  (-.5 * pow(tw * mu / (day * (P + phase - m.time)), 2. / 3.) +
                   .5 * pow(tw * mu / (day * P), 2. / 3.));
            }
            if (en > b.E + 1)
              break;
            if (!solve(b, j, sign, d, phase, en, 0, l))
              continue;
            Node n;
            append(n, c, lv, l);
            stats[lv - 1]++;
            if (lv == 6) {
              memcpy(result, n.x, sizeof(n.x));
              return 1;
            }
            n.cost = ranknode(n, 6 - lv);
            if (n.cost < cutoff + (lv < 4 ? 3. : 2.6))
              next.push_back(n);
          }
        }
      }
    }
    if (next.empty())
      return 0;
    if ((int)next.size() > width) {
      nth_element(next.begin(), next.begin() + width, next.end(), cmp);
      next.resize(width);
    }
    sort(next.begin(), next.end(), cmp);
    cur.swap(next);
  }
  return 0;
}
// Recover the discrete branches (inward/outward crossings and epoch cycles)
// from a previously scored vector. No search over orbital phases is needed
// for the subsequent continuous correction.
extern "C" int decode(const double *par, const double *x, double *data) {
  classic = x[5] > .002 && par[1] > 0;
  int i = x[27], j = x[28], sg = par[4];
  double tilt = centertilt(i, j, par[0], par[2], par[1], sg) + par[3];
  double tmp[34];
  State st = entry(i, par[0], par[2], tilt, tmp);
  for (int lv = 1; lv <= 6; lv++) {
    j = x[lv + 27];
    Fly b(st);
    double beta = x[lv * 4 - 1], rp = x[lv * 4], dt = x[lv * 4 + 2],
           burn = lv == 1 ? par[1] : 0.;
    double d = 2 * asin(1 / (1 + rp * re * b.rel2 / b.gm));
    double E = b.E + b.vp * (b.x * (cos(d) - 1) - b.y * sin(d) * sin(beta));
    double w = sqrt(b.rel2) * sin(d) * cos(beta);
    bool found = false;
    for (int s : {-1, 1}) {
      Match m;
      Leg l;
      if (!cross_orbit(b, pl[j], s, E, w, burn, m) || abs(m.dt - dt) > .01)
        continue;
      double year = tw / pl[j].n, phase = round(m.time / year) * year;
      if (!solve(b, j, s, burn, phase, E, w, l, true))
        continue;
      data[0] = s;
      data[1] = phase;
      data[2] = E;
      data[3] = w;
      data += 4;
      st = l.next;
      found = true;
      break;
    }
    if (!found)
      return 0;
  }
  return 1;
}
// Continue a selected resonance chain. A relaxed flyby is permitted for
// constraint derivatives, but only admissible vectors can leave this kernel.
extern "C" int correct(const double *par, const double *x, const double *data,
                       double *constraints, double *out) {
  classic = false;
  int i = x[27], j = x[28], sg = par[4];
  double tilt = centertilt(i, j, par[0], par[2], par[1], sg) + par[3];
  double tmp[34];
  State st = entry(i, par[0], par[2], tilt, tmp);
  bool good = true;
  for (int lv = 1; lv <= 6; lv++) {
    j = x[lv + 27];
    Fly b(st);
    Leg l;
    if (!solve(b, j, data[0], lv == 1 ? par[1] : 0., data[1], data[2], data[3],
               l, true))
      return -lv;
    constraints[lv - 1] = 1. - 1.1000002 / l.rp;
    if (l.rp < 1.1 || l.rp > 100 || l.eta < .001 || l.eta > .999 || l.dt < 5 ||
        l.dt > 2000)
      good = false;
    tmp[lv * 4 - 1] = l.beta;
    tmp[lv * 4] = l.rp;
    tmp[lv * 4 + 1] = l.eta;
    tmp[lv * 4 + 2] = l.dt;
    tmp[lv + 27] = j;
    st = l.next;
    data += 4;
  }
  if (good)
    memcpy(out, tmp, sizeof(tmp));
  return good;
}
// Choose the first burn and approach tilt jointly so that a maximally
// braking flyby at b already intersects c on a nearby synodic cycle.
extern "C" int anchor(double *params) {
  classic = false;
  double y = params[0], d = params[1], a = params[2], w = params[3] * 110;
  double tilt = centertilt(0, 1, y, a, d, -1), phase = 0;
  const double year = tw / pl[1].n;
  auto residual = [&](double v, double burn, Match &m) {
    double temp[34];
    Fly b(entry(0, y, a, v, temp));
    double q = 1 / (1 + 1.10005 * re * b.rel2 / b.gm);
    double energy =
        b.E -
        2 * b.vp * q *
            (b.x * q + sqrt(1 - q * q) *
                           sqrt(b.y * b.y - w * w / (4 * q * q * (1 - q * q))));
    return cross_orbit(b, pl[1], -1, energy, w, burn, m);
  };
  for (int k = 0; k < 6; k++) {
    Match m, f, g;
    if (!residual(tilt, d, m))
      return 0;
    if (k == 0)
      phase = round(m.time / year) * year;
    double z = m.lat, t = m.time - phase;
    if (abs(z) < 1e-10 && abs(t) < 1e-6) {
      params[1] = d;
      params[3] = tilt - centertilt(0, 1, y, a, d, -1);
      return 1;
    }
    if (!residual(tilt + .000001, d, f) || !residual(tilt, d + .000001, g))
      return 0;
    double A = (f.lat - z) * 1e6, B = (g.lat - z) * 1e6,
           C = (f.time - m.time) * 1e6, D = (g.time - m.time) * 1e6;
    tilt += (B * t - D * z) / (A * D - B * C);
    d += (C * z - A * t) / (A * D - B * C);
    if (d <= 0 || d + y >= 2.5 || abs(tilt) > .12)
      return 0;
  }
  return 0;
}
