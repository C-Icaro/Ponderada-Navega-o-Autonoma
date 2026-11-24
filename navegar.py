from collections import deque
from time import sleep

import rclpy
from cg_interfaces.srv import MoveCmd

from ler_mapa import ler_mapa


MOVIMENTOS = {"down": (1, 0), "right": (0, 1), "up": (-1, 0), "left": (0, -1)}


def planejar(grade, inicio, alvo):
    """Busca em largura. Cada passo entre células vizinhas tem custo um."""
    fila = deque([inicio])
    anterior = {inicio: None}
    while fila:
        atual = fila.popleft()
        if atual == alvo:
            break
        for direcao, (dl, dc) in MOVIMENTOS.items():
            linha, coluna = atual[0] + dl, atual[1] + dc
            vizinha = (linha, coluna)
            if not (0 <= linha < len(grade) and 0 <= coluna < len(grade[linha])):
                continue
            if grade[linha][coluna] not in ("f", "t") or vizinha in anterior:
                continue
            anterior[vizinha] = (atual, direcao)
            fila.append(vizinha)

    if alvo not in anterior:
        raise ValueError("O alvo está isolado.")
    # Segue os predecessores do alvo até o início e inverte para executar.
    rota = []
    atual = alvo
    while atual != inicio:
        origem, direcao = anterior[atual]
        rota.append((direcao, atual))
        atual = origem
    return list(reversed(rota))


def main():
    with rclpy.init():
        no = rclpy.create_node("navegador")
        grade, inicio, alvo = ler_mapa(no)
        if inicio is None or alvo is None:
            raise SystemExit("Reinicie o mapa para localizar o robô e o alvo.")
        rota = planejar(grade, inicio, alvo)
        print(f"De {inicio} até {alvo}: {len(rota)} passos.", flush=True)
        cliente = no.create_client(MoveCmd, "/move_command")
        if not cliente.wait_for_service(timeout_sec=5):
            raise SystemExit("Serviço de movimento indisponível.")
        for passo, (direcao, esperada) in enumerate(rota, start=1):
            pedido = cliente.call_async(MoveCmd.Request(direction=direcao))
            rclpy.spin_until_future_complete(no, pedido, timeout_sec=5)
            if not pedido.done():
                raise SystemExit("Movimento sem confirmação. Execução interrompida.")
            resposta = pedido.result()
            if not resposta.success or tuple(resposta.robot_pos) != esperada:
                raise SystemExit(f"Movimento divergente no passo {passo}.")
            print(f"{passo}: {direcao} -> {esperada}", flush=True)
            sleep(0.15)


if __name__ == "__main__":
    main()
