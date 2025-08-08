import pgzrun
import random
import math
from pygame import Rect

# Configurações da janela do jogo
TITLE = "Roguelike Labirinto"
WIDTH = 800
HEIGHT = 640
CELL_SIZE = 32
ROWS = HEIGHT // CELL_SIZE  # 20 linhas
COLS = WIDTH // CELL_SIZE   # 25 colunas

# Estado inicial do jogo
game_state = "menu"
music_on = True  # Controla música de fundo ligada/desligada
walls = set()    # Conjunto de posições de paredes no labirinto
map_data = []    # Representação da matriz do mapa
hero = None      # Instância do herói
enemies = []     # Lista de inimigos

# Botões do menu principal (label, retângulo, ação)
buttons = [
    {"label": "Start Game", "rect": Rect(0, 0, 200, 40), "action": "start"},
    {"label": "Toggle Music", "rect": Rect(0, 0, 200, 40), "action": "toggle_music"},
    {"label": "Exit", "rect": Rect(0, 0, 200, 40), "action": "exit"},
]

# Botão para reiniciar o jogo na tela de game over
restart_button = {"label": "RESTART", "rect": Rect(0, 0, 200, 40), "action": "restart"}

# Retângulo para o botão de ligar/desligar música durante o jogo (no topo direito)
music_toggle_rect = Rect(WIDTH - 140, 10, 130, 30)

# Cores usadas no jogo
bg_color = (30, 30, 30)
menu_color = (50, 50, 150)
font_color = (255, 255, 255)
wall_color = (100, 100, 100)
exit_color = (0, 200, 0)


def play_music():
    """
    Controla a reprodução da música de fundo.
    Se music_on for True, toca a música em loop com volume 0.5.
    Se False, para a música.
    """
    if music_on:
        music.play("background")  # arquivo 'background.ogg' deve estar na pasta sounds
        music.set_volume(0.5)
    else:
        music.stop()


def generate_maze():
    """
    Gera o labirinto usando algoritmo de backtracking.
    As paredes são representadas por '#', os caminhos por '.'.
    Depois abre algumas paredes para criar múltiplos caminhos.
    Preenche o conjunto walls com as posições das paredes.
    """
    global walls, map_data
    walls.clear()
    map_data = [["#" for _ in range(COLS)] for _ in range(ROWS)]

    visited = set()
    stack = [(1, 1)]
    map_data[1][1] = "."
    visited.add((1, 1))
    map_data[ROWS - 2][COLS - 2] = "."

    def neighbors(x, y):
        dirs = [(-2, 0), (2, 0), (0, -2), (0, 2)]  # Movimentos pulando uma célula para corredores mais largos
        random.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if 1 <= nx < COLS - 1 and 1 <= ny < ROWS - 1 and (nx, ny) not in visited:
                yield (nx, ny, dx // 2, dy // 2)

    # Algoritmo de backtracking para criar o labirinto
    while stack:
        x, y = stack[-1]
        for nx, ny, wx, wy in neighbors(x, y):
            map_data[ny][nx] = "."
            map_data[y + wy][x + wx] = "."
            visited.add((nx, ny))
            stack.append((nx, ny))
            break
        else:
            stack.pop()

    # Abre algumas paredes para aumentar complexidade e múltiplos caminhos
    wall_positions = []
    for y in range(1, ROWS - 1):
        for x in range(1, COLS - 1):
            if map_data[y][x] == "#":
                adj = 0
                for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < COLS and 0 <= ny < ROWS and map_data[ny][nx] == ".":
                        adj += 1
                if adj >= 2:
                    wall_positions.append((x, y))

    openings = min(10, len(wall_positions))  # Limita o número de aberturas
    for _ in range(openings):
        wx, wy = random.choice(wall_positions)
        map_data[wy][wx] = "."
        wall_positions.remove((wx, wy))

    # Atualiza conjunto de paredes
    walls.clear()
    for y in range(ROWS):
        for x in range(COLS):
            if map_data[y][x] == "#":
                walls.add((x, y))


class Character:
    """
    Classe base para personagens (herói e inimigos).
    Controla movimentação, animação e desenho.
    """

    def __init__(self, sprite_prefix, x, y):
        self.sprite_prefix = sprite_prefix
        self.grid_x = x
        self.grid_y = y
        self.x = x * CELL_SIZE
        self.y = y * CELL_SIZE
        self.target_x = self.x
        self.target_y = self.y
        self.speed = 4
        self.moving = False
        self.state = "idle"
        self.facing = "right"
        self.anim_timer = 0
        self.anim_frame = 0

    def update(self):
        # Atualiza posição interpolando para movimentação suave
        if self.moving:
            dx = self.target_x - self.x
            dy = self.target_y - self.y
            dist = math.hypot(dx, dy)
            if dist < self.speed:
                self.x = self.target_x
                self.y = self.target_y
                self.moving = False
                self.state = "idle"
            else:
                angle = math.atan2(dy, dx)
                self.x += self.speed * math.cos(angle)
                self.y += self.speed * math.sin(angle)
        self.animate()

    def move_to(self, new_x, new_y):
        # Move personagem no grid se a posição for válida e não tiver parede
        if not (0 <= new_x < COLS and 0 <= new_y < ROWS):
            return
        if (new_x, new_y) in walls:
            return
        self.grid_x = new_x
        self.grid_y = new_y
        self.target_x = new_x * CELL_SIZE
        self.target_y = new_y * CELL_SIZE
        self.moving = True
        self.state = "walk"

    def animate(self):
        # Controla alternância das frames de animação
        self.anim_timer += 1
        if self.anim_timer >= 10:
            self.anim_frame = (self.anim_frame + 1) % 2
            self.anim_timer = 0

    def draw(self):
        # Desenha sprite baseado no estado e direção
        suffix = "walk" if self.state == "walk" else "idle"
        direction = "1" if self.facing == "left" else "2"
        frame = f"{self.sprite_prefix}_{suffix}{direction}"
        screen.blit(frame, (self.x, self.y))


current_direction = None  # Direção atual da tecla pressionada


class Hero(Character):
    """
    Personagem controlado pelo jogador.
    """

    def __init__(self, x, y):
        super().__init__("hero", x, y)
        self.alive = True

    def handle_input(self, direction):
        # Move herói baseado na direção da tecla se não estiver se movendo
        if self.moving:
            return
        dx, dy = 0, 0
        if direction == "left":
            dx = -1
            self.facing = "left"
        elif direction == "right":
            dx = 1
            self.facing = "right"
        elif direction == "up":
            dy = -1
        elif direction == "down":
            dy = 1
        self.move_to(self.grid_x + dx, self.grid_y + dy)


class Enemy(Character):
    """
    Personagem inimigo que se movimenta aleatoriamente dentro de seu território.
    """

    def __init__(self, x, y, territory):
        super().__init__("enemy", x, y)
        self.territory = territory

    def update(self):
        super().update()
        # Chance pequena para tentar se mover para uma posição aleatória dentro do território
        if not self.moving and random.random() < 0.02:
            dx, dy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
            new_x, new_y = self.grid_x + dx, self.grid_y + dy
            if (new_x, new_y) in self.territory and (new_x, new_y) not in walls:
                self.move_to(new_x, new_y)

    def draw(self):
        # Desenha inimigo com animação simples
        if self.state == "idle":
            frame = f"enemy_idle{self.anim_frame + 1}"
        else:
            frame = "enemy_walk1"
        screen.blit(frame, (self.x, self.y))


def update():
    """
    Atualiza o estado do jogo a cada frame.
    Controla movimentação do herói e inimigos, verifica colisões e chegada na saída.
    """
    global game_state, hero, enemies, current_direction
    if game_state == "playing":
        if not hero.moving and current_direction:
            hero.handle_input(current_direction)
        hero.update()
        for enemy in enemies:
            enemy.update()
        # Verifica colisão do herói com inimigos
        for enemy in enemies:
            if hero.grid_x == enemy.grid_x and hero.grid_y == enemy.grid_y:
                hero.alive = False
                game_state = "game_over"
        # Verifica se herói chegou na saída para reiniciar o jogo
        exit_rect = Rect((COLS - 2) * CELL_SIZE, (ROWS - 2) * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        hero_rect = Rect(hero.x, hero.y, CELL_SIZE, CELL_SIZE)
        if exit_rect.colliderect(hero_rect):
            start_game()


def draw():
    """
    Desenha a tela dependendo do estado do jogo (menu, jogando, game over).
    Também desenha botão de toggle da música dentro do jogo.
    """
    screen.fill(bg_color)
    if game_state == "menu":
        draw_menu()
    elif game_state == "playing":
        draw_game()
        # Desenha botão para ligar/desligar música no canto superior direito
        music_label = "Music: On" if music_on else "Music: Off"
        screen.draw.filled_rect(music_toggle_rect, (100, 100, 200))
        screen.draw.text(music_label, center=music_toggle_rect.center, fontsize=22, color=font_color)
    elif game_state == "game_over":
        draw_game()
        screen.draw.text("GAME OVER", center=(WIDTH // 2, HEIGHT // 2 - 40), fontsize=60, color="red")
        restart_button["rect"] = Rect(0, 0, 200, 40)
        restart_button["rect"].center = (WIDTH // 2, HEIGHT // 2 + 40)
        screen.draw.filled_rect(restart_button["rect"], (200, 100, 100))
        screen.draw.text(restart_button["label"], center=restart_button["rect"].center, fontsize=30, color=font_color)


def draw_game():
    """
    Desenha o labirinto, saída, inimigos e herói.
    """
    for y in range(ROWS):
        for x in range(COLS):
            rect = Rect((x * CELL_SIZE, y * CELL_SIZE), (CELL_SIZE, CELL_SIZE))
            if (x, y) in walls:
                screen.draw.filled_rect(rect, wall_color)
            else:
                screen.draw.rect(rect, (50, 50, 50))
    # Desenha a saída (porta verde)
    screen.draw.filled_rect(Rect((COLS - 2) * CELL_SIZE, (ROWS - 2) * CELL_SIZE, CELL_SIZE, CELL_SIZE), exit_color)
    # Desenha inimigos
    for enemy in enemies:
        enemy.draw()
    # Desenha herói se vivo
    if hero.alive:
        hero.draw()


def draw_menu():
    """
    Desenha a tela do menu principal com título e botões centralizados.
    """
    screen.fill(menu_color)
    screen.draw.text("Roguelike Game", center=(WIDTH // 2, HEIGHT // 4), fontsize=50, color=font_color)
    start_y = HEIGHT // 2 - 60
    spacing = 60
    for i, btn in enumerate(buttons):
        rect = Rect(0, 0, 200, 40)
        rect.center = (WIDTH // 2, start_y + i * spacing)
        btn["rect"] = rect
        screen.draw.filled_rect(rect, (100, 100, 200))
        screen.draw.text(btn["label"], center=rect.center, fontsize=30, color=font_color)


def on_key_down(key):
    """
    Detecta tecla pressionada e ajusta a direção atual para movimentação do herói.
    """
    global current_direction
    if game_state == "playing":
        if key == keys.LEFT:
            current_direction = "left"
        elif key == keys.RIGHT:
            current_direction = "right"
        elif key == keys.UP:
            current_direction = "up"
        elif key == keys.DOWN:
            current_direction = "down"


def on_key_up(key):
    """
    Detecta tecla liberada e para o movimento se a direção corresponder.
    """
    global current_direction
    if game_state == "playing":
        if key == keys.LEFT and current_direction == "left":
            current_direction = None
        elif key == keys.RIGHT and current_direction == "right":
            current_direction = None
        elif key == keys.UP and current_direction == "up":
            current_direction = None
        elif key == keys.DOWN and current_direction == "down":
            current_direction = None


def on_mouse_down(pos):
    """
    Detecta clique do mouse:
    - No menu, checa os botões e executa ações correspondentes.
    - No jogo, checa clique no botão de toggle da música.
    - Na tela game over, checa botão de reinício.
    """
    global game_state, music_on
    if game_state == "menu":
        for btn in buttons:
            if btn["rect"].collidepoint(pos):
                if btn["action"] == "start":
                    start_game()
                elif btn["action"] == "toggle_music":
                    music_on = not music_on
                    play_music()
                elif btn["action"] == "exit":
                    exit()
    elif game_state == "playing":
        if music_toggle_rect.collidepoint(pos):
            music_on = not music_on
            play_music()
    elif game_state == "game_over":
        if restart_button["rect"].collidepoint(pos):
            start_game()


def is_near_entrance_or_exit(x, y):
    """
    Verifica se uma posição está próxima da entrada (1,1) ou da saída (COLS-2, ROWS-2),
    para evitar spawn de inimigos nessas áreas.
    """
    # Bloqueia área 4x4 ao redor da entrada (1,1)
    if 0 <= x <= 3 and 0 <= y <= 3:
        return True
    # Bloqueia área 4x4 ao redor da saída (COLS-2, ROWS-2)
    if (COLS - 4) <= x < COLS and (ROWS - 4) <= y < ROWS:
        return True
    return False


def start_game():
    """
    Inicializa o jogo:
    - Gera novo labirinto.
    - Cria o herói na posição inicial.
    - Gera inimigos em posições livres e não próximas da entrada/saída.
    - Define estado do jogo como 'playing'.
    """
    global hero, enemies, game_state
    generate_maze()
    hero = Hero(1, 1)
    enemies = []
    # Lista de espaços livres para spawn de inimigos
    free_spaces = [(x, y) for y in range(1, ROWS - 1) for x in range(1, COLS - 1)
                   if (x, y) not in walls and not is_near_entrance_or_exit(x, y)]
    random.shuffle(free_spaces)
    for i in range(6):  # Cria 6 inimigos
        if not free_spaces:
            break
        x, y = free_spaces.pop()
        # Define território do inimigo como as células adjacentes livres
        territory = set()
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                tx, ty = x + dx, y + dy
                if 0 <= tx < COLS and 0 <= ty < ROWS and (tx, ty) not in walls:
                    territory.add((tx, ty))
        enemies.append(Enemy(x, y, territory))
    game_state = "playing"


# Inicia a música no menu ao carregar o jogo
play_music()

# Inicia o loop principal do jogo
pgzrun.go()
