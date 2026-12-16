#ifndef SET_INTERFACE_H
#define SET_INTERFACE_H

#include <cstdint>

struct PerfStats {
    uint64_t locate_visits = 0;
    uint64_t rebalance_visits = 0;

    uint64_t total_visits() const { return locate_visits + rebalance_visits; }

    void reset() {
        locate_visits = 0;
        rebalance_visits = 0;
    }
};

#ifdef COUNT_VISITS
#define INC_LOCATE(n) (this->stats_.locate_visits += static_cast<uint64_t>(n))
#define INC_REBALANCE(n) (this->stats_.rebalance_visits += static_cast<uint64_t>(n))
#else
#define INC_LOCATE(n) ((void)0)
#define INC_REBALANCE(n) ((void)0)
#endif

#endif // SET_INTERFACE_H
