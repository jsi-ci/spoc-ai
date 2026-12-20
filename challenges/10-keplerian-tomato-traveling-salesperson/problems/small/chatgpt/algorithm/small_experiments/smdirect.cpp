#include <unordered_map>
#include <cmath>
#include <cstdint>
// Memoize feasible suffixes by (remaining mask, last vertex, exceptions left).
using namespace std;
using B = uint64_t;
struct Graph {
    B ordinary[49]{}, special[49]{}, lowgroup[3]{}, low{};
    B full = (B(1) << 49) - 1;
    unordered_map<B, B> memo;
    static int idx(B x) { return __builtin_ctzll(x); }
    static int size(B x) { return __builtin_popcountll(x); }
    bool viable(B todo, int i, int k) {
        B mask = todo | (1ULL << i);
        int nleft = 0;
        for (auto m : lowgroup)
            nleft += !!(m & mask);
        if (mask & ~low && 2 * nleft - int((low >> i) & 1) - 1 > k)
            return false;
        int deficit = !(todo & ordinary[i]);
        for (B t = todo; t; t &= t - 1) {
            int d = size(mask & ordinary[idx(t)]);
            if (d < 2)
                deficit += 2 - d;
            if (deficit > 2 * k + 1)
                return false;
        }
        for (int cc = 0; mask; cc++) {
            if (cc > k)
                return false;
            B front = mask & -mask;
            while (front) {
                mask ^= front;
                B next = 0;
                for (B t = front; t; t &= t - 1)
                    next |= ordinary[idx(t)];
                front = next & mask;
            }
        }
        return true;
    }
    B choices(B todo, int i, int k) {
        if (!todo)
            return 1;
        if (k < 0)
            return 0;
        B key = todo | (B(i) << 49) | (B(k) << 55);
        auto p = memo.find(key);
        if (p != memo.end())
            return p->second;
        B ans = 0;
        if (viable(todo, i, k)) {
            for (B t = todo & (ordinary[i] | (k ? special[i] : 0)); t; t &= t - 1) {
                int j = idx(t);
                B b = 1ULL << j;
                if (choices(todo ^ b, j, k - !(ordinary[i] & b)))
                    ans |= b;
            }
        }
        memo.emplace(key, ans);
        return ans;
    }
};
Graph g;
extern "C" void init(double *x) {
    for (int i = 0; i < 49; i++) {
        bool low = x[6 * i] < 1e7;
        double ii = x[6 * i + 2];
        if (low) {
            g.low |= 1ULL << i;
            g.lowgroup[(int)round(ii / 1.57)] |= 1ULL << i;
        }
        for (int j = 0; j < 49; j++)
            if (i != j) {
                bool second = x[6 * j] < 1e7;
                double di = abs(x[6 * j + 2] - ii);
                if (low == second && di < (low ? .09 : .178))
                    g.ordinary[i] |= 1ULL << j;
                if (di < (low != second ? .52 : low ? .57 : 1.16))
                    g.special[i] |= 1ULL << j;
            }
    }
}
extern "C" uint64_t choices(uint64_t todo, int i, int k) {
    return k < 0 ? 0 : g.choices(todo, i, k);
}
extern "C" uint64_t memsize() { return g.memo.size(); }
