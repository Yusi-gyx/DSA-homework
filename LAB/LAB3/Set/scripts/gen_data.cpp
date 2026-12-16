#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <unordered_map>
#include <vector>

struct Config {
    std::string mode = "random"; // random | rw_ratio | locality
    int init_ops = 100000;
    int post_ops = 500000;
    double read_ratio = 1.0 / 3.0;
    int key_range = 1000000000;
    double alpha = 1.0;
    uint64_t seed = 42;
    std::string output_path;
};

static void print_help(const char* prog) {
    std::printf(
        "Usage: %s [options]\n"
        "  --mode <random|rw_ratio|locality>  Workload type (default: random)\n"
        "  --init <N0>                        Initial insert operations (default: 100000)\n"
        "  --ops <M>                          Post-init operations (default: 500000)\n"
        "  --read-ratio <p>                   Read (lower_bound) ratio in [0,1] for random/rw_ratio\n"
        "  --key-range <R>                    Key value domain [1, R] (default: 1000000000)\n"
        "  --alpha <a >= 0>                   Zipfian skewness exponent for locality mode (default: 1.0)\n"
        "  --seed <uint64>                    Random seed (default: 42)\n"
        "  --output <path>                    Output file path (default: stdout)\n",
        prog);
}

int main(int argc, char** argv) {
    Config cfg;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--mode") == 0 && i + 1 < argc) {
            cfg.mode = argv[++i];
        } else if (std::strcmp(argv[i], "--init") == 0 && i + 1 < argc) {
            cfg.init_ops = std::atoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--ops") == 0 && i + 1 < argc) {
            cfg.post_ops = std::atoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--read-ratio") == 0 && i + 1 < argc) {
            cfg.read_ratio = std::atof(argv[++i]);
        } else if (std::strcmp(argv[i], "--key-range") == 0 && i + 1 < argc) {
            cfg.key_range = std::atoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--alpha") == 0 && i + 1 < argc) {
            cfg.alpha = std::atof(argv[++i]);
        } else if (std::strcmp(argv[i], "--seed") == 0 && i + 1 < argc) {
            cfg.seed = std::strtoull(argv[++i], nullptr, 10);
        } else if (std::strcmp(argv[i], "--output") == 0 && i + 1 < argc) {
            cfg.output_path = argv[++i];
        } else if (std::strcmp(argv[i], "--help") == 0 || std::strcmp(argv[i], "-h") == 0) {
            print_help(argv[0]);
            return 0;
        } else {
            std::fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            return 1;
        }
    }

    if (cfg.init_ops < 0 || cfg.post_ops < 0) {
        std::fprintf(stderr, "Error: init_ops and post_ops must be non-negative\n");
        return 1;
    }
    if (cfg.key_range <= cfg.init_ops * 2) {
        std::fprintf(stderr, "Error: key_range (%d) should be > 2 * init_ops (%d)\n", cfg.key_range, cfg.init_ops);
        return 1;
    }

    FILE* out = stdout;
    if (!cfg.output_path.empty()) {
        out = std::fopen(cfg.output_path.c_str(), "wb");
        if (!out) {
            std::fprintf(stderr, "Error: cannot open output file %s\n", cfg.output_path.c_str());
            return 1;
        }
    }
    // Use a large output buffer for high throughput
    static char io_buf[1 << 20];
    std::setvbuf(out, io_buf, _IOFBF, sizeof(io_buf));

    std::mt19937_64 rng(cfg.seed);
    std::uniform_int_distribution<int> key_dist(1, cfg.key_range);
    std::uniform_real_distribution<double> prob_dist(0.0, 1.0);

    std::vector<int> active;
    active.reserve(static_cast<size_t>(cfg.init_ops + cfg.post_ops / 2 + 16));
    std::unordered_map<int, size_t> pos;
    pos.reserve(static_cast<size_t>(cfg.init_ops * 2 + 16));

    auto gen_unique_insert = [&]() -> int {
        int k;
        do {
            k = key_dist(rng);
        } while (pos.find(k) != pos.end());
        pos[k] = active.size();
        active.push_back(k);
        return k;
    };

    auto gen_existing_erase = [&]() -> int {
        size_t idx = rng() % active.size();
        int k = active[idx];
        int last_k = active.back();
        active[idx] = last_k;
        pos[last_k] = idx;
        active.pop_back();
        pos.erase(k);
        return k;
    };

    const int total_ops = cfg.init_ops + cfg.post_ops;
    std::fprintf(out, "%d\n", total_ops);

    // Phase 1: Initial inserts (populates the Set to target scale N0)
    for (int i = 0; i < cfg.init_ops; ++i) {
        int k = gen_unique_insert();
        std::fprintf(out, "0 %d\n", k);
    }

    // Phase 2: Workload-specific operations
    if (cfg.mode == "random" || cfg.mode == "rw_ratio") {
        // Use a derived RNG stream for phase 2 so init phase stays identical when seed is shared
        std::mt19937_64 rng_op(cfg.seed ^ 0xA5A5A5A55A5A5A5AULL);
        std::uniform_real_distribution<double> u01(0.0, 1.0);

        for (int i = 0; i < cfg.post_ops; ++i) {
            double r = u01(rng_op);
            if (r < cfg.read_ratio) {
                int q = key_dist(rng_op);
                std::fprintf(out, "2 %d\n", q);
            } else {
                // Split write operations equally between insert and erase to keep set size stable
                bool do_insert = active.empty() || ((rng_op() & 1ULL) == 0ULL);
                if (do_insert) {
                    int k = gen_unique_insert();
                    std::fprintf(out, "0 %d\n", k);
                } else {
                    int k = gen_existing_erase();
                    std::fprintf(out, "1 %d\n", k);
                }
            }
        }
    } else if (cfg.mode == "locality") {
        if (active.empty()) {
            std::fprintf(stderr, "Error: locality mode requires init_ops > 0\n");
            return 1;
        }
        // Randomly permute active keys to assign Zipfian popularity ranks without key-order bias
        std::mt19937_64 rng_zipf(cfg.seed ^ 0xC3C3C3C33C3C3C3CULL);
        std::vector<int> ranked_keys = active;
        std::shuffle(ranked_keys.begin(), ranked_keys.end(), rng_zipf);

        const size_t M = ranked_keys.size();
        std::vector<double> cdf(M);
        double sum = 0.0;
        if (cfg.alpha == 0.0) {
            for (size_t i = 0; i < M; ++i) {
                sum += 1.0;
                cdf[i] = sum;
            }
        } else {
            for (size_t i = 0; i < M; ++i) {
                sum += std::pow(static_cast<double>(i + 1), -cfg.alpha);
                cdf[i] = sum;
            }
        }
        for (size_t i = 0; i < M; ++i) {
            cdf[i] /= sum;
        }
        cdf.back() = 1.0;

        // Print distribution summary to stderr for verification
        auto mass_at = [&](size_t k) -> double {
            return (k <= M) ? cdf[k - 1] : 1.0;
        };
        std::fprintf(stderr,
                     "[Zipf alpha=%.2f, N=%zu] Top-1=%.2f%%, Top-10=%.2f%%, Top-100=%.2f%%, Top-1%%=%.2f%%\n",
                     cfg.alpha,
                     M,
                     mass_at(1) * 100.0,
                     mass_at(10) * 100.0,
                     mass_at(100) * 100.0,
                     mass_at(std::max<size_t>(1, M / 100)) * 100.0);

        std::uniform_real_distribution<double> u01(0.0, 1.0);
        for (int i = 0; i < cfg.post_ops; ++i) {
            double u = u01(rng_zipf);
            auto it = std::lower_bound(cdf.begin(), cdf.end(), u);
            size_t rank_idx = static_cast<size_t>(it - cdf.begin());
            if (rank_idx >= M) rank_idx = M - 1;
            std::fprintf(out, "2 %d\n", ranked_keys[rank_idx]);
        }
    } else {
        std::fprintf(stderr, "Error: unknown mode '%s'\n", cfg.mode.c_str());
        return 1;
    }

    if (out != stdout) {
        std::fclose(out);
    }
    return 0;
}
