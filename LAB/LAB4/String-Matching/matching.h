// 在任务 A 中，你需要补全 KMP 和 BM 的算法实现
#ifndef MATCHING_H
#define MATCHING_H

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <vector>

// 统计一次匹配中的字符比对。
struct Counter {
    int total;  // 比对总次数 C
    int equal;  // 其中字符相等的次数 S
    std::vector<std::pair<int, int> > trace;  // 按顺序记录每次比对的 (i, j)，至多记录前 10^6 次

    Counter() : total(0), equal(0) {}

    // 比较 T[i] 与 P[j]。匹配算法中的每一次字符比对都必须调用它。
    bool same(const std::string& T, int i, const std::string& P, int j) {
        total++;
        if (total > 200000000) {  // 一次匹配不会比对这么多次，多半是死循环
            std::printf("\nmore than 2*10^8 comparisons in one match: probably an infinite loop\n");
            std::abort();
        }
        if (trace.size() < 1000000) trace.push_back(std::make_pair(i, j));
        if (T[i] != P[j]) return false;
        equal++;
        return true;
    }
};

// 三个匹配函数都返回 P 在 T 中首次出现的位置，未找到返回 -1。
// i、j 分别是 T、P 中当前比对字符的下标，对齐位置为 i - j；对齐位置超过 n - m 时立即停止。

// 蛮力算法（已给出）
int matchBF(const std::string& T, const std::string& P, Counter& c) {
    int n = T.size(), m = P.size(), i = 0, j = 0;
    while (j < m && i - j <= n - m) {
        if (c.same(T, i, P, j)) { i++; j++; }
        else { i -= j - 1; j = 0; }
    }
    return j == m ? i - j : -1;
}

// ---------------------------------------------------------------- A1 KMP

// next[j]：P[0, j) 中既是真前缀又是真后缀的最长子串的长度，next[0] = -1。
std::vector<int> buildNext(const std::string& P) {
    int m = P.size();
    std::vector<int> next(m);
    if (m == 0) return next;
    int j = 0, t = next[0] = -1;
    while (j < m - 1) {
        if (t < 0 || P[j] == P[t]) {
            j++;
            t++;
            next[j] = t;
        } else {
            t = next[t];
        }
    }
    return next;
}

int matchKMP(const std::string& T, const std::string& P, Counter& c) {
    int n = T.size(), m = P.size();
    if (m == 0) return 0;
    std::vector<int> next = buildNext(P);
    int i = 0, j = 0;
    while (j < m && i - j <= n - m) {
        if (j < 0 || c.same(T, i, P, j)) {
            i++;
            j++;
        } else {
            j = next[j];
        }
    }
    return j == m ? i - j : -1;
}

// ---------------------------------------------------------------- A2 BM

// bc[ch]：字符 ch 在 P 中最后一次出现的下标，未出现为 -1。共 128 项。
std::vector<int> buildBC(const std::string& P) {
    std::vector<int> bc(128, -1);
    int m = P.size();
    for (int j = 0; j < m; j++) {
        bc[static_cast<unsigned char>(P[j])] = j;
    }
    return bc;
}

// ss[j]：P[0, j] 与 P 的最长公共后缀的长度，ss[m - 1] = m。
std::vector<int> buildSS(const std::string& P) {
    int m = P.size();
    std::vector<int> ss(m, 0);
    if (m == 0) return ss;
    ss[m - 1] = m;
    for (int j = m - 2; j >= 0; j--) {
        int len = 0;
        while (len <= j && P[j - len] == P[m - 1 - len]) len++;
        ss[j] = len;
    }
    return ss;
}

// gs[j]：在 P[j] 处失配、P(j, m) 已经匹配时，GS 策略给出的位移量。
std::vector<int> buildGS(const std::string& P) {
    int m = P.size();
    std::vector<int> ss = buildSS(P);
    std::vector<int> gs(m, m);
    for (int i = 0, j = m - 1; j >= 0; j--) {
        if (ss[j] == j + 1) {
            while (i < m - 1 - j) {
                gs[i++] = m - 1 - j;
            }
        }
    }
    for (int j = 0; j < m - 1; j++) {
        gs[m - ss[j] - 1] = m - j - 1;
    }
    return gs;
}

int matchBM(const std::string& T, const std::string& P, Counter& c) {
    int n = T.size(), m = P.size();
    if (m == 0) return 0;
    std::vector<int> bc = buildBC(P);
    std::vector<int> gs = buildGS(P);
    int i = m - 1, j = m - 1;
    while (j >= 0 && i - j <= n - m) {
        if (c.same(T, i, P, j)) {
            i--;
            j--;
        } else {
            i += m - 1 - std::min(bc[static_cast<unsigned char>(T[i])], j - gs[j]);
            j = m - 1;
        }
    }
    return j < 0 ? i - j : -1;
}

#endif
