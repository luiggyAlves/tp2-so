"""Gera o relatório LaTeX a partir das amostras individuais."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

base = Path(__file__).resolve().parent.parent
dados = defaultdict(lambda: defaultdict(list))
for arquivo in sorted((base / "resultados").glob("*.csv")):
    with arquivo.open(newline="", encoding="utf-8") as entrada:
        for r in csv.DictReader(entrada):
            maquina = r["maquina"], int(r["cpus"]), r["sistema"]
            chave = r["tarefa"], int(r["n"]), int(r["threads"])
            # Aceita também coletas anteriores à mudança de unidade.
            ms = float(r["milissegundos"]) if "milissegundos" in r else float(r["segundos"]) * 1000
            dados[maquina][chave].append(ms)
if not dados:
    raise SystemExit("Nenhuma medição encontrada em resultados/")


def latex(texto):
    escapes = {c: "\\" + c for c in "#$%&_{}"}
    escapes.update({"\\": r"\textbackslash{}", "^": r"\textasciicircum{}", "~": r"\textasciitilde{}"})
    return "".join(escapes.get(c, c) for c in texto)


def numero(x, casas):
    return f"{x:.{casas}f}".replace(".", ",")


def grafico(ns, tempos):
    linhas = [r"\begin{center}\begin{tikzpicture}",
              r"\begin{loglogaxis}[width=.88\linewidth,height=6cm,grid=major,"
              r"xlabel={Tamanho da entrada ($n$)},ylabel={Mediana (ms)},legend pos=north west]"]
    for p, estilo, legenda in [(0, "blue,mark=*", "Sequencial"), (4, "orange,mark=square*", "4 threads")]:
        pontos = " ".join(f"({n},{tempos[n,p]})" for n in ns)
        linhas.append(rf"\addplot[{estilo}] coordinates {{{pontos}}};\addlegendentry{{{legenda}}}")
    linhas.append(r"\end{loglogaxis}\end{tikzpicture}\end{center}")
    return "\n".join(linhas)


tarefas = [
    ("produto", "Questão 1 --- Produto escalar", "Em vetores curtos há poucas multiplicações para amortizar a criação das threads. Nos maiores, todos os trabalhadores precisam ler dois vetores, o que pode limitar o ganho pela largura de banda de memória."),
    ("matrizes", "Questão 2 --- Multiplicação de matrizes", "Dobrar a ordem multiplica por oito o número de produtos. A maior carga por trabalhador ajuda a amortizar a criação das threads nas entradas grandes."),
    ("crawler", "Questão 3 --- Web crawler", "Enquanto um trabalhador espera o download simulado, outros podem esperar por páginas diferentes. A aceleração mede a sobreposição dessas esperas e inclui o custo de criar trabalhadores a cada nível."),
]
partes = []
for (nome, cpus, sistema), grupos in dados.items():
    for tarefa, titulo, comentario in tarefas:
        tempos = {(n, p): median(v) for (t, n, p), v in grupos.items() if t == tarefa}
        ns = sorted({n for n, p in tempos})
        partes.extend([r"\clearpage", rf"\subsection{{{titulo}}}",
                       rf"{latex(nome)}, {cpus} CPUs lógicas", rf"\par\small {latex(sistema)}\normalsize"])
        if len(ns) > 1:
            partes.append(grafico(ns, tempos))
        for aceleracao in (False, True):
            partes.extend([r"\begin{center}", "Aceleração em relação ao sequencial" if aceleracao
                           else "Tempo mediano (ms)", r"\par\smallskip\begin{tabular}{r*{5}{r}}\toprule",
                           r"$n$ & Sequencial & 1 thread & 2 threads & 4 threads & 8 threads \\\midrule"])
            for n in ns:
                valores = [numero(tempos[n, 0] / tempos[n, p], 2) if aceleracao else numero(tempos[n, p], 4)
                           for p in (0, 1, 2, 4, 8)]
                partes.append(" & ".join([str(n)] + valores) + r" \\")
            partes.append(r"\bottomrule\end{tabular}\end{center}")
        n = ns[-1]
        melhor = min((1, 2, 4, 8), key=lambda p: tempos[n, p])
        unidade = "thread" if melhor == 1 else "threads"
        ganho = numero(tempos[n, 0] / tempos[n, melhor], 2)
        partes.append(rf"Para $n = {n}$, a melhor configuração paralela usou {melhor} {unidade}, com aceleração de {ganho}$\times$. {comentario}")

detalhes = partes
partes = []
maquinas = sorted(dados, key=lambda m: m[1])
amostras = sum(len(v) for grupos in dados.values() for v in grupos.values())
explicacoes = {
    "produto": "O programa divide os índices em trechos contíguos. Cada trabalhador lê os dois vetores, acumula uma soma local e grava uma única parcela. O coordenador soma as parcelas após as junções. Para um vetor curto, o custo de criar os trabalhadores pode exceder o tempo de percorrer todo o vetor. À medida que a entrada cresce, há mais produtos por thread, mas todas continuam a disputar o acesso à memória.",
    "matrizes": r"Cada trabalhador recebe linhas exclusivas de $C$ e calcula os produtos correspondentes de $A$ e $B$. A ordem dos laços $i,k,j$ permite percorrer linhas contíguas de $B$ e $C$ e reutilizar o mesmo elemento de $A$. Dobrar a ordem multiplica por oito o número de produtos. Isso dá a cada thread mais trabalho para amortizar a criação e a junção, sem exigir travas para escrever nas células de saída.",
    "crawler": r"O crawler parte de \texttt{/p/0} e percorre o site em largura. Um contador atômico distribui as páginas da camada atual. Após as junções, o coordenador reúne os links e marca os destinos recém-descobertos. Links repetidos e retornos à raiz não geram uma segunda visita. Na demonstração interativa, o comando \texttt{iniciar} mostra o instante e o trabalhador de cada início e fim de download. Dois inícios antes do primeiro término tornam visível a sobreposição.",
}
for tarefa, titulo, _ in tarefas:
    tamanhos = sorted({n for t, n, p in dados[maquinas[0]] if t == tarefa})
    n = tamanhos[-1]
    partes.extend([r"\clearpage", rf"\section{{{titulo}}}"])
    if tarefa == "produto":
        partes.append(f"A avaliação reúne {amostras} amostras de {len(maquinas)} computadores. "
                      "Cada máquina executou a versão sequencial e as versões com 1, 2, 4 e 8 threads.\n")
    partes.append(explicacoes[tarefa])
    partes.extend([r"\begin{center}\small", rf"Maior entrada ($n={n}$). Tempos medianos em ms.",
                   r"\par\begin{tabular}{lrrrrr}\toprule",
                   r"Máquina (CPUs lógicas) & Sequencial & 4 threads & 8 threads & $S_8$ & $T_4/T_8$ \\\midrule"])
    for m in maquinas:
        grupos = dados[m]
        ts, t4, t8 = (median(grupos[tarefa, n, p]) for p in (0, 4, 8))
        partes.append(rf"{latex(m[0].split(' (')[0])} ({m[1]}) & {numero(ts, 3)} & "
                      rf"{numero(t4, 3)} & {numero(t8, 3)} & {numero(ts/t8, 2)} & {numero(t4/t8, 2)} \\")
    partes.append(r"\bottomrule\end{tabular}\end{center}")
    partes.append(r"$S_8$ compara oito threads ao sequencial. A última coluna mede o ganho adicional ao passar de quatro para oito threads. Um valor próximo de 1 indica pouca mudança entre essas duas configurações.")
    if tarefa != "crawler":
        partes.extend([r"\begin{center}\small Primeiro tamanho testado com vantagem paralela",
                       r"\par\begin{tabular}{lrrrr}\toprule",
                       r"Máquina & $n$ & Melhor $p$ nesse $n$ & Seq. (ms) & Paralelo (ms) \\\midrule"])
        for m in maquinas:
            g = dados[m]
            for tamanho in tamanhos:
                p = min((1, 2, 4, 8), key=lambda p: median(g[tarefa, tamanho, p]))
                ts, tp = (median(g[tarefa, tamanho, q]) for q in (0, p))
                if tp < ts:
                    partes.append(rf"{latex(m[0].split(' (')[0])} & {tamanho} & {p} & {numero(ts, 4)} & {numero(tp, 4)} \\")
                    break
            else:
                partes.append(rf"{latex(m[0].split(' (')[0])} & \multicolumn{{4}}{{c}}{{Sem vantagem nos tamanhos testados}} \\")
        partes.append(r"\bottomrule\end{tabular}\end{center}")
        partes.append("Esta tabela identifica a primeira entrada da amostra em que alguma versão paralela ficou à frente do sequencial. Entre dois tamanhos testados, o ponto exato de transição permanece desconhecido.")
    else:
        partes.append(r"\par\textbf{Quanto da espera pode ser sobreposto?} As 63 páginas se distribuem em seis níveis de 1, 2, 4, 8, 16 e 32 páginas. Em série, a espera nominal soma $63 \times 3 = 189$ ms. Com oito trabalhadores e distribuição ideal, cada nível exige respectivamente 1, 1, 1, 1, 2 e 4 lotes. Os dez lotes somam 30 ms de espera nominal. As primeiras camadas deixam trabalhadores ociosos e o próximo nível só começa após a junção. A diferença entre 30 ms e a mediana observada inclui escalonamento, espera efetiva do temporizador e processamento das páginas.")
    primeira = min(maquinas, key=lambda m: median(dados[m][tarefa, n, 8]))
    maior = max(maquinas, key=lambda m: median(dados[m][tarefa, n, 0]) / median(dados[m][tarefa, n, 8]))
    partes.append(rf"\par\textbf{{Comparação.}} Na maior entrada com oito threads, o menor tempo mediano ocorreu no {latex(primeira[0])}. A maior aceleração em relação ao próprio sequencial ocorreu no {latex(maior[0])}.")
    if tarefa == "produto":
        ts, tp = (median(dados[maior][tarefa, n, p]) for p in (0, 8))
        partes.append(rf"Nesse último caso, dividir {numero(ts, 3)} ms por {numero(tp, 3)} ms dá {numero(ts/tp, 2)}$\times$. "
                      "O primeiro resultado identifica quem terminou antes; o segundo quantifica a economia em relação ao ponto de partida de cada máquina.")
    elif tarefa == "matrizes":
        reducoes = []
        for m in maquinas:
            t4, t8 = (median(dados[m][tarefa, n, p]) for p in (4, 8))
            reducoes.append(rf"{numero(100*(1-t8/t4), 1)}\% no {latex(m[0].split(' (')[0])}")
        partes.append("Ao dobrar a equipe de quatro para oito threads, a redução do tempo foi de "
                      + ", ".join(reducoes) + ". A divisão por linhas foi a mesma nas três máquinas. "
                      "Diferenças de cache, memória e escalonamento são explicações possíveis; a coleta mediu apenas o tempo decorrido.")
    else:
        partes.append("Os downloads simulados liberam a CPU durante a espera. Assim, uma aceleração alta nessa tarefa mede sobretudo quantas esperas podem ocorrer ao mesmo tempo.")

partes.extend([r"\clearpage", r"\section{Variação entre rodadas e conclusões}",
               "A tabela abaixo mostra as cinco rodadas da maior entrada de cada tarefa com oito threads por meio de três estatísticas. O mínimo e o máximo delimitam a variação observada; a mediana é o valor usado nas comparações.",
               r"\begin{center}\small\begin{tabular}{llrrr}\toprule",
               r"Tarefa & Máquina & Mínimo (ms) & Mediana (ms) & Máximo (ms) \\\midrule"])
for tarefa, titulo, _ in tarefas:
    n = max(n for t, n, p in dados[maquinas[0]] if t == tarefa)
    for m in maquinas:
        v = dados[m][tarefa, n, 8]
        partes.append(rf"{tarefa.capitalize()} & {latex(m[0].split(' (')[0])} & {numero(min(v), 3)} & {numero(median(v), 3)} & {numero(max(v), 3)} \\")
partes.extend([r"\bottomrule\end{tabular}\end{center}",
               "Quando duas medianas são próximas, a amplitude das rodadas ajuda a avaliar a diferença. O intervalo mínimo--máximo descreve exclusivamente as cinco execuções observadas. Determinar a significância de diferenças pequenas exigiria mais repetições e controle das condições de execução."])
if len(maquinas) >= 2:
    por_tempo = sorted(maquinas, key=lambda m: median(dados[m]["crawler", 63, 8]))
    pares = zip(por_tempo, por_tempo[1:])
    for anterior, seguinte in sorted(pares, key=lambda par: median(dados[par[1]]["crawler", 63, 8]) - median(dados[par[0]]["crawler", 63, 8])):
        a, b = (dados[m]["crawler", 63, 8] for m in (anterior, seguinte))
        if max(min(a), min(b)) <= min(max(a), max(b)):
            partes.append(f"No crawler, as medianas do {latex(anterior[0])} e do {latex(seguinte[0])} "
                          f"diferem em {numero(median(b) - median(a), 3)} ms, e os intervalos observados se sobrepõem. "
                          "Por isso, a ordem das medianas merece cautela ao comparar essas máquinas.")
            break
partes.append(r"\par\textbf{Conclusão.} O produto escalar oferece pouco cálculo por elemento: nos vetores curtos, a execução direta termina antes de o custo de distribuir o trabalho se pagar. Nas matrizes grandes, o crescimento cúbico da carga torna a divisão por linhas mais vantajosa. No crawler, a vantagem vem de atender outras páginas durante a espera; a própria largura de cada nível limita o paralelismo disponível.")
partes.append(r"\par As contagens de CPUs lógicas descrevem os recursos disponíveis. O experimento limita o programa a oito trabalhadores em todas as máquinas, inclusive nas que têm mais CPUs lógicas. Os CSVs identificam macOS no M5 e Linux via WSL2 no Acer e no Intel. A comparação entre máquinas reúne, portanto, diferenças de hardware e ambiente. Isolar a contribuição de cada fator exigiria controlá-los em novas coletas.")
partes.append(r"\par\textbf{Dados detalhados.} As páginas seguintes mostram as medianas e as acelerações para todas as configurações, inclusive aquelas em que criar mais trabalhadores aumentou o tempo.")
partes.extend([r"\clearpage", r"\section{Resultados detalhados por máquina}"])
partes.extend(detalhes[1:])

modelo = (base / "scripts/modelo.tex").read_text(encoding="utf-8")
equipe = (base / "equipe.txt").read_text(encoding="utf-8").splitlines()
relatorio = modelo.replace("@@RESULTADOS@@", "\n".join(partes)).replace("@@EQUIPE@@", r",\\".join(", ".join(map(latex, equipe[i:i+2])) for i in range(0, len(equipe), 2)))
(base / "relatorio.tex").write_text(relatorio, encoding="utf-8")
