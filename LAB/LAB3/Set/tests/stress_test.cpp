#include "avl_set.h"
#include "rb_set.h"
#include "skiplist_set.h"
#include "splay_set.h"
#include "stl_set.h"

#include <algorithm>
#include <cassert>
#include <climits>
#include <cstdio>
#include <random>
#include <unordered_map>
#include <vector>

// Recursive validator for BST ordering + parent links + node count
static size_t validate_bst(const BSTNode* node, const BSTNode* expected_parent, int min_key, int max_key) {
    if (node == nullptr) return 0;
    assert(node->parent == expected_parent);
    assert(node->key > min_key && node->key < max_key);
    return 1 + validate_bst(node->left, node, min_key, node->key)
             + validate_bst(node->right, node, node->key, max_key);
}

// Recursive validator for AVL height and |bf| <= 1
static int validate_avl_height(const BSTNode* node) {
    if (node == nullptr) return 0;
    int lh = validate_avl_height(node->left);
    int rh = validate_avl_height(node->right);
    assert(std::abs(lh - rh) <= 1);
    int expected_h = 1 + std::max(lh, rh);
    assert(node->meta == expected_h);
    return expected_h;
}

// Recursive validator for Red-Black properties (no red-red, equal black height)
static int validate_rb_black_height(const BSTNode* node) {
    if (node == nullptr) return 1; // null leaf is black
    if (node->meta == 1) {         // RED
        assert(node->left == nullptr || node->left->meta == 0);
        assert(node->right == nullptr || node->right->meta == 0);
    } else {
        assert(node->meta == 0);
    }
    int lbh = validate_rb_black_height(node->left);
    int rbh = validate_rb_black_height(node->right);
    assert(lbh == rbh);
    return lbh + (node->meta == 0 ? 1 : 0);
}

static void check_all_invariants(const AVLSet& avl, const RBSet& rb, const SplaySet& splay, size_t expected_size) {
    size_t c_avl = validate_bst(avl.debug_root(), nullptr, INT_MIN, INT_MAX);
    assert(c_avl == expected_size);
    validate_avl_height(avl.debug_root());

    size_t c_rb = validate_bst(rb.debug_root(), nullptr, INT_MIN, INT_MAX);
    assert(c_rb == expected_size);
    if (rb.debug_root() != nullptr) {
        assert(rb.debug_root()->meta == 0); // root must be black
    }
    validate_rb_black_height(rb.debug_root());

    size_t c_splay = validate_bst(splay.debug_root(), nullptr, INT_MIN, INT_MAX);
    assert(c_splay == expected_size);
}

static void test_edge_cases() {
    AVLSet avl;
    RBSet rb;
    SplaySet splay;
    SkipListSet sl;
    STLSet stl;

    auto check_lb = [&](int q) {
        int r_stl = stl.lower_bound(q);
        assert(avl.lower_bound(q) == r_stl);
        assert(rb.lower_bound(q) == r_stl);
        assert(splay.lower_bound(q) == r_stl);
        assert(sl.lower_bound(q) == r_stl);
    };

    // Empty set queries
    check_lb(0);
    check_lb(100);

    // Ascending inserts
    for (int i = 1; i <= 500; ++i) {
        int k = i * 10;
        avl.insert(k);
        rb.insert(k);
        splay.insert(k);
        sl.insert(k);
        stl.insert(k);
    }
    check_all_invariants(avl, rb, splay, 500);
    for (int q : {0, 10, 15, 2500, 5000, 5001}) check_lb(q);

    // Erase in descending order
    for (int i = 500; i >= 1; --i) {
        int k = i * 10;
        avl.erase(k);
        rb.erase(k);
        splay.erase(k);
        sl.erase(k);
        stl.erase(k);
        if (i % 50 == 0) check_all_invariants(avl, rb, splay, static_cast<size_t>(i - 1));
    }
    check_all_invariants(avl, rb, splay, 0);
    check_lb(10);

    // Descending inserts then alternating min/max erases
    for (int i = 500; i >= 1; --i) {
        int k = i * 3;
        avl.insert(k);
        rb.insert(k);
        splay.insert(k);
        sl.insert(k);
        stl.insert(k);
    }
    check_all_invariants(avl, rb, splay, 500);
    for (int i = 1; i <= 250; ++i) {
        int k1 = i * 3;
        int k2 = (501 - i) * 3;
        avl.erase(k1); rb.erase(k1); splay.erase(k1); sl.erase(k1); stl.erase(k1);
        avl.erase(k2); rb.erase(k2); splay.erase(k2); sl.erase(k2); stl.erase(k2);
        check_lb(k1);
        check_lb(k2);
    }
    check_all_invariants(avl, rb, splay, 0);
    std::printf("[PASS] Edge cases & structural invariants passed.\n");
}

static void test_randomized_stress(int num_ops, uint64_t seed) {
    AVLSet avl;
    RBSet rb;
    SplaySet splay;
    SkipListSet sl;
    STLSet stl;

    std::mt19937_64 rng(seed);
    std::vector<int> active;
    std::unordered_map<int, size_t> pos;
    const int key_space = 20000;

    for (int step = 1; step <= num_ops; ++step) {
        int op;
        if (active.empty()) {
            op = (rng() % 5 == 0) ? 2 : 0;
        } else if (active.size() >= static_cast<size_t>(key_space / 2)) {
            op = (rng() % 2 == 0) ? 1 : 2;
        } else {
            int r = static_cast<int>(rng() % 100);
            if (r < 35) op = 0;
            else if (r < 65) op = 1;
            else op = 2;
        }

        if (op == 0) {
            int k;
            do {
                k = static_cast<int>(rng() % key_space) + 1;
            } while (pos.count(k));
            pos[k] = active.size();
            active.push_back(k);

            avl.insert(k);
            rb.insert(k);
            splay.insert(k);
            sl.insert(k);
            stl.insert(k);
        } else if (op == 1) {
            size_t idx = rng() % active.size();
            int k = active[idx];
            int last_k = active.back();
            active[idx] = last_k;
            pos[last_k] = idx;
            active.pop_back();
            pos.erase(k);

            avl.erase(k);
            rb.erase(k);
            splay.erase(k);
            sl.erase(k);
            stl.erase(k);
        } else {
            int q = static_cast<int>(rng() % (key_space + 10));
            int r_stl = stl.lower_bound(q);
            int r_avl = avl.lower_bound(q);
            int r_rb = rb.lower_bound(q);
            int r_splay = splay.lower_bound(q);
            int r_sl = sl.lower_bound(q);
            assert(r_avl == r_stl);
            assert(r_rb == r_stl);
            assert(r_splay == r_stl);
            assert(r_sl == r_stl);
        }

        if (step % 1000 == 0) {
            check_all_invariants(avl, rb, splay, active.size());
        }
    }

    check_all_invariants(avl, rb, splay, active.size());
    std::printf("[PASS] Randomized stress test (%d ops, seed=%llu, final size=%zu) passed.\n",
                num_ops,
                static_cast<unsigned long long>(seed),
                active.size());
    std::printf("       Visit counts — AVL: %llu | RB: %llu | Splay: %llu | SkipList: %llu\n",
                static_cast<unsigned long long>(avl.stats().total_visits()),
                static_cast<unsigned long long>(rb.stats().total_visits()),
                static_cast<unsigned long long>(splay.stats().total_visits()),
                static_cast<unsigned long long>(sl.stats().total_visits()));
}

int main() {
    test_edge_cases();
    test_randomized_stress(60000, 42);
    test_randomized_stress(60000, 2026);
    std::printf("ALL CORRECTNESS TESTS PASSED!\n");
    return 0;
}
