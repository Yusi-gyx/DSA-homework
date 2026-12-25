#include <cstdio>

const int MAXN = 1000005;

struct Process {
    int pid;
    int prio;
    int create;
    int rem;
};

// 大根堆比较：优先级高者优先；相同则创建时间小者优先；仍相同则进程号小者优先
inline bool higher(const Process& a, const Process& b) {
    if (a.prio != b.prio) return a.prio > b.prio;
    if (a.create != b.create) return a.create < b.create;
    return a.pid < b.pid;
}

// 1-indexed 完全二叉大根堆
Process heap[MAXN];
int heapSize = 0;

inline void push(const Process& x) {
    int i = ++heapSize;
    while (i > 1) {
        int parent = i >> 1;
        if (!higher(x, heap[parent])) break;
        heap[i] = heap[parent];
        i = parent;
    }
    heap[i] = x;
}

inline void pop() {
    Process x = heap[heapSize--];
    if (heapSize == 0) return;
    int i = 1;
    int half = heapSize >> 1;
    while (i <= half) {
        int child = i << 1;
        if (child < heapSize && higher(heap[child + 1], heap[child])) {
            ++child;
        }
        if (!higher(heap[child], x)) break;
        heap[i] = heap[child];
        i = child;
    }
    heap[i] = x;
}

namespace FastIO {
    const int BUF_SIZE = 1 << 20;
    char inBuf[BUF_SIZE];
    int inPos = 0, inLen = 0;

    inline char nextChar() {
        if (inPos == inLen) {
            inLen = static_cast<int>(fread(inBuf, 1, BUF_SIZE, stdin));
            inPos = 0;
            if (inLen == 0) return '\0';
        }
        return inBuf[inPos++];
    }

    inline bool readInt(int& x) {
        char c = nextChar();
        while (c != '\0' && (c < '0' || c > '9') && c != '-') {
            c = nextChar();
        }
        if (c == '\0') return false;
        bool neg = false;
        if (c == '-') {
            neg = true;
            c = nextChar();
        }
        unsigned int val = 0;
        while (c >= '0' && c <= '9') {
            val = val * 10u + static_cast<unsigned int>(c - '0');
            c = nextChar();
        }
        x = neg ? static_cast<int>(0u - val) : static_cast<int>(val);
        return true;
    }

    char outBuf[BUF_SIZE];
    int outPos = 0;

    inline void flush() {
        if (outPos > 0) {
            fwrite(outBuf, 1, outPos, stdout);
            outPos = 0;
        }
    }

    inline void pushChar(char c) {
        if (outPos == BUF_SIZE) flush();
        outBuf[outPos++] = c;
    }

    inline void writeLong(long long x) {
        if (x == 0) {
            pushChar('0');
            return;
        }
        unsigned long long u;
        if (x < 0) {
            pushChar('-');
            u = 0ULL - static_cast<unsigned long long>(x);
        } else {
            u = static_cast<unsigned long long>(x);
        }
        char tmp[24];
        int len = 0;
        while (u > 0) {
            tmp[len++] = static_cast<char>('0' + (u % 10));
            u /= 10;
        }
        while (len > 0) {
            pushChar(tmp[--len]);
        }
    }

    inline void writePair(int pid, long long finishTime) {
        writeLong(pid);
        pushChar(' ');
        writeLong(finishTime);
        pushChar('\n');
    }
}

int main() {
    int n = 0;
    if (!FastIO::readInt(n)) return 0;

    long long cur_t = 0;
    for (int i = 0; i < n; ++i) {
        Process p;
        FastIO::readInt(p.pid);
        FastIO::readInt(p.prio);
        FastIO::readInt(p.create);
        FastIO::readInt(p.rem);

        // 推进时间，处理新进程到来前正在执行和可继续执行的进程
        while (heapSize > 0 && cur_t < p.create) {
            Process& top = heap[1];
            long long dt = static_cast<long long>(p.create) - cur_t;
            if (top.rem <= dt) {
                cur_t += top.rem;
                FastIO::writePair(top.pid, cur_t);
                pop();
            } else {
                top.rem = static_cast<int>(top.rem - dt);
                cur_t = p.create;
            }
        }

        // 若堆提前为空（存在空闲期），将时钟对齐到新进程创建时间
        cur_t = p.create;
        push(p);
    }

    // 所有进程均已到达，按优先级依次执行完毕
    while (heapSize > 0) {
        Process top = heap[1];
        pop();
        cur_t += top.rem;
        FastIO::writePair(top.pid, cur_t);
    }

    FastIO::flush();
    return 0;
}
