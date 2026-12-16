#ifndef BST_BASE_H
#define BST_BASE_H

#include "set_interface.h"

struct BSTNode {
    int key;
    int meta; // AVL: height; RBTree: color (0=BLACK, 1=RED); Splay: unused
    BSTNode* parent;
    BSTNode* left;
    BSTNode* right;

    BSTNode(int k, int m = 0, BSTNode* p = nullptr, BSTNode* l = nullptr, BSTNode* r = nullptr)
        : key(k), meta(m), parent(p), left(l), right(r) {}
};

// Shared base class for AVL, Red-Black, and Splay trees so that node layout,
// memory allocation, basic traversal, rotations, and cleanup stay identical.
class BSTBase {
protected:
    BSTNode* root_ = nullptr;
    PerfStats stats_;

    // Left rotation around x (y = x->right becomes parent of x)
    inline void rotate_left(BSTNode* x) {
        BSTNode* y = x->right;
        x->right = y->left;
        if (y->left != nullptr) {
            y->left->parent = x;
        }
        y->parent = x->parent;
        if (x->parent == nullptr) {
            root_ = y;
        } else if (x == x->parent->left) {
            x->parent->left = y;
        } else {
            x->parent->right = y;
        }
        y->left = x;
        x->parent = y;
        INC_REBALANCE(2);
    }

    // Right rotation around x (y = x->left becomes parent of x)
    inline void rotate_right(BSTNode* x) {
        BSTNode* y = x->left;
        x->left = y->right;
        if (y->right != nullptr) {
            y->right->parent = x;
        }
        y->parent = x->parent;
        if (x->parent == nullptr) {
            root_ = y;
        } else if (x == x->parent->left) {
            x->parent->left = y;
        } else {
            x->parent->right = y;
        }
        y->right = x;
        x->parent = y;
        INC_REBALANCE(2);
    }

    // Shared BST insert helper (assumes key does not exist)
    inline BSTNode* bst_insert_node(int key, int init_meta) {
        if (root_ == nullptr) {
            root_ = new BSTNode(key, init_meta);
            return root_;
        }
        BSTNode* cur = root_;
        BSTNode* p = nullptr;
        while (cur != nullptr) {
            INC_LOCATE(1);
            p = cur;
            if (key < cur->key) {
                cur = cur->left;
            } else {
                cur = cur->right;
            }
        }
        BSTNode* node = new BSTNode(key, init_meta, p);
        if (key < p->key) {
            p->left = node;
        } else {
            p->right = node;
        }
        return node;
    }

    // Shared BST locate helper (assumes key exists)
    inline BSTNode* bst_find(int key) {
        BSTNode* cur = root_;
        while (cur != nullptr) {
            INC_LOCATE(1);
            if (key == cur->key) {
                return cur;
            } else if (key < cur->key) {
                cur = cur->left;
            } else {
                cur = cur->right;
            }
        }
        return nullptr;
    }

    // Shared BST lower_bound (used by AVL and Red-Black trees)
    inline int bst_lower_bound(int key) {
        BSTNode* cur = root_;
        int ans = -1;
        while (cur != nullptr) {
            INC_LOCATE(1);
            if (cur->key == key) {
                return key;
            } else if (cur->key > key) {
                ans = cur->key;
                cur = cur->left;
            } else {
                cur = cur->right;
            }
        }
        return ans;
    }

public:
    BSTBase() = default;
    BSTBase(const BSTBase&) = delete;
    BSTBase& operator=(const BSTBase&) = delete;

    ~BSTBase() { clear(); }

    // Iterative O(N) time, O(1) space tree cleanup (prevents recursion stack overflow)
    void clear() {
        BSTNode* cur = root_;
        while (cur != nullptr) {
            if (cur->left != nullptr) {
                cur = cur->left;
            } else if (cur->right != nullptr) {
                cur = cur->right;
            } else {
                BSTNode* p = cur->parent;
                if (p != nullptr) {
                    if (p->left == cur) {
                        p->left = nullptr;
                    } else {
                        p->right = nullptr;
                    }
                }
                delete cur;
                cur = p;
            }
        }
        root_ = nullptr;
    }

    const PerfStats& stats() const { return stats_; }
    void reset_stats() { stats_.reset(); }
    BSTNode* debug_root() const { return root_; }
};

#endif // BST_BASE_H
