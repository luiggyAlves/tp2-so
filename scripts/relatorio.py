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
                       rf"{latex(nome)} · {cpus} CPUs lógicas · {latex(sistema)}"])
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

partes.append(r"\section*{Comparação entre computadores}")
if len({m[1] for m in dados}) < 3:
    partes.append("A coleta disponível ainda não cobre três computadores com contagens distintas de CPUs. As variações de threads na mesma máquina medem a escalabilidade local. A conclusão sobre diferenças entre computadores depende das coletas restantes.")
if len(dados) > 1:
    for tarefa, n in [("produto", 10000000), ("matrizes", 768), ("crawler", 63)]:
        medidas = [f"{latex(m[0])} ({m[1]} CPUs), {numero(median(g[tarefa, n, 4]), 3)} ms"
                   for m, g in dados.items()]
        partes.append(rf"{tarefa}, $n = {n}$, 4 threads: " + " · ".join(medidas) + ".")

modelo = (base / "scripts/modelo.tex").read_text(encoding="utf-8")
equipe = (base / "equipe.txt").read_text(encoding="utf-8").splitlines()
relatorio = modelo.replace("@@RESULTADOS@@", "\n".join(partes)).replace("@@EQUIPE@@", r"\\".join(map(latex, equipe)))
(base / "relatorio.tex").write_text(relatorio, encoding="utf-8")
