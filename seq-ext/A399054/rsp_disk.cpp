// rsp.cpp -- A399054 by partitioning the VALUE range (independent of res.c, which partitions a hash of the key).
//
//   S_1 = {1, 2};  S_n = { x + y,  x*y/(x+y) : x in S_k, y in S_{n-k}, 1 <= k <= n/2 }     a(n) = |S_n|
//
// Every S_k (k < N) is kept as an array of reduced fractions p/q sorted by value.  The value range is cut into disjoint
// intervals [c_i/2^40, c_{i+1}/2^40).  For one interval and one x in S_k, both predicates "x + y >= c/2^40" and
// "x*y/(x+y) >= c/2^40" are monotone in y, so the y of S_{n-k} whose series (parallel) value falls into the interval form a
// contiguous block of the sorted array, found by binary search with exact 128-bit integer arithmetic.  Only these pairs are
// generated, reduced (binary gcd), sorted and de-duplicated; intervals are disjoint, so the counts simply add up, and the
// concatenation of the sorted distinct values is S_n sorted by value.  The last set S_N is only counted, never stored.
// Intervals are processed in parallel (OpenMP); an interval whose exact pair count (from the binary searches) exceeds CAP is split.
//
// Distinct reduced fractions with denominators < 2^20 differ by more than 2^-40, so v = floor(p*2^40/q) identifies the fraction
// (checked at run time: q < 2^20 and p < 2^22, i.e. valid for N <= 20).
//
// rsp_disk.cpp = rsp.cpp with ONE change of storage: the sets S_n with n >= disk_from are written to a file (one chunk file per interval,
// concatenated in value order) and memory-mapped instead of being kept in RAM, so that S_18 (about 2e9 fractions, 16 GB) can be an input
// of the count of S_19.  The algorithm, the predicates and every check are unchanged.
// Build:  g++ -O2 -march=native -fopenmp -o rsp_disk rsp_disk.cpp
// Usage:  ./rsp_disk N [threads] [disk_from] [dir]   (disk_from default 99 = never; dir default /tmp)
//         ./rsp N [threads] [dump]  (rsp.cpp)     prints "n |S_n|" for n = 1..N  (dump: also writes all fractions of S_N to stdout, N <= 12)
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
typedef uint64_t u64; typedef uint32_t u32; typedef unsigned __int128 u128;
struct Fr { u32 p, q; };
struct Cand { u64 v; u32 p, q; };
struct View { const Fr *d; size_t n; size_t size() const { return n; } const Fr *data() const { return d; } const Fr &operator[](size_t i) const { return d[i]; } };
static const u64 CAP = 40000000ULL;               // max candidate pairs per interval

static inline u64 gcd64(u64 a, u64 b) {            // a, b > 0, binary (Stein) gcd
    int s = __builtin_ctzll(a | b); a >>= __builtin_ctzll(a);
    do { b >>= __builtin_ctzll(b); if (a > b) { u64 t = a; a = b; b = t; } b -= a; } while (b);
    return a << s;
}
// first index j in [0,nb] with  x + B[j] >= c/2^40   (B sorted ascending, predicate monotone)
static inline size_t first_series(const Fr *B, size_t nb, u64 c, u64 p1, u64 q1) {
    size_t lo = 0, hi = nb;
    while (lo < hi) {
        size_t mid = (lo + hi) >> 1; u64 p2 = B[mid].p, q2 = B[mid].q;
        u128 lhs = (u128)(p1 * q2 + p2 * q1) << 40, rhs = (u128)c * (q1 * q2);
        if (lhs >= rhs) hi = mid; else lo = mid + 1;
    }
    return lo;
}
// first index j with  x*B[j]/(x+B[j]) >= c/2^40
static inline size_t first_par(const Fr *B, size_t nb, u64 c, u64 p1, u64 q1) {
    size_t lo = 0, hi = nb;
    while (lo < hi) {
        size_t mid = (lo + hi) >> 1; u64 p2 = B[mid].p, q2 = B[mid].q;
        u128 lhs = (u128)(p1 * p2) << 40, rhs = (u128)c * (p1 * q2 + p2 * q1);
        if (lhs >= rhs) hi = mid; else lo = mid + 1;
    }
    return lo;
}
// F(c) = number of (k, x, y, operation) with value < c/2^40
static u64 cum_count(int n, const std::vector<View> &S, u64 c) {
    u64 tot = 0;
    for (int k = 1; k <= n / 2; k++) {
        const View &A = S[k], &B = S[n - k];
        for (size_t i = 0; i < A.size(); i++) {
            tot += first_series(B.data(), B.size(), c, A[i].p, A[i].q);
            tot += first_par(B.data(), B.size(), c, A[i].p, A[i].q);
        }
    }
    return tot;
}
template <bool STORE>
static u64 do_interval(int n, const std::vector<View> &S, u64 ca, u64 cb, u64 expect,
                       std::vector<Cand> &cv, std::vector<u64> &vv, std::vector<Fr> *out) {
    cv.clear(); vv.clear();
    if (STORE) cv.reserve(expect); else vv.reserve(expect);      // exact size known from the binary searches: no growth copies
    u64 made = 0;
    for (int k = 1; k <= n / 2; k++) {
        const View &A = S[k], &B = S[n - k];
        for (size_t i = 0; i < A.size(); i++) {
            u64 p1 = A[i].p, q1 = A[i].q;
            size_t s0 = first_series(B.data(), B.size(), ca, p1, q1), s1 = first_series(B.data(), B.size(), cb, p1, q1);
            for (size_t j = s0; j < s1; j++) {
                u64 p2 = B[j].p, q2 = B[j].q;
                u64 num = p1 * q2 + p2 * q1, den = q1 * q2; u64 g = gcd64(num, den); num /= g; den /= g;
                if (num >> 22 || den >> 20) { fprintf(stderr, "range overflow\n"); exit(2); }
                u64 v = (num << 40) / den;
                if (STORE) cv.push_back({v, (u32)num, (u32)den}); else vv.push_back(v);
            }
            made += s1 - s0;
            size_t t0 = first_par(B.data(), B.size(), ca, p1, q1), t1 = first_par(B.data(), B.size(), cb, p1, q1);
            for (size_t j = t0; j < t1; j++) {
                u64 p2 = B[j].p, q2 = B[j].q;
                u64 num = p1 * p2, den = p1 * q2 + p2 * q1; u64 g = gcd64(num, den); num /= g; den /= g;
                if (num >> 22 || den >> 20) { fprintf(stderr, "range overflow\n"); exit(2); }
                u64 v = (num << 40) / den;
                if (STORE) cv.push_back({v, (u32)num, (u32)den}); else vv.push_back(v);
            }
            made += t1 - t0;
        }
    }
    if (made != expect) { fprintf(stderr, "pair count mismatch in interval: made %llu expected %llu\n", (unsigned long long)made, (unsigned long long)expect); exit(5); }
    u64 distinct = 0;
    if (STORE) {
        std::sort(cv.begin(), cv.end(), [](const Cand &a, const Cand &b) { return a.v < b.v; });
        for (size_t i = 0; i < cv.size(); i++) {
            if (i && cv[i].v == cv[i - 1].v) { if (cv[i].p != cv[i - 1].p || cv[i].q != cv[i - 1].q) { fprintf(stderr, "v collision\n"); exit(6); } continue; }
            if (cv[i].v < ca || cv[i].v >= cb) { fprintf(stderr, "value outside its interval\n"); exit(7); }
            out->push_back({cv[i].p, cv[i].q}); distinct++;
        }
    } else {
        std::sort(vv.begin(), vv.end());
        for (size_t i = 0; i < vv.size(); i++) if (!i || vv[i] != vv[i - 1]) distinct++;
    }
    return distinct;
}
struct Iv { u64 a, b, cnt; };
static void split_rec(int n, const std::vector<View> &S, u64 a, u64 b, u64 Fa, u64 Fb, std::vector<Iv> &res) {
    u64 cnt = Fb - Fa;
    if (cnt == 0) return;
    if (cnt > CAP && b - a > 1) {
        u64 m = a + (b - a) / 2; u64 Fm = cum_count(n, S, m);
        split_rec(n, S, a, m, Fa, Fm, res); split_rec(n, S, m, b, Fm, Fb, res);
    } else {
        if (cnt > 8 * CAP) { fprintf(stderr, "unsplittable interval with %llu pairs\n", (unsigned long long)cnt); exit(4); }
        res.push_back({a, b, cnt});
    }
}
int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s N [threads] [disk_from] [dir]\n", argv[0]); return 1; }
    int N = atoi(argv[1]); int th = argc > 2 ? atoi(argv[2]) : omp_get_max_threads();
    int disk_from = argc > 3 ? atoi(argv[3]) : 99; std::string dir = argc > 4 ? argv[4] : "/tmp";
    if (N < 2 || N > 20) { fprintf(stderr, "N must be in 2..20\n"); return 1; }
    omp_set_num_threads(th);
    std::vector<std::vector<Fr>> store(N + 1);
    std::vector<View> S(N + 1, View{nullptr, 0});
    store[1] = {{1, 1}, {2, 1}}; S[1] = View{store[1].data(), store[1].size()};
    printf("1 2\n"); fflush(stdout);
    for (int n = 2; n <= N; n++) {
        double t0 = omp_get_wtime();
        bool store_it = n < N, on_disk = store_it && n >= disk_from;
        u64 cmax = (u64)(2 * n + 1) << 40, step = 1ULL << 36;
        std::vector<u64> cuts; for (u64 c = 0; c < cmax; c += step) cuts.push_back(c); cuts.push_back(cmax);
        std::vector<u64> Fc(cuts.size());
        #pragma omp parallel for schedule(dynamic, 1)
        for (long i = 0; i < (long)cuts.size(); i++) Fc[i] = cum_count(n, S, cuts[i]);
        std::vector<Iv> iv;
        for (size_t i = 0; i + 1 < cuts.size(); i++) split_rec(n, S, cuts[i], cuts[i + 1], Fc[i], Fc[i + 1], iv);
        u64 pairs = 0; for (auto &x : iv) pairs += x.cnt;
        std::vector<u64> dist(iv.size(), 0);
        std::vector<std::vector<Fr>> chunks((store_it && !on_disk) ? iv.size() : 0);
        auto chunk_name = [&](size_t i) { return dir + "/rsp_S" + std::to_string(n) + "_" + std::to_string(i) + ".bin"; };
        #pragma omp parallel
        {
            std::vector<Cand> cv; std::vector<u64> vv; std::vector<Fr> tmp;
            #pragma omp for schedule(dynamic, 1)
            for (long i = 0; i < (long)iv.size(); i++) {
                if (on_disk) {
                    tmp.clear();
                    dist[i] = do_interval<true>(n, S, iv[i].a, iv[i].b, iv[i].cnt, cv, vv, &tmp);
                    FILE *f = fopen(chunk_name(i).c_str(), "wb"); if (!f) { perror("chunk"); exit(8); }
                    if (!tmp.empty() && fwrite(tmp.data(), sizeof(Fr), tmp.size(), f) != tmp.size()) { perror("write"); exit(8); }
                    fclose(f);
                } else if (store_it) dist[i] = do_interval<true>(n, S, iv[i].a, iv[i].b, iv[i].cnt, cv, vv, &chunks[i]);
                else dist[i] = do_interval<false>(n, S, iv[i].a, iv[i].b, iv[i].cnt, cv, vv, nullptr);
            }
        }
        u64 total = 0; for (u64 d : dist) total += d;
        if (store_it && !on_disk) {
            store[n].reserve(total);
            for (size_t i = 0; i < chunks.size(); i++) { store[n].insert(store[n].end(), chunks[i].begin(), chunks[i].end()); std::vector<Fr>().swap(chunks[i]); }
            if (store[n].size() != total) { fprintf(stderr, "size mismatch\n"); return 3; }
            S[n] = View{store[n].data(), store[n].size()};
        } else if (on_disk) {
            std::string fin = dir + "/rsp_S" + std::to_string(n) + ".bin";
            FILE *o = fopen(fin.c_str(), "wb"); if (!o) { perror("final"); return 8; }
            std::vector<Fr> buf;
            for (size_t i = 0; i < iv.size(); i++) {
                buf.resize(dist[i]);
                if (dist[i]) {
                    FILE *f = fopen(chunk_name(i).c_str(), "rb"); if (!f) { perror("reread"); return 8; }
                    if (fread(buf.data(), sizeof(Fr), dist[i], f) != dist[i]) { fprintf(stderr, "short read\n"); return 8; }
                    fclose(f);
                    if (fwrite(buf.data(), sizeof(Fr), dist[i], o) != dist[i]) { perror("write final"); return 8; }
                }
                remove(chunk_name(i).c_str());
            }
            fclose(o);
            int fd = open(fin.c_str(), O_RDONLY); struct stat st; fstat(fd, &st);
            if ((u64)st.st_size != total * sizeof(Fr)) { fprintf(stderr, "file size mismatch\n"); return 3; }
            void *p = mmap(nullptr, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
            if (p == MAP_FAILED) { perror("mmap"); return 8; }
            S[n] = View{(const Fr *)p, total};
        }
        printf("%d %llu\n", n, (unsigned long long)total); fflush(stdout);
        fprintf(stderr, "# n=%d: %zu intervals, %llu candidate pairs, %llu distinct, %.1f s%s\n", n, iv.size(), (unsigned long long)pairs, (unsigned long long)total, omp_get_wtime() - t0, on_disk ? " (set stored on disk)" : "");
    }
    return 0;
}
