"""Executar na raiz do projeto após make. Preserva as amostras individuais."""
import argparse
import csv
import platform
import random
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("saida", type=Path)
parser.add_argument("--maquina", required=True)
parser.add_argument("--cpus", type=int, required=True, help="CPUs lógicas disponíveis")
args = parser.parse_args()
if args.cpus < 1:
    parser.error("A contagem de CPUs deve ser positiva")

casos = {"produto": [10000, 100000, 1000000, 5000000, 10000000],
         "matrizes": [64, 128, 256, 512, 768],
         "crawler": [63]}
rng = random.Random(2026)
linhas = []
for tarefa, tamanhos in casos.items():
    for n in tamanhos:
        referencia = None
        for rodada in range(6):
            ordem = [0, 1, 2, 4, 8]
            rng.shuffle(ordem)
            for p in ordem:
                comando = [f"bin/{tarefa}_{'par' if p else 'seq'}", str(n)]
                if tarefa == "crawler":
                    comando.append("3")
                if p:
                    comando.append(str(p))
                if tarefa == "crawler":
                    comando.append("--silencioso")
                saida = subprocess.check_output(comando, text=True)
                campos = dict(item.split("=") for item in saida.split())
                valor = int(campos["resultado"])
                if referencia is None:
                    referencia = valor
                if referencia != valor or (tarefa == "crawler" and valor != n):
                    raise ValueError(f"Resultado divergente em {comando}")
                if rodada:
                    linhas.append([args.maquina, args.cpus, platform.platform(), tarefa,
                                   n, p, rodada, campos["milissegundos"], valor])

args.saida.parent.mkdir(parents=True, exist_ok=True)
with args.saida.open("x", newline="") as arquivo:
    writer = csv.writer(arquivo, lineterminator="\n")
    writer.writerow(["maquina", "cpus", "sistema", "tarefa", "n", "threads", "rodada",
                     "milissegundos", "resultado"])
    writer.writerows(linhas)
print(f"{len(linhas)} amostras em {args.saida}")
