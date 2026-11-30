CXXFLAGS = -O3 -std=c++17 -Wall -Wextra -Wpedantic -pthread
APPS = produto matrizes crawler
BIN = $(addprefix bin/,$(addsuffix _seq,$(APPS)) $(addsuffix _par,$(APPS)))
all: $(BIN)
bin/%_seq: src/%.cpp src/comum.hpp
	@mkdir -p bin
	$(CXX) $(CXXFLAGS) -DPARALELO=0 $< -o $@
bin/%_par: src/%.cpp src/comum.hpp
	@mkdir -p bin
	$(CXX) $(CXXFLAGS) -DPARALELO=1 $< -o $@
.PHONY: all
