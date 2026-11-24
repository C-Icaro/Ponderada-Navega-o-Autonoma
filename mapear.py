import argparse
import json
from pathlib import Path

import rclpy
from cg_interfaces.msg import RobotSensors
from cg_interfaces.srv import MoveCmd
from rclpy.qos import qos_profile_sensor_data
from rclpy.wait_for_message import wait_for_message


from navegar import MOVIMENTOS, planejar


VIZINHAS = {
    "up": (-1, 0), "down": (1, 0),
    "left": (0, -1), "right": (0, 1),
    "up_left": (-1, -1), "up_right": (-1, 1),
    "down_left": (1, -1), "down_right": (1, 1),
}


def registrar_leitura(mapa, posicao, leitura):
    linha, coluna = posicao
    for direcao, (dl, dc) in VIZINHAS.items():
        vizinha = (linha + dl, coluna + dc)
        mapa[vizinha] = getattr(leitura, direcao)


def ler_sensor(no):
    recebeu, leitura = wait_for_message(
        RobotSensors, no, "/culling_games/robot_sensors",
        qos_profile=qos_profile_sensor_data, time_to_wait=5,
    )
    if not recebeu:
        raise SystemExit("Sem leitura do sensor. Confira se o jogo está aberto.")
    return leitura


def mostrar_mapa(mapa, posicao):
    for linha in range(-2, 4):
        casas = []
        for coluna in range(-2, 3):
            casa = (linha, coluna)
            casas.append("R" if casa == posicao else mapa.get(casa, "?"))
        print(" ".join(casas))


def demonstrar(no):
    posicao = (0, 0)  # Origem local: onde o robô fez a primeira leitura.
    mapa = {posicao: "f"}
    registrar_leitura(mapa, posicao, ler_sensor(no))
    print("Antes de descer:")
    mostrar_mapa(mapa, posicao)

    abaixo = (posicao[0] + 1, posicao[1])
    if mapa[abaixo] != "f":
        print("A casa abaixo não está livre. O robô ficou parado.")
        return
    cliente = no.create_client(MoveCmd, "/move_command")
    if not cliente.wait_for_service(timeout_sec=5):
        raise SystemExit("Serviço de movimento indisponível.")
    pedido = cliente.call_async(MoveCmd.Request(direction="down"))
    rclpy.spin_until_future_complete(no, pedido, timeout_sec=5)
    if not pedido.done() or not pedido.result().success:
        raise SystemExit("Descida sem confirmação. Mapeamento interrompido.")

    posicao = abaixo
    print("Posição no jogo:", tuple(pedido.result().robot_pos))
    conhecidas = set(mapa)
    registrar_leitura(mapa, posicao, ler_sensor(no))
    print("Depois de descer:")
    mostrar_mapa(mapa, posicao)
    for casa in sorted(mapa.keys() - conhecidas):
        print("Casa descoberta:", casa, mapa[casa])


def mover(cliente, no, direcao, destino, origem_global):
    pedido = cliente.call_async(MoveCmd.Request(direction=direcao))
    rclpy.spin_until_future_complete(no, pedido, timeout_sec=5)
    if not pedido.done() or not pedido.result().success:
        raise SystemExit(f"Passo sem confirmação: {direcao}.")
    linha, coluna = map(int, pedido.result().robot_pos)
    origem = (linha - destino[0], coluna - destino[1])
    if origem_global is not None and origem != origem_global:
        raise SystemExit("A posição informada pelo jogo divergiu da posição local.")
    return origem


def explorar(no, cliente):
    inicio = (0, 0)
    mapa = {inicio: "f"}
    visitadas = {inicio}
    # Pilha do caminho atual. Ao esgotar uma casa, refazemos o último passo.
    caminho = [inicio]
    oposta = {"up": "down", "down": "up", "left": "right", "right": "left"}
    ida = []
    origem_global = None
    passos = 0
    registrar_leitura(mapa, inicio, ler_sensor(no))
    while caminho:
        linha, coluna = caminho[-1]
        for direcao, (dl, dc) in MOVIMENTOS.items():
            vizinha = (linha + dl, coluna + dc)
            if mapa.get(vizinha) == "f" and vizinha not in visitadas:
                origem_global = mover(cliente, no, direcao, vizinha, origem_global)
                visitadas.add(vizinha)
                caminho.append(vizinha)
                ida.append(direcao)
                registrar_leitura(mapa, vizinha, ler_sensor(no))
                passos += 1
                break
        else:
            caminho.pop()
            if caminho:
                mover(cliente, no, oposta[ida.pop()], caminho[-1], origem_global)
                passos += 1
    return mapa, origem_global, passos


def rota_aprendida(mapa):
    alvos = [pos for pos, valor in mapa.items() if valor == "t"]
    if len(alvos) != 1:
        raise SystemExit("A exploração não encontrou um alvo único acessível.")
    # A grade pode incluir coordenadas locais negativas.
    linhas, colunas = zip(*mapa)
    topo, esquerda = min(linhas), min(colunas)
    grade = [[mapa.get((l, c), "?") for c in range(esquerda, max(colunas) + 1)]
             for l in range(topo, max(linhas) + 1)]
    alvo = alvos[0]
    rota = planejar(grade, (-topo, -esquerda), (alvo[0] - topo, alvo[1] - esquerda))
    return [(d, (l + topo, c + esquerda)) for d, (l, c) in rota]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Mostrar a primeira descida.")
    parser.add_argument("--salvar", type=Path, help="Salvar mapa local e rota em JSON.")
    args = parser.parse_args()
    with rclpy.init():
        no = rclpy.create_node("mapeador")
        if args.demo:
            demonstrar(no)
            return
        cliente = no.create_client(MoveCmd, "/move_command")
        if not cliente.wait_for_service(timeout_sec=5):
            raise SystemExit("Serviço de movimento indisponível.")
        mapa, origem, passos = explorar(no, cliente)
        rota = rota_aprendida(mapa)
        print(f"Exploração: {passos} movimentos, {len(mapa)} casas observadas. Retorno ao início.", flush=True)
        for direcao, destino in rota:
            origem = mover(cliente, no, direcao, destino, origem)
        print(f"Chegada confirmada: {len(rota)} passos desde a origem.", flush=True)
        if args.salvar:
            linhas, colunas = zip(*mapa)
            grade = ["".join(mapa.get((l, c), "?") for c in range(min(colunas), max(colunas) + 1))
                     for l in range(min(linhas), max(linhas) + 1)]
            dados = {"origem_no_jogo": origem, "canto_superior_local": [min(linhas), min(colunas)],
                     "grade": grade, "passos_exploracao": passos, "rota_local": rota}
            args.salvar.write_text(json.dumps(dados, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
