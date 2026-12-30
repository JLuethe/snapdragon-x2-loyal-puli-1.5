// No model load. Measure bounded, cache-resident kernels on the same input.
#include <algorithm>
#include <arm_neon.h>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <dlfcn.h>
#include <omp.h>
#include <random>
#include <sched.h>
#include <type_traits>
#include <unistd.h>
using Clock = std::chrono::steady_clock;
using Dot = void (*)(int, float *, size_t, const void *, size_t, const void *,
                     size_t, int);
extern "C" int x2_repack(const unsigned char *, unsigned char *, size_t);
constexpr int B = 26, N = 6656, R = 96;
alignas(64) static unsigned char w[R][B * 58], q[R][B * 70], acts[B * 292];
static float inputs[512], out[512], expected[R], result[R];
static volatile float sink;
static Dot fn[3];
static std::mt19937 rng(145);
static double ns(Clock::time_point t) {
  return std::chrono::duration<double, std::nano>(Clock::now() - t).count();
}
static void check(bool ok, const char *why) {
  if (!ok) {
    fprintf(stderr, "%s\n", why);
    exit(1);
  }
}

template <typename src_t>
__attribute__((noinline)) static void
fused(const src_t *src_row, float *dst_row, int n, float scale) {
  for (int once = 0; once < 1; once++) {
#include "../kernels/fwht.inc"
  }
}
__attribute__((noinline)) static void separate(const float *x, float *y,
                                               float scale) {
  for (int i = 0; i < 512; i++)
    y[i] = x[i] * scale;
  for (int h = 1; h < 512; h *= 2)
    for (int i = 0; i < 512; i += 2 * h)
      for (int j = i; j < i + h; j++) {
        float a = y[j], b = y[j + h];
        y[j] = a + b;
        y[j + h] = a - b;
      }
}
__attribute__((noinline)) static int gain(const unsigned char *x) {
  int idx = 0;
  for (int j = 0; j < 16; j++)
    idx += ((x[j / 4] >> (2 * (j % 4))) & 3) * (j + 1);
  return idx;
}
__attribute__((noinline)) static unsigned reduce(const unsigned char *x) {
  unsigned sum = 0;
  for (int j = 0; j < 16; j++)
    sum += vaddvq_s32(vreinterpretq_s32_u8(vld1q_u8(x + 16 * j)));
  return sum;
}
__attribute__((noinline)) static int dot_reduce(const unsigned char *x) {
  int sum = 0;
  for (int j = 0; j < 16; j++) {
    int8x16_t a = vreinterpretq_s8_u8(vld1q_u8(x + 16 * j));
    sum += vaddvq_s32(vdotq_s32(vdupq_n_s32(0), a, vdupq_n_s8(1)));
  }
  return sum;
}
static void row(int k, int i) {
  fn[k](N, &result[i], 0, k == 2 ? q[i] : w[i], 0, acts, 0, 1);
}
// Extract the unsigned trit codes into the same logical order for both formats.
static uint8_t codes[256];
__attribute__((noinline)) static void unpack_tq(const uint8_t *p,
                                                uint8_t *dst) {
  const uint8_t powers[16] = {1, 1, 1, 1, 3,  3,  3,  3,
                              9, 9, 9, 9, 27, 27, 27, 27};
  auto decode = [](uint8x16_t v) {
    return vsubq_u8(vdupq_n_u8(0), vaddq_u8(vcgeq_u8(v, vdupq_n_u8(86)),
                                            vcgeq_u8(v, vdupq_n_u8(171))));
  };
  for (int i = 0; i < 3; i++) {
    auto x = vld1q_u8(p + 16 * i);
    for (int j = 0; j < 5; j++) {
      vst1q_u8(dst + (i == 2 ? 160 + 16 * j : 32 * j + 16 * i), decode(x));
      x = vmulq_u8(x, vdupq_n_u8(3));
    }
  }
  uint32_t tail;
  memcpy(&tail, p + 48, 4);
  vst1q_u8(dst + 240, decode(vmulq_u8(vreinterpretq_u8_u32(vdupq_n_u32(tail)),
                                      vld1q_u8(powers))));
}
__attribute__((noinline)) static void unpack_x2(const uint8_t *p,
                                                uint8_t *dst) {
  for (int i = 0; i < 64; i += 16) {
    auto x = vld1q_u8(p + i);
    for (int j = 0; j < 4; j++) {
      vst1q_u8(dst + 64 * j + i, vandq_u8(x, vdupq_n_u8(3)));
      x = vshrq_n_u8(x, 2);
    }
  }
}
static double trial(int k) {
  const int n = k < 3 ? 768 : k < 5 ? 1500 : 50000;
  auto start = Clock::now();
  float scale = 1.f / sqrtf(512);
  unsigned sum = 0;
  for (int i = 0; i < n; i++) {
    if (k < 3)
      row(k, i % R);
    else if (k == 3)
      separate(inputs, out, scale);
    else if (k == 4)
      fused(inputs, out, 512, scale);
    else if (k == 5)
      sum += gain(q[i % R] + 64);
    else if (k == 6)
      sum += reduce(acts + (i % B) * 292 + 4);
    else if (k == 7)
      sum += dot_reduce(acts + (i % B) * 292 + 4);
    else if (k == 8)
      unpack_tq(w[i % R] + (i % B) * 58, codes);
    else
      unpack_x2(q[i % R] + (i % B) * 70, codes);
    asm volatile("" ::: "memory");
  }
  double duration = ns(start) / n;
  sink = sum + out[0];
  if (k < 3)
    check(!memcmp(result, expected, sizeof result), "row parity");
  return duration;
}
int main(int argc, char **argv) {
  puts("Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), synthetic Q2_X2 "
       "fixture");
  if (argc != 3)
    return 1;
  void *a = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL),
       *b = dlopen(argv[2], RTLD_NOW | RTLD_LOCAL);
  check(a && b, "libraries");
  fn[0] = (Dot)dlsym(a, "ggml_vec_dot_tq1_g_q8_K_generic");
  fn[1] = (Dot)dlsym(a, "ggml_vec_dot_tq1_g_q8_K");
  fn[2] = (Dot)dlsym(b, "ggml_vec_dot_q2_x2_q8_K");
  check(fn[0] && fn[1] && fn[2], "dot symbols");
  for (auto &x : inputs)
    x = float(int(rng() % 20001) - 10000) * .01f;
  for (int i = 0; i < B; i++) {
    float scale = .001f;
    auto *p = acts + 292 * i;
    memcpy(p, &scale, 4);
    for (int j = 0; j < 16; j++) {
      int16_t total = 0;
      for (int l = 0; l < 16; l++) {
        int8_t v = int(rng() % 255) - 127;
        p[4 + j * 16 + l] = v;
        total += v;
      }
      memcpy(p + 260 + j * 2, &total, 2);
    }
  }
  for (int i = 0; i < R; i++) {
    for (auto &x : w[i])
      x = rng();
    check(!x2_repack(w[i], q[i], B), "packing");
    for (int j = 0; j < B; j++) {
      uint8_t alt[256];
      unpack_tq(w[i] + j * 58, codes);
      unpack_x2(q[i] + j * 70, alt);
      check(!memcmp(codes, alt, 256), "trit parity");
    }
    row(0, i);
    check(std::isfinite(result[i]), "nonfinite");
    expected[i] = result[i];
  }
  float ref[512];
  separate(inputs, ref, 1.f / sqrtf(512));
  fused(inputs, out, 512, 1.f / sqrtf(512));
  check(!memcmp(out, ref, sizeof ref), "transform parity");
  const char *names[] = {"reference", "neon",     "x2",     "separate",
                         "fused",     "gain",     "reduce", "dot_reduce",
                         "unpack_tq", "unpack_x2"};
  std::array<int, 10> order = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9};
  for (int k : order)
    trial(k);
  for (int rep = 0; rep < 5; rep++) {
    std::shuffle(order.begin(), order.end(), rng);
    for (int k : order)
      printf("ns,%s,%d,%.3f\n", names[k], rep, trial(k));
    usleep(150000);
  }
  // A fixed 96-row job, including worker scheduling and synchronization.
  omp_set_dynamic(0);
  auto workers = [](int n, int k) {
    auto start = Clock::now();
    int seen = 0;
#pragma omp parallel num_threads(n)
    {
#pragma omp single
      seen = omp_get_num_threads();
#pragma omp for schedule(static)
      for (int i = 0; i < R; i++)
        row(k, i);
    }
    double duration = ns(start) / 1000;
    check(seen == n && !memcmp(result, expected, sizeof result),
          "thread parity");
    std::printf("workers_%s,%d,%.3f\n", k == 0 ? "ref" : "x2", n, duration);
  };
  workers(12, 0);
  for (int n : {4, 6, 8, 10, 12, 14, 16, 18}) {
    if (n > omp_get_num_procs())
      continue;
    workers(n, 2);
    for (int rep = 0; rep < 5; rep++) {
      usleep(20000);
      workers(n, 2);
    }
    usleep(60000);
  }
}
