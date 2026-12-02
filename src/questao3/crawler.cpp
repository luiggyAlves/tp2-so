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
        for (int destino : {2*i+1, 2*i+2, 0, 2*i+1})
            if (destino < n)
                paginas[i] += "<a href=\"/p/" + std::to_string(destino) + "\">link</a>";
        paginas[i] += "</body></html>";
    }
    return paginas;
}

struct Visita {
    std::array<int, 4> links{};
    int total = 0;
};

Visita extrair_links(const std::string& html) {
    Visita visita;
    const std::string prefixo = "href=\"/p/";
    size_t pos = 0;
    while ((pos = html.find(prefixo, pos)) != std::string::npos) {
        pos += prefixo.size();
        std::from_chars(html.data()+pos, html.data()+html.size(),
                        visita.links[visita.total++]);
    }
    return visita;
}

void rastrear(int n, int atraso, int p, bool log) {
    auto paginas = site(n);
    std::vector<bool> descoberta(n);
    descoberta[0] = true;
    std::vector<int> camada{0};
    std::mutex tela;
    int visitadas = 0;
    auto inicio = Relogio::now();
    auto mostrar = [&](int id, const char* evento, int pagina) {
        if (!log) return;
        std::lock_guard<std::mutex> trava(tela);
        std::cout << std::fixed << std::setprecision(2) << milissegundos(inicio) << " ms | "
                  << (PARALELO ? "thread " : "sequencial ") << id << " | " << evento
                  << " /p/" << pagina << std::endl;
    };
    while (!camada.empty()) {
        std::vector<Visita> extraidos(camada.size());
        std::atomic<size_t> proxima{0};
        executar(std::min<int>(p, camada.size()), [&](int id) {
            for (size_t i; (i = proxima.fetch_add(1)) < camada.size();) {
                int pagina = camada[i];
                mostrar(id, "iniciou download", pagina);
                std::this_thread::sleep_for(std::chrono::milliseconds(atraso));
                extraidos[i] = extrair_links(paginas[pagina]);
                mostrar(id, "extraiu links de", pagina);
            }
        });
        visitadas += camada.size();
        camada.clear();
        for (const auto& visita : extraidos)
            for (int j = 0; j < visita.total; ++j) {
                int link = visita.links[j];
                if (!descoberta[link]) {
                    descoberta[link] = true;
                    camada.push_back(link);
                }
            }
    }
    std::cout << std::defaultfloat;
    resultado(milissegundos(inicio), visitadas);
}

int main(int argc, char** argv) try {
    int obrigatorios = 3 + PARALELO;
    bool quieto = argc == obrigatorios+1 && std::string(argv[argc-1]) == "--silencioso";
    if (argc != obrigatorios && !quieto)
        throw std::invalid_argument(std::string("Uso: ") + argv[0] + " PAGINAS ATRASO_MS" +
                                    (PARALELO ? " THREADS" : "") + " [--silencioso]");
    int n = inteiro(argv[1], 1, 100000);
    int atraso = inteiro(argv[2], 0, 60000);
    int p = PARALELO ? inteiro(argv[3], 1, 256) : 1;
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
