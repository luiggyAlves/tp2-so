# Sistemas Operacionais · TP2

Abra [relatorio.pdf](relatorio.pdf) para ler a metodologia, os gráficos e as tabelas de tempos e aceleração. O [fonte LaTeX](relatorio.tex) contém os dados dos gráficos e das tabelas.

## Organização por questão

| Questão | Implementação | Compilar na raiz | Executáveis em `bin/` |
| --- | --- | --- | --- |
| 1 | [Produto escalar de dois vetores](src/questao1/produto.cpp) | `make questao1` | `produto_seq`, `produto_par` |
| 2 | [Multiplicação de matrizes](src/questao2/matrizes.cpp) | `make questao2` | `matrizes_seq`, `matrizes_par` |
| 3 | [Simulação interativa de um web crawler](src/questao3/crawler.cpp) | `make questao3` | `crawler_seq`, `crawler_par` |

Cada questão gera uma versão sequencial e outra com número configurável de threads. As três compartilham a medição em milissegundos, a leitura de parâmetros e a execução com pthreads em [src/comum](src/comum/comum.hpp). O comando `make` compila as três questões.

## Compilar e executar

### Windows com WSL e Ubuntu

No Windows 11 ou no Windows 10 a partir da versão 2004 (build 19041), o WSL permite compilar e executar os programas com o Makefile e as threads POSIX do projeto. [Guia de instalação do WSL da Microsoft](https://learn.microsoft.com/pt-br/windows/wsl/install)

1. Se o Ubuntu ainda não estiver instalado no WSL, abra o **PowerShell como administrador** e execute o comando abaixo. Reinicie o Windows se solicitado.

   ```powershell
   wsl --install -d Ubuntu
   ```

2. Abra o **Ubuntu** pelo menu Iniciar. No primeiro acesso, crie seu usuário e senha. No terminal do Ubuntu, instale o Make e o compilador C++.

   ```sh
   sudo apt update
   sudo apt install build-essential
   ```

3. No mesmo terminal, entre na pasta que contém o `Makefile`. O exemplo usa um projeto extraído em `C:\projetos\tp2-so`. Ajuste o caminho para a sua pasta.

   ```sh
   cd /mnt/c/projetos/tp2-so
   make
   ./bin/produto_par 10000 4
   ```

O último comando deve imprimir `milissegundos=...` e `resultado=777`. Os seis executáveis ficam em `bin/` e podem ser usados no terminal do Ubuntu.

### macOS e Linux

Use Make e um compilador C++17 com pthreads. Na raiz do projeto, execute:

```sh
make
bin/produto_seq 10000000
bin/produto_par 10000000 4
bin/matrizes_seq 512
bin/matrizes_par 512 4
bin/crawler_seq 31 120
bin/crawler_par 31 120 4
```

Nos dois últimos comandos, digite `status`, depois `iniciar` e, ao terminar a busca, `sair`. O primeiro argumento define o número de páginas e o segundo, o atraso de cada download em milissegundos. O terceiro argumento do crawler paralelo limita a quantidade de trabalhadores por nível. Compare os instantes em que páginas diferentes começam e terminam. O comando `iniciar` pode ser repetido e reinicia a busca na raiz. Para executar uma única busca sem interação e imprimir o tempo e o número de páginas visitadas:

```sh
bin/crawler_par 63 3 8 --silencioso
```

O site simulado é gerado localmente e contém links repetidos e ciclos. A demonstração dispensa rede. O produto escalar aceita de 1 a 50 milhões de elementos, a multiplicação aceita matrizes quadradas de ordem 1 a 4096 e o crawler aceita de 1 a 100 mil páginas com atraso de 0 a 60000 ms. Cada executável paralelo aceita de 1 a 256 threads.

## Reproduzir a avaliação

O conjunto fornecido reúne 825 medições em três computadores: Acer Aspire A315-23G (Ryzen 7 3700U, 8 CPUs lógicas), Apple M5 (10) e Intel Core i5-12500H (16). As coletas do Acer e do Intel usaram WSL2 e a do M5 usou macOS. Para medir em outra máquina, compile localmente com `make`. Use Python 3.8 ou superior e execute o comando abaixo substituindo o modelo, a contagem e o nome do arquivo pelos valores reais. Consulte `lscpu` no Linux ou `sysctl -n machdep.cpu.brand_string hw.logicalcpu` no macOS.

```sh
python3 scripts/medir.py resultados/maquina-2.csv --maquina "Modelo do segundo computador" --cpus 8
```

O script compara os resultados e grava cinco amostras por configuração. Cada executável mede o tempo em milissegundos fracionários, registrados na coluna `milissegundos`. No CSV, a coluna `threads` usa 0 para identificar o programa sequencial. Reúna um CSV por computador em `resultados/`, preencha `equipe.txt` com a identificação de até quatro integrantes (uma pessoa por linha) e atualize o relatório:

```sh
python3 scripts/relatorio.py
tectonic relatorio.tex
```

O primeiro comando gera o fonte a partir de `scripts/modelo.tex` e dos CSVs. O segundo compila o PDF com Tectonic usando o arquivo de estilo incluído na raiz. [Modelo SBC distribuído pelo SBGames](https://www.sbgames.org/arquivos/Template_SBC/template-latex/)

Para gerar um novo pacote a partir da raiz após completar a identificação e as coletas:

```sh
zip -FS -r TP2_GuilhermePereira_LuiggyAlves_VithorVitorio.zip Makefile README.md equipe.txt sbc-template.sty src scripts/*.py scripts/modelo.tex resultados/*.csv relatorio.tex relatorio.pdf
```

O enunciado solicita aprovação prévia do tema pelo professor e envio pelo ColabWeb por um integrante da equipe.
