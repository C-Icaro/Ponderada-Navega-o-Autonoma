# Ponderada de navegação autônoma

## Como abrir o jogo e testar a navegação

Os comandos abaixo usam Bash no Ubuntu com ROS 2 Lyrical. Abra dois terminais na raiz deste repositório, na pasta que contém `navegar.py`.

### Preparar o simulador uma vez

Com o ROS 2 e o `colcon` instalados, instale o Pygame caso ele ainda falte no Python do sistema:

```bash
sudo apt install python3-pygame
```

Compile o simulador e as interfaces que definem os serviços ROS 2:

```bash
source /opt/ros/lyrical/setup.bash
(cd culling_games && colcon build --packages-up-to cg --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3)
```

### Terminal 1 — abrir o jogo

```bash
source culling_games/install/setup.bash
ros2 run cg maze --map 1.csv
```

Deixe a janela do jogo aberta. Para reproduzir o teste desde a posição inicial, deixe o bloco azul onde ele apareceu.

### Terminal 2 — testar o algoritmo

```bash
source culling_games/install/setup.bash
/usr/bin/python3 ler_mapa.py
/usr/bin/python3 navegar.py
```

O primeiro comando Python consulta o mapa. No `1.csv`, ele mostra uma grade de 29 × 29, com o robô em `(1, 1)` e o alvo em `(14, 14)`. O segundo calcula a rota e move o robô. A última linha esperada é `102: left -> (14, 14)`.

Para repetir o teste, reinicie o tabuleiro pelo segundo terminal. Troque `1.csv` por outro nome, como `3.csv`, para testar outro labirinto. Quando o azul reaparecer na posição inicial, execute o navegador novamente.

```bash
ros2 service call /reset cg_interfaces/srv/Reset "{is_random: false, map_name: '1.csv'}"
/usr/bin/python3 navegar.py
```

### Parte 2 — explorar com o sensor e reproduzir a rota

Com o jogo aberto, use o segundo terminal. Reinicie o mesmo labirinto para começar no ponto de partida da parte 1. Espere o azul reaparecer e deixe o mapeador controlar os movimentos.

```bash
source culling_games/install/setup.bash
ros2 service call /reset cg_interfaces/srv/Reset "{map_name: '1.csv'}"
/usr/bin/python3 mapear.py --salvar /tmp/rota-mapa-1.json
/usr/bin/python3 verificar_rota.py culling_games/src/cg/maps/1.csv /tmp/rota-mapa-1.json
```

O mapeador chama de `(0, 0)` a casa onde começa. Ele registra as oito vizinhas publicadas em `/culling_games/robot_sensors`. A primeira descida revela três casas novas porque as outras casas ao redor já estavam visíveis. Para observar só essa descida, reinicie o mapa 1 e rode `/usr/bin/python3 mapear.py --demo`.

Na exploração, o robô segue uma vizinha livre ainda não visitada. Quando esgota as opções, volta uma casa pelo caminho que guardou. Essa busca em profundidade percorre os corredores acessíveis e devolve o robô à origem. Ele registra o alvo quando o enxerga e deixa a entrada nessa casa para o percurso final, pois tocar no alvo encerra a partida.

De volta à origem, a mesma BFS da parte 1 calcula uma rota usando a grade aprendida. O programa envia cada passo ao serviço `/move_command` e confere a posição devolvida pelo simulador. O CSV original entra apenas na verificação posterior, quando `verificar_rota.py` compara cada direção e coordenada com a referência da parte 1.

No mapa 1, foram **780 movimentos para explorar e voltar**, seguidos de **102 passos até o alvo**. O [registro dessa execução](evidencias/mapa-1.json) contém a grade aprendida e a rota confirmada. Para conferir a evidência salva, execute:

```bash
/usr/bin/python3 verificar_rota.py culling_games/src/cg/maps/1.csv evidencias/mapa-1.json
```

---
## Log de evolução

24/11/2026

11:16 - Comecei executando o culling game do repo do Nicola.

11:21 - O jogo funciona enviando comandos para um nó Ros de teleoperação. J desce, K sobe, L vai pra direita e H vai pra esquerda. Esses comandos controlam um bloco se movendo em um grid (linha, coluna), que representa a movimentação de um robô recebendo os comandos via ROS.

![alt text](image.png)

11:27 - O desafio consiste em encontrar a melhor rota para chegar no ponto vermelho, esse algoritimo deve realizar o mapeamento e comprovar que a melhor rota

11:36 - O jogo tem vários mapas e o algoritmo deve conseguir mapear e chegar no ponto vermelho em todos eles

11:44 - Tela de completude do jogo:

![alt text](image-1.png)

A primeira etapa é encontrar a melhor rota em um mapa conhecido. 

11:56 - Para isso foi aplicado um algoritmo de busca em largura (BFS) na função "planejar" em "navegar.py".

12:07 - O mapa em si é um CSV onde "b" representa uma parede, "f" representa uma casa livre e "t" representa o alvo.

![alt text](image-2.png)

O algoritmo escolhido foi BFS nesse cenário por conta de que os algoritmos Dijkstra e A* seriam mais complexos e o resultado final não seria tão diferente visto as caracteristicas do mapa e a forma de movimentação do bloco azul. O mapa do jogo não tem pesos, então todos 1 para o peso do passo, logo o caminho com menos passos é o melhor caminho, não sendo necessário utilizar Dijkstra.  

12:19 - No código, o Ros2 entra na função main, na criação do nó "navegador". 

![alt text](image-3.png)

rclpy inicia o ros2, rclpy.create_node cria o nó "navegador"

12:27 - def ler_mapa consulta get_map do jogo, espera a resposta do nó do simulador e retorna a grade (29x29), a posição inicial do bloco azul (1,1 no mapa 1) e a posição do alvo (14,14 no mapa 1). 

![alt text](image-4.png)

Com essas informações já é possível chegar no alvo, mas ainda precisamos trasnformar isso numa sequencia de passos.

12:35 - Para isso criamos o dicionário chave:valor "movimentos". 

![alt text](image-5.png)

12:42 - O primeiro While da função planejar cria a fila de investigação das rotas em "fila = deque([inicio])" e guarda a fila de investigações das rotas, depois, o segundo while guarda cada movimento realizado em "rota=[]" que recebe a tupla (diretação, atual). Quando finalizado, os passos são calculados pelo tamanho da lista rota, 102 passos no mapa 1, por exemplo.

![alt text](image-6.png)

13:06 - Resultados da parte 1: Com o mapa conhecido, o robô chegou ao alvo nos 11 mapas testados

| Mapa | Passos confirmados | Chegou ao alvo? |
|---|---:|---|
| `1.csv` | 102 | Sim |
| `2.csv` | 102 | Sim |
| `3.csv` | 192 | Sim |
| `4.csv` | 114 | Sim |
| `5.csv` | 204 | Sim |
| `6.csv` | 110 | Sim |
| `7.csv` | 96 | Sim |
| `8.csv` | 164 | Sim |
| `9.csv` | 190 | Sim |
| `10.csv` | 48 | Sim |
| `test.csv` | 25 | Sim |

13:13 - Na parte 1 recebemos o mapa pelo nó /get_map. Na parte 2 precisamos mapear, visto que não conhecemos o mapa. Para isso fiz o mapear.py 

13:20 - De início não sabemos onde o robõ está no grid, por isso precisamos tomar um ponto referencial no mapa local. Em "def ler_sensor" lemos o tópico que informa o que o robô enxerga. no mapa 1, por exemplo adotamos a posição inicial como (0,0) e leitura.down informa "f", uma posição vazia para movimentação.

![alt text](image-8.png)

13:25 - Como o robô não sabe quais posições estão livres, os pontos que ele não conhece são marcados como "?". A cada movimentação o mapa conhecido cresce em um 3x3 com o robô no centro, dessa forma ele mapeia em todas as direções e avança para a próxima casa livre. 

![alt text](image-7.png)

13:30 - Dessa forma conseguimos explorar o mapa todo e fundamentar o caminho escolhido na etapa 1.

| Mapa | Movimentos para explorar e voltar ao início | Movimentos do início ao alvo | Total de movimentos |
|---|---:|---:|---:|
| `1.csv` | 780 | 102 | 882 |
| `2.csv` | 780 | 102 | 882 |
| `3.csv` | 780 | 192 | 972 |
| `4.csv` | 780 | 114 | 894 |
| `5.csv` | 780 | 204 | 984 |
| `6.csv` | 780 | 110 | 890 |
| `7.csv` | 780 | 96 | 876 |
| `8.csv` | 780 | 164 | 944 |
| `9.csv` | 780 | 190 | 970 |
| `10.csv` | 780 | 48 | 828 |
| `test.csv` | 1.454 | 25 | 1.479 |