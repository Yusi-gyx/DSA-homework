#include <cstdio>
#include <cstring>

const int MAXN = 1000005;     //串的最大长度

char T[MAXN], P[MAXN];
int nxt[MAXN];    //next表

void reverseStr(char* s, int len) {     //翻转串
    for (int l = 0, r = len - 1; l < r; ++l, --r) {
        char tmp = s[l];
        s[l] = s[r];
        s[r] = tmp;
    }
}

void buildNext(const char* p, int m) {
    nxt[0] = 0;
    for (int i = 1, j = 0; i < m; ++i) {
        while (j > 0 && p[i] != p[j]) j = nxt[j - 1];
        if (p[i] == p[j]) ++j;
        nxt[i] = j;
    }
}

int main() {
    if (scanf("%1000000s%1000000s", T, P) != 2) return 0;
    int n = static_cast<int>(strlen(T));
    int m = static_cast<int>(strlen(P));

    long long ans = n - 1;

    // 1. 正向无重叠KMP：减去每个正向贪心匹配的右端点r_t
    buildNext(P, m);
    for (int i = 0, j = 0; i < n; ++i) {
        while (j > 0 && T[i] != P[j]) j = nxt[j - 1];
        if (T[i] == P[j]) ++j;
        if (j == m) {
            ans -= i;
            j = 0;
        }
    }

    // 2. 反转后无重叠KMP：加上映射回原串的左端点l'_t = n - 1 - i
    reverseStr(T, n);
    reverseStr(P, m);
    buildNext(P, m);
    for (int i = 0, j = 0; i < n; ++i) {
        while (j > 0 && T[i] != P[j]) j = nxt[j - 1];
        if (T[i] == P[j]) ++j;
        if (j == m) {
            ans += (n - 1 - i);
            j = 0;
        }
    }

    printf("%lld\n", ans);
    return 0;
}
