#ifndef STL_SET_H
#define STL_SET_H

#include "set_interface.h"
#include <set>

class STLSet {
private:
    std::set<int> set_;
    PerfStats stats_;

public:
    void insert(int key) {
        set_.insert(key);
    }

    void erase(int key) {
        set_.erase(key);
    }

    int lower_bound(int key) {
        auto it = set_.lower_bound(key);
        return (it == set_.end()) ? -1 : *it;
    }

    const PerfStats& stats() const { return stats_; }
    void reset_stats() { stats_.reset(); }
};

#endif // STL_SET_H
