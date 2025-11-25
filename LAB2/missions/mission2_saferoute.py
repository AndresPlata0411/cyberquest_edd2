import pygame, time, random, string
from core.game import Game
from core.visualizer import VisualGraph


# ============================================================
#  GRAFO PONDERADO
# ============================================================
class WeightedGraph:
    def __init__(self, n):
        self.n = n
        self.adj = [[] for _ in range(n)]
        self.weights = {}
        self.edge_labels = {}

    def add_edge(self, u, v, w, label=None):
        self.adj[u].append(v)
        self.adj[v].append(u)
        a, b = (u, v) if u < v else (v, u)
        self.weights[(a, b)] = w
        if label:
            self.edge_labels[(a, b)] = label

    def assign_labels(self):
        letters = iter(string.ascii_uppercase)
        for a in range(self.n):
            for b in self.adj[a]:
                if a < b:
                    if (a, b) not in self.edge_labels:
                        try:
                            self.edge_labels[(a, b)] = next(letters)
                        except StopIteration:
                            self.edge_labels[(a, b)] = f"E{len(self.edge_labels)}"


# ============================================================
#  MISION 2 – SAFEROUTE
# ============================================================
class Mission2:
    def __init__(self, window, cheat_mode=False):
        self.window = window
        self.cheat_mode = cheat_mode
        self.game = Game(window)
        self.font = pygame.font.SysFont("consolas", 20)

        self.server_names = [
            "Centro de Control", "Firewall Oeste", "Servidor Registros",
            "Enlace Frontera", "Router Externo", "Nodo Infectado"
        ]

        self.positions = [
            (150, 150), (325, 90), (325, 230),
            (500, 90), (500, 230), (700, 150)
        ]

        self.correct_edges = set()

    # ============================================================
    #  🔥 PARCHE IMPLEMENTADO: GENERAR CAMINO OBLIGATORIO 0-5
    # ============================================================
    def generate_random_weighted_graph(self, n):
        g = WeightedGraph(n)

        # --- CAMINO PRINCIPAL OBLIGATORIO: 0→1→2→3→4→5 ---
        for i in range(1, n):
            w = random.randint(3, 12)
            g.add_edge(i - 1, i, w)

        # --- ARISTAS EXTRA (evitar atajo 0→5) ---
        for _ in range(random.randint(1, 3)):
            a, b = random.sample(range(n), 2)
            key = (a, b) if a < b else (b, a)

            # evitar duplicados y evitar conectar directamente 0-5
            if key not in g.weights and key != (0, n - 1):
                g.add_edge(a, b, random.randint(4, 15))

        # asignar etiquetas a TODAS las aristas
        g.assign_labels()
        return g

    # -------------------------
    # DIJKSTRA
    # -------------------------
    def dijkstra_path(self, g, start, target):
        import heapq

        dist = [float("inf")] * g.n
        parent = [-1] * g.n
        dist[start] = 0
        pq = [(0, start)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            if u == target:
                break
            for v in g.adj[u]:
                w = g.weights[(u, v) if u < v else (v, u)]
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    parent[v] = u
                    heapq.heappush(pq, (dist[v], v))

        if dist[target] == float("inf"):
            return None, float("inf")

        path = []
        cur = target
        while cur != -1:
            path.append(cur)
            cur = parent[cur]

        return list(reversed(path)), dist[target]

    # -------------------------
    # FLOYD
    # -------------------------
    def floyd_path(self, g, start, target):
        n = g.n
        INF = float("inf")
        dist = [[INF] * n for _ in range(n)]
        nxt = [[-1] * n for _ in range(n)]

        for i in range(n):
            dist[i][i] = 0
            nxt[i][i] = i

        for (u, v), w in g.weights.items():
            dist[u][v] = w
            dist[v][u] = w
            nxt[u][v] = v
            nxt[v][u] = u

        for k in range(n):
            for i in range(n):
                for j in range(n):
                    if dist[i][k] + dist[k][j] < dist[i][j]:
                        dist[i][j] = dist[i][k] + dist[k][j]
                        nxt[i][j] = nxt[i][k]

        if dist[start][target] == INF:
            return None, INF

        path = [start]
        u = start
        while u != target:
            u = nxt[u][target]
            if u == -1:
                return None, INF
            path.append(u)

        return path, dist[start][target]

    # -------------------------
    # MENÚ
    # -------------------------
    def run(self):
        self.lives = 1000 if self.cheat_mode else 5
        self.time_limit = 1000 if self.cheat_mode else 25

        self.g = self.generate_random_weighted_graph(6)
        self.visual = VisualGraph(self.window, self.g, self.positions)

        self.source = 0
        self.target = self.g.n - 1

        mode = "DIJKSTRA"
        running = True

        while running:
            self.game.clear()
            self.game.draw_title("Misión 2 – SafeRoute", 36)
            self.game.draw_subtitle(f"Objetivo: Aislar {self.server_names[self.target]}", 90)
            self.game.draw_subtitle(f"Algoritmo: {mode}", 120)

            menu = ["D: Dijkstra", "F: Floyd-Warshall",
                    "ENTER: Iniciar misión", "ESC: Volver"]
            self.game.draw_menu(menu, 160)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_d:
                        mode = "DIJKSTRA"
                    if event.key == pygame.K_f:
                        mode = "FLOYD"
                    if event.key == pygame.K_RETURN:
                        self.interactive_play(mode)
                    if event.key == pygame.K_ESCAPE:
                        running = False

            pygame.display.update()

    # ============================================================
    #  INTERACTIVE PLAY (Simplificado)
    # ============================================================
    def interactive_play(self, mode):
        self.correct_edges = set()

        if mode == "DIJKSTRA":
            solution, total_cost = self.dijkstra_path(self.g, self.source, self.target)
        else:
            solution, total_cost = self.floyd_path(self.g, self.source, self.target)

        if solution is None:
            return self.fail_and_restart("No existe ruta segura")

        solution_edges = []
        for i in range(len(solution) - 1):
            a, b = solution[i], solution[i + 1]
            solution_edges.append((a, b) if a < b else (b, a))

        label_to_edge = {}
        for (a, b), lbl in self.g.edge_labels.items():
            label_to_edge[lbl] = (a, b) if a < b else (b, a)

        step = 0

        # ---------------- LOOP DEL JUEGO ----------------
        while True:
            start_time = time.time()

            while True:
                elapsed = time.time() - start_time
                remaining = max(0, int(self.time_limit - elapsed))
                if remaining == 0:
                    return self.fail_and_restart("Se acabó el tiempo")

                self.window.fill((0, 0, 0))
                self.visual.draw_graph(correct_edges=self.correct_edges)

                self.window.blit(self.font.render(f"Vidas: {self.lives}", True, (255, 80, 80)), (20, 20))
                self.window.blit(self.font.render(f"Tiempo: {remaining}s", True, (255, 255, 0)), (20, 50))
                self.window.blit(self.font.render(f"Coste mínimo: {total_cost}",
                                                  True, (180, 255, 180)), (20, 90))

                self.window.blit(self.font.render("Aristas:", True, (200, 200, 200)), (20, 500))
                x, y = 20, 530
                for (a, b), lbl in self.g.edge_labels.items():
                    w = self.g.weights[(a, b)]
                    self.window.blit(self.font.render(f"{lbl}:{w}", True, (230, 230, 150)), (x, y))
                    x += 90
                    if x > 700:
                        x = 20
                        y += 26

                if self.cheat_mode:
                    self.window.blit(self.font.render(f"CHEAT: {solution}",
                                                      True, (255, 255, 0)), (20, 470))

                pygame.display.update()

                # ---------------- INPUT ----------------
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            return

                        key = event.unicode.upper()
                        if len(key) == 1 and key.isalpha():

                            if key not in label_to_edge:
                                self.lives -= 1
                                if self.lives == 0:
                                    return self.fail_and_restart("Sin vidas restantes")
                                self.show_error("Etiqueta desconocida")
                                continue

                            chosen_edge = label_to_edge[key]
                            expected_edge = solution_edges[step]

                            if chosen_edge != expected_edge:
                                self.lives -= 1
                                if self.lives == 0:
                                    return self.fail_and_restart("Sin vidas restantes")
                                self.show_error("Arista incorrecta")
                                continue
                            self.correct_edges.add(expected_edge)
                            step += 1
                            if step == len(solution_edges):
                                return self.success_message()

                            break

    # ============================================================
    #  UTILIDADES
    # ============================================================
    def fail_and_restart(self, cause):
        self.window.fill((0, 0, 0))
        self.game.draw_title("Fallo – SafeRoute", 36)
        self.game.draw_subtitle(cause, 150)
        self.game.draw_subtitle("Reiniciando...", 240)
        pygame.display.update()
        pygame.time.delay(1200)
        return self.run()

    def show_error(self, text):
        self.window.fill((20, 0, 0))
        self.game.draw_title("Error", 40)
        self.game.draw_subtitle(text, 150)
        pygame.display.update()
        pygame.time.delay(900)

    def success_message(self):
        while True:
            self.game.clear()
            self.game.draw_title("Ruta Segura Establecida", 36)
            self.game.draw_subtitle("Sistema aislado con éxito.", 120)
            self.game.draw_subtitle("Presiona ESC para volver", 220)

            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return

            pygame.display.update()
