CXXFLAGS = -O3 -std=c++17 -Wall -Wextra -Wpedantic -pthread
vpath %.cpp src/questao1 src/questao2 src/questao3

all: questao1 questao2 questao3
questao1: bin/produto_seq bin/produto_par
questao2: bin/matrizes_seq bin/matrizes_par
questao3: bin/crawler_seq bin/crawler_par

bin/%_seq: %.cpp src/comum/comum.hpp Makefile
	@mkdir -p bin
	$(CXX) $(CXXFLAGS) -Isrc/comum -DPARALELO=0 $< -o $@
bin/%_par: %.cpp src/comum/comum.hpp Makefile
	@mkdir -p bin
	$(CXX) $(CXXFLAGS) -Isrc/comum -DPARALELO=1 $< -o $@
.PHONY: all questao1 questao2 questao3
