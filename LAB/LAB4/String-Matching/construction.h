#ifndef CONSTRUCTION_H
#define CONSTRUCTION_H

#include <string>

// 一个构造：模式串 P、失配下标 d、替换字符 x。
struct Construction {
    std::string P;
    int d;
    char x;
};

// B1：体现 KMP 特点的构造。
Construction constructionKMP() {
    Construction c;
    c.P = "ABAABABAABAABABAABABAABAABABAABAABABAABABAABAABABAABABA";  // F_10 (|P| = 55)
    c.d = 53;
    c.x = 'C';
    return c;
}

// B2：体现 BM 特点的构造。
Construction constructionBM() {
    Construction c;
    c.P = "ABCDEFGDEFGABC";  // U = ABC, V = DEFGDEFG, P = UVU (|P| = 14)
    c.d = 2;
    c.x = 'H';
    return c;
}

#endif
