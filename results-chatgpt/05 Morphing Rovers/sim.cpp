// Fast search model of the ESA Morphing Rovers simulator. For scoring use official.py.
// Build with g++ -O3 -std=c++17 -march=native -fno-math-errno -ffp-contract=off
//            -fopenmp -fPIC -shared sim.cpp -o sim.so
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <random>
#include <unordered_map>
#include <vector>
#if defined(__AVX512F__)
#include <immintrin.h>
#endif

namespace {
constexpr int N = 121, modes = 4;
constexpr double pi = 3.14159265358979323846;
#ifdef ANGLE_FLOAT32
using Angle = float; // NumPy 2 weak scalar promotion
#else
using Angle = double; // NumPy 1 legacy scalar promotion
#endif
constexpr Angle half_turn = Angle(pi);

// Fixed pixel locations in the centered 11x11 view.
struct Grid {
    alignas(64) float x[128]{}, y[128]{};
    constexpr Grid() {
        for (int i = 0; i < N; ++i) {
            x[i] = i % 11 - 5;
            y[i] = i / 11 - 5;
        }
    }
};
constexpr Grid grid{};

// Compute just the middle patches, using the same normalized 89x89 coordinates,
// align_corners=False, and bilinear interpolation as torchvision.rotate.
inline void patch(const float *center, int width, Angle angle, float *view) {
    double radians = (Angle(90) - angle / half_turn * Angle(180)) * (pi / 180.);
    float c = float(std::cos(radians)) / 44.5f, s = float(std::sin(radians)) / 44.5f;
    float h = *center;
#if defined(__AVX512F__)
    // Gather all four bilinear neighbors in 16 parallel lanes. Padding lanes
    // sample the center and are ignored by the subsequent norm.
    const __m512 one = _mm512_set1_ps(1), scale = _mm512_set1_ps(44.5f);
    const __m512 shift = _mm512_set1_ps(-0.5f);
    const __m512 cc = _mm512_set1_ps(c), ss = _mm512_set1_ps(s);
    const __m512i mid = _mm512_set1_epi32(44), pitch = _mm512_set1_epi32(width);
    for (int k = 0; k < 128; k += 16) {
        __m512 xx = _mm512_load_ps(grid.x + k), yy = _mm512_load_ps(grid.y + k);
        __m512 x = _mm512_fmadd_ps(xx * cc - yy * ss + one, scale, shift);
        __m512 y = _mm512_fmadd_ps(xx * ss + yy * cc + one, scale, shift);
        __m512i j = _mm512_maskz_cvttps_epi32(0xffff, x);
        __m512i i = _mm512_maskz_cvttps_epi32(0xffff, y);
        __m512 u = x - _mm512_maskz_cvtepi32_ps(0xffff, j);
        __m512 v = y - _mm512_maskz_cvtepi32_ps(0xffff, i);
        __m512i idx = _mm512_add_epi32(_mm512_mullo_epi32(_mm512_sub_epi32(i, mid), pitch),
                                       _mm512_sub_epi32(j, mid));
        auto gather = [&](int offset) {
            return _mm512_mask_i32gather_ps(_mm512_setzero_ps(), 0xffff, idx, center + offset, 4);
        };
        __m512 val = gather(0) * ((one - u) * (one - v));
        val = _mm512_fmadd_ps(gather(1), u * (one - v), val);
        val = _mm512_fmadd_ps(gather(width), (one - u) * v, val);
        val = _mm512_fmadd_ps(gather(width + 1), u * v, val);
        _mm512_storeu_ps(view + k, val - _mm512_set1_ps(h) + one);
    }
#else
#pragma omp simd
    for (int k = 0; k < 128; ++k) {
        float gx = grid.x[k] * c - grid.y[k] * s;
        float gy = grid.x[k] * s + grid.y[k] * c;
        float x = std::fma(gx + 1, 44.5f, -0.5f);
        float y = std::fma(gy + 1, 44.5f, -0.5f);
        int j = int(x), i = int(y);
        float u = x - j, v = y - i;
        int idx = (i - 44) * width + j - 44;
        float val = center[idx] * ((1 - u) * (1 - v));
        val = std::fma(center[idx + 1], u * (1 - v), val);
        val = std::fma(center[idx + width], (1 - u) * v, val);
        val = std::fma(center[idx + width + 1], u * v, val);
        view[k] = (val - h) + 1;
    }
#endif
}

// CPU PyTorch float norm on a contiguous 121-vector uses eight partial sums,
// a horizontal reduction and a final scalar. Last bits can vary by build.
inline float norm(const float *values) {
    alignas(32) float sum[8]{};
    for (int i = 0; i < 120; i += 8) {
#pragma omp simd
        for (int j = 0; j < 8; ++j) {
            float x = values[i + j];
            sum[j] = std::fma(x, x, sum[j]);
        }
    }
    float total = 0;
    for (float partial : sum)
        total += partial;
    return std::sqrt(std::fma(values[120], values[120], total));
}

struct Normalized {
    alignas(64) float unit[128];
    float length;
    void assign(const float *data) {
        length = norm(data);
#pragma omp simd
        for (int i = 0; i < N; ++i)
            unit[i] = data[i] / length;
    }
};

inline float velocity(const Normalized &form, const Normalized &terrain) {
    float a = form.length, b = terrain.length;
    float luminance = (2 * a * b + 0.0009f) / ((a * a + b * b) + 0.0009f);
    alignas(64) float diff[N];
#pragma omp simd
    for (int i = 0; i < N; ++i)
        diff[i] = form.unit[i] - terrain.unit[i];
    float distance = (2 - norm(diff)) * 0.5f;
    float x = (1 - distance * std::sqrt(luminance)) * 2;
    return 1.f / (1 + x * x * x);
}

inline float distance(float dx, float dy) { return std::sqrt(std::fma(dy, dy, dx * dx)); }

inline float relative_bearing(float dx, float dy, Angle angle) {
    Angle error = Angle(std::atan2(double(dy), double(dx))) - angle;
    // Equivalent to Python's positive remainder modulo 2*pi.
    Angle wrapped = error + half_turn;
    while (wrapped >= 2 * half_turn)
        wrapped -= 2 * half_turn;
    while (wrapped < 0)
        wrapped += 2 * half_turn;
    return float((wrapped - half_turn) / half_turn);
}

inline float steering(const float *p, int stride, float bearing, float ratio, int t, float &held) {
    // The first morphology experiment used ideal proportional steering.
    if (stride == 3)
        return std::clamp(p[0] * bearing + p[2], -1.f, 1.f);
    if (stride == 32) {
        if (t >= 2 && !(t % 2)) {
            int bin = std::clamp(int(ratio * 30), 0, 29);
            int k = int(ratio * 30 + .5f);
            held = p[2 + bin];
            // Two hard-tanh layers implement a steep distance comparison.
            if (k > 0 && k < 30 && std::abs(90 * ratio - 3 * k) < .0112f) {
                float g = std::clamp((90 * ratio - 3 * k) * 90, -1.f, 1.f);
                held = std::max(-.5f, p[g >= 0 ? 2 + k : 1 + k] - 2 * (1 - std::abs(g)));
            }
        }
        float quant = (bearing + 48.f) - 48.f;
        return std::clamp(p[0] * quant + held, -1.f, 1.f);
    }
    int bins = stride - 2;
    int bin = std::clamp(int(ratio * bins), 0, bins - 1);
    float value = t ? p[2 + bin] : 0;
    // Near a distance threshold, adjacent Hardtanh gates interpolate.
    if (t && bins == 10) {
        int edge = int(10 * ratio + 0.5f);
        if (edge > 0 && edge < 10 && std::abs(100 * ratio - 10 * edge) < 0.0101f) {
            float gate = std::clamp((100 * ratio - 10 * edge) * 100, -1.f, 1.f);
            value = .5f * (1 + std::max(-1.f, 2 * p[1 + edge] - 2 - 2 * gate) +
                           std::max(-1.f, 2 * p[2 + edge] - 2 + 2 * gate));
        }
    }
    return std::clamp((p[0] * bearing + value - 4.5f) + 4.5f, -1.f, 1.f);
}

struct State {
    float x, y, dx, dy, start, dist, previous = 0, held = 0, launch = 0;
    int mode = 0, cooldown = 0, switches = 0, t = 0;
    Angle angle = 0;
    bool done = false;
    State(const float *coord)
        : x(coord[0]), y(coord[1]), dx(coord[2] - x), dy(coord[3] - y), start(distance(dx, dy)),
          dist(start) {}
    void run(const float *map, int height, int width, const float *coord, const Normalized *forms,
             const float *params, int stride, float stop, int limit = 500) {
        Normalized terrain;
        for (; t < 500 && dist / start >= stop; ++t) {
            // Optimistic travel bound for incomplete branches. Until the
            // first goal arrival every trajectory is eligible.
            if (limit < 500 && dist > 6.05f + 11.001f * (limit - t))
                return;
            int row = height - int(std::nearbyint(y)), col = int(std::nearbyint(x));
            alignas(64) float view[128];
            patch(map + row * width + col, width, angle, view);
            terrain.assign(view);
            float turn =
                steering(params, stride, relative_bearing(dx, dy, angle), dist / start, t, held);
            if (t == 0 && launch != 0) {
                float b = relative_bearing(dx, dy, angle);
                turn = std::clamp(params[0] * ((b + 48.f) - 48.f) + launch, -1.f, 1.f);
            }
            // Current mode and heading determine today's step. A switch affects
            // the next step only, and blocks further changes for eight steps.
            float speed = velocity(forms[mode], terrain);
            if (cooldown > 0) {
                --cooldown;
            } else if (previous < params[1]) {
                int best = 0;
                float fastest = -1;
                for (int i = 0; i < modes; ++i) {
                    float v = (mode == i) ? speed : velocity(forms[i], terrain);
                    if (v > fastest) {
                        best = i;
                        fastest = v;
                    }
                }
                if (best != mode) {
                    cooldown = 8;
                    mode = best;
                    ++switches;
                }
            }
            previous = speed;
            x += (11 * speed) * float(std::cos(angle));
            y += (11 * speed) * float(std::sin(angle));
            angle += (half_turn / 4) * turn;
            dx = coord[2] - x;
            dy = coord[3] - y;
            dist = distance(dx, dy);

            if (!(x >= 52 && x <= width - 52 && y >= 52 && y <= height - 52)) {
                t = 500;
                break;
            }
            if (dist <= 6) {
                done = true;
                break;
            }
        }
    }
    float score() const { return (1 + (done ? 0 : dist / start)) * (t / (start / 11)); }
};

void simulate(const float *map, int height, int width, const float *coord, const float *masks,
              const float *params, int stride, float *out) {
    Normalized forms[modes], terrain;
    for (int i = 0; i < modes; ++i)
        forms[i].assign(masks + i * N);
    State st(coord);
    st.run(map, height, width, coord, forms, params, stride, 0);
    out[0] = st.score();
    out[1] = st.t;
    out[2] = st.dist;
    out[3] = st.switches;
}
} // namespace

// One row per scenario prediction, float32 arrays except int32 ids and shapes.
// maps[6] holds pointers to pre-blurred contiguous maps. Shapes are [6,2] in
// height,width order. coords[30,4], masks[n,4,121], params[n,stride] contain
// coordinates, forms, and [gain, switch threshold, offsets starting near goal].
// The caller supplies 0 <= ids[i] < 30 and stride >= 3. Results are [n,4].
extern "C" void batch(int n, int *ids, float **maps, int *shapes, float *coords, float *masks,
                      float *params, int stride, float *results) {
#pragma omp parallel for schedule(dynamic, 4) if (n >= 8)
    for (int i = 0; i < n; ++i) {
        int id = ids[i], m = id / 5;
        simulate(maps[m], shapes[2 * m], shapes[2 * m + 1], coords + 4 * id,
                 masks + (modes * N) * i, params + stride * i, stride, results + 4 * i);
    }
}

// Beam search over the partial trajectory tree. Each node represents a
// prefix ending just before a distance gate can respond to the next gene.
namespace {
struct Node {
    State st;
    std::array<float, 32> p{};
    float key = 0;
    explicit Node(const float *coord) : st(coord) {}
};
void plan(const float *map, int h, int w, const float *coord, const float *mask, float gain,
          int bins, int beam, int branches, int seed, float launch, float *results, int *counts) {
    Normalized forms[4];
    for (int k = 0; k < 4; k++)
        forms[k].assign(mask + k * N);
    std::mt19937 gen(seed);
    Node root(coord);
    root.st.launch = launch;
    root.p[0] = gain;
    root.p[1] = 1.1f;
    std::vector<Node> layer{root}, next;
    std::uniform_real_distribution<float> unif(-1, 1);
    float init = std::atan2(root.st.dy, root.st.dx);
    // Keep distinct travel directions and mode histories in the beam.
    // Negative seeds select the later search variant with pruning.
    int n = 0, limit = 500;
    for (int j = bins - 1; j >= 0 && !layer.empty(); j--) {
        next.clear();
        int branches_here = j == bins - 1 ? std::min(beam * branches, 8193) : branches;
        for (auto &parent : layer) {
            for (int k = 0; k < branches_here; k++) {
                Node nd = parent;
                auto &st = nd.st;
                bool only = st.dist / st.start < float(j) / bins;
                float z = (2.f * k + 1 + unif(gen)) / branches_here - 1.f;
                float scale = (j == 0 ? .31f : .50f);
                nd.p[2 + j] = k == 0 && j < bins - 1 ? 0 : std::round(scale * 16384 * z) / 16384;
                st.run(map, h, w, coord, forms, nd.p.data(), bins + 2,
                       j > 0 ? float(j) / bins + (bins == 10 ? .000101f : .000125f) : 0, limit);
                if (st.t == 500 || st.done) {
                    if (seed < 0 && st.done)
                        limit = std::min(st.t, limit);
                    float *r = results + (n++) * (bins + 3);
                    r[0] = st.score();
                    r[1] = st.t;
                    r[2] = st.dist;
                    std::copy(nd.p.begin() + 2, nd.p.begin() + bins + 2, r + 3);
                } else if (j > 0 && st.dist / st.start <
                                        float(j) / bins + (bins == 10 ? .000101f : .000125f)) {
                    nd.key = st.t + (st.dist - float(j) / bins * st.start) * .16f -
                             .85f * st.previous + .30f * unif(gen);
                    next.push_back(nd);
                }
                if (seed < 0 && only && st.t == parent.st.t)
                    break;
            }
        }
        layer.clear();
        if (j == 0)
            break;
        // Apply a soft quota per angular cell so a locally fast path
        // does not immediately evict the alternative routes round a hill.
        std::sort(next.begin(), next.end(), [](auto &a, auto &b) { return a.key < b.key; });
        std::unordered_map<int, int> visited;
        float bin = std::max(3.f, root.st.start * .004f);
        for (auto &nd : next) {
            auto &s = nd.st;
            float lateral = (s.dy * std::cos(init) - s.dx * std::sin(init));
            int idx = std::lround(lateral / bin);
            int k = visited[idx]++;
            nd.key += k * (.55f + root.st.start * .0004f);
        }
        int take = std::min(beam, (int)next.size());
        std::partial_sort(next.begin(), next.begin() + take, next.end(),
                          [](auto &a, auto &b) { return a.key < b.key; });
        layer.assign(next.begin(), next.begin() + take);
    }
    *counts = n;
}
} // namespace
extern "C" void plan_batch(int n, int *ids, float **maps, int *shapes, float *coords, float *masks,
                           float gain, int bins, int beam, int branches, int seed, float *results,
                           int *counts, float *launches) {
#pragma omp parallel for schedule(dynamic, 1)
    for (int i = 0; i < n; ++i) {
        int id = ids[i], m = id / 5;
        plan(maps[m], shapes[2 * m], shapes[2 * m + 1], coords + 4 * id, masks + (modes * N) * i,
             gain, bins, beam, branches, seed + id * 1109, launches[i],
             results + (bins + 3LL) * beam * branches * bins * i, counts + i);
    }
}
