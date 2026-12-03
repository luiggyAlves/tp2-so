#include "comum.hpp"

// Cada célula C[i,j] acumula A[i,k] * B[k,j] para todos os valores de k.
// Esta chamada calcula apenas as linhas de inicio até fim-1. A e B são
// compartilhadas para leitura, e cada linha de C tem um único responsável.
void multiplicar_linhas(const int* a, const int* b, int* c, int n, int inicio, int fim) {
    for (int i = inicio; i < fim; ++i) {
        // As matrizes estão em vetores contíguos, linha após linha. O elemento
        // (i,j) ocupa a posição i*n+j. Somar i*n ao ponteiro c localiza o início
        // da linha de saída, que pode então ser acessada como linha_c[j].
        int* linha_c = c + i*n;
        for (int k = 0; k < n; ++k) {
            // Com i e k fixos, o mesmo valor de A contribui para toda a linha de C.
            // O laço em j lê posições vizinhas de B e atualiza posições vizinhas de C,
            // favorecendo o aproveitamento das linhas de cache.
            const int fator = a[i*n+k];
            const int* linha_b = b + k*n;
            for (int j = 0; j < n; ++j) linha_c[j] += fator * linha_b[j];
        }
    }
}

// A soma ponderada resume a saída para comparar as versões. Os pesos de
// 1 a 101 variam com a posição, o que ajuda a detectar trocas de células.
// A conversão para 64 bits ocorre antes da multiplicação pelo peso.
int64_t soma_verificacao(const std::vector<int>& matriz) {
    int64_t soma = 0;
    for (size_t i = 0; i < matriz.size(); ++i)
        soma += int64_t(matriz[i]) * (1 + int(i % 101));
    return soma;
}

int main(int argc, char** argv) try {
    // n é a ordem da matriz quadrada. parametros também define p, que vale 1
    // no sequencial e vem da linha de comando no paralelo.
    int p;
    int n = parametros(argc, argv, "ORDEM", 4096, p);
    // Cada matriz tem n*n células. A e B recebem padrões reproduzíveis e C
    // começa zerada, pois o laço interno acumula os produtos com +=.
    std::vector<int> a(n*n), b(n*n), c(n*n);
    for (int i = 0; i < n*n; ++i) { a[i] = i % 13 - 6; b[i] = i % 17 - 8; }
    auto inicio = Relogio::now();
    // O trabalhador id recebe o intervalo de linhas [n*id/p, n*(id+1)/p).
    // Esses limites incluem todas as linhas mesmo quando n não é múltiplo
    // de p. data() fornece o endereço dos elementos, sem copiar as matrizes.
    executar(p, [&](int id) {
        multiplicar_linhas(a.data(), b.data(), c.data(), n, n*id/p, n*(id+1)/p);
    });
    // executar já aguardou todos os trabalhadores. Guardar o tempo agora
    // mantém a soma de verificação fora do tempo atribuído à multiplicação.
    double tempo = milissegundos(inicio);
    resultado(tempo, soma_verificacao(c));
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
