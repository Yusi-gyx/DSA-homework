CXX      := g++
CXXFLAGS := -O2 -std=c++17 -Wall -Wextra
BUILD    := build

HEADERS  := src/set_interface.h src/bst_base.h src/avl_set.h src/rb_set.h \
            src/splay_set.h src/skiplist_set.h src/stl_set.h

.PHONY: all test clean

all: $(BUILD)/set_bench $(BUILD)/set_count $(BUILD)/stress_test $(BUILD)/gen_data

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/set_bench: src/main.cpp $(HEADERS) | $(BUILD)
	$(CXX) $(CXXFLAGS) src/main.cpp -o $@

$(BUILD)/set_count: src/main.cpp $(HEADERS) | $(BUILD)
	$(CXX) $(CXXFLAGS) -DCOUNT_VISITS src/main.cpp -o $@

$(BUILD)/stress_test: tests/stress_test.cpp $(HEADERS) | $(BUILD)
	$(CXX) $(CXXFLAGS) -Isrc -DCOUNT_VISITS tests/stress_test.cpp -o $@

$(BUILD)/gen_data: scripts/gen_data.cpp | $(BUILD)
	$(CXX) $(CXXFLAGS) scripts/gen_data.cpp -o $@

test: all
	./$(BUILD)/stress_test
	@for impl in avl rb splay skiplist stl; do \
		./$(BUILD)/set_bench --impl $$impl < data/sample.in | diff -u data/sample.ans - && \
		echo "[PASS] Sample input verified for $$impl"; \
	done

clean:
	rm -rf $(BUILD)
