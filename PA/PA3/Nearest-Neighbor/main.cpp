#include <climits>
#include <stdio.h>
#include <vector>

void selectMedian(std::vector<std::vector<int>>& vec, int l, int r, int mid, int axis) {
    while(r - l >= 1) {
        int pivot = vec[l + (r - l) / 2][axis];
        int lt = l;
        int i = l;
        int gt = r;
        while(i < gt) {
            int value = vec[i][axis];
            if(value < pivot) {
                vec[lt++].swap(vec[i++]);
            } else if(value > pivot) {
                vec[i].swap(vec[--gt]);
            } else {
                ++i;
            }
        }
        if(mid < lt) {
            r = lt;
        } else if(mid >= gt) {
            l = gt;
        } else {
            return;
        }
    }
}

void build(std::vector<std::vector<int>>& vec, int l, int r, int depth, int d) {
    if(r - l <= 1) return;
    int mid = (l + r) / 2;
    int axis = depth % d;    //表示用于切分的坐标维度
    selectMedian(vec, l, r, mid, axis);
    build(vec, l, mid, depth + 1, d);
    build(vec, mid + 1, r, depth + 1, d);
}

void nearestNeighbor(const std::vector<std::vector<int>>& vec,
                     const std::vector<int>& query, int l, int r,
                     int depth, int d, long long& best) {
    if(l >= r) return;

    int mid = (l + r) / 2;
    int axis = depth % d;
    const std::vector<int>& point = vec[mid];       

    long long distance = 0;      //计算查找节点和子树根节点之间的距离
    for(int k = 0; k < d; ++k) {
        long long diff = static_cast<long long>(query[k]) - point[k];
        distance += diff * diff;
    }
    if(distance < best) best = distance;

    long long delta = static_cast<long long>(query[axis]) - point[axis];
    long long splitDistance = delta * delta;
    // 先查近侧，再用更新后的 best 判断远侧能否剪枝。当用于切分的坐标差的平方已经大于等于best时，另一侧的节点就不需要进行访问了
    if(delta < 0) {      //查找左树
        nearestNeighbor(vec, query, l, mid, depth + 1, d, best);
        if(splitDistance < best) {
            nearestNeighbor(vec, query, mid + 1, r, depth + 1, d, best);
        }
    } else {         //查找右树
        nearestNeighbor(vec, query, mid + 1, r, depth + 1, d, best);
        if(splitDistance < best) {
            nearestNeighbor(vec, query, l, mid, depth + 1, d, best);
        }
    }
}

int main() {
    int n, d;
    scanf("%d %d", &d, &n);
    std::vector<std::vector<int>> vec(n, std::vector<int>(d));
    for(int i = 0; i < n; ++i) {
        for(int j = 0; j < d; ++j) {
            scanf("%d", &vec[i][j]);
        }
    }
    //建树
    build(vec, 0, n, 0, d);

    //查找
    int q;
    scanf("%d", &q);
    std::vector<int> query_node(d);
    for(int i = 0; i < q; ++i) {
        for(int j = 0; j < d; ++j) {
            scanf("%d", &query_node[j]);
        }
        long long best = LLONG_MAX;
        nearestNeighbor(vec, query_node, 0, n, 0, d, best);
        printf("%lld", best);
        if(i != q - 1) printf("\n");
    }
}
