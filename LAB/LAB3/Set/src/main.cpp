#include "avl_set.h"
#include "rb_set.h"
#include "skiplist_set.h"
#include "splay_set.h"
#include "stl_set.h"

#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>

struct Operation {
    uint8_t type;
    int key;
};

static std::vector<Operation> load_operations(FILE* fp) {
    int n = 0;
    if (std::fscanf(fp, "%d", &n) != 1 || n < 0) {
        std::fprintf(stderr, "Error: failed to read operation count n\n");
        std::exit(1);
    }
    std::vector<Operation> ops;
    ops.reserve(static_cast<size_t>(n));
    for (int i = 0; i < n; ++i) {
        int t = 0, x = 0;
        if (std::fscanf(fp, "%d %d", &t, &x) != 2) {
            std::fprintf(stderr, "Error: failed to read operation at line %d\n", i + 2);
            std::exit(1);
        }
        ops.push_back(Operation{static_cast<uint8_t>(t), x});
    }
    return ops;
}

template <typename SetType>
static void run_oj_mode(const std::vector<Operation>& ops) {
    SetType s;
    for (const auto& op : ops) {
        if (op.type == 0) {
            s.insert(op.key);
        } else if (op.type == 1) {
            s.erase(op.key);
        } else if (op.type == 2) {
            int res = s.lower_bound(op.key);
            std::printf("%d\n", res);
        }
    }
}

template <typename SetType>
static void run_bench_mode(const std::string& impl_name,
                           const std::vector<Operation>& ops,
                           size_t warmup_ops) {
    if (warmup_ops > ops.size()) {
        warmup_ops = ops.size();
    }

    SetType s;
    uint64_t checksum = 14695981039346656037ULL; // FNV-1a 64-bit offset basis
    uint64_t query_count = 0;

    auto apply_op = [&](const Operation& op) {
        if (op.type == 0) {
            s.insert(op.key);
        } else if (op.type == 1) {
            s.erase(op.key);
        } else if (op.type == 2) {
            int res = s.lower_bound(op.key);
            checksum ^= static_cast<uint64_t>(static_cast<uint32_t>(res));
            checksum *= 1099511628211ULL;
            ++query_count;
        }
    };

    // Execute warmup/init operations (excluded from timed/counted region if warmup_ops > 0)
    for (size_t i = 0; i < warmup_ops; ++i) {
        apply_op(ops[i]);
    }
    s.reset_stats();

    auto t0 = std::chrono::steady_clock::now();
    for (size_t i = warmup_ops; i < ops.size(); ++i) {
        apply_op(ops[i]);
    }
    auto t1 = std::chrono::steady_clock::now();

    double elapsed_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    const PerfStats& st = s.stats();

    std::printf(
        "{\"impl\":\"%s\",\"total_ops\":%zu,\"warmup_ops\":%zu,\"measured_ops\":%zu,"
        "\"query_count\":%llu,\"elapsed_ms\":%.4f,\"checksum\":\"%016llx\","
        "\"locate_visits\":%llu,\"rebalance_visits\":%llu,\"total_visits\":%llu}\n",
        impl_name.c_str(),
        ops.size(),
        warmup_ops,
        ops.size() - warmup_ops,
        static_cast<unsigned long long>(query_count),
        elapsed_ms,
        static_cast<unsigned long long>(checksum),
        static_cast<unsigned long long>(st.locate_visits),
        static_cast<unsigned long long>(st.rebalance_visits),
        static_cast<unsigned long long>(st.total_visits()));
}

template <typename SetType>
static void dispatch(const std::string& impl_name,
                     const std::vector<Operation>& ops,
                     bool bench_mode,
                     size_t warmup_ops) {
    if (bench_mode) {
        run_bench_mode<SetType>(impl_name, ops, warmup_ops);
    } else {
        run_oj_mode<SetType>(ops);
    }
}

int main(int argc, char** argv) {
    std::string impl = "avl";
    std::string input_path;
    bool bench_mode = false;
    size_t warmup_ops = 0;

    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--impl") == 0 && i + 1 < argc) {
            impl = argv[++i];
        } else if (std::strcmp(argv[i], "--input") == 0 && i + 1 < argc) {
            input_path = argv[++i];
        } else if (std::strcmp(argv[i], "--bench") == 0) {
            bench_mode = true;
        } else if (std::strcmp(argv[i], "--warmup-ops") == 0 && i + 1 < argc) {
            warmup_ops = static_cast<size_t>(std::strtoull(argv[++i], nullptr, 10));
        } else if (std::strcmp(argv[i], "--help") == 0 || std::strcmp(argv[i], "-h") == 0) {
            std::printf("Usage: %s --impl <avl|rb|splay|skiplist|stl> [--input <file>] [--bench] [--warmup-ops <k>]\n", argv[0]);
            return 0;
        } else {
            std::fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            return 1;
        }
    }

    FILE* fp = stdin;
    if (!input_path.empty()) {
        fp = std::fopen(input_path.c_str(), "rb");
        if (!fp) {
            std::fprintf(stderr, "Error: cannot open input file %s\n", input_path.c_str());
            return 1;
        }
    }

    std::vector<Operation> ops = load_operations(fp);
    if (fp != stdin) {
        std::fclose(fp);
    }

    if (impl == "avl") {
        dispatch<AVLSet>(impl, ops, bench_mode, warmup_ops);
    } else if (impl == "rb") {
        dispatch<RBSet>(impl, ops, bench_mode, warmup_ops);
    } else if (impl == "splay") {
        dispatch<SplaySet>(impl, ops, bench_mode, warmup_ops);
    } else if (impl == "skiplist") {
        dispatch<SkipListSet>(impl, ops, bench_mode, warmup_ops);
    } else if (impl == "stl") {
        dispatch<STLSet>(impl, ops, bench_mode, warmup_ops);
    } else {
        std::fprintf(stderr, "Error: unknown impl '%s' (choose avl|rb|splay|skiplist|stl)\n", impl.c_str());
        return 1;
    }

    return 0;
}
