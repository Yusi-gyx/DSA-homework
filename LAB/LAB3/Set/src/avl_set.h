#ifndef AVL_SET_H
#define AVL_SET_H

#include "bst_base.h"
#include <algorithm>

class AVLSet : public BSTBase {
private:
    static inline int node_height(const BSTNode* n) {
        return n ? n->meta : 0;
    }

    static inline void update_height(BSTNode* n) {
        n->meta = 1 + std::max(node_height(n->left), node_height(n->right));
    }

    static inline int balance_factor(const BSTNode* n) {
        return node_height(n->left) - node_height(n->right);
    }

    // Rebalance at cur when |balance_factor(cur)| == 2; returns new subtree root
    inline BSTNode* rebalance_node(BSTNode* cur, int bf) {
        if (bf > 1) {
            if (balance_factor(cur->left) < 0) {
                BSTNode* left_child = cur->left;
                rotate_left(left_child);
                update_height(left_child);
                update_height(left_child->parent);
            }
            rotate_right(cur);
            update_height(cur);
            BSTNode* new_root = cur->parent;
            update_height(new_root);
            return new_root;
        } else {
            if (balance_factor(cur->right) > 0) {
                BSTNode* right_child = cur->right;
                rotate_right(right_child);
                update_height(right_child);
                update_height(right_child->parent);
            }
            rotate_left(cur);
            update_height(cur);
            BSTNode* new_root = cur->parent;
            update_height(new_root);
            return new_root;
        }
    }

public:
    void insert(int key) {
        BSTNode* node = bst_insert_node(key, 1);
        BSTNode* cur = node->parent;
        while (cur != nullptr) {
            INC_REBALANCE(1);
            int old_h = cur->meta;
            int bf = balance_factor(cur);
            if (bf > 1 || bf < -1) {
                rebalance_node(cur, bf);
                // After a single/double rotation on insert, subtree height is restored
                break;
            }
            int new_h = 1 + std::max(node_height(cur->left), node_height(cur->right));
            if (new_h == old_h) {
                break;
            }
            cur->meta = new_h;
            cur = cur->parent;
        }
    }

    void erase(int key) {
        BSTNode* z = bst_find(key);
        if (z == nullptr) return;

        if (z->left != nullptr && z->right != nullptr) {
            BSTNode* succ = z->right;
            INC_LOCATE(1);
            while (succ->left != nullptr) {
                succ = succ->left;
                INC_LOCATE(1);
            }
            z->key = succ->key;
            z = succ;
        }

        BSTNode* child = (z->left != nullptr) ? z->left : z->right;
        BSTNode* start = z->parent;
        if (child != nullptr) {
            child->parent = start;
        }
        if (start == nullptr) {
            root_ = child;
        } else if (z == start->left) {
            start->left = child;
        } else {
            start->right = child;
        }
        delete z;

        BSTNode* cur = start;
        while (cur != nullptr) {
            INC_REBALANCE(1);
            int old_h = cur->meta;
            int bf = balance_factor(cur);
            if (bf > 1 || bf < -1) {
                BSTNode* new_sub = rebalance_node(cur, bf);
                if (new_sub->meta == old_h) {
                    break;
                }
                cur = new_sub->parent;
            } else {
                int new_h = 1 + std::max(node_height(cur->left), node_height(cur->right));
                cur->meta = new_h;
                if (new_h == old_h) {
                    break;
                }
                cur = cur->parent;
            }
        }
    }

    int lower_bound(int key) {
        return bst_lower_bound(key);
    }
};

#endif // AVL_SET_H
