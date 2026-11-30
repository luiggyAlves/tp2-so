# Sistemas Operacionais · TP2

Abra **relatorio.html** em um navegador para ler a metodologia, os gráficos, as tabelas de aceleração e as fontes. O relatório funciona offline e pode ser impresso pelo navegador.

## Compilar e executar

Use macOS ou Linux com Make e compilador C++17 com pthreads. Na raiz do projeto, execute:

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

O conjunto fornecido foi medido em um Apple M5 com 10 CPUs lógicas e Apple Clang 21. Em cada um dos dois computadores adicionais exigidos, com contagens de CPUs lógicas diferentes entre si e da primeira máquina, compile localmente com `make`. Use Python 3.8 ou superior e execute o comando abaixo substituindo o modelo, a contagem e o nome do arquivo pelos valores reais. Consulte `lscpu` no Linux ou `sysctl -n machdep.cpu.brand_string hw.logicalcpu` no macOS.

```sh
python3 scripts/medir.py resultados/maquina-2.csv --maquina "Modelo do segundo computador" --cpus 8
```

O script compara os resultados e grava cinco amostras por configuração. No CSV, a coluna `threads` usa 0 para identificar o programa sequencial. Reúna um CSV por computador em `resultados/`, preencha `equipe.txt` com a identificação de até quatro integrantes (uma pessoa por linha) e atualize o relatório:

```sh
python3 scripts/relatorio.py
```

Para gerar um novo pacote a partir da raiz após completar a identificação e as coletas:

```sh
zip -r TP2-web-crawler.zip Makefile README.md equipe.txt src scripts/*.py resultados/*.csv relatorio.html
```

O enunciado solicita aprovação prévia do tema pelo professor e envio pelo ColabWeb por um integrante da equipe.
