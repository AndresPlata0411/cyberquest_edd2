import pygame, time, random, string
from core.game import Game
from core.visualizer import VisualGraph


# ============================================================
#  ESTRUCTURAS DE DATOS
# ============================================================

class UnionFind:
    """Estructura para detectar ciclos eficientemente."""

    def __init__(self, n):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, i):
        if self.parent[i] != i:
            self.parent[i] = self.find(self.parent[i])
        return self.parent[i]

    def union(self, i, j):
        root_i = self.find(i)
        root_j = self.find(j)
        if root_i != root_j:
            if self.rank[root_i] > self.rank[root_j]:
                self.parent[root_j] = root_i
            else:
                self.parent[root_i] = root_j
                if self.rank[root_i] == self.rank[root_j]:
                    self.rank[root_j] += 1
            return True  # Unión exitosa
        return False  # Ciclo detectado


class WeightedGraphM3:
    def __init__(self, n):
        self.n = n
        self.adj = [[] for _ in range(n)]
        self.weights = {}  # (u, v) -> peso
        self.edge_labels = {}  # (u, v) -> 'A', 'B'...
        self.edges_list = []  # Lista de tuplas (u, v, peso, label)

    def add_edge(self, u, v, w):
        if u > v: u, v = v, u  # Normalizar siempre menor primero
        self.adj[u].append(v)
        self.adj[v].append(u)
        self.weights[(u, v)] = w
        # La etiqueta se asigna después

    def assign_labels(self):
        letters = iter(string.ascii_uppercase)
        self.edges_list = []
        for (u, v), w in self.weights.items():
            try:
                lbl = next(letters)
            except StopIteration:
                lbl = "?"
            self.edge_labels[(u, v)] = lbl
            self.edges_list.append((u, v, w, lbl))


# ============================================================
#  MISIÓN 3 – REBUILDNET (Interactive)
# ============================================================

class Mission3:
    def __init__(self, window, cheat_mode=False):
        self.window = window
        self.cheat_mode = cheat_mode
        self.game = Game(window)
        self.font = pygame.font.SysFont("consolas", 20)

        self.positions = [
            (150, 100), (400, 80), (650, 100),
            (150, 300), (400, 320), (650, 300),
            (400, 500)  # Nodo extra central abajo
        ]

    def generate_scenario(self, n_nodes=7):
        """Genera un grafo conexo con pesos aleatorios."""
        g = WeightedGraphM3(n_nodes)

        # 1. Árbol generador base para asegurar conexidad
        nodes = list(range(n_nodes))
        random.shuffle(nodes)
        for i in range(n_nodes - 1):
            u, v = nodes[i], nodes[i + 1]
            g.add_edge(u, v, random.randint(10, 30))

        # 2. Añadir aristas extra para crear ciclos y opciones
        extra_edges = 6
        for _ in range(extra_edges):
            u, v = random.sample(range(n_nodes), 2)
            if u != v:
                u, v = min(u, v), max(u, v)
                if (u, v) not in g.weights:
                    g.add_edge(u, v, random.randint(15, 99))

        g.assign_labels()
        return g

    def solve_kruskal(self, graph):
        """Devuelve la lista de etiquetas ('A', 'C'...) en orden correcto."""
        # Ordenar todas las aristas por peso
        sorted_edges = sorted(graph.edges_list, key=lambda x: x[2])  # x[2] es peso

        uf = UnionFind(graph.n)
        solution_sequence = []  # Lista de letras correctas
        mst_edges_data = []  # Para verificar

        for u, v, w, lbl in sorted_edges:
            if uf.union(u, v):
                solution_sequence.append(lbl)
                mst_edges_data.append((u, v))

        return solution_sequence

    def run(self):
        # Configuración inicial de partida
        self.lives = 1000 if self.cheat_mode else 5
        self.time_limit = 1000 if self.cheat_mode else 40

        self.graph = self.generate_scenario(7)

        # Usamos VisualGraph igual que las otras misiones
        # Nota: VisualGraph espera 'adj' estándar, que ya tenemos.
        self.visual = VisualGraph(self.window, self.graph, self.positions)

        running = True
        while running:
            self.game.clear()
            self.game.draw_title("Misión 3 – RebuildNet", 30)
            self.game.draw_subtitle("Tema: Árbol de Expansión Mínima (Kruskal)", 80)

            menu = [
                "OBJETIVO: Reconstruir la red al menor costo.",
                "1. Selecciona aristas (letras A-Z) en orden.",
                "2. Empieza por la más barata.",
                "3. No formes ciclos (circuitos cerrados).",
                "",
                "ENTER: Iniciar Misión",
                "ESC: Volver"
            ]
            self.game.draw_menu(menu, 150)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        self.interactive_play()
                    if event.key == pygame.K_ESCAPE:
                        running = False

            pygame.display.update()

    def interactive_play(self):
        # Calcular solución correcta (Secuencia de teclas)
        solution_labels = self.solve_kruskal(self.graph)

        # Mapeo de Tecla -> Datos de Arista para validación rápida
        label_map = {lbl: (u, v, w) for u, v, w, lbl in self.graph.edges_list}

        # Estado del jugador
        current_step = 0
        selected_edges = []  # Lista de tuplas (u, v) para dibujar en CYAN

        running = True
        start_time = time.time()

        while running:
            # --- LÓGICA DE TIEMPO ---
            elapsed = time.time() - start_time
            remaining = max(0, int(self.time_limit - elapsed))

            if remaining == 0:
                return self.fail_and_restart("¡Tiempo agotado! La red colapsó.")

            # --- DIBUJADO ---
            self.window.fill((0, 0, 0))

            # 1. Dibujar Grafo base (Gris) + Seleccionados (Cyan)
            # (Reutilizamos lógica manual similar a Mission 2 para control total)
            for u, v, w, lbl in self.graph.edges_list:
                color = (50, 50, 50)  # Gris apagado
                width = 2

                # Si está seleccionada, cambiar color
                if (u, v) in selected_edges or (v, u) in selected_edges:
                    color = (0, 255, 255)  # Cyan neón
                    width = 5

                p1 = self.positions[u]
                p2 = self.positions[v]
                pygame.draw.line(self.window, color, p1, p2, width)

                # Dibujar Etiqueta y Peso
                mid_x = (p1[0] + p2[0]) // 2
                mid_y = (p1[1] + p2[1]) // 2

                # Fondo etiqueta
                pygame.draw.rect(self.window, (0, 0, 0), (mid_x - 10, mid_y - 10, 40, 20))
                txt = self.font.render(f"{lbl}:{w}", True, (255, 255, 255))
                self.window.blit(txt, (mid_x - 8, mid_y - 10))

            # 2. Dibujar Nodos
            for i, pos in enumerate(self.positions):
                pygame.draw.circle(self.window, (0, 200, 100), pos, 15)
                id_txt = self.font.render(str(i), True, (0, 0, 0))
                self.window.blit(id_txt, (pos[0] - 5, pos[1] - 10))

            # 3. HUD (Vidas, Tiempo, Instrucción)
            self.window.blit(self.font.render(f"Vidas: {self.lives}", True, (255, 50, 50)), (20, 20))
            self.window.blit(self.font.render(f"Tiempo: {remaining}s", True, (255, 255, 0)), (20, 50))

            next_msg = "Busca la conexión más barata..."
            if remaining < 10: next_msg = "¡RÁPIDO!"
            self.window.blit(self.font.render(next_msg, True, (0, 255, 255)), (20, 550))

            # CHEAT MODE
            if self.cheat_mode:
                upcoming = "".join(solution_labels[current_step:])
                self.window.blit(self.font.render(f"CHEAT: {upcoming}", True, (255, 0, 255)), (20, 500))

            pygame.display.update()

            # --- INPUT ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return  # Sale al menú principal si el loop superior lo maneja

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return

                    # Detectar letra
                    key_name = pygame.key.name(event.key).upper()
                    if len(key_name) == 1 and key_name in label_map:

                        # Validar jugada
                        expected_label = solution_labels[current_step]

                        if key_name == expected_label:
                            # CORRECTO
                            u, v, w = label_map[key_name]
                            selected_edges.append((u, v))
                            current_step += 1

                            # Victoria?
                            if current_step == len(solution_labels):
                                return self.success_message()
                        else:
                            # INCORRECTO
                            self.lives -= 1
                            if self.lives <= 0:
                                return self.fail_and_restart("Sistema crítico: Sin vidas.")

                            # Mensaje de error específico
                            user_w = label_map[key_name][2]
                            correct_w = label_map[expected_label][2]

                            if user_w > correct_w:
                                self.show_error("¡Muy caro! Hay una opción mejor.")
                            elif user_w < correct_w:
                                # Esto pasaría si elige una barata que forma ciclo (que ya nos saltamos)
                                self.show_error("¡Eso crea un ciclo (circuito)!")
                            else:
                                # Mismo peso pero orden interno diferente o ciclo
                                self.show_error("Orden incorrecto o ciclo.")

    # ============================================================
    #  PANTALLAS DE FINALIZACIÓN
    # ============================================================
    def fail_and_restart(self, cause):
        self.window.fill((0, 0, 0))
        self.game.draw_title("CONEXIÓN FALLIDA", 40)
        self.game.draw_subtitle(cause, 150)
        self.game.draw_subtitle("Reiniciando protocolos...", 250)
        pygame.display.update()
        pygame.time.delay(2000)
        return self.run()  # Reiniciar misión

    def show_error(self, text):
        # Pequeño flash rojo
        overlay = pygame.Surface(self.window.get_size())
        overlay.set_alpha(100)
        overlay.fill((255, 0, 0))
        self.window.blit(overlay, (0, 0))

        # Texto
        err_surf = self.font.render(text, True, (255, 255, 255))
        rect = err_surf.get_rect(center=(self.window.get_width() // 2, self.window.get_height() // 2))
        pygame.draw.rect(self.window, (0, 0, 0), rect.inflate(20, 20))
        self.window.blit(err_surf, rect)

        pygame.display.update()
        pygame.time.delay(1000)

    def success_message(self):
        while True:
            self.game.clear()
            self.game.draw_title("RED RESTAURADA", 40)
            self.game.draw_subtitle("Todos los servidores están sincronizados.", 120)
            self.game.draw_subtitle("Eficiencia máxima lograda (MST).", 170)
            self.game.draw_subtitle("Presiona ESC para volver al menú", 300)

            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return

            pygame.display.update()