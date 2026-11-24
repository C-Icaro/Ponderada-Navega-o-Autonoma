import rclpy
from cg_interfaces.srv import GetMap


def ler_mapa(no):
    cliente = no.create_client(GetMap, "/get_map")
    if not cliente.wait_for_service(timeout_sec=5):
        raise SystemExit("Abra o simulador para disponibilizar /get_map.")

    pedido = cliente.call_async(GetMap.Request())
    rclpy.spin_until_future_complete(no, pedido, timeout_sec=5)
    if not pedido.done():
        raise SystemExit("O simulador não respondeu em cinco segundos.")
    resposta = pedido.result()
    linhas, colunas = resposta.occupancy_grid_shape
    celulas = resposta.occupancy_grid_flattened
    grade = [celulas[i * colunas:(i + 1) * colunas] for i in range(linhas)]
    inicio = alvo = None
    for linha, valores in enumerate(grade):
        for coluna, valor in enumerate(valores):
            if valor == "r":
                inicio = (linha, coluna)
            elif valor == "t":
                alvo = (linha, coluna)
    return grade, inicio, alvo


def main():
    with rclpy.init():
        no = rclpy.create_node("leitor_do_mapa")
        grade, inicio, alvo = ler_mapa(no)
        print(f"Mapa com {len(grade)} linhas e {len(grade[0])} colunas")
        print(f"Robô em {inicio}")
        if alvo is not None:
            print(f"Alvo em {alvo}")


if __name__ == "__main__":
    main()
