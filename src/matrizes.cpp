#include "comum.hpp"
void multiplicar_linhas(const int* a, const int* b, int* c, int n, int inicio, int fim) {
    for (int i = inicio; i < fim; ++i) {
        int* linha_c = c + i*n;
        for (int k = 0; k < n; ++k) {
            const int fator = a[i*n+k];
            const int* linha_b = b + k*n;
            for (int j = 0; j < n; ++j) linha_c[j] += fator * linha_b[j];
        }
    }
}
int main(int argc, char** argv) try {
    int p;
    int n = parametros(argc, argv, "ORDEM", 4096, p);
    std::vector<int> a(n*n), b(n*n), c(n*n);
    for (int i = 0; i < n*n; ++i) { a[i] = i % 13 - 6; b[i] = i % 17 - 8; }
    auto inicio = Relogio::now();
    executar(p, [&](int id) {
        multiplicar_linhas(a.data(), b.data(), c.data(), n, n*id/p, n*(id+1)/p);
    });
    double tempo = segundos(inicio);
    int64_t checksum = 0;
    for (int i = 0; i < n*n; ++i) checksum += int64_t(c[i]) * (1 + i % 101);
    resultado(tempo, checksum);
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
