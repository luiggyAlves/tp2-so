#include "comum.hpp"
#include <array>
#include <atomic>
#include <mutex>
#include <thread>

// Site simulado: árvore binária com links de retorno e links repetidos.
std::vector<std::string> site(int n) {
    std::vector<std::string> paginas(n);
    for (int i = 0; i < n; ++i) {
        paginas[i] = "<html><body>";
        // Os índices 2*i+1 e 2*i+2 são os filhos da página i. O link para 0
        // cria um retorno à raiz e repetir o primeiro filho testa a detecção de
        // duplicatas. O teste destino < n exclui filhos que não existem.
        for (int destino : {2*i+1, 2*i+2, 0, 2*i+1})
            if (destino < n)
                paginas[i] += "<a href=\"/p/" + std::to_string(destino) + "\">link</a>";
        paginas[i] += "</body></html>";
    }
    return paginas;
}

// Uma página gerada por site tem no máximo quatro links. total indica
// quantas posições do array contêm destinos extraídos daquela página.
struct Visita {
    std::array<int, 4> links{};
    int total = 0;
};

Visita extrair_links(const std::string& html) {
    Visita visita;
    const std::string prefixo = "href=\"/p/";
    size_t pos = 0;
    // O HTML gerado segue sempre o mesmo formato. find localiza o prefixo;
    // a soma avança até o primeiro dígito. from_chars lê o número até a aspa
    // e o grava na próxima posição livre. npos indica o fim das ocorrências.
    while ((pos = html.find(prefixo, pos)) != std::string::npos) {
        pos += prefixo.size();
        std::from_chars(html.data()+pos, html.data()+html.size(),
                        visita.links[visita.total++]);
    }
    return visita;
}

void rastrear(int n, int atraso, int p, bool log) {
    // A busca em largura começa em /p/0. camada reúne as páginas a processar
    // neste nível. descoberta marca cada página assim que ela entra na busca,
    // mesmo que seu download ainda esteja pendente.
    auto paginas = site(n);
    std::vector<bool> descoberta(n);
    descoberta[0] = true;
    std::vector<int> camada{0};
    std::mutex tela;
    int visitadas = 0;
    // O relógio começa após a montagem do site. Na coleta silenciosa, mostrar
    // retorna imediatamente. Na demonstração, o mutex protege a impressão de
    // uma linha inteira, evitando misturar mensagens de trabalhadores distintos.
    auto inicio = Relogio::now();
    auto mostrar = [&](int id, const char* evento, int pagina) {
        if (!log) return;
        std::lock_guard<std::mutex> trava(tela);
        std::cout << std::fixed << std::setprecision(2) << milissegundos(inicio) << " ms | "
                  << (PARALELO ? "thread " : "sequencial ") << id << " | " << evento
                  << " /p/" << pagina << std::endl;
    };
    while (!camada.empty()) {
        // Há uma posição de saída por página da camada. proxima volta a zero a
        // cada nível. O limite de trabalhadores é o menor entre p e o número de
        // páginas disponíveis, por isso a raiz exige só um trabalhador.
        std::vector<Visita> extraidos(camada.size());
        std::atomic<size_t> proxima{0};
        executar(std::min<int>(p, camada.size()), [&](int id) {
            // fetch_add devolve o índice anterior e avança o contador em uma operação
            // atômica. Cada índice válido é entregue uma vez. Ao terminar uma página,
            // o trabalhador pede outra até esgotar a camada.
            for (size_t i; (i = proxima.fetch_add(1)) < camada.size();) {
                int pagina = camada[i];
                mostrar(id, "iniciou download", pagina);
                // A espera simula a latência de download. Enquanto esta thread dorme,
                // outras podem atender páginas. Ao acordar, cada uma guarda os links
                // na posição i que reservou, sem disputar essa escrita.
                std::this_thread::sleep_for(std::chrono::milliseconds(atraso));
                extraidos[i] = extrair_links(paginas[pagina]);
                mostrar(id, "extraiu links de", pagina);
            }
        });
        // Aqui executar já reuniu todos os trabalhadores do nível. A thread
        // principal pode ler extraidos, contar as páginas processadas e reutilizar
        // camada para montar o próximo nível da busca.
        visitadas += camada.size();
        camada.clear();
        for (const auto& visita : extraidos)
            for (int j = 0; j < visita.total; ++j) {
                int link = visita.links[j];
                // Marcar antes de inserir impede uma segunda inclusão, mesmo se dois
                // links apontarem ao mesmo destino. Só a thread principal altera essas
                // marcas e a próxima camada, após a junção dos trabalhadores.
                if (!descoberta[link]) {
                    descoberta[link] = true;
                    camada.push_back(link);
                }
            }
    }
    // Ao esgotar as camadas, resta imprimir o tempo da busca e o total de
    // páginas visitadas. defaultfloat desfaz a formatação usada nos eventos.
    std::cout << std::defaultfloat;
    resultado(milissegundos(inicio), visitadas);
}

int main(int argc, char** argv) try {
    // argc inclui o nome do executável, a quantidade de páginas e o atraso em
    // milissegundos. A compilação paralela (PARALELO=1) exige ainda o número
    // de trabalhadores. --silencioso pode ser acrescentado ao final.
    int obrigatorios = 3 + PARALELO;
    bool quieto = argc == obrigatorios+1 && std::string(argv[argc-1]) == "--silencioso";
    if (argc != obrigatorios && !quieto)
        throw std::invalid_argument(std::string("Uso: ") + argv[0] + " PAGINAS ATRASO_MS" +
                                    (PARALELO ? " THREADS" : "") + " [--silencioso]");
    int n = inteiro(argv[1], 1, 100000);
    int atraso = inteiro(argv[2], 0, 60000);
    int p = PARALELO ? inteiro(argv[3], 1, 256) : 1;
    // Na coleta, executa uma busca e imprime apenas o resultado. No modo
    // interativo, status mostra os parâmetros e iniciar cria uma nova busca
    // a partir da raiz, com os eventos de cada download visíveis.
    if (quieto) { rastrear(n, atraso, p, false); return 0; }
    std::cout << "Comandos: iniciar, status, sair\n";
    std::string linha;
    while (std::cout << "> " && std::getline(std::cin, linha)) {
        if (linha == "sair") break;
        if (linha == "iniciar") rastrear(n, atraso, p, true);
        else if (linha == "status")
            std::cout << "Páginas: " << n << ", atraso: " << atraso << " ms, trabalhadores: " << p << '\n';
        else std::cout << "Comandos: iniciar, status, sair\n";
    }
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
