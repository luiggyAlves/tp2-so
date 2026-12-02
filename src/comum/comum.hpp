#pragma once
#include <pthread.h>
#include <algorithm>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <system_error>
#include <vector>

using Relogio = std::chrono::steady_clock;
inline double milissegundos(Relogio::time_point inicio) {
    return std::chrono::duration<double, std::milli>(Relogio::now() - inicio).count();
}
inline int inteiro(const std::string& s, int minimo, int maximo) {
    int n = 0;
    auto fim = s.data() + s.size();
    auto r = std::from_chars(s.data(), fim, n);
    if (r.ec != std::errc{} || r.ptr != fim || n < minimo || n > maximo)
        throw std::invalid_argument("Valor fora do intervalo [" + std::to_string(minimo) +
                                    ", " + std::to_string(maximo) + "]: " + s);
    return n;
}
template<class F> void executar(int quantidade, F tarefa) {
#if PARALELO
    struct Contexto { int id; F* tarefa; };
    std::vector<Contexto> contextos(quantidade);
    std::vector<pthread_t> threads(quantidade);
    int criadas = 0;
    int erro = 0;
    for (; criadas < quantidade; ++criadas) {
        contextos[criadas] = {criadas, &tarefa};
        erro = pthread_create(&threads[criadas], nullptr, [](void* p) -> void* {
            auto& c = *static_cast<Contexto*>(p);
            (*c.tarefa)(c.id);
            return nullptr;
        }, &contextos[criadas]);
        if (erro) break;
    }
    for (int i = 0; i < criadas; ++i) pthread_join(threads[i], nullptr);
    if (erro) throw std::system_error(erro, std::generic_category(), "pthread_create");
#else
    (void)quantidade;
    tarefa(0);
#endif
}
inline int parametros(int argc, char** argv, const char* unidade, int limite, int& threads) {
    if (argc != 2 + PARALELO)
        throw std::invalid_argument(std::string("Uso: ") + argv[0] + " " + unidade +
                                    (PARALELO ? " THREADS" : ""));
    threads = PARALELO ? inteiro(argv[2], 1, 256) : 1;
    return inteiro(argv[1], 1, limite);
}
inline void resultado(double tempo, int64_t valor) {
    std::cout << std::setprecision(10) << "milissegundos=" << tempo << " resultado=" << valor << '\n';
}
