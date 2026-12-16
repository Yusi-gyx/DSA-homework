#ifndef SKIPLIST_SET_H
#define SKIPLIST_SET_H

#include "set_interface.h"
#include <cstddef>
#include <cstdint>
#include <new>

class SkipListSet {
private:
    static constexpr int MAX_LEVEL = 32;

    struct SkipNode {
        int key;
        int level;
        SkipNode* forward[1]; // variable-length array allocated contiguously
    };

    SkipNode* header_;
    int level_ = 1;
    uint64_t rng_state_ = 0x9e3779b97f4a7c15ULL;
    PerfStats stats_;

    static SkipNode* alloc_node(int key, int level) {
        size_t bytes = sizeof(SkipNode) + static_cast<size_t>(level - 1) * sizeof(SkipNode*);
        SkipNode* node = static_cast<SkipNode*>(::operator new(bytes));
        node->key = key;
        node->level = level;
        for (int i = 0; i < level; ++i) {
            node->forward[i] = nullptr;
        }
        return node;
    }

    static void free_node(SkipNode* node) {
        ::operator delete(node);
    }

    // Fast deterministic xorshift64* PRNG, p = 0.5 via trailing zero count
    inline int random_level() {
        uint64_t x = rng_state_;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        rng_state_ = x;
        uint64_t r = x * 0x2545F4914F6CDD1DULL;
        if (r == 0) return MAX_LEVEL;
        int lvl = 1 + __builtin_ctzll(r);
        return lvl > MAX_LEVEL ? MAX_LEVEL : lvl;
    }

public:
    SkipListSet() {
        header_ = alloc_node(-1, MAX_LEVEL);
    }

    SkipListSet(const SkipListSet&) = delete;
    SkipListSet& operator=(const SkipListSet&) = delete;

    ~SkipListSet() {
        SkipNode* cur = header_->forward[0];
        while (cur != nullptr) {
            SkipNode* next = cur->forward[0];
            free_node(cur);
            cur = next;
        }
        free_node(header_);
    }

    void insert(int key) {
        SkipNode* update[MAX_LEVEL];
        SkipNode* cur = header_;
        for (int i = level_ - 1; i >= 0; --i) {
            SkipNode* next = cur->forward[i];
            while (next != nullptr) {
                INC_LOCATE(1);
                if (next->key < key) {
                    cur = next;
                    next = cur->forward[i];
                } else {
                    break;
                }
            }
            update[i] = cur;
        }

        int new_lvl = random_level();
        if (new_lvl > level_) {
            for (int i = level_; i < new_lvl; ++i) {
                update[i] = header_;
            }
            level_ = new_lvl;
        }

        SkipNode* node = alloc_node(key, new_lvl);
        for (int i = 0; i < new_lvl; ++i) {
            node->forward[i] = update[i]->forward[i];
            update[i]->forward[i] = node;
        }
        INC_REBALANCE(new_lvl);
    }

    void erase(int key) {
        SkipNode* update[MAX_LEVEL];
        SkipNode* cur = header_;
        for (int i = level_ - 1; i >= 0; --i) {
            SkipNode* next = cur->forward[i];
            while (next != nullptr) {
                INC_LOCATE(1);
                if (next->key < key) {
                    cur = next;
                    next = cur->forward[i];
                } else {
                    break;
                }
            }
            update[i] = cur;
        }

        SkipNode* target = update[0]->forward[0];
        if (target == nullptr || target->key != key) return;

        int target_lvl = target->level;
        for (int i = 0; i < target_lvl; ++i) {
            update[i]->forward[i] = target->forward[i];
        }
        INC_REBALANCE(target_lvl);
        free_node(target);

        while (level_ > 1 && header_->forward[level_ - 1] == nullptr) {
            --level_;
        }
    }

    int lower_bound(int key) {
        SkipNode* cur = header_;
        for (int i = level_ - 1; i >= 0; --i) {
            SkipNode* next = cur->forward[i];
            while (next != nullptr) {
                INC_LOCATE(1);
                if (next->key < key) {
                    cur = next;
                    next = cur->forward[i];
                } else {
                    break;
                }
            }
        }
        SkipNode* ans = cur->forward[0];
        return (ans != nullptr) ? ans->key : -1;
    }

    const PerfStats& stats() const { return stats_; }
    void reset_stats() { stats_.reset(); }
};

#endif // SKIPLIST_SET_H
