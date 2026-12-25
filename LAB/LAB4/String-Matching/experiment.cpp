// 任务 C 的实验程序：补全 C1（字母表大小）、C2（模式串长度与 BM 的两种策略）、C3（近似拷贝）。
//
// 编译：g++ -O2 experiment.cpp -o experiment
// 运行：./experiment > result.csv，再用 plot_charts.py 作图与汇总

#include "construction.h"
#include "matching.h"

#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

using namespace std;

// 只使用坏字符（BC）策略的 BM：失配时右移 max(1, j - bc[T[i]]) 位。
int matchBM_BC(const string& T, const string& P, Counter& c) {
    int n = T.size(), m = P.size();
    if (m == 0) return 0;
    vector<int> bc = buildBC(P);
    int i = m - 1, j = m - 1;
    while (j >= 0 && i - j <= n - m) {
        if (c.same(T, i, P, j)) {
            i--;
            j--;
        } else {
            int shift = max(1, j - bc[static_cast<unsigned char>(T[i])]);
            i = (i - j) + shift + m - 1;
            j = m - 1;
        }
    }
    return j < 0 ? i - j : -1;
}

// 只使用好后缀（GS）策略的 BM：失配时右移 gs[j] 位。
int matchBM_GS(const string& T, const string& P, Counter& c) {
    int n = T.size(), m = P.size();
    if (m == 0) return 0;
    vector<int> gs = buildGS(P);
    int i = m - 1, j = m - 1;
    while (j >= 0 && i - j <= n - m) {
        if (c.same(T, i, P, j)) {
            i--;
            j--;
        } else {
            int shift = gs[j];
            i = (i - j) + shift + m - 1;
            j = m - 1;
        }
    }
    return j < 0 ? i - j : -1;
}

// 返回长度为 len、字符取自前 s 个大写字母的随机串。
string randomString(int s, int len) {
    string str(len, 'A');
    for (int k = 0; k < len; k++) str[k] += rand() % s;
    return str;
}

// 返回由长度为 L 的 A...AB 重复到长度 m 得到的块状模式串。
string blockPattern(int m, int L) {
    string block(L - 1, 'A');
    block += 'B';
    string P;
    while ((int)P.size() < m) P += block;
    return P.substr(0, m);
}

// 返回 q 段用 '#' 连接的文本：每段随机选一个位置将 A<->B 翻转。
string nearCopiesBlock(const string& P, int q) {
    string T;
    int m = P.size();
    T.reserve((size_t)q * (m + 1));
    for (int k = 0; k < q; k++) {
        if (k) T += '#';
        string seg = P;
        int d = rand() % m;
        seg[d] = (seg[d] == 'A') ? 'B' : 'A';
        T += seg;
    }
    return T;
}

// 返回 q 段用 '#' 连接的文本：每段都是把 P[d] 替换为 x 得到的 P'。
string nearCopiesFixed(const Construction& c, int q) {
    string seg = c.P;
    seg[c.d] = c.x;
    string T;
    T.reserve((size_t)q * (seg.size() + 1));
    for (int k = 0; k < q; k++) {
        if (k) T += '#';
        T += seg;
    }
    return T;
}

// 对 (P, T) 运行全部 5 种算法，输出一行 CSV：λ 和五种算法的 ρ = C/n。
// n 为 |T|；中途找到匹配时只扫描了前 pos + m 个字符，取 pos + m。
void report(const char* group, int param, const string& P, const string& T) {
    Counter bf, kmp, bm, bmbc, bmgs;
    int pos = matchBF(T, P, bf);
    int posKMP = matchKMP(T, P, kmp);
    int posBM = matchBM(T, P, bm);
    int posBC = matchBM_BC(T, P, bmbc);
    int posGS = matchBM_GS(T, P, bmgs);
    assert(pos == posKMP && pos == posBM && pos == posBC && pos == posGS);
    double n = pos < 0 ? T.size() : pos + P.size();
    printf("%s,%d,%d,%.0f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\n",
           group, param, (int)P.size(), n,
           (double)bf.equal / bf.total,
           bf.total / n, kmp.total / n, bm.total / n,
           bmbc.total / n, bmgs.total / n);
}

int main() {
    printf("group,param,m,n,lambda,bf,kmp,bm,bm_bc,bm_gs\n");

    // C1：字母表大小 s ∈ {26, 13, 8, 6, 4, 3, 2}，m = 32，|T| = 100000
    const int c1_s[] = {26, 13, 8, 6, 4, 3, 2};
    for (int s : c1_s) {
        for (int run = 1; run <= 5; run++) {
            srand(run);
            string P = randomString(s, 32);
            string T = randomString(s, 100000);
            report("C1", s, P, T);
        }
    }

    // C2：模式串长度与 BM 的两种策略，s ∈ {26, 4}，m ∈ {8, 16, ..., 1024}，|T| = 100000
    const int c2_s[] = {26, 4};
    for (int s : c2_s) {
        for (int m = 8; m <= 1024; m *= 2) {
            for (int run = 1; run <= 5; run++) {
                srand(run);
                string P = randomString(s, m);
                string T = randomString(s, 100000);
                report("C2", s, P, T);
            }
        }
    }

    // C3：近似拷贝，1000 段用 '#' 连接
    // 1) 块状 P：m = 32，L ∈ {4, 8, 16, 32}
    const int c3_L[] = {4, 8, 16, 32};
    for (int L : c3_L) {
        string P = blockPattern(32, L);
        for (int run = 1; run <= 5; run++) {
            srand(run);
            string T = nearCopiesBlock(P, 1000);
            report("C3_block", L, P, T);
        }
    }

    // 2) 任务 B 的两个构造（确定性文本）
    Construction b1 = constructionKMP();
    report("C3_B1", 0, b1.P, nearCopiesFixed(b1, 1000));
    Construction b2 = constructionBM();
    report("C3_B2", 0, b2.P, nearCopiesFixed(b2, 1000));

    return 0;
}
