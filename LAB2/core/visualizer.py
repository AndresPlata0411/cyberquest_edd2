import pygame
from core.colors import *


class VisualGraph:
    def __init__(self, window, graph, positions):
        self.window = window
        self.graph = graph
        self.positions = positions
        self.font = pygame.font.SysFont("consolas", 22)

    def draw_graph(self, highlight_node=None, highlight_edge=None, visited=None, correct_edges=None):
        if visited is None:
            visited = set()
        if correct_edges is None:
            correct_edges = set()

        # ---- Dibujar aristas ----
        for u in range(self.graph.n):
            for v in self.graph.adj[u]:
                if u < v:  # evitar duplicados

                    # Color por estado
                    edge = (u, v) if u < v else (v, u)
                    if edge in correct_edges:
                        color = GREEN
                    elif highlight_edge == (u, v) or highlight_edge == (v, u):
                        color = YELLOW
                    elif u in visited and v in visited:
                        color = GREEN
                    else:
                        color = WHITE

                    pygame.draw.line(
                        self.window,
                        color,
                        self.positions[u],
                        self.positions[v],
                        2
                    )

                    # ------------------------------------------
                    #         DIBUJAR texto de arista
                    #  (peso + etiqueta si existen en el grafo)
                    # ------------------------------------------
                    key = (u, v)

                    # Label (A, B, C, ...)
                    label = None
                    if hasattr(self.graph, "edge_labels"):
                        label = self.graph.edge_labels.get(key)

                    # Weight OR capacity (Mission 4 uses "capacities")
                    value = None
                    if hasattr(self.graph, "weights"):
                        value = self.graph.weights.get(key)
                    elif hasattr(self.graph, "capacities"):
                        value = self.graph.capacities.get(key)

                    # Draw label/value if available
                    if label is not None or value is not None:
                        mx = (self.positions[u][0] + self.positions[v][0]) // 2
                        my = (self.positions[u][1] + self.positions[v][1]) // 2

                        offset_x = 0
                        offset_y = -14

                        if label is not None and value is not None:
                            txt = f"{label}:{value}"
                        elif label is not None:
                            txt = label
                        else:
                            txt = str(value)

                        text = self.font.render(txt, True, (255, 255, 120))
                        self.window.blit(text, (mx + offset_x, my + offset_y))

        # ---- Dibujar nodos ----
        for i, pos in enumerate(self.positions):

            # Nodo seleccionado
            if i == highlight_node:
                pygame.draw.circle(self.window, CYAN, pos, 28)

            # Nodo ya visitado
            elif i in visited:
                pygame.draw.circle(self.window, (0, 180, 255), pos, 26)

            # Nodo normal
            else:
                pygame.draw.circle(self.window, BLUE, pos, 25)

            # Número del nodo
            label = self.font.render(str(i), True, WHITE)
            self.window.blit(label, (pos[0] - 6, pos[1] - 10))

    # -----------------------------------
    # Animación básica (M1 la usa)
    # -----------------------------------
    def animate_path(self, path, delay=500):
        for node in path:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return

            self.window.fill(BLACK)
            self.draw_graph(highlight_node=node)
            pygame.display.update()
            pygame.time.delay(delay)
