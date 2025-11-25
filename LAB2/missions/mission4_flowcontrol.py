import pygame
import time
import random
import string
from core.game import Game
from core.visualizer import VisualGraph


class CapacityGraph:
    def __init__(self, n):
        self.n = n
        self.adj = [[] for _ in range(n)]
        self.capacities = {}     # capacities keyed by (a,b) with a<b
        self.edge_labels = {}

    def add_edge(self, u, v, cap, label=None):
        # undirected adjacency for visualization & label listing,
        # but capacities and flow will be treated as directed (u->v and v->u)
        if v not in self.adj[u]:
            self.adj[u].append(v)
        if u not in self.adj[v]:
            self.adj[v].append(u)
        a, b = (u, v) if u < v else (v, u)
        self.capacities[(a, b)] = cap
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


class Mission4:
    def __init__(self, window, cheat_mode=False):
        self.window = window
        self.cheat_mode = cheat_mode
        self.game = Game(window)
        self.font = pygame.font.SysFont("consolas", 20)

        self.positions = [
            (120, 150), (300, 80), (300, 220),
            (480, 80), (480, 220), (660, 150)
        ]

        self.correct_edges = set()

    # ---------- random graph generator ----------
    def generate_random_capacity_graph(self, n):
        g = CapacityGraph(n)

        # base path to ensure connectivity (0->...->n-1)
        for i in range(1, n):
            cap = random.randint(5, 15)
            g.add_edge(i - 1, i, cap)

        # add some extra edges
        for _ in range(random.randint(2, 4)):
            a, b = random.sample(range(n), 2)
            key = (a, b) if a < b else (b, a)
            if key not in g.capacities and key != (0, n - 1):
                g.add_edge(a, b, random.randint(3, 12))

        g.assign_labels()
        return g

    # ---------- Edmonds-Karp implementation ----------
    def edmonds_karp(self, g, source, sink):
        n = g.n
        # build directed adjacency for algorithm (list neighbours)
        adj = [[] for _ in range(n)]
        capacity = [[0] * n for _ in range(n)]

        # capacities are stored as undirected keyed by (a,b) with a<b
        for (a, b), cap in g.capacities.items():
            # make directed edges both ways with same capacity (since graph visually undirected)
            capacity[a][b] += cap
            capacity[b][a] += cap
            if b not in adj[a]:
                adj[a].append(b)
            if a not in adj[b]:
                adj[b].append(a)

        flow = [[0] * n for _ in range(n)]
        max_flow = 0

        while True:
            # BFS to find shortest augmenting path
            parent = [-1] * n
            q = [source]
            parent[source] = source
            head = 0
            while head < len(q) and parent[sink] == -1:
                u = q[head]; head += 1
                for v in adj[u]:
                    if parent[v] == -1 and capacity[u][v] - flow[u][v] > 0:
                        parent[v] = u
                        q.append(v)

            if parent[sink] == -1:
                break  # no more augmenting paths

            # find bottleneck
            v = sink
            bottleneck = float("inf")
            while v != source:
                u = parent[v]
                bottleneck = min(bottleneck, capacity[u][v] - flow[u][v])
                v = u

            # augment
            v = sink
            while v != source:
                u = parent[v]
                flow[u][v] += bottleneck
                flow[v][u] -= bottleneck
                v = u

            max_flow += bottleneck

        # Build flows dict keyed by undirected (a,b) with a<b: positive net flow from a->b OR b->a
        flows = {}
        for a in range(n):
            for b in adj[a]:
                if a < b:
                    net = flow[a][b] - flow[b][a]  # net flow a->b
                    if net > 0:
                        flows[(a, b)] = net
                    elif net < 0:
                        flows[(a, b)] = -net  # positive flow but in the reverse direction
        return max_flow, flows

    # ---------- run / menu ----------
    def run(self):
        self.lives = 1000 if self.cheat_mode else 5
        self.time_limit = 1000 if self.cheat_mode else 40

        self.g = self.generate_random_capacity_graph(6)
        self.visual = VisualGraph(self.window, self.g, self.positions)

        self.source = 0
        self.sink = self.g.n - 1

        mode = "EDMONDS-KARP"
        running = True

        while running:
            self.game.clear()
            self.game.draw_title("Misión 4 – FlowControl", 36)
            self.game.draw_subtitle("Tema: Flujo Máximo (Edmonds–Karp)", 90)
            self.game.draw_subtitle(f"Algoritmo: {mode}", 120)

            menu = ["ENTER: Iniciar misión", "ESC: Volver"]
            self.game.draw_menu(menu, 160)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        self.interactive_play()
                    if event.key == pygame.K_ESCAPE:
                        running = False

            pygame.display.update()

    # ---------- interactive play ----------
    def interactive_play(self):
        # reset
        self.correct_edges = set()
        self.lives = 1000 if self.cheat_mode else 5
        start_time = time.time()

        # compute solution (max flow and which undirected edges carry positive flow)
        maxflow, flows = self.edmonds_karp(self.g, self.source, self.sink)
        # solution edges are undirected keys (a,b) with positive flow
        solution_edges = set(flows.keys())

        # label -> edge mapping
        label_to_edge = {}
        for (a, b), lbl in self.g.edge_labels.items():
            label_to_edge[lbl] = (a, b) if a < b else (b, a)

        # main loop
        while True:
            elapsed = time.time() - start_time
            remaining = max(0, int(self.time_limit - elapsed))
            if remaining == 0:
                return self.fail_and_restart("Se acabó el tiempo")

            self.window.fill((0, 0, 0))
            # pass correct edges so visualizer paints them green
            self.visual.draw_graph(correct_edges=self.correct_edges)

            # HUD
            self.window.blit(self.font.render(f"Vidas: {self.lives}", True, (255, 80, 80)), (20, 20))
            self.window.blit(self.font.render(f"Tiempo: {remaining}s", True, (255, 255, 0)), (20, 50))
            self.window.blit(self.font.render(f"Flujo máximo: {maxflow}", True, (180, 255, 180)), (20, 90))

            # list capacities and labels
            start_y = 300  # <<< Change this to wherever looks best
            self.window.blit(self.font.render("Aristas (capacidad):", True, (200, 200, 200)), (20, start_y))
            x, y = 20, start_y + 30
            for (a, b), lbl in self.g.edge_labels.items():
                cap = self.g.capacities[(a, b)]
                text = f"{lbl}:{cap}"
                self.window.blit(self.font.render(text, True, (230, 230, 150)), (x, y))
                x += 100
                if x > 680:
                    x = 20
                    y += 26

            # cheat mode shows which edges are in solution and flows
            if self.cheat_mode:
                self.window.blit(self.font.render(f"CHEAT edges: {sorted(solution_edges)}", True, (255, 255, 0)), (20, 420))
                # show flows
                flow_text = ", ".join([f"{self.g.edge_labels.get(e)}={int(f)}" for e, f in flows.items()])
                self.window.blit(self.font.render(f"Flows: {flow_text}", True, (255, 255, 0)), (20, 450))

            pygame.display.update()

            # input handling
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
                        # normalize
                        chosen_edge = (chosen_edge[0], chosen_edge[1]) if chosen_edge[0] < chosen_edge[1] else (chosen_edge[1], chosen_edge[0])

                        if chosen_edge in self.correct_edges:
                            # already selected
                            self.show_error("Arista ya seleccionada")
                            continue

                        if chosen_edge not in solution_edges:
                            self.lives -= 1
                            if self.lives == 0:
                                return self.fail_and_restart("Sin vidas restantes")
                            self.show_error("Arista incorrecta")
                            continue

                        # correct selection
                        self.correct_edges.add(chosen_edge)
                        # win condition: all solution edges revealed
                        if self.correct_edges >= solution_edges:
                            return self.success_message()

    # ---------- utilities ----------
    def fail_and_restart(self, cause):
        self.window.fill((0, 0, 0))
        self.game.draw_title("Fallo – FlowControl", 36)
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
            self.game.draw_title("Flujo seguro establecido", 36)
            self.game.draw_subtitle("El ataque ha sido contenido. NEMESIS ha sido aislado.", 120)
            self.game.draw_subtitle("Presiona ESC para volver", 220)
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return
            pygame.display.update()
