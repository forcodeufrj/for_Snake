import csv
import math
import random
import sys
from collections import deque
from pathlib import Path

import pygame
from pygame.math import Vector2


def carregar_recordes():
    recordes = []
    if ARQUIVO_RECORDES.exists():
        with open(ARQUIVO_RECORDES, newline="", encoding="utf-8") as arquivo:
            leitor = csv.reader(arquivo)
            next(leitor, None)
            for linha in leitor:
                if len(linha) < 2:
                    continue
                try:
                    pontos = int(linha[1])
                except ValueError:
                    continue
                recordes.append((linha[0], pontos))
    return recordes


def salvar_recordes(recordes):
    with open(ARQUIVO_RECORDES, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["nome", "pontuacao"])
        for nome, pontos in recordes:
            escritor.writerow([nome, pontos])


# Em ambiente PyInstaller (--onefile), recursos ficam em _MEIPASS
# e arquivos gravaveis (recordes) devem ficar ao lado do .exe.
if getattr(sys, "frozen", False):
    base_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    data_dir = Path(sys.executable).resolve().parent
else:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir

ARQUIVO_RECORDES = data_dir / "recordes.csv"
usr_path = base_dir / "assets"
sounds_dir = base_dir / "sounds"


class Caminhos:
    def __init__(self, folder_path):
        path = Path(folder_path)
        for arquivo in path.rglob("*"):
            if arquivo.is_file():
                self.__dict__[arquivo.stem] = arquivo

    def __getattr__(self, name):
        raise AttributeError(f"ERRO: arquivo '{name}' nao encontrado.")


caminho = Caminhos(usr_path)

tamanho_cel = 30
num_cel_x = 25
num_cel_y = 20
offset = 60
MIN_CEL_SIZE = 18
WINDOWED_CELL_SIZE = 30
modo_fullscreen = False
offset_x = offset
offset_y = offset


def calcular_tamanho_janela_por_celula(cel_size):
    largura = (cel_size * num_cel_x) + (2 * offset)
    altura = (cel_size * num_cel_y) + (2 * offset)
    return largura, altura


def calcular_celula_suportada(window_w, window_h):
    max_cel_x = (window_w - (2 * offset)) // num_cel_x
    max_cel_y = (window_h - (2 * offset)) // num_cel_y
    cel_size = max(MIN_CEL_SIZE, min(max_cel_x, max_cel_y))
    return cel_size


largura_tela, altura_tela = calcular_tamanho_janela_por_celula(tamanho_cel)

FPS = 30
MOVE_UPDATE_EVENT = pygame.USEREVENT + 1
velocidade_cobra_ms = 150
WINDOWRESIZED_EVENT = getattr(pygame, "WINDOWRESIZED", None)
WINDOWSIZECHANGED_EVENT = getattr(pygame, "WINDOWSIZECHANGED", None)

roxo_1 = (97, 74, 211)
roxo_2 = (30, 22, 71)
cor_cobra = (56, 74, 12)
cor_fruta = (231, 71, 29)
UI_BG_COLOR = (0x1E, 0x16, 0x47)
cor_texto = (0xFF, 0xFF, 0xFF)
cor_borda = (0xFF, 0xFF, 0x00)
cor_botao = (0x61, 0x4A, 0xD3)

# Paleta principal do projeto
cor_escura = (0x1E, 0x16, 0x47)
cor_clara = (0x61, 0x4A, 0xD3)
cor_amarela = (0xFF, 0xFF, 0x00)
cor_branca = (0xFF, 0xFF, 0xFF)

# Tons derivados para profundidade sem sair da identidade visual
cor_escura_sombra = (20, 15, 50)
cor_escura_linha = (44, 34, 98)
cor_clara_sombra = (73, 56, 160)
cor_menu_fundo = cor_escura

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
if not sounds_dir.exists() and not getattr(sys, "frozen", False):
    sounds_dir.mkdir(exist_ok=True)


musica_atual = None


def carregar_som(nome_arquivo, volume=1.0):
    if not pygame.mixer.get_init():
        return None
    arquivo_som = sounds_dir / nome_arquivo
    if not arquivo_som.exists():
        return None
    try:
        som = pygame.mixer.Sound(str(arquivo_som))
        som.set_volume(volume)
        return som
    except Exception:
        return None


def tocar_som(som):
    if som:
        som.play()


def tocar_musica_loop(nome_arquivo, volume=0.35):
    global musica_atual

    if not pygame.mixer.get_init():
        return

    if musica_atual == nome_arquivo and pygame.mixer.music.get_busy():
        return

    arquivo_trilha = sounds_dir / nome_arquivo

    if not arquivo_trilha.exists():
        pygame.mixer.music.stop()
        musica_atual = None
        return

    try:
        pygame.mixer.music.load(str(arquivo_trilha))
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(-1)
        musica_atual = nome_arquivo
    except Exception:
        pass


def parar_musica():
    global musica_atual
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
    musica_atual = None


som_comer_a_maca = carregar_som("comer_a_maca.mp3", 0.7)
som_bater_na_parede = carregar_som("bater_na_parede.mp3", 0.8)
som_iniciar_jogo = carregar_som("iniciar_jogo.mp3", 0.9)

tela = pygame.display.set_mode((largura_tela, altura_tela), pygame.RESIZABLE)
pygame.display.set_caption("for_Snake")
clock = pygame.time.Clock()

ITHACA_FONT_PATH = usr_path / "font" / "ithaca-font" / "Ithaca-LVB75.ttf"


def carregar_fonte_ithaca(size):
    if ITHACA_FONT_PATH.exists():
        try:
            return pygame.font.Font(str(ITHACA_FONT_PATH), size)
        except Exception:
            pass
    return pygame.font.Font(None, size)


game_font = pygame.font.Font(None, 24)
title_font = pygame.font.Font(None, 40)
score_font = pygame.font.Font(None, 32)
menu_font = pygame.font.Font(None, 50)
name_font = pygame.font.Font(None, 35)

arcade_title_font = pygame.font.SysFont("consolas", 74, bold=True)
arcade_font = pygame.font.SysFont("consolas", 40, bold=True)
arcade_medium_font = pygame.font.SysFont("consolas", 30, bold=True)
arcade_small_font = pygame.font.SysFont("consolas", 24, bold=True)
arcade_credit_font = pygame.font.SysFont("consolas", 20, bold=True)

# Fonte dedicada para textos brancos
white_font_xl = carregar_fonte_ithaca(40)
white_font_l = carregar_fonte_ithaca(32)
white_font_m = carregar_fonte_ithaca(28)
white_font_s = carregar_fonte_ithaca(24)
white_font_xs = carregar_fonte_ithaca(20)
ithaca_title_menu_font = carregar_fonte_ithaca(80)
ithaca_title_game_font = carregar_fonte_ithaca(48)

RANK_LABELS = ["1ST", "2ND", "3RD", "4TH", "5TH"]


def atualizar_fontes_visuais(cel_size):
    global white_font_xl, white_font_l, white_font_m, white_font_s, white_font_xs
    global ithaca_title_menu_font, ithaca_title_game_font, game_font, menu_font, name_font

    escala = cel_size / WINDOWED_CELL_SIZE
    white_font_xl = carregar_fonte_ithaca(max(32, int(40 * escala)))
    white_font_l = carregar_fonte_ithaca(max(26, int(32 * escala)))
    white_font_m = carregar_fonte_ithaca(max(22, int(28 * escala)))
    white_font_s = carregar_fonte_ithaca(max(19, int(24 * escala)))
    white_font_xs = carregar_fonte_ithaca(max(16, int(20 * escala)))
    ithaca_title_menu_font = carregar_fonte_ithaca(max(56, int(80 * escala)))
    ithaca_title_game_font = carregar_fonte_ithaca(max(38, int(52 * escala)))

    # Fontes auxiliares usadas em telas de input/game over
    game_font = pygame.font.Font(None, max(20, int(24 * escala)))
    menu_font = pygame.font.Font(None, max(42, int(50 * escala)))
    name_font = pygame.font.Font(None, max(30, int(35 * escala)))


atualizar_fontes_visuais(tamanho_cel)


class fruta:
    def __init__(self):
        self.pos = Vector2(0, 0)
        self.images = self.carregar_imagens_fruta()
        self.tipo = self.images[0][0]
        self.image = self.images[0][1]
        self.randomize()

    def carregar_imagens_fruta(self):
        imagens = []
        pasta_frutas = usr_path / "fruta"

        for nome_arquivo, tipo in [
            ("laranja.png", "laranja"),
            ("maca.png", "maca"),
            ("morango.png", "morango"),
            ("especial.png", "especial"),
        ]:
            arquivo = pasta_frutas / nome_arquivo
            if not arquivo.exists():
                continue
            try:
                img = pygame.image.load(str(arquivo)).convert_alpha()
                img = pygame.transform.scale(img, (tamanho_cel, tamanho_cel))
                imagens.append((tipo, img))
            except Exception:
                continue

        # fallback para manter o jogo funcional mesmo se algum asset estiver ausente
        if not imagens:
            try:
                img = pygame.image.load(caminho.fruta).convert_alpha()
                imagens.append(("padrao", pygame.transform.scale(img, (tamanho_cel, tamanho_cel))))
            except Exception:
                fallback = pygame.Surface((tamanho_cel, tamanho_cel))
                fallback.fill(cor_fruta)
                imagens.append(("padrao", fallback))

        return imagens

    def randomize(self):
        self.pos = Vector2(
            random.randint(0, num_cel_x - 1),
            random.randint(0, num_cel_y - 1),
        )
        self.tipo, self.image = random.choice(self.images)

    def draw(self, surface):
        fruta_rect = pygame.Rect(
            int(self.pos.x * tamanho_cel),
            int(self.pos.y * tamanho_cel),
            tamanho_cel,
            tamanho_cel,
        )
        surface.blit(self.image, fruta_rect)


class cobra:
    def __init__(self):
        self.carregar_sprite()
        self.reset()

    def carregar_sprite(self):
        def carregar_escala(path_file):
            try:
                img = pygame.image.load(path_file).convert_alpha()
                return pygame.transform.scale(img, (tamanho_cel, tamanho_cel))
            except Exception:
                surf = pygame.Surface((tamanho_cel, tamanho_cel), pygame.SRCALPHA)
                surf.fill(cor_cobra)
                return surf

        self.headN = carregar_escala(caminho.headN)
        self.headS = carregar_escala(caminho.headS)
        self.headO = carregar_escala(caminho.headO)
        self.headL = carregar_escala(caminho.headL)
        self.head_cN = carregar_escala(caminho.head_cN)
        self.head_cS = carregar_escala(caminho.head_cS)
        self.head_cO = carregar_escala(caminho.head_cO)
        self.head_cL = carregar_escala(caminho.head_cL)
        self.cauda_N = carregar_escala(caminho.cauda_N)
        self.cauda_S = carregar_escala(caminho.cauda_S)
        self.cauda_O = carregar_escala(caminho.cauda_O)
        self.cauda_L = carregar_escala(caminho.cauda_L)
        self.corpo_h = carregar_escala(caminho.corpo_h)
        self.corpo_v = carregar_escala(caminho.corpo_v)
        self.curva_NL = carregar_escala(caminho.curva_NL)
        self.curva_NO = carregar_escala(caminho.curva_NO)
        self.curva_SL = carregar_escala(caminho.curva_SL)
        self.curva_SO = carregar_escala(caminho.curva_SO)
        self.sprite_filtro_vermelho = {}

    def reset(self):
        self.body = deque([Vector2(5, 10), Vector2(4, 10), Vector2(3, 10)])
        self.direction = Vector2(1, 0)
        self.new_block = False
        self.direction_queue = deque()

    def get_sprite_com_filtro_vermelho(self, sprite):
        key = id(sprite)
        if key in self.sprite_filtro_vermelho:
            return self.sprite_filtro_vermelho[key]

        sprite_filtrado = sprite.copy()
        overlay = pygame.Surface((tamanho_cel, tamanho_cel), pygame.SRCALPHA)
        overlay.fill((255, 0, 0, 95))
        sprite_filtrado.blit(overlay, (0, 0))
        self.sprite_filtro_vermelho[key] = sprite_filtrado
        return sprite_filtrado

    def blit_sprite(self, surface, sprite, rect, filtro_vermelho):
        if filtro_vermelho:
            sprite = self.get_sprite_com_filtro_vermelho(sprite)
        surface.blit(sprite, rect)

    def design_cobra(self, surface, fruta_pos, filtro_vermelho=False):
        self.update_head_graphics()
        self.update_cauda_graphics()
        self.sprite_head_comer(fruta_pos)
        for index, block in enumerate(self.body):
            x_pos = int(block.x * tamanho_cel)
            y_pos = int(block.y * tamanho_cel)
            block_rect = pygame.Rect(x_pos, y_pos, tamanho_cel, tamanho_cel)
            if index == 0:
                self.blit_sprite(surface, self.head, block_rect, filtro_vermelho)
            elif index == len(self.body) - 1:
                self.blit_sprite(surface, self.cauda, block_rect, filtro_vermelho)
            else:
                ant = self.body[index + 1] - block
                prox = self.body[index - 1] - block
                if ant.x == prox.x:
                    self.blit_sprite(surface, self.corpo_v, block_rect, filtro_vermelho)
                elif ant.y == prox.y:
                    self.blit_sprite(surface, self.corpo_h, block_rect, filtro_vermelho)
                elif (ant.x == -1 and prox.y == -1) or (ant.y == -1 and prox.x == -1):
                    self.blit_sprite(surface, self.curva_NO, block_rect, filtro_vermelho)
                elif (ant.x == -1 and prox.y == 1) or (ant.y == 1 and prox.x == -1):
                    self.blit_sprite(surface, self.curva_SO, block_rect, filtro_vermelho)
                elif (ant.x == 1 and prox.y == -1) or (ant.y == -1 and prox.x == 1):
                    self.blit_sprite(surface, self.curva_NL, block_rect, filtro_vermelho)
                elif (ant.x == 1 and prox.y == 1) or (ant.y == 1 and prox.x == 1):
                    self.blit_sprite(surface, self.curva_SL, block_rect, filtro_vermelho)

    def update_head_graphics(self):
        rel = self.body[1] - self.body[0]
        if rel == Vector2(1, 0):
            self.head = self.headO
        elif rel == Vector2(-1, 0):
            self.head = self.headL
        elif rel == Vector2(0, 1):
            self.head = self.headN
        elif rel == Vector2(0, -1):
            self.head = self.headS

    def sprite_head_comer(self, fruta_pos):
        dist = fruta_pos - self.body[0]
        if dist.length() == 1:
            if dist == Vector2(0, -1):
                self.head = self.head_cN
            elif dist == Vector2(0, 1):
                self.head = self.head_cS
            elif dist == Vector2(-1, 0):
                self.head = self.head_cO
            elif dist == Vector2(1, 0):
                self.head = self.head_cL

    def update_cauda_graphics(self):
        rel = self.body[-2] - self.body[-1]
        if rel == Vector2(1, 0):
            self.cauda = self.cauda_O
        elif rel == Vector2(-1, 0):
            self.cauda = self.cauda_L
        elif rel == Vector2(0, 1):
            self.cauda = self.cauda_N
        elif rel == Vector2(0, -1):
            self.cauda = self.cauda_S

    def move_cobra(self):
        if self.direction_queue:
            nova_direcao = self.direction_queue.popleft()
            if nova_direcao != -self.direction:
                self.direction = nova_direcao
        new_head = self.body[0] + self.direction
        self.body.appendleft(new_head)
        if not self.new_block:
            self.body.pop()
        else:
            self.new_block = False


class Main:
    def __init__(self):
        self.cobra = cobra()
        self.fruta = fruta()
        self.recordes = []
        self.high_score = 0
        self.refresh_recordes()

        self.state = "MENU"
        self.pontuacao_pendente = None
        self.velocidade_atual_ms = velocidade_cobra_ms
        self.bonus_velocidade_ativo = False
        self.bonus_velocidade_fim_ms = 0

        self.game_width = 0
        self.game_height = 0
        self.game_surface = None
        self.grid_overlay = None
        self.btn_menu_jogar = pygame.Rect(0, 0, 0, 0)
        self.btn_menu_sair = pygame.Rect(0, 0, 0, 0)
        self.btn_recomecar = pygame.Rect(0, 0, 0, 0)
        self.btn_menu = pygame.Rect(0, 0, 0, 0)
        self.star_positions = []
        self.play_bg_stars = []

        self.bg_source = None
        try:
            self.bg_source = pygame.image.load(caminho.grid).convert()
        except Exception:
            self.bg_source = None
        self.bg_image = None

        self.aplicar_resize_visual(tamanho_cel, largura_tela, altura_tela)

        self.reset_velocidade_padrao()
        self.tocar_musica_menu()

    def refresh_recordes(self):
        self.recordes = sorted(carregar_recordes(), key=lambda x: x[1], reverse=True)[:5]
        self.high_score = max([p for _, p in self.recordes], default=0)

    def atualizar_layout_botoes(self):
        board_height = max(190, min(int(altura_tela * 0.30), int(tamanho_cel * 7.2)))
        board_top = altura_tela - board_height - max(20, int(tamanho_cel * 0.85))

        btn_w = max(260, min(int(largura_tela * 0.42), int(self.game_width * 0.68)))
        btn_h = max(46, int(altura_tela * 0.065))
        btn_x = (largura_tela - btn_w) // 2
        gap = max(28, int(btn_h * 0.75))
        total_btn_h = (btn_h * 2) + gap

        btn_top_preferido = int(altura_tela * 0.40)
        btn_top_min = int(altura_tela * 0.33)
        btn_top_max = board_top - total_btn_h - max(22, int(tamanho_cel * 0.8))
        btn_y = max(btn_top_min, min(btn_top_preferido, btn_top_max))

        self.btn_menu_jogar = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
        self.btn_menu_sair = pygame.Rect(btn_x, btn_y + btn_h + gap, btn_w, btn_h)

        go_w = max(240, min(int(largura_tela * 0.34), int(self.game_width * 0.52)))
        go_h = max(44, int(btn_h * 0.95))
        go_x = (largura_tela - go_w) // 2
        go_gap = max(34, int(go_h * 0.82))
        total_go_h = (go_h * 2) + go_gap
        go_y_preferido = altura_tela // 2 + max(34, int(tamanho_cel * 1.35))
        go_y_min = altura_tela // 2 + max(28, int(tamanho_cel * 1.0))
        go_y_max = altura_tela - total_go_h - max(20, int(tamanho_cel * 0.8))
        go_y = max(go_y_min, min(go_y_preferido, go_y_max))

        self.btn_recomecar = pygame.Rect(go_x, go_y, go_w, go_h)
        self.btn_menu = pygame.Rect(go_x, go_y + go_h + go_gap, go_w, go_h)

    def gerar_estrelas(self):
        self.star_positions = [
            (random.randint(0, largura_tela), random.randint(0, altura_tela))
            for _ in range(90)
        ]
        self.play_bg_stars = [
            (
                random.randint(0, largura_tela - 1),
                random.randint(0, altura_tela - 1),
                random.uniform(0, 2 * math.pi),
                random.randint(1, 2),
                random.randint(0, 4) == 0,
            )
            for _ in range(75)
        ]

    def reconstruir_fundo_grid(self):
        self.bg_image = None
        self.grid_overlay = None

        if self.bg_source is not None:
            source = self.bg_source
            src_w, src_h = source.get_size()

            # Remove barras pretas laterais do asset
            limiar = 18
            left = 0
            while left < src_w // 2:
                media_col = pygame.transform.average_color(source, pygame.Rect(left, 0, 1, src_h))
                if (media_col[0] + media_col[1] + media_col[2]) / 3 > limiar:
                    break
                left += 1

            right = src_w - 1
            while right > src_w // 2:
                media_col = pygame.transform.average_color(source, pygame.Rect(right, 0, 1, src_h))
                if (media_col[0] + media_col[1] + media_col[2]) / 3 > limiar:
                    break
                right -= 1

            if right - left > src_w * 0.4:
                source = source.subsurface((left, 0, right - left + 1, src_h)).copy()
                src_w, src_h = source.get_size()

            alvo_ratio = self.game_width / self.game_height
            src_ratio = src_w / src_h

            if src_ratio > alvo_ratio:
                crop_w = int(src_h * alvo_ratio)
                crop_x = (src_w - crop_w) // 2
                crop_rect = pygame.Rect(crop_x, 0, crop_w, src_h)
            else:
                crop_h = int(src_w / alvo_ratio)
                crop_y = (src_h - crop_h) // 2
                crop_rect = pygame.Rect(0, crop_y, src_w, crop_h)

            bg_crop = source.subsurface(crop_rect).copy()
            self.bg_image = pygame.transform.scale(bg_crop, (self.game_width, self.game_height))

    def aplicar_resize_visual(self, novo_cel, nova_largura, nova_altura):
        global tamanho_cel, largura_tela, altura_tela, offset_x, offset_y

        cel_mudou = novo_cel != tamanho_cel
        tamanho_cel = novo_cel
        largura_tela = nova_largura
        altura_tela = nova_altura

        self.game_width = num_cel_x * tamanho_cel
        self.game_height = num_cel_y * tamanho_cel
        # Centraliza sempre a area jogavel dentro da janela atual.
        offset_x = max(0, (largura_tela - self.game_width) // 2)
        offset_y = max(0, (altura_tela - self.game_height) // 2)
        self.game_surface = pygame.Surface((self.game_width, self.game_height))
        atualizar_fontes_visuais(tamanho_cel)

        self.atualizar_layout_botoes()
        self.gerar_estrelas()
        self.reconstruir_fundo_grid()

        if cel_mudou:
            self.cobra.carregar_sprite()
            self.fruta.images = self.fruta.carregar_imagens_fruta()
            self.fruta.image = self.fruta.images[0][1]
            self.garantir_fruta_fora_da_cobra()

    def calcular_resize_valido(self, largura_janela, altura_janela):
        largura_min, altura_min = calcular_tamanho_janela_por_celula(MIN_CEL_SIZE)
        largura_janela = max(largura_min, largura_janela)
        altura_janela = max(altura_min, altura_janela)

        if modo_fullscreen:
            # Reserva uma faixa superior/inferior maior para HUD no fullscreen.
            margem_x = offset
            margem_y = max(offset + 10, int(altura_janela * 0.09))
            max_cel_x = (largura_janela - (2 * margem_x)) // num_cel_x
            max_cel_y = (altura_janela - (2 * margem_y)) // num_cel_y
            cel_suportado = max(MIN_CEL_SIZE, min(max_cel_x, max_cel_y))
        else:
            cel_suportado = calcular_celula_suportada(largura_janela, altura_janela)

        return cel_suportado, largura_janela, altura_janela

    def garantir_fruta_fora_da_cobra(self):
        self.fruta.randomize()
        while self.fruta.pos in self.cobra.body:
            self.fruta.randomize()

    def tocar_musica_menu(self):
        # Preparado para trilha exclusiva do menu (arquivo sera adicionado depois)
        tocar_musica_loop("menu_sound.mp3", volume=0.4)

    def tocar_musica_jogo(self):
        tocar_musica_loop("soundtrack.mp3", volume=0.35)

    def reset_velocidade_padrao(self):
        self.velocidade_atual_ms = velocidade_cobra_ms
        self.bonus_velocidade_ativo = False
        self.bonus_velocidade_fim_ms = 0
        pygame.time.set_timer(MOVE_UPDATE_EVENT, self.velocidade_atual_ms)

    def aplicar_bonus_velocidade(self):
        self.velocidade_atual_ms = max(35, velocidade_cobra_ms // 2)
        self.bonus_velocidade_ativo = True
        self.bonus_velocidade_fim_ms = pygame.time.get_ticks() + 5000
        pygame.time.set_timer(MOVE_UPDATE_EVENT, self.velocidade_atual_ms)

    def atualizar_bonus_velocidade(self):
        if (
            self.bonus_velocidade_ativo
            and pygame.time.get_ticks() >= self.bonus_velocidade_fim_ms
        ):
            self.reset_velocidade_padrao()

    def iniciar_partida(self):
        self.cobra.reset()
        self.garantir_fruta_fora_da_cobra()
        self.pontuacao_pendente = None
        self.reset_velocidade_padrao()
        self.state = "JOGANDO"
        self.tocar_musica_jogo()
        tocar_som(som_iniciar_jogo)

    def ir_para_menu(self):
        self.salvar_pontuacao_pendente()
        self.cobra.reset()
        self.garantir_fruta_fora_da_cobra()
        self.reset_velocidade_padrao()
        self.state = "MENU"
        self.refresh_recordes()
        self.tocar_musica_menu()

    def update(self):
        if self.state == "JOGANDO":
            self.atualizar_bonus_velocidade()
            self.cobra.move_cobra()
            self.check_collision()
            self.check_fail()

    def draw_elements(self, main_tela):
        if self.state == "MENU":
            self.draw_menu(main_tela)
            return

        game_rect = self.game_surface.get_rect(topleft=(offset_x, offset_y))
        self.draw_game_space_background(main_tela, game_rect)
        self.draw_fundo(self.game_surface)
        self.fruta.draw(self.game_surface)
        self.cobra.design_cobra(
            self.game_surface,
            self.fruta.pos,
            filtro_vermelho=self.bonus_velocidade_ativo,
        )

        main_tela.blit(self.game_surface, game_rect)
        pygame.draw.rect(main_tela, cor_borda, game_rect, 2)

        self.draw_ui(main_tela)

        if self.state == "GAME_OVER":
            self.draw_game_over(main_tela)

    def draw_game_space_background(self, surface, game_rect):
        surface.fill(cor_escura)

        ticks = pygame.time.get_ticks()
        for i in range(0, altura_tela, 6):
            brilho = 2 + int(2 * math.sin((ticks / 1800) + i))
            pygame.draw.line(
                surface,
                (cor_escura_linha[0], cor_escura_linha[1], cor_escura_linha[2] + brilho),
                (0, i),
                (largura_tela, i),
            )

        for x_pos, y_pos, fase, tamanho, amarela in self.play_bg_stars:
            if game_rect.collidepoint(x_pos, y_pos):
                continue

            brilho = 190 + int(16 * math.sin((ticks / 1300) + fase))
            if amarela:
                cor_estrela = (brilho, brilho, 0)
            else:
                cor_estrela = (brilho, brilho, brilho)

            surface.fill(cor_estrela, (x_pos, y_pos, tamanho, tamanho))

    def draw_menu(self, surface):
        surface.fill(cor_menu_fundo)

        ticks = pygame.time.get_ticks()

        for i in range(0, altura_tela, 4):
            brilho = 8 + int(5 * math.sin((ticks / 500) + i))
            pygame.draw.line(
                surface,
                (cor_escura_linha[0], cor_escura_linha[1], cor_escura_linha[2] + brilho),
                (0, i),
                (largura_tela, i),
            )

        for idx, (x_pos, y_pos) in enumerate(self.star_positions):
            glow = 170 + int(80 * (1 + math.sin((ticks / 350) + idx)) / 2)
            cor_estrela = cor_branca if idx % 3 else (glow, glow, 0)
            surface.fill(cor_estrela, (x_pos, y_pos, 2, 2))

        title = ithaca_title_menu_font.render("for_Snake", True, cor_amarela)
        title_shadow = ithaca_title_menu_font.render("for_Snake", True, cor_clara)
        title_y = max(80, int(altura_tela * 0.12))
        if not modo_fullscreen:
            title_y = max(62, title_y - max(8, int(tamanho_cel * 0.28)))
        title_rect = title.get_rect(center=(largura_tela // 2, title_y))
        surface.blit(
            title_shadow,
            title_shadow.get_rect(center=(largura_tela // 2 + 3, title_y + 3)),
        )
        surface.blit(title, title_rect)

        if (ticks // 450) % 2 == 0:
            insert_coin = white_font_xl.render("INSERT COIN", True, cor_branca)
            # Centraliza verticalmente entre o titulo e o primeiro botao.
            midpoint = (title_rect.bottom + self.btn_menu_jogar.top) // 2
            min_clearance = max(14, int(tamanho_cel * 0.45))
            min_y = title_rect.bottom + min_clearance
            max_y = self.btn_menu_jogar.top - min_clearance
            insert_coin_y = max(min_y, min(midpoint, max_y))
            surface.blit(
                insert_coin,
                insert_coin.get_rect(center=(largura_tela // 2, insert_coin_y)),
            )

        self.draw_arcade_button(surface, self.btn_menu_jogar, "JOGAR")
        self.draw_arcade_button(surface, self.btn_menu_sair, "SAIR")

        self.draw_leaderboard_menu(surface)

        credit = white_font_xs.render("Créditos 0", True, cor_branca)
        surface.blit(credit, credit.get_rect(bottomright=(largura_tela - 4, altura_tela - 4)))

    def draw_leaderboard_menu(self, surface):
        board_width = max(560, min(int(largura_tela * 0.84), int(self.game_width * 0.95)))
        board_height = max(190, min(int(altura_tela * 0.30), int(tamanho_cel * 7.2)))
        board_rect = pygame.Rect(
            (largura_tela - board_width) // 2,
            altura_tela - board_height - max(20, int(tamanho_cel * 0.85)),
            board_width,
            board_height,
        )

        pygame.draw.rect(surface, cor_escura_sombra, board_rect)
        pygame.draw.rect(surface, cor_clara, board_rect, width=4)
        pygame.draw.rect(surface, cor_amarela, board_rect.inflate(-8, -8), width=2)

        x_rank = int(board_rect.x + board_rect.width * 0.18)
        x_score = int(board_rect.x + board_rect.width * 0.50)
        x_nome = int(board_rect.x + board_rect.width * 0.80)

        header_y = board_rect.y + max(26, int(tamanho_cel * 1.0))
        txt_rank = white_font_m.render("RANK", True, cor_amarela)
        txt_score = white_font_m.render("SCORE", True, cor_amarela)
        txt_nome = white_font_m.render("NOME", True, cor_amarela)
        surface.blit(txt_rank, txt_rank.get_rect(center=(x_rank, header_y)))
        surface.blit(txt_score, txt_score.get_rect(center=(x_score, header_y)))
        surface.blit(txt_nome, txt_nome.get_rect(center=(x_nome, header_y)))

        cores_linha = [
            cor_amarela,
            cor_clara,
            cor_clara,
            cor_branca,
            cor_branca,
        ]

        for index in range(5):
            if index < len(self.recordes):
                nome, pontos = self.recordes[index]
                nome = (nome or "---")[:10].upper()
            else:
                nome, pontos = "---", 0

            fonte_linha = white_font_s
            rank_txt = fonte_linha.render(RANK_LABELS[index], True, cores_linha[index])
            score_txt = fonte_linha.render(f"{pontos:06d}", True, cores_linha[index])
            nome_txt = fonte_linha.render(nome, True, cores_linha[index])
            y_linha = board_rect.y + max(54, int(tamanho_cel * 2.1)) + (index * max(22, int(tamanho_cel * 0.9)))
            surface.blit(rank_txt, rank_txt.get_rect(center=(x_rank, y_linha)))
            surface.blit(score_txt, score_txt.get_rect(center=(x_score, y_linha)))
            surface.blit(nome_txt, nome_txt.get_rect(center=(x_nome, y_linha)))

    def draw_arcade_button(self, surface, rect, texto):
        mouse_pos = pygame.mouse.get_pos()
        hover = rect.collidepoint(mouse_pos)

        cor_fundo = cor_amarela if hover else cor_botao
        cor_texto_btn = cor_escura if hover else cor_branca

        step = 7
        base = [
            (rect.left + step, rect.top),
            (rect.right - step, rect.top),
            (rect.right, rect.top + step),
            (rect.right, rect.bottom - step),
            (rect.right - step, rect.bottom),
            (rect.left + step, rect.bottom),
            (rect.left, rect.bottom - step),
            (rect.left, rect.top + step),
        ]
        sombra = [(x + 4, y + 4) for x, y in base]

        pygame.draw.polygon(surface, cor_escura_sombra, sombra)
        pygame.draw.polygon(surface, cor_fundo, base)
        pygame.draw.polygon(surface, cor_escura, base, width=3)

        # brilho superior para reforcar estilo pixel/button 8-bit
        pygame.draw.rect(
            surface,
            cor_branca,
            (rect.left + step + 4, rect.top + 4, rect.width // 3, 3),
        )
        pygame.draw.rect(surface, cor_branca, (rect.left + 8, rect.top + 8, 6, 6))

        if rect.height >= 70:
            fonte_btn = white_font_xl
        elif rect.height >= 58:
            fonte_btn = white_font_l
        else:
            fonte_btn = white_font_m
        if fonte_btn.size(texto)[0] > rect.width - 24:
            fonte_btn = white_font_m
        if fonte_btn.size(texto)[0] > rect.width - 24:
            fonte_btn = white_font_s
        txt_shadow = fonte_btn.render(texto, True, cor_escura)
        txt = fonte_btn.render(texto, True, cor_texto_btn)
        txt_rect = txt.get_rect(center=rect.center)
        surface.blit(txt_shadow, (txt_rect.x + 1, txt_rect.y + 1))
        surface.blit(txt, txt_rect)

    def draw_fundo(self, surface):
        if self.bg_image:
            surface.blit(self.bg_image, (0, 0))
        else:
            surface.fill(roxo_1)
            for row in range(num_cel_y):
                for col in range(num_cel_x):
                    if (row + col) % 2 == 0:
                        fundo_rect = pygame.Rect(
                            col * tamanho_cel,
                            row * tamanho_cel,
                            tamanho_cel,
                            tamanho_cel,
                        )
                        pygame.draw.rect(surface, roxo_2, fundo_rect)
    def draw_ui(self, surface):
        score_val = len(self.cobra.body) - 3
        score_label = f"SCORE ATUAL: {score_val:03d}"
        top_score_label = f"TOP SCORE: {self.high_score:03d}"

        # HUD ancorado na borda superior da area jogavel.
        borda_topo = offset_y
        margem_lateral = max(10, int(tamanho_cel * 0.35))
        center_x = offset_x + (self.game_width // 2)
        deslocamento_titulo = max(6, int(tamanho_cel * 0.18))

        if modo_fullscreen:
            # Fullscreen: titulo sobe bastante, indicadores sobem levemente.
            linha_indicadores = max(18, borda_topo - max(16, int(tamanho_cel * 0.48)))
            linha_titulo = max(
                14,
                linha_indicadores
                - max(34, int(tamanho_cel * 1.05))
                + deslocamento_titulo
                + max(2, int(tamanho_cel * 0.08)),
            )
            fonte_indicadores = white_font_l
        else:
            # Janela: sobe os textos para evitar HUD "caida".
            linha_indicadores = max(16, borda_topo - max(16, int(tamanho_cel * 0.50)))
            linha_titulo = linha_indicadores - max(8, int(tamanho_cel * 0.28))
            fonte_indicadores = white_font_m

        title_shadow = ithaca_title_game_font.render("for_Snake", True, cor_clara)
        title_surf = ithaca_title_game_font.render("for_Snake", True, cor_amarela)
        score_text = fonte_indicadores.render(score_label, True, cor_branca)
        score_shadow = fonte_indicadores.render(score_label, True, cor_escura)
        hs_text = fonte_indicadores.render(top_score_label, True, cor_branca)
        hs_shadow = fonte_indicadores.render(top_score_label, True, cor_escura)

        score_rect = score_text.get_rect(midleft=(offset_x + margem_lateral, linha_indicadores))
        hs_rect = hs_text.get_rect(midright=(offset_x + self.game_width - margem_lateral, linha_indicadores))
        title_rect = title_surf.get_rect(center=(center_x, linha_titulo))

        surface.blit(title_shadow, (title_rect.x + 2, title_rect.y + 2))
        surface.blit(title_surf, title_rect)

        surface.blit(score_shadow, (score_rect.x + 1, score_rect.y + 1))
        surface.blit(score_text, score_rect)
        surface.blit(hs_shadow, (hs_rect.x + 1, hs_rect.y + 1))
        surface.blit(hs_text, hs_rect)

    def draw_game_over(self, surface):
        overlay = pygame.Surface((largura_tela, altura_tela), pygame.SRCALPHA)
        overlay.fill((cor_escura[0], cor_escura[1], cor_escura[2], 215))
        surface.blit(overlay, (0, 0))

        go_shadow = ithaca_title_game_font.render("FIM DE JOGO", True, cor_clara)
        go_surf = ithaca_title_game_font.render("FIM DE JOGO", True, cor_amarela)
        score_final = len(self.cobra.body) - 3
        score_surf = white_font_l.render(f"SUA PONTUACAO: {score_final}", True, cor_branca)
        titulo_y = altura_tela // 2 - max(120, int(tamanho_cel * 4.0))
        pontuacao_y = titulo_y + max(58, int(tamanho_cel * 1.9))
        go_rect = go_surf.get_rect(center=(largura_tela // 2, titulo_y))
        surface.blit(go_shadow, (go_rect.x + 2, go_rect.y + 2))
        surface.blit(
            go_surf,
            go_rect,
        )
        surface.blit(
            score_surf,
            score_surf.get_rect(center=(largura_tela // 2, pontuacao_y)),
        )

        self.draw_arcade_button(surface, self.btn_recomecar, "RECOMECAR")
        self.draw_arcade_button(surface, self.btn_menu, "MENU")

    def check_collision(self):
        if self.fruta.pos == self.cobra.body[0]:
            fruta_especial = self.fruta.tipo == "especial"
            self.fruta.randomize()
            while self.fruta.pos in self.cobra.body:
                self.fruta.randomize()
            self.cobra.new_block = True
            if fruta_especial:
                self.aplicar_bonus_velocidade()
            tocar_som(som_comer_a_maca)

    def check_fail(self):
        cabeca = self.cobra.body[0]
        fora_do_grid = not (0 <= cabeca.x < num_cel_x and 0 <= cabeca.y < num_cel_y)
        bateu_no_corpo = any(bloco == cabeca for bloco in list(self.cobra.body)[1:])
        if fora_do_grid or bateu_no_corpo:
            self.game_over_trigger()

    def game_over_trigger(self):
        if self.state == "GAME_OVER":
            return
        tocar_som(som_bater_na_parede)
        pontos = len(self.cobra.body) - 3
        self.pontuacao_pendente = pontos
        if pontos > self.high_score:
            self.high_score = pontos
        self.state = "GAME_OVER"

    def salvar_pontuacao_pendente(self):
        if self.pontuacao_pendente is None:
            return

        pontos = self.pontuacao_pendente
        menor_recorde = min([p for _, p in self.recordes], default=0)
        entra_no_ranking = len(self.recordes) < 5 or pontos > menor_recorde

        if entra_no_ranking:
            nome = self.digitar_nome().strip() or "Jogador"
            self.recordes.append((nome, pontos))
            self.recordes.sort(key=lambda x: x[1], reverse=True)
            self.recordes = self.recordes[:5]
            self.high_score = max([p for _, p in self.recordes], default=self.high_score)
            salvar_recordes(self.recordes)

        self.pontuacao_pendente = None
        self.refresh_recordes()

    def reset_game(self):
        self.salvar_pontuacao_pendente()
        self.iniciar_partida()

    def digitar_nome(self):
        nome = ""
        digitando = True

        while digitando:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        digitando = False
                    elif event.key == pygame.K_BACKSPACE:
                        nome = nome[:-1]
                    elif len(nome) < 10 and event.unicode.isprintable():
                        nome += event.unicode

            tela.fill((12, 9, 38))
            t1 = name_font.render("NOVO RECORDE!", True, cor_borda)
            t2 = white_font_s.render("Digite seu nome e pressione ENTER:", True, cor_texto)
            t3 = name_font.render(nome or "_", True, (255, 130, 130))
            tela.blit(t1, t1.get_rect(center=(largura_tela // 2, altura_tela // 2 - 50)))
            tela.blit(t2, t2.get_rect(center=(largura_tela // 2, altura_tela // 2 - 10)))
            tela.blit(t3, t3.get_rect(center=(largura_tela // 2, altura_tela // 2 + 35)))

            pygame.display.update()
            clock.tick(30)

        return nome

    def queue_input(self, direction):
        if not self.cobra.direction_queue:
            last_dir = self.cobra.direction
        else:
            last_dir = self.cobra.direction_queue[-1]
        if direction != -last_dir:
            self.cobra.direction_queue.append(direction)


main_game = Main()
pygame.time.set_timer(MOVE_UPDATE_EVENT, velocidade_cobra_ms)


def aplicar_resize_janela(main_ref, largura_janela, altura_janela, atualizar_display=True):
    global tela
    novo_cel, nova_largura, nova_altura = main_ref.calcular_resize_valido(
        largura_janela, altura_janela
    )
    if (
        novo_cel == tamanho_cel
        and nova_largura == largura_tela
        and nova_altura == altura_tela
    ):
        return
    if atualizar_display:
        flags = pygame.FULLSCREEN if modo_fullscreen else pygame.RESIZABLE
        if tela.get_size() != (nova_largura, nova_altura):
            tela = pygame.display.set_mode((nova_largura, nova_altura), flags)
    main_ref.aplicar_resize_visual(novo_cel, nova_largura, nova_altura)


def alternar_fullscreen(main_ref):
    global modo_fullscreen, tela
    modo_fullscreen = not modo_fullscreen

    if modo_fullscreen:
        info = pygame.display.Info()
        tela = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN)
        aplicar_resize_janela(main_ref, info.current_w, info.current_h, atualizar_display=False)
    else:
        win_w, win_h = calcular_tamanho_janela_por_celula(WINDOWED_CELL_SIZE)
        tela = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
        aplicar_resize_janela(main_ref, win_w, win_h, atualizar_display=False)

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if not modo_fullscreen and event.type == pygame.VIDEORESIZE:
            aplicar_resize_janela(main_game, event.w, event.h)

        if (
            not modo_fullscreen
            and WINDOWRESIZED_EVENT is not None
            and event.type == WINDOWRESIZED_EVENT
        ):
            w_atual, h_atual = pygame.display.get_window_size()
            aplicar_resize_janela(main_game, w_atual, h_atual)

        if (
            not modo_fullscreen
            and WINDOWSIZECHANGED_EVENT is not None
            and event.type == WINDOWSIZECHANGED_EVENT
        ):
            w_atual, h_atual = pygame.display.get_window_size()
            aplicar_resize_janela(main_game, w_atual, h_atual)

        if event.type == MOVE_UPDATE_EVENT:
            main_game.update()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11:
                alternar_fullscreen(main_game)
                continue

            if main_game.state == "MENU":
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    main_game.iniciar_partida()
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            elif main_game.state == "JOGANDO":
                if event.key == pygame.K_UP:
                    main_game.queue_input(Vector2(0, -1))
                if event.key == pygame.K_DOWN:
                    main_game.queue_input(Vector2(0, 1))
                if event.key == pygame.K_LEFT:
                    main_game.queue_input(Vector2(-1, 0))
                if event.key == pygame.K_RIGHT:
                    main_game.queue_input(Vector2(1, 0))
                if event.key == pygame.K_ESCAPE:
                    main_game.ir_para_menu()

            elif main_game.state == "GAME_OVER":
                if event.key == pygame.K_ESCAPE:
                    main_game.ir_para_menu()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if main_game.state == "MENU":
                if main_game.btn_menu_jogar.collidepoint(event.pos):
                    main_game.iniciar_partida()
                if main_game.btn_menu_sair.collidepoint(event.pos):
                    pygame.quit()
                    sys.exit()

            elif main_game.state == "GAME_OVER":
                if main_game.btn_recomecar.collidepoint(event.pos):
                    main_game.reset_game()
                if main_game.btn_menu.collidepoint(event.pos):
                    main_game.ir_para_menu()

    main_game.draw_elements(tela)
    pygame.display.update()
    clock.tick(FPS)
