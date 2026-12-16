#ifndef RB_SET_H
#define RB_SET_H

#include "bst_base.h"

class RBSet : public BSTBase {
private:
    static constexpr int BLACK = 0;
    static constexpr int RED = 1;

    static inline bool is_red(const BSTNode* n) {
        return n != nullptr && n->meta == RED;
    }

    static inline bool is_black(const BSTNode* n) {
        return n == nullptr || n->meta == BLACK;
    }

    void insert_fixup(BSTNode* z) {
        while (z != root_ && is_red(z->parent)) {
            INC_REBALANCE(1);
            BSTNode* p = z->parent;
            BSTNode* g = p->parent;
            if (p == g->left) {
                BSTNode* u = g->right;
                if (is_red(u)) {
                    p->meta = BLACK;
                    u->meta = BLACK;
                    g->meta = RED;
                    z = g;
                } else {
                    if (z == p->right) {
                        z = p;
                        rotate_left(z);
                        p = z->parent;
                        g = p->parent;
                    }
                    p->meta = BLACK;
                    g->meta = RED;
                    rotate_right(g);
                }
            } else {
                BSTNode* u = g->left;
                if (is_red(u)) {
                    p->meta = BLACK;
                    u->meta = BLACK;
                    g->meta = RED;
                    z = g;
                } else {
                    if (z == p->left) {
                        z = p;
                        rotate_right(z);
                        p = z->parent;
                        g = p->parent;
                    }
                    p->meta = BLACK;
                    g->meta = RED;
                    rotate_left(g);
                }
            }
        }
        root_->meta = BLACK;
    }

    void erase_fixup(BSTNode* x, BSTNode* x_parent) {
        while (x != root_ && is_black(x)) {
            INC_REBALANCE(1);
            if (x == x_parent->left) {
                BSTNode* w = x_parent->right;
                if (is_red(w)) {
                    w->meta = BLACK;
                    x_parent->meta = RED;
                    rotate_left(x_parent);
                    w = x_parent->right;
                }
                if (is_black(w->left) && is_black(w->right)) {
                    w->meta = RED;
                    x = x_parent;
                    x_parent = x->parent;
                } else {
                    if (is_black(w->right)) {
                        if (w->left != nullptr) w->left->meta = BLACK;
                        w->meta = RED;
                        rotate_right(w);
                        w = x_parent->right;
                    }
                    w->meta = x_parent->meta;
                    x_parent->meta = BLACK;
                    if (w->right != nullptr) w->right->meta = BLACK;
                    rotate_left(x_parent);
                    x = root_;
                    break;
                }
            } else {
                BSTNode* w = x_parent->left;
                if (is_red(w)) {
                    w->meta = BLACK;
                    x_parent->meta = RED;
                    rotate_right(x_parent);
                    w = x_parent->left;
                }
                if (is_black(w->right) && is_black(w->left)) {
                    w->meta = RED;
                    x = x_parent;
                    x_parent = x->parent;
                } else {
                    if (is_black(w->left)) {
                        if (w->right != nullptr) w->right->meta = BLACK;
                        w->meta = RED;
                        rotate_left(w);
                        w = x_parent->left;
                    }
                    w->meta = x_parent->meta;
                    x_parent->meta = BLACK;
                    if (w->left != nullptr) w->left->meta = BLACK;
                    rotate_right(x_parent);
                    x = root_;
                    break;
                }
            }
        }
        if (x != nullptr) {
            x->meta = BLACK;
        }
    }

public:
    void insert(int key) {
        BSTNode* z = bst_insert_node(key, RED);
        insert_fixup(z);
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

        BSTNode* x = (z->left != nullptr) ? z->left : z->right;
        BSTNode* x_parent = z->parent;
        int removed_color = z->meta;

        if (x != nullptr) {
            x->parent = x_parent;
        }
        if (x_parent == nullptr) {
            root_ = x;
        } else if (z == x_parent->left) {
            x_parent->left = x;
        } else {
            x_parent->right = x;
        }
        delete z;

        if (removed_color == BLACK) {
            erase_fixup(x, x_parent);
        }
    }

    int lower_bound(int key) {
        return bst_lower_bound(key);
    }
};

#endif // RB_SET_H
