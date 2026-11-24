"""Compara a rota registrada pelo robô com a referência da parte 1."""

import argparse
import csv
import json
from pathlib import Path

from navegar import planejar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Mapa original usado na parte 1")
    parser.add_argument("registro", type=Path, help="JSON produzido por mapear.py")
    args = parser.parse_args()
    with args.csv.open(newline="") as arquivo:
        grade = list(csv.reader(arquivo))
    pontos = {valor: (l, c) for l, linha in enumerate(grade)
              for c, valor in enumerate(linha) if valor in ("r", "t")}
    referencia = planejar(grade, pontos["r"], pontos["t"])

    dados = json.loads(args.registro.read_text())
    linha, coluna = dados["origem_no_jogo"]
    if (linha, coluna) != pontos["r"]:
        raise SystemExit("A exploração começou fora da posição inicial do CSV.")
    executada = [(direcao, (linha + l, coluna + c))
                 for direcao, (l, c) in dados["rota_local"]]
    if executada != referencia:
        raise SystemExit("A rota executada diverge da referência.")
    print(f"Conferidos {len(referencia)} passos: mesmas direções e posições da parte 1.")


if __name__ == "__main__":
    main()
