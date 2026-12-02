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
    ("produto", "Questão 1 — Produto escalar", "Em vetores curtos há poucas multiplicações para amortizar a criação das threads. Nos maiores, todos os trabalhadores precisam ler dois vetores, o que pode limitar o ganho pela largura de banda de memória."),
    ("matrizes", "Questão 2 — Multiplicação de matrizes", "Dobrar a ordem multiplica por oito o número de produtos. A maior carga por trabalhador ajuda a amortizar a criação das threads nas entradas grandes."),
    ("crawler", "Questão 3 — Web crawler", "Enquanto um trabalhador espera o download simulado, outros podem esperar por páginas diferentes. A aceleração mede a sobreposição dessas esperas e inclui o custo de criar trabalhadores a cada nível."),
]
partes = []
for (nome, cpus, sistema), grupos in dados.items():
    for tarefa, titulo, comentario in tarefas:
        tempos = {(n, p): median(v) for (t, n, p), v in grupos.items() if t == tarefa}
        ns = sorted({n for n, p in tempos})
        partes.extend([r"\clearpage", rf"\section*{{{titulo}}}",
                       rf"{latex(nome)} · {cpus} CPUs lógicas", rf"\par\small {latex(sistema)}\normalsize"])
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

partes.extend([r"\clearpage", r"\section*{Comparação entre computadores}"])
amostras = sum(len(v) for grupos in dados.values() for v in grupos.values())
partes.append(f"As {amostras} medições abrangem {len(dados)} computadores. "
              "As tabelas comparam a maior entrada de cada tarefa em duas configurações comuns "
              "a todas as máquinas. A aceleração usa o sequencial da própria máquina como referência.")
if len({m[1] for m in dados}) < 3:
    partes.append("Ainda faltam coletas para comparar três contagens distintas de CPUs lógicas.")
for tarefa, titulo, _ in tarefas:
    n = max(n for t, n, p in next(iter(dados.values())) if t == tarefa)
    partes.extend([rf"\subsection*{{{titulo.split(' — ')[1]} (n = {n})}}",
                   r"\begin{center}\small\begin{tabular}{lrrrr}\toprule",
                   r"Máquina & CPUs lógicas & Seq. (ms) & 8 threads (ms) & Aceleração \\\midrule"])
    for (nome, cpus, _), grupos in sorted(dados.items(), key=lambda item: item[0][1]):
        ts = median(grupos[tarefa, n, 0])
        tp = median(grupos[tarefa, n, 8])
        partes.append(rf"{latex(nome.split(' (')[0])} & {cpus} & {numero(ts, 3)} & "
                      rf"{numero(tp, 3)} & {numero(ts/tp, 2)}$\times$ \\")
    partes.append(r"\bottomrule\end{tabular}\end{center}")

    if len(dados) > 1:
        primeira = min(dados, key=lambda m: median(dados[m][tarefa, n, 8]))
        def ganho(m):
            return median(dados[m][tarefa, n, 0]) / median(dados[m][tarefa, n, 8])
        maior = max(dados, key=ganho)
        partes.append(f"Com oito threads, {latex(primeira[0])} teve o menor tempo "
                      f"({numero(median(dados[primeira][tarefa, n, 8]), 2)} ms). "
                      f"A maior aceleração foi de {numero(ganho(maior), 2)}"
                      rf"$\times$ em {latex(maior[0])}.")
        if tarefa == "crawler":
            partes.append("A sobreposição das esperas de 3 ms por página contribui para o ganho "
                          "do crawler. Um tempo sequencial mais alto também aumenta a aceleração "
                          "quando os tempos paralelos são próximos.")
if len(dados) > 1:
    partes.append("As medições comparam os computadores como um todo. Isolar o efeito da "
                  "contagem de CPUs exigiria controlar também a arquitetura, a memória e o ambiente de execução.")

modelo = (base / "scripts/modelo.tex").read_text(encoding="utf-8")
equipe = (base / "equipe.txt").read_text(encoding="utf-8").splitlines()
relatorio = modelo.replace("@@RESULTADOS@@", "\n".join(partes)).replace("@@EQUIPE@@", r"\\".join(map(latex, equipe)))
(base / "relatorio.tex").write_text(relatorio, encoding="utf-8")
