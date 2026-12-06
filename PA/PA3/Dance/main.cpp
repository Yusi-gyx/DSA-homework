#include <stdio.h>
#include <vector>
#include <stack>
#include <utility>

const int M_max = 500000;
struct Node {
    int lc = -1;
    int rc = -1;
    int p = -1;
    int val = 0;    //代号
    int index = -1;   //编号
    int size = 1;
    bool reverse = false;    //记录是否已经翻转子树
};
std::vector<Node> st(M_max);     //splay tree
int root = -1;
int n = 0; //当前舞者的数量

int subtreeSize(int v) {
    return v < 0 ? 0 : st[v].size;
}

void updateSize(int v) {
    st[v].size = 1 + subtreeSize(st[v].lc) + subtreeSize(st[v].rc);
}

void zag(int p, int v) {
    int g = st[p].p;
    st[p].rc = st[v].lc;
    if (st[p].rc >= 0) st[st[p].rc].p = p;
    st[v].lc = p;

    st[v].p = g;
    st[p].p = v;
    if (g < 0) {
        root = v;
    } else if (st[g].lc == p) {
        st[g].lc = v;
    } else {
        st[g].rc = v;
    }
    updateSize(p);
    updateSize(v);
}

void zig(int p, int v) {
    int g = st[p].p;
    st[p].lc = st[v].rc;
    if (st[p].lc >= 0) st[st[p].lc].p = p;
    st[v].rc = p;

    st[v].p = g;
    st[p].p = v;
    if (g < 0) {
        root = v;
    } else if (st[g].lc == p) {
        st[g].lc = v;
    } else {
        st[g].rc = v;
    }
    updateSize(p);
    updateSize(v);
}
void pushDownReverse(int v);
void splay(const Node& v, int goal = -1) {
    // 从根到目标节点下推翻转标记，再判断旋转方向。
    std::vector<int> path;
    for (int u = v.index; u >= 0; u = st[u].p) {
        path.push_back(u);
    }
    for (auto it = path.rbegin(); it != path.rend(); ++it) {
        pushDownReverse(*it);
    }

    if (goal == -1)    //伸展至根
    {
        for (int p, g; (p = v.p) >= 0 && (g = st[p].p) >= 0;)
        {
            if (st[p].lc == v.index)
            {
                if (st[g].lc == p)
                { // LL
                    zig(g, p);
                    zig(p, v.index);
                }
                else
                { // RL
                    zig(p, v.index);
                    zag(g, v.index);
                }
            }
            else
            {
                if (st[g].lc == p)
                { // LR
                    zag(p, v.index);
                    zig(g, v.index);
                }
                else
                { // RR
                    zag(g, p);
                    zag(p, v.index);
                }
            }
        }
        int p = v.p;
        if (p >= 0)
        {
            if (st[p].lc == v.index)
                zig(p, v.index);
            else
                zag(p, v.index);
        }
    }
    else
    { // 伸展至指定编号位置的子树
        for (int p, g; (p = v.p) >= 0 && (g = st[p].p) >= 0 && p != goal && g != goal;)
        {
            if (st[p].lc == v.index)
            {
                if (st[g].lc == p)
                { // LL
                    zig(g, p);
                    zig(p, v.index);
                }
                else
                { // RL
                    zig(p, v.index);
                    zag(g, v.index);
                }
            }
            else
            {
                if (st[g].lc == p)
                { // LR
                    zag(p, v.index);
                    zig(g, v.index);
                }
                else
                { // RR
                    zag(g, p);
                    zag(p, v.index);
                }
            }
        }
        int p = v.p;
        if (p != goal)
        { // 祖父是goal，需要对父亲进行旋转
            if (st[p].lc == v.index)
                zig(p, v.index);
            else
                zag(p, v.index);
        }
    }
}
void applyReverse(int v) {
    if(v < 0) return;
    std::swap(st[v].lc, st[v].rc);
    st[v].reverse ^= 1;
}
void pushDownReverse(int v) {
    if(v < 0 || st[v].reverse == false) return;
    applyReverse(st[v].lc);
    applyReverse(st[v].rc);
    st[v].reverse = false;
}

int search(int p) {
    if (p < 0 || p >= n) return -1;

    int s = root;   //查询的节点
    while (s >= 0) {
        pushDownReverse(s);
        int leftSize = subtreeSize(st[s].lc);
        if (p == leftSize) return s;
        if (p < leftSize) {
            s = st[s].lc;
        } else {
            p -= leftSize + 1;
            s = st[s].rc;
        }
    }
    return -1;
}

void insert(int x, int p) {
    if (p < 0 || p > n || n == M_max) return;

    bool append = p == n;
    int pos = search(append ? n - 1 : p);
    Node& d = st[n];
    d.index = n;
    d.val = x;
    d.p = pos;

    if (pos < 0) {
        root = d.index;
    } else if (append) {
        st[pos].rc = d.index;
    } else {
        //原左子树排在新节点之前，接到新节点的左边
        d.lc = st[pos].lc;
        if (d.lc >= 0) st[d.lc].p = d.index;
        st[pos].lc = d.index;
    }

    ++n;
    for (int v = d.index; v >= 0; v = st[v].p) {
        updateSize(v);
    }
    splay(d);
}
void swap(int i, int j) {
    if (i < 0 || i >= n || j < 0 || j >= n || i == j) return;

    int pos1 = search(i);
    splay(st[pos1]);
    int pos2 = search(j);
    splay(st[pos2]);
    std::swap(st[pos1].val, st[pos2].val);
}
void rotate(int r) {
    if (n <= 1) return;
    r %= n;
    if (r < 0) r += n;
    if (r == 0) return;

    int prefix = search(n - r - 1);
    splay(st[prefix]);
    int rightMost = search(n - 1);
    int suffix = st[prefix].rc;

    // 断开前缀和后缀，把后缀作为当前的树。
    st[prefix].rc = -1;
    st[suffix].p = -1;
    updateSize(prefix);
    root = suffix;

    splay(st[rightMost]);
    st[rightMost].rc = prefix;
    st[prefix].p = rightMost;
    updateSize(rightMost);
}
void flipLinear(int i, int j) {
    int prev = search(i - 1);
    int succ = search(j + 1);

    if (prev < 0 && succ < 0) {
        applyReverse(root);
    } else if (prev < 0) {
        splay(st[succ]);
        applyReverse(st[succ].lc);
    } else if (succ < 0) {
        splay(st[prev]);
        applyReverse(st[prev].rc);
    } else {
        splay(st[prev]);
        splay(st[succ], prev);
        applyReverse(st[succ].lc);
    }
}

void flip(int i, int j) {
    if (i < 0 || i >= n || j < 0 || j >= n) return;

    if (i <= j) {
        flipLinear(i, j);
    } else {
        rotate(-i);
        flipLinear(0, n - i + j);
        rotate(i);
    }
}
void output() {
    std::stack<int> out;
    int s = root;
    bool first = true;

    while (s >= 0 || !out.empty()) {
        while (s >= 0) {
            pushDownReverse(s);
            out.push(s);
            s = st[s].lc;
        }
        s = out.top();
        out.pop();

        if (!first) putchar(' ');
        printf("%d", st[s].val);
        first = false;
        s = st[s].rc;
    }
}

int main () {
    int N = 0, M = 0;
    scanf("%d %d", &N, &M);
    for(int i = 0; i < M; ++i) {
        char instruction;
        scanf(" %c", &instruction);
        switch (instruction) {
            case 'I': {
                int x, p;
                scanf(" %d %d", &x, &p);
                insert(x, p);
                break;
            };
            case 'S': {
                int i, j;
                scanf(" %d %d", &i, &j);
                swap(i, j);
                break;
            };
            case 'R': {
                int r;
                scanf(" %d", &r);
                rotate(r);
                break;
            };
            case 'F': {
                int i, j;
                scanf(" %d %d", &i, &j);
                flip(i, j);
                break;
            };
        };
    }
    output();
    return 0;
}
