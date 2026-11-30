"""Gera um relatório HTML autocontido a partir dos CSVs do experimento."""
import csv
import io
import math
from collections import defaultdict
from html import escape
from pathlib import Path
from statistics import median

base = Path(__file__).resolve().parent.parent
dados = defaultdict(lambda: defaultdict(list))
for arquivo in sorted((base / "resultados").glob("*.csv")):
    with arquivo.open() as entrada:
        for r in csv.DictReader(entrada):
            maquina = r["maquina"], int(r["cpus"]), r["sistema"]
            chave = r["tarefa"], int(r["n"]), int(r["threads"])
            dados[maquina][chave].append(float(r["segundos"]) * 1000)
if not dados:
    raise SystemExit("Nenhuma medição encontrada em resultados/")

def numero(x, casas=3):
    return f"{x:.{casas}f}".replace(".", ",")

def grafico(ns, tempos, titulo):
    # As duas escalas logarítmicas preservam a leitura dos menores tempos.
    series = [(0, "#005a91"), (4, "#ae3615")]
    minimo = math.floor(math.log10(min(tempos[n,p] for n in ns for p,_ in series)))
    maximo = max(minimo+1, math.ceil(math.log10(max(tempos[n,p] for n in ns for p,_ in series))))
    def x(n):
        return 76 + 596 * math.log(n/ns[0]) / math.log(ns[-1]/ns[0])
    def y(ms):
        return 181 - 156*(math.log10(ms)-minimo)/(maximo-minimo)
    partes = [f'<figure><figcaption>{titulo} · sequencial e 4 threads</figcaption>',
              f'<svg viewBox="0 0 750 232" role="img" aria-label="{titulo}, tempos medianos em milissegundos">',
              '<text x="6" y="15">ms</text>']
    for exp in range(minimo, maximo+1):
        h = y(10**exp)
        partes += [f'<path d="M76 {h} H672" stroke="#ddd"/>',
                   f'<text x="68" y="{h+4}" text-anchor="end">{10**exp:g}</text>']
    for n in ns:
        partes.append(f'<text x="{x(n)}" y="202" text-anchor="middle">{n}</text>')
    for p, cor in series:
        pontos = " ".join(f"{x(n)},{y(tempos[n,p])}" for n in ns)
        partes.append(f'<polyline points="{pontos}" fill="none" stroke="{cor}" stroke-width="2.5"/>')
        for n in ns:
            partes.append(f'<circle cx="{x(n)}" cy="{y(tempos[n,p])}" r="3" fill="{cor}"/>')
    partes.append('<text x="375" y="227" text-anchor="middle">Tamanho da entrada (n)</text></svg>'
                  '<small>Azul: sequencial · Laranja: 4 threads · Eixos logarítmicos</small></figure>')
    return "".join(partes)

pagina = io.StringIO()
def escrever(conteudo):
    print(conteudo, file=pagina)

escrever("""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TP2 · Programação com threads</title>
<style>body{max-width:950px;margin:2em auto;padding:0 16px;font:16px/1.55 system-ui;color:#182638}
h1,h2,h3{line-height:1.2}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:.4em;text-align:right;border-bottom:1px solid #ccc}th{background:#edf3f7}
figure{margin:1em 0;break-inside:avoid}svg{display:block;width:100%;max-width:750px;font:13px sans-serif}
@media print{body{font-size:10pt}table{break-inside:avoid}h2,h3{break-after:avoid}}</style>
<h1>Programação com threads</h1><p>Universidade Federal do Amazonas · Instituto de Computação<br>
Sistemas Operacionais · Trabalho Prático 2 · 2026/2<br>Professor João Marcos Bastos Cavalcanti</p>""")
equipe = base / "equipe.txt"
escrever("<p><b>Equipe</b><br>" + "<br>".join(escape(x) for x in equipe.read_text().splitlines()) + "</p>")
escrever("""<h2>Desenho dos experimentos</h2>
<p>Os seis executáveis em C++17 compartilham a mesma entrada determinística e o mesmo núcleo
de cálculo em cada par. O executável sequencial chama o núcleo diretamente. A versão com
pthreads cria e aguarda os trabalhadores dentro da região cronometrada. Esse custo também
entra no tempo da versão com uma única thread.</p>
<p>No produto escalar, cada trabalhador acumula os produtos de um trecho contíguo dos vetores.
Após as junções, o programa soma as parcelas em 64 bits. Na multiplicação de matrizes quadradas,
cada trabalhador escreve em linhas exclusivas de C. A ordem i, k, j percorre linhas contíguas
de B e C no laço interno. Ambas as divisões usam limites proporcionais que incluem as sobras.</p>
<p>O crawler inicia em /p/0 e segue os links de documentos HTML mantidos em memória.
Dois links levam aos filhos quando eles existem, um volta à raiz e outro repete o primeiro filho.
A busca em largura marca destinos na descoberta. Em cada nível, um contador atômico entrega a próxima
página a um trabalhador. Após as junções, o coordenador incorpora os links descobertos.
Assim, ciclos e links repetidos não geram novos downloads. O primeiro nível só tem uma página,
o que limita a concorrência mesmo com vários trabalhadores disponíveis.</p>
<p>O comando iniciar exibe o instante, o identificador do trabalhador no nível e a página ao
iniciar o download e ao concluir a extração. Os intervalos sobrepostos mostram a concorrência.
Na comparação de desempenho, os logs ficam desligados e cada uma das 63 páginas tem espera
simulada de 3 ms. A busca mede também as junções e a deduplicação.</p>
<p>Compilação com -O3. Cada configuração teve uma rodada de aquecimento e cinco medições
em processos separados, com ordem das versões embaralhada a cada rodada. O relógio monotônico
mede o processamento após a preparação das entradas. As tabelas mostram a mediana em ms.
A aceleração é a mediana sequencial dividida pela mediana paralela para o mesmo tamanho e máquina.
Valores abaixo de 1 indicam que o sequencial terminou antes. Cada resultado foi conferido
contra as outras versões (produto, soma de verificação ponderada da matriz ou total de páginas).</p>""")
for (nome, cpus, sistema), grupos in dados.items():
    escrever(f"<h2>{escape(nome)} · {cpus} CPUs lógicas</h2><p>{escape(sistema)}</p>")
    for tarefa, titulo in [("produto","Produto escalar"), ("matrizes","Multiplicação de matrizes"),
                          ("crawler","Web crawler")]:
        tempos = {(n,p):median(v) for (t,n,p),v in grupos.items() if t == tarefa}
        ns = sorted({n for n,p in tempos})
        escrever(f"<h3>{titulo}</h3>")
        if len(ns)>1:
            escrever(grafico(ns, tempos, titulo))
        escrever("<table><thead><tr><th>n</th><th>Sequencial (ms)</th>")
        for p in [1,2,4,8]:
            escrever(f"<th>{p} {'thread' if p==1 else 'threads'}<br>ms / acel.</th>")
        escrever("</tr></thead><tbody>")
        for n in ns:
            ts = tempos[n,0]
            escrever(f"<tr><td>{n}</td><td>{numero(ts,4)}</td>")
            for p in [1,2,4,8]:
                tp = tempos[n,p]
                escrever(f"<td>{numero(tp,4)} / {numero(ts/tp,2)}×</td>")
            escrever("</tr>")
        escrever("</tbody></table>")
        n = ns[-1]
        melhor = min([1,2,4,8], key=lambda p:tempos[n,p])
        escrever(f"<p>Para n = {n}, a melhor configuração paralela medida usou {melhor} "
                 f"thread(s), com aceleração de {numero(tempos[n,0]/tempos[n,melhor],2)}×.</p>")
        if tarefa == "produto":
            escrever("<p>Em vetores curtos há poucas multiplicações para amortizar a criação das threads. "
                     "Nos maiores, todos os trabalhadores precisam ler dois vetores, o que pode limitar o ganho pela largura de banda de memória.</p>")
        elif tarefa == "matrizes":
            escrever("<p>Dobrar a ordem multiplica por oito o número de produtos. A maior carga por trabalhador ajuda a amortizar a criação das threads nas entradas grandes.</p>")
        else:
            escrever("<p>Enquanto um trabalhador espera o download simulado, outros podem esperar por páginas diferentes. A aceleração mede a sobreposição dessas esperas e inclui o custo de criar trabalhadores a cada nível.</p>")
escrever("<h2>Comparação entre computadores</h2>")
if len({m[1] for m in dados}) < 3:
    escrever("<p>A coleta disponível ainda não cobre três computadores com contagens distintas de CPUs. "
             "As variações de threads na mesma máquina medem a escalabilidade local. A conclusão sobre diferenças entre computadores depende das coletas restantes.</p>")
if len(dados) > 1:
    for t,n in [("produto",10000000),("matrizes",768),("crawler",63)]:
        escrever(f"<p>{t}, n = {n}, 4 threads: " + " · ".join(
            f"{escape(m[0])} ({m[1]} CPUs), {numero(median(g[t,n,4]))} ms"
            for m,g in dados.items()) + ". Diferenças entre sistemas também podem refletir memória, arquitetura e compilador.</p>")
escrever("""<h2>Fontes</h2><p>Enunciado SO_TP2_2026-2.pdf, UFAM/IComp, fornecido pela equipe
(requisitos, sugestão de aplicação e definição de aceleração). OpenAI Codex (IA), utilizado
na implementação, na automatização dos experimentos e na redação. Tempos provenientes das
execuções registradas nos arquivos CSV do projeto.</p></html>""")
(base / "relatorio.html").write_text(pagina.getvalue(), encoding="utf-8")
