#include <stdio.h>
#include <vector>

const int M_max = 500000;
struct Node {
    int lc = -1;
    int rc = -1;
    int p = -1;
    int val = 0;
    int size = 1;
};
std::vector<Node> st(M_max);     //splay tree
int root = -1;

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
                break;
            };
            case 'S': {
                int i, j;
                scanf(" %d %d", &i, &j);
                break;
            };
            case 'R': {
                int r;
                scanf(" %d", &r);
                break;
            };
            case 'F': {
                int i, j;
                scanf(" %d %d", &i, &j);
                break;
            };
        };
    }
}