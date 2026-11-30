#include "comum.hpp"
int main(int argc, char** argv) try {
    int p;
    int n = parametros(argc, argv, "ELEMENTOS", 50000000, p);
    std::vector<int> a(n), b(n);
    for (int i = 0; i < n; ++i) { a[i] = i % 31 - 15; b[i] = i % 23 - 11; }
    std::vector<int64_t> parcelas(p);
    auto inicio = Relogio::now();
    executar(p, [&](int id) {
        int fim = int64_t(n) * (id + 1) / p;
        int64_t soma = 0;
        for (int i = int64_t(n) * id / p; i < fim; ++i) soma += a[i] * b[i];
        parcelas[id] = soma;
    });
    int64_t soma = 0;
    for (auto x : parcelas) soma += x;
    resultado(segundos(inicio), soma);
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
