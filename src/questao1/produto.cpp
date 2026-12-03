#include "comum.hpp"

// O produto escalar associa elementos de mesmo índice. Por exemplo, [2, 3]
// e [4, 5] produzem 2*4 + 3*5 = 23. A função calcula essa soma por partes.
int64_t produto_escalar(const std::vector<int>& a, const std::vector<int>& b,
                        int trabalhadores, std::vector<int64_t>& parcelas) {
    const int64_t n = a.size();
    // executar chama esta função diretamente no sequencial ou cria uma pthread
    // por trabalhador no paralelo. O id identifica qual parte cabe a cada um.
    // A captura [&] permite acessar os vetores originais sem copiá-los.
    executar(trabalhadores, [&](int id) {
        // O intervalo inclui inicio e exclui fim. O fim de um trabalhador coincide
        // com o início do próximo. Com n=10 e três trabalhadores, os intervalos
        // são [0,3), [3,6) e [6,10), cobrindo até a sobra da divisão inteira.
        const int inicio = n * id / trabalhadores;
        const int fim = n * (id + 1) / trabalhadores;
        // Cada chamada tem um acumulador local de 64 bits. Os trabalhadores leem
        // os vetores compartilhados e só escrevem em parcelas[id] ao terminar.
        // Assim, nenhuma atualização da soma precisa disputar uma trava.
        int64_t soma = 0;
        for (int i = inicio; i < fim; ++i) soma += a[i] * b[i];
        parcelas[id] = soma;
    });
    // Ao retornar de executar, todos os trabalhadores terminaram (pthread_join
    // na versão paralela). A redução combina as parcelas em um único valor.
    int64_t total = 0;
    for (auto parcela : parcelas) total += parcela;
    return total;
}

int main(int argc, char** argv) try {
    // parametros valida o número de elementos e preenche p com a quantidade
    // de trabalhadores. No sequencial, p vale 1.
    int p;
    int n = parametros(argc, argv, "ELEMENTOS", 50000000, p);
    std::vector<int> a(n), b(n);
    // Os restos das divisões geram valores periódicos, inclusive negativos.
    // Isso garante entradas idênticas nas execuções de um mesmo tamanho.
    for (int i = 0; i < n; ++i) { a[i] = i % 31 - 15; b[i] = i % 23 - 11; }
    std::vector<int64_t> parcelas(p);
    // A medição começa com os vetores já preparados. Ela inclui os produtos,
    // a redução e, na versão paralela, a criação e a junção dos trabalhadores.
    auto inicio = Relogio::now();
    const auto soma = produto_escalar(a, b, p, parcelas);
    resultado(milissegundos(inicio), soma);
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
