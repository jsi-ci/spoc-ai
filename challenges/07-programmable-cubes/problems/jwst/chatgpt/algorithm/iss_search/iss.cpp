#include <bits/stdc++.h>
// Specialized ISS search kernel. All coordinates fit a padded 32^3 lattice.
// Action patterns match ESA's x-y, y-z, x-z conventions. The terminal
// schedule is always replayed from the unmodified initial arrangement.
using namespace std;
bool classic = false, allow_exchange = true;
using U = uint64_t;
constexpr int N = 148, S = 32, M = 32 * 32 * 32, H = 14, INF = 1e8;
constexpr int D[6] = {1, -1, S, -S, S * S, -S * S};

// Keep the full 5-by-5 stencil in bounds in every orientation.
inline bool interior(int p) {
  if (p < 0 || p >= M)
    return false;
  for (int k : {1, S, S * S}) {
    int a = (p / k) % S;
    if (a < 2 || a >= S - 2)
      return false;
  }
  return true;
}
U z[2][3][M], seedval = 1238478321;
inline U rng() {
  seedval ^= seedval << 7;
  seedval ^= seedval >> 9;
  return seedval;
}
double unif() { return (rng() & ((1u << 30) - 1)) * (1. / (1 << 30)); }
int typ[N], from[N], to[N], cubeid[N], dist[2 * M];
int px[2][N], indexof[2][N];
struct Step {
  short src, dst;
  unsigned char side, id, cmd;
};
using Path = vector<Step>;
// Both sides are moved toward the same meeting state. The assignment is
// independent per type. m holds a primal assignment, u its dual prices.
struct State {
  int16_t p[2][N]; // physical locations, sorted by category
  uint8_t m[2][N]; // dual matching
  int u[2][N];
  int value;
  U hash;
  void init() {
    hash = value = 0;
    memset(u, 0, sizeof u);
    memset(m, 255, sizeof m);
    for (int s = 0; s < 2; s++)
      for (int i = 0; i < N; i++) {
        p[s][i] = px[s][i];
        hash ^= z[s][typ[i]][p[s][i]];
      }
    for (int i = 0; i < N; i++)
      augment(0, i);
  }
  inline int d(int s, int x, int j) const { return dist[M + x - p[s ^ 1][j]]; }
  // Repair a minimum-cost matching after replacing one row.
  void augment(int s, int i) {
    int l = from[i], r = to[i];
    int last[N], minv[N];
    bool done[N];
    for (int j = l; j < r; j++) {
      minv[j] = INF;
      done[j] = false;
    }
    int a = i, b = -1;
    int *U = u[s];
    int *V = u[s ^ 1];
    auto A = m[s], B = m[s ^ 1];
    while (true) {
      int mn = INF, j1 = -1, x = p[s][a];
      for (int j = l; j < r; j++)
        if (!done[j]) {
          int v = d(s, x, j) - U[a] - V[j];
          if (v < minv[j])
            minv[j] = v, last[j] = b;
          if (minv[j] < mn)
            mn = minv[j], j1 = j;
        }
      for (int j = l; j < r; j++)
        if (done[j])
          U[B[j]] += mn, V[j] -= mn;
        else
          minv[j] -= mn;
      U[i] += mn;
      value += mn;
      b = j1;
      if (B[b] == 255 || B[b] == i)
        break;
      a = B[b];
      done[b] = true;
    }
    while (b != -1) {
      a = last[b] == -1 ? i : B[last[b]];
      B[b] = a;
      A[a] = b;
      b = last[b];
    }
  }
  // Fast lower and upper estimates from the dual and current matching.
  inline int lb(int s, int i, int y) const {
    int mn = INF;
    for (int j = from[i]; j < to[i]; j++)
      mn = min(mn, d(s, y, j) - u[s ^ 1][j]);
    return mn - u[s][i];
  }
  inline int ub(int s, int i, int y) const {
    int j = m[s][i];
    return d(s, y, j) - d(s, p[s][i], j);
  }
  void move(Step t) {
    p[t.side][t.id] = t.dst;
    hash ^= z[t.side][typ[t.id]][t.src] ^ z[t.side][typ[t.id]][t.dst];
    augment(t.side, t.id);
  }
};
int oc[2][M];
int vis[N], tic, low[N];
bool cut[N];
// Tarjan articulation points. An articulation cube cannot move.
void visit(int side, int i, int par, const State &st) {
  int p = st.p[side][i];
  vis[i] = low[i] = ++tic;
  cut[i] = false;
  int nc = 0;
  for (int k : D) {
    int j = oc[side][p + k] - 1;
    if (j < 0 || j == par)
      continue;
    if (!vis[j]) {
      visit(side, j, i, st);
      nc++;
      if (par >= 0 && low[j] >= vis[i])
        cut[i] = true;
      low[i] = min(low[i], low[j]);
    } else
      low[i] = min(low[i], vis[j]);
  }
  if (par < 0 && nc > 1)
    cut[i] = true;
}
// u is the outward direction of motion, v is the required support.
template <int u, int v> inline int rot(int *g) {
  if (!g[v] || g[u] || g[-v] || g[u - v])
    return 0;
  if (g[u + v])
    return u;
  if (g[2 * u] || g[2 * u + v])
    return 0;
  return u + v;
}
template <int a, int b> inline int swing(int *g) {
  int r;
  if ((r = rot<a, b>(g)))
    return r;
  if ((r = rot<b, -a>(g)))
    return r;
  if ((r = rot<-a, -b>(g)))
    return r;
  return rot<-b, a>(g);
}
inline int delta(int *g, int cmd) {
  switch (cmd) {
  case 0:
    return swing<1, S>(g);
  case 1:
    return swing<S, 1>(g);
  case 2:
    return swing<S, S * S>(g);
  case 3:
    return swing<S * S, S>(g);
  case 4:
    return swing<1, S * S>(g);
  default:
    return swing<S * S, 1>(g);
  }
}
struct Next {
  Step t;
  float merit;
  U h;
  bool operator<(const Next &b) const { return merit < b.merit; }
};
struct Node {
  State st;
  int len = 0, par = -1, mis = 0;
  Step t{};
  float h;
};
struct Trace {
  int par;
  Step t;
};
float lockcost = 100, cover = 40, clash = 100, noise = 90;
inline void grid(const State &st, int v) {
  for (int s = 0; s < 2; s++)
    for (int i = 0; i < N; i++)
      oc[s][st.p[s][i]] = v ? i + 1 : 0;
}
int inspect(Node &nd, Next *moves) {
  auto &st = nd.st;
  grid(st, 1);
  int ct = 0, mis = 0, conflict = 0, blocked = 0;
  int obstacles = 0;
  int nearby[128], nnear = 0;
  if (!classic && nd.mis <= 25)
    for (int s = 0; s < 2; s++)
      for (int i = 0; i < N; i++) {
        int x = st.p[s][i], j = oc[s ^ 1][x] - 1;
        if ((j < 0 || typ[i] != typ[j]) && nnear < 128)
          nearby[nnear++] = x;
      }
  for (int s = 0; s < 2; s++) {
    memset(vis, 0, sizeof(vis));
    tic = 0;
    visit(s, 0, -1, st);
    assert(tic == N);
    for (int i = 0; i < N; i++) {
      int x = st.p[s][i], j = oc[s ^ 1][x] - 1;
      bool wrong = j < 0 || typ[i] != typ[j];
      if (wrong) {
        mis++;
        if (j >= 0)
          conflict++;
      }
      int n = 0, adv = INF;
      if (!cut[i]) {
        int *g = oc[s] + x;
        for (int cmd = 0; cmd < 6; cmd++) {
          int a = delta(g, cmd);
          if (!a)
            continue;
          int y = x + a;
          if (!interior(y))
            continue;
          n++;
          if (wrong)
            adv = min(adv, st.ub(s, i, y));
          if (moves) {
            Step t = {(short)x, (short)y, (unsigned char)s, (unsigned char)i, (unsigned char)cmd};
            int jj = oc[s ^ 1][y] - 1;
            bool wrong2 = jj < 0 || typ[i] != typ[jj];
            int hi = st.ub(s, i, y), lo = st.lb(s, i, y);
            float merit = lo * .5 + hi * .5 + cover * (wrong2 - wrong) +
                          clash * ((wrong2 && jj >= 0) - (wrong && j >= 0));
            if (nnear && !wrong) {
              int dd = INF;
              for (int a = 0; a < nnear; a++)
                dd = min(dd, min(dist[M + x - nearby[a]], dist[M + y - nearby[a]]));
              merit += max(0, dd - 140) * .65f;
            }
            moves[ct++] = {t, merit, st.hash ^ z[s][typ[i]][x] ^ z[s][typ[i]][y]};
          }
        }
      }
      if (wrong) {
        blocked += n == 0 ? 4 : n == 1 ? 1 : 0;
        obstacles += adv >= 100 ? 3 : adv >= 0 ? 2 : adv >= -100 ? 1 : 0;
      }
    }
  }
  grid(st, 0);
  nd.mis = mis / 2;
  nd.h = st.value + cover * mis * .5 + clash * conflict * .5 +
         (classic ? lockcost * blocked * .25 : lockcost * (blocked * .18 + obstacles * .25));
  return ct;
}
struct Record {
  float cost;
  int id;
  bool operator<(const Record &b) const { return cost < b.cost; }
};
int Width, branch, limit;
double deadline;
double now() {
  return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();
}
Path solve() {
  vector<Node> beam(1);
  beam[0].st.init();
  inspect(beam[0], nullptr);
  unordered_set<U> seen;
  seen.reserve(1000000);
  seen.insert(beam[0].st.hash);
  vector<Trace> trace;
  auto getpath = [&](Node a) {
    Path p;
    if (a.len > 0)
      p.push_back(a.t);
    for (int i = a.par; i >= 0; i = trace[i].par)
      p.push_back(trace[i].t);
    reverse(p.begin(), p.end());
    return p;
  };
  Node best = beam[0];
  float bestval = best.h;

  for (int d = 1; d <= limit; d++) {
    vector<Node> kids;
    kids.reserve(beam.size() * branch);
    vector<Record> scores;
    float jitter = noise * (.3 + .7 * unif());
    for (Node &nd : beam) {
      Next cand[12 * N];
      int n = inspect(nd, cand);
      int p = nd.len ? trace.size() : -1;
      if (nd.len)
        trace.push_back({nd.par, nd.t});
      for (int k = 0; k < n; k++)
        cand[k].merit += jitter * (unif() + unif());
      int end = min(n, branch * 4);
      partial_sort(cand, cand + end, cand + n);
      int kept = 0;
      for (int k = 0; k < end && kept < branch; k++) {
        Next c = cand[k];
        if (!seen.insert(c.h).second)
          continue;
        kept++;
        Node &child = kids.emplace_back(nd);
        child.par = p;
        child.t = c.t;
        child.len = d;
        child.st.move(c.t);
        inspect(child, nullptr);
        if (child.h < bestval) {
          best = child;
          bestval = child.h;
          if (!best.mis)
            return getpath(best);
        }
        scores.push_back({float(child.h + jitter * .5 * unif()), int(kids.size() - 1)});
      }
    }
    if (kids.empty())
      break;
    int cnt = min(Width, (int)scores.size());
    partial_sort(scores.begin(), scores.begin() + cnt, scores.end());
    beam.clear();
    beam.reserve(cnt);
    for (int k = 0; k < cnt; k++)
      beam.push_back(kids[scores[k].id]);
    if (now() >= deadline || d - best.len > (classic ? 55 : 45))
      break;
  }
  return getpath(best);
}
void read() {
  for (int s = 0; s < 2; s++) {
    vector<tuple<int, int, int>> a;
    for (int i = 0; i < N; i++) {
      int x, y, k, c;
      cin >> x >> y >> k >> c;
      a.push_back({c, i, (x + H) + S * (y + H) + S * S * (k + H)});
    }
    sort(a.begin(), a.end());
    for (int i = 0; i < N; i++) {
      auto [c, id, p] = a[i];
      typ[i] = c;
      px[s][i] = p;
      indexof[s][i] = id;
      if (!s)
        cubeid[i] = id;
    }
  }
  for (int i = 0; i < N; i++)
    from[i] = lower_bound(typ, typ + N, typ[i]) - typ,
    to[i] = upper_bound(typ, typ + N, typ[i]) - typ;
  for (int i = -15; i <= 15; i++)
    for (int j = -15; j <= 15; j++)
      for (int k = -15; k <= 15; k++) {
        int x = abs(i), y = abs(j), z = abs(k), md = x + y + z;
        dist[M + i + j * S + k * S * S] =
            md * 36 + max({x, y, z, (md + 1) / 2}) * 104 + 4 * (x * x + y * y + z * z);
      }
  for (auto &side : z)
    for (auto &t : side)
      for (auto &h : t)
        h = rng();
}
string replay(const Path &path, int &matches, int &len) {
  State st;
  st.init();
  grid(st, 1);

  ostringstream out;
  len = 0;
  auto step = [&](int p, int q, int cmd) {
    assert(oc[0][p] && !oc[0][q] && p + delta(oc[0] + p, cmd) == q);
    int i = oc[0][p] - 1;
    memset(vis, 0, sizeof vis);
    tic = 0;
    visit(0, 0, -1, st);
    assert(tic == N && !cut[i]);
    oc[0][q] = i + 1;
    oc[0][p] = 0;
    st.p[0][i] = q;
    out << cubeid[i] * 6 + cmd << " ";
    len++;
  };
  for (auto t : path)
    if (!t.side)
      step(t.src, t.dst, t.cmd);
  bool meeting = true;
  for (int i = 0; i < N; i++) {
    int q = st.p[1][i];
    for (auto t : path)
      if (t.side && t.id == i)
        q = t.dst;
    if (!oc[0][q] || typ[oc[0][q] - 1] != typ[i])
      meeting = false;
  }
  if (meeting)
    for (auto i = path.rbegin(); i != path.rend(); i++)
      if (i->side)
        step(i->dst, i->src, i->cmd ^ 1);
  matches = 0;
  for (int i = 0; i < N; i++) {
    int j = oc[1][st.p[0][i]] - 1;
    if (j >= 0 && typ[i] == typ[j])
      matches++;
  }
  grid(st, 0);
  return out.str();
}
int beam_search(char **argv) {
  string out = argv[1];
  seedval = stoull(argv[2]);
  Width = atoi(argv[3]);
  branch = atoi(argv[4]);
  limit = atoi(argv[5]);
  deadline = now() + atof(argv[6]);
  ofstream log(out + ".csv");
  log << "evaluation,elapsed_s,matches,moves,score,representation\n";
  double start = now();
  int repeats = atoi(argv[7]);
  classic = atoi(argv[8]);
  for (int r = 1; r <= repeats && (r == 1 || now() < deadline); r++) {
    if (r > 1 && classic)
      lockcost = 45 + unif() * 150, cover = unif() * 100, clash = unif() * 160,
      noise = 45 + unif() * 160;
    else if (r > 1)
      lockcost = 40 + unif() * 110, cover = unif() * 50, clash = 30 + unif() * 110,
      noise = 55 + unif() * 100;
    Path p = solve();
    int n, m;
    string rep = replay(p, n, m);
    double f0 = .2337837837837838,
           score = -(.9 * (double(n) / N) + .1 * (1. - double(m) / 6000) - f0) / (1 - f0);
    log << r << "," << setprecision(17) << now() - start << "," << n << "," << m << "," << score
        << "," << rep << endl;
    cerr << "run " << r << " " << n << " " << m << " score=" << score << endl;
  }
  return 0;
}

int LB[2 * M];
int comp[M], loc[N];
int numcc(int skip, int second = -1, int third = -1) {
  int q[N], c = 0;
  for (int i = 0; i < N; i++)
    comp[loc[i]] = 0;
  for (int i = 0; i < N; i++)
    if (i != skip && i != second && i != third && !comp[loc[i]]) {
      c++;
      int n = 1;
      q[0] = loc[i];
      comp[q[0]] = 1 << (c - 1);
      for (int j = 0; j < n; j++) {
        int x = q[j];
        for (int a : D) {
          int y = x + a;
          if (oc[0][y] && !comp[y]) {
            comp[y] = comp[x];
            q[n++] = y;
          }
        }
      }
    }
  return c;
}
inline int neigh(int p) {
  int bits = 0;
  for (int a : D)
    if (oc[0][p + a])
      bits |= comp[p + a];
  return bits;
}
int shuf(int v) { return rng() % v; }
template <class T> void reorder(vector<T> &v) {
  for (int i = (int)v.size() - 1; i > 0; i--)
    swap(v[i], v[shuf(i + 1)]);
}
struct Chain {
  Step t;
  int tm, parent;
};
struct Frame {
  int d = INF, par = 0, iter = -1;
};
Frame at[M];
vector<int> active;
vector<Chain> nodes;
vector<int> bucket[2048];
// Hold all but one trajectory fixed. Within each time slice search for
// shortest surface walks, carrying reachable positions to the next slice
// when the next fixed command remains legal. The frontier stores only the
// cheapest way to reach each point. Tied schedules are varied between sweeps.
void optimize1(Path &path, int a, int extra = 0) {
  int start = px[0][a], end = start, orig = 0;
  for (auto t : path)
    if (t.id == a)
      end = t.dst, orig++;
  if (orig == 0)
    return;
  int budget = orig + extra;
  if (budget >= 1024 || path.size() >= 1024)
    return;
  Path rest;
  rest.reserve(path.size());
  for (auto t : path)
    if (t.id != a)
      rest.push_back(t);
  for (int i = 0; i < N; i++) {
    loc[i] = px[0][i];
    if (i != a)
      oc[0][loc[i]] = i + 1;
  }
  nodes.clear();
  active.clear();
  int stay = shuf(3);
  bool connected = numcc(a) == 1;
  active.push_back(start);
  at[start] = {0, -1, -1};
  // Two reserved draws retain the random stream of the recorded runs.
  shuf(3);
  shuf(2);
  for (int tm = 0; tm <= int(rest.size()); tm++) {
    if (connected) {
      // Time advances for free. Each spatial command costs one.
      int minstep = 0;
      for (auto p : active) {
        minstep = min(minstep, at[p].d);
        bucket[at[p].d + 1024].push_back(p);
      }
      for (int k = minstep; k <= budget; k++) {
        if (k < budget) {
          int r = shuf(6);
          for (int x : bucket[k + 1024])
            if (at[x].d == k) {
              if (k + LB[M + x - end] > budget)
                continue;
              for (int l = 0; l < 6; l++) {
                int cmd = (l + r) % 6, d = delta(oc[0] + x, cmd);
                if (!d)
                  continue;
                int q = x + d;
                if (!interior(q))
                  continue;
                auto &cell = at[q];
                if (k + 1 + LB[M + q - end] > budget || cell.d < k + 1)
                  continue;
                if (cell.d == k + 1 && (stay == 0 || shuf(stay == 1 ? 4 : 2)))
                  continue;
                if (cell.d == INF)
                  active.push_back(q);
                if (cell.d > k + 1)
                  bucket[k + 1025].push_back(q);
                cell = {k + 1, int(nodes.size()), tm};
                nodes.push_back(
                    {{(short)x, (short)q, 0, (unsigned char)a, (unsigned char)cmd}, tm, at[x].par});
              }
            }
        }
        bucket[k + 1024].clear();
      }
    }
    if (tm == int(rest.size()))
      break;
    Step t = rest[tm];
    assert(oc[0][t.src] == t.id + 1 && !oc[0][t.dst]);
    oc[0][t.src] = 0;
    // The dynamic cube has to be adjacent to every remaining component.
    int nc = numcc(a, t.id);
    int mask = (1 << nc) - 1;
    connected = neigh(t.dst) == mask;
    int cnt = 0;
    // A fixed same-type motion may exchange identities with our moving cube.
    // Leave our cube at the landing site and take over the source instead.
    Frame exchange = at[t.dst];
    bool normal = delta(oc[0] + t.src, t.cmd) == t.dst - t.src;
    for (int p : active) {
      bool good = p != t.dst && neigh(p) == mask;
      if (good && (!normal || abs(p - t.src) < 2 * S * S + 2 * S + 3)) {
        oc[0][p] = a + 1;
        good = delta(oc[0] + t.src, t.cmd) == t.dst - t.src;
        oc[0][p] = 0;
      }
      if (good)
        active[cnt++] = p;
      else
        at[p].d = INF;
    }
    active.resize(cnt);
    if (allow_exchange && exchange.d < INF && typ[t.id] == typ[a]) {
      active.push_back(t.src);
      at[t.src] = {exchange.d - 1, int(nodes.size()), tm};
      Step skip = t;
      skip.side = 1;
      nodes.push_back({skip, tm, exchange.par});
    }
    assert(!active.empty());
    oc[0][t.dst] = t.id + 1;
    loc[t.id] = t.dst;
  }
  int par = at[end].par;
  assert(at[end].d <= orig);
  Path out;
  for (int j = rest.size(); j >= 0; j--) {
    while (par >= 0 && nodes[par].tm == j && !nodes[par].t.side)
      out.push_back(nodes[par].t), par = nodes[par].parent;
    if (par >= 0 && nodes[par].t.side && nodes[par].tm == j - 1)
      par = nodes[par].parent;
    else if (j)
      out.push_back(rest[j - 1]);
  }
  reverse(out.begin(), out.end());
  path.swap(out);
  for (int p : active)
    at[p].d = INF;
  for (int i = 0; i < N; i++)
    oc[0][loc[i]] = 0;
  for (int i = 0; i < N; i++)
    oc[0][px[0][i]] = i + 1;
  for (auto &t : path) {
    int i = oc[0][t.src] - 1;
    assert(i >= 0 && typ[i] == typ[t.id] && !oc[0][t.dst]);
    t.id = i;
    oc[0][t.src] = 0;
    oc[0][t.dst] = i + 1;
  }
  memset(oc[0], 0, sizeof(oc[0]));
}
Path load(string rep) {
  istringstream ss(rep);
  int q;
  State st;
  st.init();
  grid(st, 1);
  Path p;
  while (ss >> q) {
    if (q < 0 || q >= 6 * N)
      throw invalid_argument("Out-of-range ISS action");
    int i = find(cubeid, cubeid + N, q / 6) - cubeid, x = st.p[0][i], d = delta(oc[0] + x, q % 6);
    if (!d || !interior(x + d))
      throw invalid_argument("Invalid ISS trajectory");
    p.push_back({(short)x, (short)(x + d), 0, (unsigned char)i, (unsigned char)(q % 6)});
    oc[0][x] = 0;
    oc[0][x + d] = i + 1;
    st.p[0][i] = x + d;
  }
  grid(st, 0);
  return p;
}
ofstream logfile;
int evalnum = 0;
double starttime;
void examine(Path &path) {
  int n, m;
  string rep = replay(path, n, m);
  assert(n == 148 && int(path.size()) == m);
  double f0 = .2337837837837838,
         score = -(.9 * (double(n) / N) + .1 * (1. - double(m) / 6000) - f0) / (1 - f0);
  logfile << ++evalnum << "," << setprecision(17) << now() - starttime << "," << n << "," << m
          << "," << score << "," << rep << endl;
  cerr << evalnum << " " << now() - starttime << " " << m << endl;
}
void sweep(Path &p) {
  vector<int> ids(N);
  iota(ids.begin(), ids.end(), 0);
  reorder(ids);
  for (int i : ids)
    optimize1(p, i);
}

int main(int argc, char **argv) {
  read();
  if (argc == 9)
    return beam_search(argv);
  assert(argc == 6);
  for (int i = -15; i <= 15; i++)
    for (int j = -15; j <= 15; j++)
      for (int k = -15; k <= 15; k++) {
        int x = abs(i), y = abs(j), z = abs(k), md = x + y + z;
        LB[M + i + j * S + k * S * S] = max({x, y, z, (md + 1) / 2});
      }
  string out = argv[1], data;
  getline(cin, data);
  seedval = stoull(argv[2]);
  logfile.open(out + ".csv");
  logfile << "evaluation,elapsed_s,matches,moves,score,representation\n";
  starttime = now();
  allow_exchange = atoi(argv[4]);
  deadline = starttime + atof(argv[5]);
  while (getline(cin, data) && data.size()) {
    Path p = load(data);
    cerr << "seed " << p.size() << endl;
    for (int n = 0; n < atoi(argv[3]) && now() < deadline; n++) {
      sweep(p);
      examine(p);
    }
  }
}
