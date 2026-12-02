#include "comum.hpp"

int64_t produto_escalar(const std::vector<int>& a, const std::vector<int>& b,
                        int trabalhadores, std::vector<int64_t>& parcelas) {
    const int64_t n = a.size();
    executar(trabalhadores, [&](int id) {
        const int inicio = n * id / trabalhadores;
        const int fim = n * (id + 1) / trabalhadores;
        int64_t soma = 0;
        for (int i = inicio; i < fim; ++i) soma += a[i] * b[i];
        parcelas[id] = soma;
    });
    int64_t total = 0;
    for (auto parcela : parcelas) total += parcela;
    return total;
}

int main(int argc, char** argv) try {
    int p;
    int n = parametros(argc, argv, "ELEMENTOS", 50000000, p);
    std::vector<int> a(n), b(n);
    for (int i = 0; i < n; ++i) { a[i] = i % 31 - 15; b[i] = i % 23 - 11; }
    std::vector<int64_t> parcelas(p);
    auto inicio = Relogio::now();
    const auto soma = produto_escalar(a, b, p, parcelas);
    resultado(milissegundos(inicio), soma);
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
