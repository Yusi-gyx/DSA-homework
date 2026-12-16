#ifndef SPLAY_SET_H
#define SPLAY_SET_H

#include "bst_base.h"

class SplaySet : public BSTBase {
private:
    void splay(BSTNode* x) {
        if (x == nullptr) return;
        while (x->parent != nullptr) {
            BSTNode* p = x->parent;
            BSTNode* g = p->parent;
            if (g == nullptr) {
                // Zig
                if (x == p->left) {
                    rotate_right(p);
                } else {
                    rotate_left(p);
                }
            } else if (x == p->left && p == g->left) {
                // Zig-Zig (LL)
                rotate_right(g);
                rotate_right(p);
            } else if (x == p->right && p == g->right) {
                // Zig-Zig (RR)
                rotate_left(g);
                rotate_left(p);
            } else if (x == p->right && p == g->left) {
                // Zig-Zag (LR)
                rotate_left(p);
                rotate_right(g);
            } else {
                // Zig-Zag (RL)
                rotate_right(p);
                rotate_left(g);
            }
        }
    }

public:
    void insert(int key) {
        BSTNode* node = bst_insert_node(key, 0);
        splay(node);
    }

    void erase(int key) {
        BSTNode* z = bst_find(key);
        if (z == nullptr) return;
        splay(z);

        BSTNode* left_sub = z->left;
        BSTNode* right_sub = z->right;
        delete z;

        if (left_sub == nullptr) {
            root_ = right_sub;
            if (root_ != nullptr) root_->parent = nullptr;
        } else if (right_sub == nullptr) {
            root_ = left_sub;
            root_->parent = nullptr;
        } else {
            left_sub->parent = nullptr;
            right_sub->parent = nullptr;
            BSTNode* max_left = left_sub;
            INC_LOCATE(1);
            while (max_left->right != nullptr) {
                max_left = max_left->right;
                INC_LOCATE(1);
            }
            root_ = left_sub;
            splay(max_left);
            root_->right = right_sub;
            right_sub->parent = root_;
        }
    }

    int lower_bound(int key) {
        BSTNode* cur = root_;
        BSTNode* last = nullptr;
        int ans = -1;
        while (cur != nullptr) {
            INC_LOCATE(1);
            last = cur;
            if (cur->key == key) {
                ans = key;
                break;
            } else if (cur->key > key) {
                ans = cur->key;
                cur = cur->left;
            } else {
                cur = cur->right;
            }
        }
        // Always splay the last visited node to preserve O(log n) amortized complexity
        if (last != nullptr) {
            splay(last);
        }
        return ans;
    }
};

#endif // SPLAY_SET_H
