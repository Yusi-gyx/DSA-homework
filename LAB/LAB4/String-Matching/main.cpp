// 自检与查看工具，不需要修改。
//
// 编译：g++ main.cpp -o lab
// 用法：lab          检查任务 A 的实现和任务 B 的构造
//       lab P        输出 P 的 next、ss、gs、bc 表
//       lab P T      另外输出三种算法在 T 上的匹配位置 pos、比对次数 C、相等次数 S 和轨迹

#include "construction.h"
#include "matching.h"

#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <sstream>
#include <string>
#include <vector>

using namespace std;

int failures = 0;
string running = "the self-check";  // 正在运行的函数和输入，程序崩溃时输出

// 记下接下来要运行的函数和输入。
void track(const char* function, const string& input) {
    running = string(function) + " with " + input;
}

// 程序崩溃（如下标越界）或因死循环被终止时，说明是在哪个函数、哪个输入上发生的。
void onCrash(int) {
    printf("\n  [FAIL] the program stopped while running %s\n", running.c_str());
    printf("         look for out-of-range indices (e.g. next[-1]), tables of the wrong size, or infinite loops\n");
    fflush(stdout);
    exit(1);
}

void mark(bool ok, const char* what) {
    printf("  [%s] %s\n", ok ? " ok " : "FAIL", what);
    if (!ok) failures++;
}

// 返回 "-1 0 1 ..." 形式的表。
string join(const vector<int>& table) {
    ostringstream out;
    for (int k = 0; k < (int)table.size(); k++) out << (k ? " " : "") << table[k];
    return out.str();
}

// 返回 "A=9 B=10" 形式的 bc 表，只列出在 P 中出现的字符。
string bcString(const vector<int>& bc) {
    ostringstream out;
    for (int ch = 0; ch < (int)bc.size(); ch++)
        if (bc[ch] >= 0) out << (out.str().empty() ? "" : " ") << (char)ch << "=" << bc[ch];
    return out.str();
}

// 返回 "pos=4 C=12 S=9" 形式的匹配结果。
string result(int pos, int C, int S) {
    ostringstream out;
    out << "pos=" << pos << " C=" << C << " S=" << S;
    return out.str();
}

void printTables(const string& P) {
    string input = "P=" + P;
    track("buildNext", input);
    printf("next: %s\n", join(buildNext(P)).c_str());
    track("buildSS", input);
    printf("ss  : %s\n", join(buildSS(P)).c_str());
    track("buildGS", input);
    printf("gs  : %s\n", join(buildGS(P)).c_str());
    track("buildBC", input);
    printf("bc  : %s\n", bcString(buildBC(P)).c_str());
}

// 每个对齐位置 i - j 的比对占一行；"i/j" 表示比较 T[i] 与 P[j]，末尾的 x 表示失配。
void printRun(const char* name, const string& T, const string& P, int pos, const Counter& c) {
    printf("%-3s %s", name, result(pos, c.total, c.equal).c_str());
    for (int k = 0; k < (int)c.trace.size(); k++) {
        int i = c.trace[k].first, j = c.trace[k].second;
        if (k == 0 || i - j != c.trace[k - 1].first - c.trace[k - 1].second) printf("\n  @%d:", i - j);
        printf(" %d/%d%s", i, j, T[i] == P[j] ? "" : "x");
    }
    printf("\n");
}

// ---------------------------------------------------------------- 任务 A

// 查询表样例：P 及其 next、bc、ss、gs 表。
struct TableCase {
    const char *P, *next, *bc, *ss, *gs;
};

const TableCase TABLES[] = {
    {"A", "-1", "A=0", "1", "1"},
    {"AB", "-1 0", "A=0 B=1", "0 2", "2 1"},
    {"AAAA", "-1 0 1 2", "A=3", "1 2 3 4", "1 2 3 4"},
    {"ABAB", "-1 0 0 1", "A=2 B=3", "0 2 0 4", "2 2 4 1"},
    {"AAAB", "-1 0 1 2", "A=2 B=3", "0 0 0 4", "4 4 4 1"},
    {"BAAA", "-1 0 0 0", "A=3 B=0", "0 1 2 4", "4 1 2 3"},
    {"ABCABCAB", "-1 0 0 0 1 2 3 4", "A=6 B=7 C=5", "0 2 0 0 5 0 0 8", "3 3 3 6 6 6 8 1"},
    {"ABABACA", "-1 0 0 1 2 3 0", "A=6 B=3 C=5", "1 0 1 0 1 0 7", "6 6 6 6 6 2 1"},
    {"AABAABABAAB", "-1 0 1 0 1 2 3 4 0 1 2", "A=9 B=10", "0 0 3 0 0 5 0 2 0 0 11", "8 8 8 8 8 5 8 8 3 11 1"},
    {"ABCDABD", "-1 0 0 0 0 1 2", "A=4 B=5 C=2 D=6", "0 0 0 1 0 0 7", "7 7 7 7 7 3 1"},
    {"GCAGAGAG", "-1 0 0 0 1 0 1 0", "A=6 C=1 G=7", "1 0 0 2 0 4 0 8", "7 7 7 2 7 4 7 1"},
    {"ANPANMAN", "-1 0 0 0 1 2 0 1", "A=6 M=5 N=7 P=2", "0 2 0 0 2 0 0 8", "6 6 6 6 6 3 8 1"},
    {"ABCDEABC", "-1 0 0 0 0 0 1 2", "A=5 B=6 C=7 D=3 E=4", "0 0 3 0 0 0 0 8", "5 5 5 5 5 8 8 1"},
    {"ABCDEFEABCD", "-1 0 0 0 0 0 0 0 1 2 3", "A=7 B=8 C=9 D=10 E=6 F=5",
     "0 0 0 4 0 0 0 0 0 0 11", "7 7 7 7 7 7 7 11 11 11 1"},
    {"ABAABABAABAAB", "-1 0 0 1 1 2 3 2 3 4 5 6 4", "A=11 B=12", "0 2 0 0 5 0 2 0 0 5 0 0 13",
     "8 8 8 8 8 8 8 3 11 11 6 13 1"},
    {"AAABAAAB", "-1 0 1 2 0 1 2 3", "A=6 B=7", "0 0 0 4 0 0 0 8", "4 4 4 4 8 8 8 1"},
    {"CABAB", "-1 0 0 0 0", "A=3 B=4 C=0", "0 0 2 0 5", "5 5 2 5 1"},
    {"BABBABAB", "-1 0 0 1 1 2 3 2", "A=6 B=7", "1 0 3 1 0 3 0 8", "5 5 5 5 2 7 4 1"},
};

// 匹配样例：P、T、匹配位置，以及 KMP 和 BM 的比对次数 C、相等次数 S。
struct MatchCase {
    const char *P, *T;
    int pos, kmpC, kmpS, bmC, bmS;
};

const MatchCase MATCHES[] = {
    {"A", "A", 0, 1, 1, 1, 1},
    {"A", "BBB", -1, 3, 0, 3, 0},
    {"A", "", -1, 0, 0, 0, 0},
    {"ABCDE", "ABC", -1, 0, 0, 0, 0},
    {"AB", "AB", 0, 2, 2, 2, 2},
    {"ABA", "ABABA", 0, 3, 3, 3, 3},
    {"ABAB", "BBBBABAB", 4, 8, 4, 6, 5},
    {"AB", "BBBBBBBBBB", -1, 9, 0, 10, 5},
    {"ABC", "CBACBABCAB", 5, 9, 4, 6, 3},
    {"ACA", "ACACACBACA", 0, 3, 3, 3, 3},
    {"ABBA", "ABBBABBBABBA", 8, 14, 10, 14, 10},
    {"ABAAB", "ABAAABAABAAB", 4, 11, 9, 10, 8},
    {"AAAA", "AAABAAAABAAAAA", 4, 11, 7, 5, 4},
    {"AAAB", "AAAAAAAAAAAB", 8, 20, 12, 12, 4},
    {"BAAA", "AAAAAAAAAAAA", -1, 9, 0, 12, 9},
    {"AAAAAAAB", "AAAAAAAAAAAAAAAAAAAAB", 13, 34, 21, 21, 8},
    {"BAAAAAAA", "AAAAAAAAAAAAAAAAAAAAAAAA", -1, 17, 0, 24, 21},
    {"ABCABCAB", "ABCABDABCABCABCAB", 6, 16, 13, 11, 10},
    {"ABABACA", "ZZABABABACABABACA", 4, 12, 9, 11, 9},
    {"AABAABABAAB", "AABAABAABAABABAABABAAB", 6, 19, 17, 18, 16},
    {"ABCDABD", "ABCXABCDABXABCDABCDABDE", 15, 26, 20, 10, 7},
    {"GCAGAGAG", "GCATCGCAGAGAGTATACAGTACG", 5, 14, 11, 12, 10},
    {"ANPANMAN", "ANPANMAPANPANMANMAN", 8, 18, 15, 12, 10},
    {"ABCDEABC", "ABCDEABDABCDEABC", 8, 18, 15, 10, 8},
    {"ABCDEFEABCD", "ABCGEFEABCD#ABCDEFEABCD", 12, 25, 18, 20, 18},
    {"ABCDEFEABCD", "ABCGEFEABCD#ABCGEFEABCD#ABCGEFEABCD", -1, 32, 17, 26, 21},
    {"ABAABABAABAAB", "ABAABABAABACBABAABABAABAAB", 13, 30, 24, 15, 14},
    {"ABAABABAABAAB", "ABAABABAABACB", -1, 12, 11, 2, 1},
    {"AAABAAAB", "AABBAAAB#AAABAABB#AAABAAAB", 18, 32, 20, 23, 18},
    {"CABAB", "ABABABABCBABAB", -1, 11, 1, 11, 7},
    {"BABBABAB", "BABBABBABBABABBABAB", 6, 16, 14, 18, 14},
    {"ABACAB", "CABACABBABACABA", 1, 7, 6, 7, 6},
};

// 较长的样例由下面几个函数生成，各平台结果相同。四张表太长，只比较校验和。

unsigned int seed;

// 返回 [0, k) 中的伪随机整数。
int randomInt(int k) {
    seed = seed * 1103515245u + 12345u;
    return (seed >> 16) % k;
}

// 返回长度为 len、字母取自前 s 个大写字母的随机串。
string randomString(int s, int len) {
    string str(len, 'A');
    for (int k = 0; k < len; k++) str[k] += randomInt(s);
    return str;
}

// 返回 Zimin 串：Z1 = A，Zk = Z(k-1) + 第 k 个字母 + Z(k-1)，长度为 2^k - 1。
string zimin(int k) {
    string z;
    for (int t = 0; t < k; t++) z = z + char('A' + t) + z;
    return z;
}

// 返回把 piece 重复到长度为 len 的串。
string repeat(const string& piece, int len) {
    string str;
    while ((int)str.size() < len) str += piece;
    return str.substr(0, len);
}

// 返回 q 段用 # 连接的文本，每段由 P 随机改动一个字符得到（A 改成 B，其他字母改成 A）。
string nearCopies(const string& P, int q) {
    string T;
    for (int k = 0; k < q; k++) {
        string seg = P;
        int d = randomInt(P.size());
        seg[d] = seg[d] == 'A' ? 'B' : 'A';
        T += (k ? "#" : "") + seg;
    }
    return T;
}

// 生成第 k 个较长的样例，返回它的说明。
string makeLarge(int k, string& P, string& T) {
    seed = k + 1;
    switch (k) {
    case 0:
        P = zimin(8);
        T = nearCopies(P, 10) + "#" + P;
        return "P = Zimin string Z8 (m = 255), T = 10 near copies of P, then P";
    case 1:
        P = zimin(7);
        T = zimin(12).substr(1);
        return "P = Zimin string Z7 (m = 127), T = Zimin string Z12 without its first letter";
    case 2:
        P = string(299, 'A') + "B";
        T = nearCopies(P, 10) + "#" + P;
        return "P = A...AB (m = 300), T = 10 near copies of P, then P";
    case 3:
        P = "B" + string(299, 'A');
        T = string(5000, 'A') + P;
        return "P = BA...A (m = 300), T = 5000 A's, then P";
    case 4:
        P = randomString(26, 256);
        T = randomString(26, 10000);
        T.replace(9000, P.size(), P);
        return "P = random string over 26 letters (m = 256), T = random string (n = 10000) with P at 9000";
    case 5:
        P = randomString(4, 300);
        T = randomString(4, 10000);
        return "P = random string over 4 letters (m = 300), T = random string (n = 10000)";
    case 6:
        P = randomString(2, 16);
        T = randomString(2, 10000);
        return "P = random string over 2 letters (m = 16), T = random string (n = 10000)";
    case 7:
        P = repeat("AAAAAAAB", 256);
        T = nearCopies(P, 10);
        return "P = (AAAAAAAB)^32 (m = 256), T = 10 near copies of P";
    case 8:
        P = repeat("AB", 201);
        T = repeat("AB", 150) + "C" + repeat("AB", 300);
        return "P = (AB)^100 A (m = 201), T = (AB)^75 C (AB)^150";
    case 9:
        P = randomString(3, 300);
        T = P;
        return "P = random string over 3 letters (m = 300), T = P";
    case 10:
        P = randomString(3, 300);
        T = P;
        T[299] = T[299] == 'A' ? 'B' : 'A';
        return "P = random string over 3 letters (m = 300), T = P with its last letter changed";
    case 11:
        P = repeat("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 130);
        T = nearCopies(P, 20);
        return "P = (A...Z)^5 (m = 130), T = 20 near copies of P";
    default:
        P = repeat(randomString(4, 37), 296);
        T = nearCopies(P, 10);
        return "P = a random string of length 37 over 4 letters, repeated to m = 296, T = 10 near copies of P";
    }
}

// 较长样例的期望结果：匹配位置，KMP 和 BM 的比对次数 C、相等次数 S，以及 next、bc、ss、gs 表的校验和。
struct LargeCase {
    int pos, kmpC, kmpS, bmC, bmS;
    unsigned int next, bc, ss, gs;
};

const LargeCase LARGE[] = {
    {2560, 3029, 2755, 1854, 1837, 1191898497u, 1990453205u, 1941298242u, 381939719u},
    {127, 275, 247, 128, 127, 2104524161u, 475277269u, 739865090u, 282029319u},
    {3010, 6290, 3280, 1306, 1286, 2703816534u, 3539684927u, 2046604972u, 4094627157u},
    {5000, 5300, 300, 5200, 5183, 1333406753u, 2711516107u, 1579635223u, 790646122u},
    {9000, 9563, 578, 654, 270, 2260094945u, 2204663216u, 825149953u, 903086113u},
    {-1, 12154, 3155, 1875, 573, 3339738532u, 2603705985u, 1368638290u, 4036873382u},
    {-1, 14022, 5492, 6316, 3513, 4150785949u, 2312230497u, 664836110u, 3343843923u},
    {-1, 2838, 2477, 1409, 1385, 2327434240u, 2073387967u, 4268863616u, 2499043073u},
    {151, 427, 351, 254, 252, 599412932u, 2913407809u, 2968263515u, 2521622659u},
    {0, 300, 300, 300, 300, 43748779u, 64595695u, 3932379241u, 2161597304u},
    {-1, 300, 299, 1, 0, 2548168412u, 3240380264u, 3575170696u, 2610790976u},
    {-1, 2658, 2311, 982, 938, 641710165u, 1421159795u, 1392736198u, 3647056255u},
    {-1, 3011, 2762, 1184, 1162, 3811680519u, 2870191174u, 672029204u, 194159344u},
};

// 返回表的校验和。
unsigned int checksum(const vector<int>& table) {
    unsigned int h = 0;
    for (int k = 0; k < (int)table.size(); k++) h = h * 31 + (unsigned int)(table[k] + 2);
    return h;
}

// 返回 "checksum 123" 形式的字符串。
string checksumString(unsigned int h) {
    ostringstream out;
    out << "checksum " << h;
    return out.str();
}

// 统计一项检查的通过数，并记录第一个出错的样例。
struct Tally {
    int passed, total;
    string firstFailure;

    Tally() : passed(0), total(0) {}

    void add(const string& got, const string& want, const string& input) {
        total++;
        if (got == want) passed++;
        else if (firstFailure.empty())
            firstFailure = input + "\n           expected " + want + "\n           got      " + got;
    }

    void print(const char* name) {
        printf("  [%s] %-8s %d/%d\n", passed == total ? " ok " : "FAIL", name, passed, total);
        if (passed < total) {
            printf("         %s\n", firstFailure.c_str());
            failures++;
        }
    }
};

void checkMatching() {
    Tally next, bc, ss, gs, kmp, bm;
    for (int k = 0; k < (int)(sizeof(TABLES) / sizeof(TABLES[0])); k++) {
        const TableCase& t = TABLES[k];
        string input = string("P=") + t.P;
        track("buildNext", input);
        next.add(join(buildNext(t.P)), t.next, input);
        track("buildBC", input);
        bc.add(bcString(buildBC(t.P)), t.bc, input);
        track("buildSS", input);
        ss.add(join(buildSS(t.P)), t.ss, input);
        track("buildGS", input);
        gs.add(join(buildGS(t.P)), t.gs, input);
    }
    for (int k = 0; k < (int)(sizeof(MATCHES) / sizeof(MATCHES[0])); k++) {
        const MatchCase& s = MATCHES[k];
        string input = string("P=") + s.P + " T=" + s.T;
        Counter c1, c2;
        track("matchKMP", input);
        int p1 = matchKMP(s.T, s.P, c1);
        track("matchBM", input);
        int p2 = matchBM(s.T, s.P, c2);
        kmp.add(result(p1, c1.total, c1.equal), result(s.pos, s.kmpC, s.kmpS), input);
        bm.add(result(p2, c2.total, c2.equal), result(s.pos, s.bmC, s.bmS), input);
    }
    for (int k = 0; k < (int)(sizeof(LARGE) / sizeof(LARGE[0])); k++) {
        const LargeCase& s = LARGE[k];
        string P, T;
        string input = "large case: " + makeLarge(k, P, T);
        track("buildNext", input);
        next.add(checksumString(checksum(buildNext(P))), checksumString(s.next), input);
        track("buildBC", input);
        bc.add(checksumString(checksum(buildBC(P))), checksumString(s.bc), input);
        track("buildSS", input);
        ss.add(checksumString(checksum(buildSS(P))), checksumString(s.ss), input);
        track("buildGS", input);
        gs.add(checksumString(checksum(buildGS(P))), checksumString(s.gs), input);
        Counter c1, c2;
        track("matchKMP", input);
        int p1 = matchKMP(T, P, c1);
        track("matchBM", input);
        int p2 = matchBM(T, P, c2);
        kmp.add(result(p1, c1.total, c1.equal), result(s.pos, s.kmpC, s.kmpS), input);
        bm.add(result(p2, c2.total, c2.equal), result(s.pos, s.bmC, s.bmS), input);
    }
    printf("task A:\n");
    next.print("A1 next");
    kmp.print("A1 KMP");
    bc.print("A2 bc");
    ss.print("A2 ss");
    gs.print("A2 gs");
    bm.print("A2 BM");
}

// ---------------------------------------------------------------- 任务 B

// 返回 P 中不同字母的个数，并把出现最多的字母的出现次数存入 most。
int letters(const string& P, int& most) {
    int count[128] = {0}, n = 0;
    most = 0;
    for (int k = 0; k < (int)P.size(); k++) {
        int ch = P[k];
        if (count[ch]++ == 0) n++;
        most = max(most, count[ch]);
    }
    return n;
}

// 输出观察构造的命令。文本为 P' + P，其中 P' 是把 P[d] 换成 x 得到的串。
void suggest(const Construction& c) {
    string T = c.P;
    T[c.d] = c.x;
    printf("  to see the trace: lab %s %s%s\n", c.P.c_str(), T.c_str(), c.P.c_str());
}

// 检查构造已经填写、d 在范围内，并取得任务 A 的查询表。任一项不满足时输出原因并返回 false。
bool prepare(const char* name, const Construction& c, vector<int>& next, vector<int>& gs) {
    int m = c.P.size();
    printf("%s: P=%s d=%d x=%c\n", name, c.P.c_str(), c.d, c.x);
    if (m == 0) {
        mark(false, "not filled in yet (P is empty)");
        return false;
    }
    if (c.d < 0 || c.d >= m) {
        mark(false, "d must satisfy 0 <= d < |P|");
        return false;
    }
    track("buildNext", string("the P of ") + name);
    next = buildNext(c.P);
    track("buildGS", string("the P of ") + name);
    gs = buildGS(c.P);
    if ((int)next.size() != m || (int)gs.size() != m) {
        mark(false, "needs buildNext and buildGS from task A");
        return false;
    }
    return true;
}

void checkB1(const Construction& c) {
    const string& P = c.P;
    int m = P.size(), d = c.d, most;
    vector<int> next, gs;
    if (!prepare("B1", c, next, gs)) return;

    int k = letters(P, most);
    bool shortPeriod = false;
    for (int b = 1; b <= 8 && b < m; b++)
        if (P.compare(b, m - b, P, 0, m - b) == 0) shortPeriod = true;
    mark(m == 55, "m = 55");
    mark(P.find_first_not_of("ABCDE") == string::npos && 2 <= k && k <= 4, "P uses 2 to 4 letters of A-E");
    mark(string("ABCDE").find(c.x) != string::npos && P.find(c.x) == string::npos, "x is a letter of A-E not in P");
    mark(most <= 37, "no letter occurs more than 37 times");
    mark(!shortPeriod, "P has no period <= 8");
    mark(27 <= d && next[d] >= 18, "d >= 27, next[d] >= 18");

    int positive = 0;
    printf("         next chain from d:");
    for (int t = d; t >= 0; t = next[t]) {
        printf(" %d", t);
        if (t > 0) positive++;
        if (next[t] >= t) break;  // next 表有误时避免死循环
    }
    printf("\n");
    mark(positive >= 7, "at least 7 positive indices in the chain");
    suggest(c);
}

void checkB2(const Construction& c) {
    const string& P = c.P;
    int m = P.size(), d = c.d, most;
    vector<int> next, gs;
    if (!prepare("B2", c, next, gs)) return;

    int k = letters(P, most);
    bool run4 = false;
    for (int j = 3; j < m; j++)
        if (P[j] == P[j - 1] && P[j] == P[j - 2] && P[j] == P[j - 3]) run4 = true;
    mark(13 <= m && m <= 21, "13 <= m <= 21");
    mark(P.find_first_not_of("ABCDEFGH") == string::npos && k == 7, "P uses exactly 7 letters of A-H");
    mark(string("ABCDEFGH").find(c.x) != string::npos && P.find(c.x) == string::npos, "x is the letter of A-H not in P");
    mark(most <= (m + 2) / 3 && !run4, "no letter occurs more than ceil(m/3) times, or 4 times in a row");
    mark(1 <= d && d <= m / 3 && next[d] <= 1, "1 <= d <= floor(m/3), next[d] <= 1");
    printf("         shifts at P[d]: KMP d - next[d] = %d, BC d + 1 = %d, GS gs[d] = %d\n",
           d - next[d], d + 1, gs[d]);
    mark((m + 1) / 2 <= gs[d] && gs[d] < m && gs[d] > d + 1, "ceil(m/2) <= gs[d] < m, gs[d] > d + 1");
    suggest(c);
}

int main(int argc, char* argv[]) {
    signal(SIGSEGV, onCrash);
    signal(SIGFPE, onCrash);
    signal(SIGABRT, onCrash);
    if (argc == 1) {
        checkMatching();
        printf("task B:\n");
        checkB1(constructionKMP());
        checkB2(constructionBM());
        if (failures) printf("%d check(s) failed\n", failures);
        else printf("all checks passed\n");
        return 0;
    }
    string P = argv[1];
    if (P.empty()) {
        printf("P must not be empty\n");
        return 0;
    }
    printTables(P);
    if (argc > 2) {
        string T = argv[2], input = "P=" + P + " T=" + T;
        Counter bf, kmp, bm;
        track("matchBF", input);
        printRun("BF", T, P, matchBF(T, P, bf), bf);
        track("matchKMP", input);
        printRun("KMP", T, P, matchKMP(T, P, kmp), kmp);
        track("matchBM", input);
        printRun("BM", T, P, matchBM(T, P, bm), bm);
    }
    return 0;
}
