import pygame
import random
import string
import heapq
import math
from core.game import Game

# ============================================================
#  ESTRUCTURAS DE DATOS HÍBRIDAS (Para soportar todas las fases)
# ============================================================

class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))
    def find(self, i):
        if self.parent[i] != i:
            self.parent[i] = self.find(self.parent[i])
        return self.parent[i]
    def union(self, i, j):
        root_i, root_j = self.find(i), self.find(j)
        if root_i != root_j:
            self.parent[root_j] = root_i
            return True
        return False

class FinalGraph:
    def __init__(self, n):
        self.n = n
        self.adj = [[] for _ in range(n)] # Para BFS/DFS
        self.edges = {}      # (u,v) -> {weight, label, capacity}
        self.edge_keys = {}  # label -> (u,v) para input rápido

    def add_edge(self, u, v, w, cap, label):
        # Grafo no dirigido visualmente
        self.adj[u].append(v)
        self.adj[v].append(u)
        
        # Normalizamos llave menor->mayor
        k = (min(u,v), max(u,v))
        self.edges[k] = {'weight': w, 'capacity': cap, 'label': label}
        self.edge_keys[label] = k

# ============================================================
#  CLASE PRINCIPAL: THE CORE
# ============================================================

class MissionFinal:
    def __init__(self, window, cheat_mode=False):
        self.window = window
        self.cheat_mode = cheat_mode # Heredado del Main
        self.game = Game(window)
        self.font = pygame.font.SysFont("consolas", 18)
        self.title_font = pygame.font.SysFont("consolas", 28, bold=True)
        
        self.width, self.height = window.get_size()
        
        # Posiciones en círculo (Estilo Núcleo)
        self.positions = []
        center_x, center_y = self.width // 2, self.height // 2
        radius = 180
        for i in range(8):
            ang = (2 * math.pi / 8) * i
            x = center_x + int(radius * math.cos(ang))
            y = center_y + int(radius * math.sin(ang))
            self.positions.append((x, y))

    def generate_level(self):
        g = FinalGraph(8)
        letters = iter(string.ascii_uppercase)
        
        # Crear un anillo base para asegurar conectividad
        for i in range(8):
            u, v = i, (i+1)%8
            w = random.randint(5, 20)
            cap = random.randint(50, 100)
            lbl = next(letters)
            g.add_edge(u, v, w, cap, lbl)
            
        # Añadir cruces internos (aristas extra)
        for _ in range(6):
            u, v = random.sample(range(8), 2)
            k = (min(u,v), max(u,v))
            if u != v and k not in g.edges:
                w = random.randint(10, 30)
                cap = random.randint(20, 80)
                lbl = next(letters)
                g.add_edge(u, v, w, cap, lbl)
        
        return g

    # ------------------------------------------------------------
    #  SOLVERS (Lógica de las misiones anteriores integrada)
    # ------------------------------------------------------------
    def solve_bfs(self, start, target):
        # Retorna camino de nodos [0, 1, 5...]
        queue = [(start, [start])]
        visited = set([start])
        while queue:
            (vertex, path) = queue.pop(0)
            for neighbor in self.graph.adj[vertex]:
                if neighbor == target:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        return []

    def solve_dijkstra(self, start, target):
        # Retorna lista de etiquetas de aristas ['A', 'C'...]
        pq = [(0, start, [])] # cost, node, edge_labels_path
        visited = {} # node -> min_cost
        
        while pq:
            cost, u, path = heapq.heappop(pq)
            if u in visited and visited[u] <= cost: continue
            visited[u] = cost
            
            if u == target: return path
            
            for v in self.graph.adj[u]:
                k = (min(u,v), max(u,v))
                w = self.graph.edges[k]['weight']
                lbl = self.graph.edges[k]['label']
                if v not in visited or visited[v] > cost + w:
                    heapq.heappush(pq, (cost + w, v, path + [lbl]))
        return []

    def solve_kruskal(self):
        # Retorna lista de etiquetas ordenadas por peso
        edges_flat = []
        for k, data in self.graph.edges.items():
            edges_flat.append((data['weight'], data['label'], k[0], k[1]))
        
        edges_flat.sort() # Ordenar por peso
        uf = UnionFind(self.graph.n)
        mst_labels = []
        
        for w, lbl, u, v in edges_flat:
            if uf.union(u, v):
                mst_labels.append(lbl)
        return mst_labels

    # ------------------------------------------------------------
    #  GAME LOOP PRINCIPAL
    # ------------------------------------------------------------
    def run(self):
        self.lives = 5
        self.graph = self.generate_level()
        
        # --- CONFIGURACIÓN DE FASES ---
        # FASE 1: BFS (Encontrar virus)
        self.target_node = random.randint(3, 7) # Lejos del inicio
        self.current_node = 0
        self.phase = 1
        self.visited_nodes = {0}
        
        # FASE 2: Dijkstra (Ruta segura)
        self.dijkstra_path = []
        self.dijkstra_step = 0
        
        # FASE 3: Kruskal (Reconstruir)
        self.mst_labels = []
        self.mst_step = 0
        self.mst_user_selection = []
        
        # FASE 4: Flow (Sobrecarga)
        self.upload_progress = 0

        running = True
        clock = pygame.time.Clock()

        while running:
            self.game.clear()
            
            # --- DIBUJADO COMÚN (HUD) ---
            self.draw_hud()
            
            # --- DIBUJADO DEL GRAFO SEGÚN FASE ---
            self.draw_graph_phase()

            # --- LÓGICA DE INTERACCIÓN ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    
                    # INPUT FASE 1: Números (Moverse por nodos)
                    if self.phase == 1:
                        if event.unicode.isdigit():
                            try:
                                chosen = int(event.unicode)
                                self.handle_phase_1(chosen)
                            except: pass

                    # INPUT FASE 2 y 3: Letras (Seleccionar aristas)
                    elif self.phase in [2, 3]:
                        key = event.unicode.upper()
                        if key in self.graph.edge_keys:
                            if self.phase == 2: self.handle_phase_2(key)
                            if self.phase == 3: self.handle_phase_3(key)
                    
                    # INPUT FASE 4: Espacio (Machacar)
                    elif self.phase == 4:
                        if event.key == pygame.K_SPACE:
                            self.upload_progress += 4
                            if self.upload_progress >= 100:
                                self.phase = 5 # Win

            # Verificar derrota
            if self.lives <= 0:
                return self.fail_screen()

            if self.phase == 5:
                return self.win_screen()

            pygame.display.update()
            clock.tick(30)

    # ------------------------------------------------------------
    #  MANEJADORES DE FASE (LÓGICA & PISTAS)
    # ------------------------------------------------------------
    
    def handle_phase_1(self, next_node):
        # Lógica BFS/Exploración
        if next_node in self.graph.adj[self.current_node]:
            self.current_node = next_node
            self.visited_nodes.add(next_node)
            if self.current_node == self.target_node:
                # Transición a Fase 2
                self.phase = 2
                self.dijkstra_path = self.solve_dijkstra(0, self.target_node)
                # Reseteamos grafo visual
        else:
            self.lives -= 1
            self.show_error("Nodo no adyacente")

    def handle_phase_2(self, label):
        # Lógica Dijkstra
        if self.dijkstra_step < len(self.dijkstra_path):
            expected = self.dijkstra_path[self.dijkstra_step]
            if label == expected:
                self.dijkstra_step += 1
                if self.dijkstra_step == len(self.dijkstra_path):
                    # Transición a Fase 3
                    self.phase = 3
                    self.mst_labels = self.solve_kruskal()
            else:
                self.lives -= 1
                self.show_error("Esa no es la ruta más corta (Pesos)")

    def handle_phase_3(self, label):
        # Lógica Kruskal
        if label in self.mst_user_selection:
            return # Ya seleccionada
            
        expected = self.mst_labels[self.mst_step]
        
        # Nota: Permitimos seleccionar cualquier arista válida del MST
        # Pero para enseñar Kruskal estricto, exigimos orden de peso
        
        k_user = self.graph.edge_keys[label]
        w_user = self.graph.edges[k_user]['weight']
        
        k_exp = self.graph.edge_keys[expected]
        w_exp = self.graph.edges[k_exp]['weight']
        
        if label == expected:
            self.mst_user_selection.append(label)
            self.mst_step += 1
            if self.mst_step == len(self.mst_labels):
                self.phase = 4
        elif w_user < w_exp:
            self.show_error("Esa arista forma ciclo (Ya conectada)")
            self.lives -= 1
        elif w_user > w_exp:
            self.show_error("Hay una arista más barata disponible")
            self.lives -= 1
        else:
            # Mismo peso pero otra letra
            self.show_error("Orden incorrecto (Sigue la lógica Kruskal)")
            self.lives -= 1

    # ------------------------------------------------------------
    #  SISTEMA DE PISTAS Y DIBUJADO
    # ------------------------------------------------------------
    def draw_hud(self):
        self.game.draw_title("MISIÓN FINAL: THE CORE", 30)
        
        # Barra de Estado
        status_color = (0, 255, 0) if self.lives > 2 else (255, 0, 0)
        self.window.blit(self.font.render(f"VIDAS: {self.lives}", True, status_color), (50, 80))
        
        # PISTAS ADAPTATIVAS
        hint = ""
        sub_hint = ""
        
        if self.phase == 1:
            hint = "FASE 1: RASTREO (BFS)"
            sub_hint = "Pista: Usa las teclas NUMÉRICAS. Muévete nodo a nodo buscando el ROJO."
        elif self.phase == 2:
            hint = "FASE 2: AISLAMIENTO (Dijkstra)"
            sub_hint = "Pista: Escribe las LETRAS del camino con MENOR peso total (Inicio -> Virus)."
        elif self.phase == 3:
            hint = "FASE 3: RECONSTRUCCIÓN (Kruskal)"
            sub_hint = "Pista: Selecciona aristas por orden de PESO (Menor a Mayor) sin ciclos."
        elif self.phase == 4:
            hint = "FASE 4: SOBRECARGA (Max Flow)"
            sub_hint = "Pista: ¡Presiona ESPACIO repetidamente para saturar la red!"
            
        self.window.blit(self.title_font.render(hint, True, (0, 255, 255)), (50, 520))
        self.window.blit(self.font.render(sub_hint, True, (200, 200, 200)), (50, 560))

    def draw_graph_phase(self):
        # Dibujar Aristas
        for (u, v), data in self.graph.edges.items():
            p1, p2 = self.positions[u], self.positions[v]
            color = (50, 50, 50) # Base apagada
            width = 2
            
            # Colores según fase
            if self.phase == 1:
                pass # Todo apagado al inicio
            
            elif self.phase == 2:
                # Mostrar camino acumulado
                if data['label'] in self.dijkstra_path[:self.dijkstra_step]:
                    color = (0, 255, 255) # Cyan activo
                    width = 4
            
            elif self.phase == 3:
                # Mostrar MST acumulado
                if data['label'] in self.mst_user_selection:
                    color = (0, 255, 0) # Verde reconstrucción
                    width = 4
            
            elif self.phase == 4:
                # Efecto RGB Gamer para el final
                if random.random() > 0.7:
                    color = (random.randint(0,255), random.randint(0,255), 255)
                    width = 3
            
            pygame.draw.line(self.window, color, p1, p2, width)
            
            # Etiquetas (Solo fase 2 y 3 necesitan ver pesos/letras)
            if self.phase in [2, 3]:
                mid_x, mid_y = (p1[0]+p2[0])//2, (p1[1]+p2[1])//2
                info = f"{data['label']}:{data['weight']}"
                txt = self.font.render(info, True, (255, 255, 255))
                pygame.draw.rect(self.window, (0,0,0), (mid_x-10, mid_y-10, 40, 20))
                self.window.blit(txt, (mid_x-8, mid_y-10))

        # Dibujar Nodos
        for i, pos in enumerate(self.positions):
            color = (0, 0, 255) # Azul normal
            radius = 20
            
            if self.phase == 1:
                if i == self.current_node: color = (0, 255, 0) # Jugador
                elif i == self.target_node: 
                    # En BFS real no deberías verlo hasta llegar, pero por jugabilidad:
                    if self.cheat_mode: color = (255, 0, 0) 
                    else: color = (0, 0, 100) # Oculto
                elif i in self.visited_nodes: color = (100, 100, 100)
            
            elif self.phase == 2:
                if i == 0: color = (0, 255, 0)
                if i == self.target_node: color = (255, 0, 0)
            
            elif self.phase == 4:
                # Barra de progreso visual en los nodos
                radius = 15 + int(self.upload_progress/10)
                color = (255, int(2.5*self.upload_progress), 0)

            pygame.draw.circle(self.window, color, pos, radius)
            pygame.draw.circle(self.window, (255,255,255), pos, radius, 2)
            
            # IDs
            if self.phase == 1:
                txt = self.font.render(str(i), True, (255,255,255))
                self.window.blit(txt, (pos[0]-5, pos[1]-10))

        # Barra de Carga Fase 4
        if self.phase == 4:
            pygame.draw.rect(self.window, (50,50,50), (200, 100, 400, 30))
            pygame.draw.rect(self.window, (0,255,255), (200, 100, 4*self.upload_progress, 30))

    # ------------------------------------------------------------
    #  UTILIDADES
    # ------------------------------------------------------------
    def show_error(self, msg):
        overlay = pygame.Surface((self.width, 50))
        overlay.fill((255, 0, 0))
        self.window.blit(overlay, (0, self.height//2))
        txt = self.title_font.render(msg, True, (255,255,255))
        self.window.blit(txt, (50, self.height//2 + 10))
        pygame.display.update()
        pygame.time.delay(800)

    def fail_screen(self):
        self.window.fill((0,0,0))
        self.game.draw_title("NÚCLEO CORROMPIDO", 100)
        self.game.draw_subtitle("NEMESIS ha ganado.", 200)
        pygame.display.update()
        pygame.time.delay(3000)

    def win_screen(self):
        while True:
            self.window.fill((0,0,0))
            self.game.draw_title("¡SISTEMA RESTAURADO!", 100)
            self.game.draw_subtitle("Has derrotado a NEMESIS y salvado la red.", 200)
            self.game.draw_menu(["Presiona ESC para Salir"], 400)
            
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return
            pygame.display.update()