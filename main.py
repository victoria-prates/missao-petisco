import sys
print(sys.executable)

import os
import sys
import random
import pygame

# Inicializa o pygame e o sistema de som
pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass

# Configuracoes da tela e FPS
LARGURA = 800
ALTURA = 600
FPS = 60

# Botao SAIR do menu (x, y, largura, altura)
botao_sair = pygame.Rect(LARGURA // 2 - 80, 535, 160, 40)

# Tamanhos dos objetos
NAVE_L = 80
NAVE_A = 64
NAVE_A_BAIXA = 40
OBS_TAM = 64
TIRO_L = 28
TIRO_A = 16

tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Missão Petisco")
relogio = pygame.time.Clock()

# Fontes para os textos
fonte_titulo = pygame.font.SysFont("arial", 38, bold=True)
fonte_subtitulo = pygame.font.SysFont("arial", 21, bold=True)
fonte_texto = pygame.font.SysFont("arial", 19)
fonte_hud = pygame.font.SysFont("arial", 18, bold=True)
fonte_fim = pygame.font.SysFont("arial", 30, bold=True)


# Funcao para achar a pasta do projeto (funciona no pycharm e no exe)
def pegar_pasta_base():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


PASTA_BASE = pegar_pasta_base()


# Funcao para carregar imagens com desenho reserva se nao tiver o arquivo
def carregar_imagem(caminho_relativo, largura, altura, cor_padrao, estilo_gata=None):
    caminho = os.path.join(PASTA_BASE, caminho_relativo)

    # Tenta puxar a imagem da pasta
    if os.path.exists(caminho):
        try:
            img = pygame.image.load(caminho).convert_alpha()
            return pygame.transform.smoothscale(img, (largura, altura))
        except pygame.error:
            pass
    print("Imagem nao encontrada:", caminho)
    # Se a imagem nao existir ainda, desenha algo simples para nao dar erro
    surf = pygame.Surface((largura, altura), pygame.SRCALPHA)
    if estilo_gata is not None:
        pygame.draw.rect(surf, (70, 80, 110), (4, 14, largura - 8, altura - 18), border_radius=12)
        pygame.draw.rect(surf, cor_padrao, (14, 4, largura - 28, 22), border_radius=8)
        if estilo_gata == "bicolor":
            pygame.draw.rect(surf, (245, 245, 245), (18, 15, largura - 36, 9), border_radius=4)
        elif estilo_gata == "siames":
            pygame.draw.rect(surf, (75, 55, 40), (18, 12, largura - 36, 8), border_radius=4)
    else:
        pygame.draw.rect(surf, cor_padrao, (0, 0, largura, altura), border_radius=8)

    return surf


# Funcao para carregar os sons de forma segura
def carregar_som(caminho_relativo):
    caminho = os.path.join(PASTA_BASE, caminho_relativo)
    if os.path.exists(caminho):
        try:
            return pygame.mixer.Sound(caminho)
        except pygame.error:
            print("Som nao abriu (tente converter para .wav):", caminho)
            return None
    print("Som nao encontrado:", caminho)
    return None


# Lista das 3 gatas selecionaveis (nome, tipo, caminho da imagem, cor reserva, estilo)
GATAS = [
    ("Luedji", "Preta", "imagens/luedji_nave.png", (45, 45, 52), "preta"),
    ("Bethânia", "Bicolor", "imagens/bethania_nave.png", (85, 92, 110), "bicolor"),
    ("Guadalupe", "Siamês", "imagens/guadalupe_nave.png", (225, 205, 170), "siames"),
]

# Carrega as 3 gatas
sprites_gatas = [
    carregar_imagem(arq, NAVE_L, NAVE_A, cor, estilo)
    for _, _, arq, cor, estilo in GATAS
]

# Carrega tiro, obstaculos e petiscos
imgs_tiro = [
    carregar_imagem("imagens/tiro_luedji.png", 60, 30, (120, 240, 255)),
    carregar_imagem("imagens/tiro_bethania.png", 60, 30, (120, 240, 255)),
    carregar_imagem("imagens/tiro_guadalupe.png", 60, 30, (120, 240, 255)),
]
img_obstaculo = carregar_imagem("imagens/obstaculo.png", OBS_TAM, OBS_TAM, (215, 75, 85))
img_petiscos = carregar_imagem("imagens/petiscos.png", 96, 72, (255, 200, 60))
img_fundo = carregar_imagem("imagens/fundo.png", LARGURA, ALTURA, (24, 26, 42))

# Carrega os efeitos sonoros
som_tiro = carregar_som("sons/tiro.mp3")
som_explosao = carregar_som("sons/explosao.wav")
som_vitoria = carregar_som("sons/vitoria.mp3")
som_derrota = carregar_som("sons/derrota.wav")
som_desistir = carregar_som("sons/desistir.mp3")
som_pote = carregar_som("sons/pote.wav")
# musica de fundo
try:
    pygame.mixer.music.load(os.path.join(PASTA_BASE, "sons/musica.mp3"))
    pygame.mixer.music.set_volume(0.4)
    pygame.mixer.music.play(-1)
except pygame.error:
    pass

# Variaveis globais de controle
estado = "MENU"  # MENU, JOGANDO, VITORIA, DERROTA
motivo_fim = "DERROTA"  # DERROTA ou DESISTIU
gata_escolhida = 0

nome_gata = GATAS[0][0]
estilo_gata = GATAS[0][1]

nave = pygame.Rect(60, 280, 54, 44)
vel_nave = 320
modo_baixo = False

tiros = []
obstaculos = []
tempo_spawn_obstaculo = 0.0

ponto_petiscos = pygame.Rect(LARGURA + 50, 264, 96, 72)
distancia_petiscos = 100.0
vidas = 3
tempo_invencivel = 0.0
cooldown_tiro = 0.0


# Cria obstaculos vindo da direita em alturas variadas
def criar_obstaculo():
    y = random.randint(55, ALTURA - OBS_TAM - 10)
    return pygame.Rect(LARGURA + 10, y, OBS_TAM, OBS_TAM)


# Reinicia as variaveis para uma nova partida
def resetar_jogo():
    global nome_gata, estilo_gata, nave, modo_baixo, tiros, obstaculos
    global tempo_spawn_obstaculo, distancia_petiscos, vidas, tempo_invencivel, cooldown_tiro, motivo_fim

    nome_gata = GATAS[gata_escolhida][0]
    estilo_gata = GATAS[gata_escolhida][1]

    motivo_fim = "DERROTA"
    modo_baixo = False
    nave = pygame.Rect(60, 280, NAVE_L, NAVE_A)
    tiros = []
    obstaculos = [criar_obstaculo(), criar_obstaculo()]
    tempo_spawn_obstaculo = 1.0
    distancia_petiscos = 100.0
    vidas = 3
    tempo_invencivel = 0.0
    cooldown_tiro = 0.0


# Desenha o menu com as gatas e os comandos na tela
def desenhar_menu():
    tela.fill((22, 24, 38))
    tela.blit(img_fundo, (0, 0))

    titulo = fonte_titulo.render("MISSÃO PETISCO", True, (255, 215, 110))
    subtitulo = fonte_subtitulo.render(
        "Escolha sua gata na nave e chegue até os petiscos!", True, (135, 235, 175)
    )
    tela.blit(titulo, titulo.get_rect(center=(LARGURA // 2, 46)))
    tela.blit(subtitulo, subtitulo.get_rect(center=(LARGURA // 2, 82)))

    # Quadros das gatas no menu
    largura_card = 215
    espaco = 24
    inicio_x = (LARGURA - (3 * largura_card + 2 * espaco)) // 2
    y_card = 112

    for i, (nome, estilo, _, _, _) in enumerate(GATAS):
        x_card = inicio_x + i * (largura_card + espaco)
        card = pygame.Rect(x_card, y_card, largura_card, 134)
        selecionada = i == gata_escolhida

        cor_fundo = (44, 48, 74) if selecionada else (32, 35, 54)
        cor_borda = (255, 215, 110) if selecionada else (85, 90, 115)
        pygame.draw.rect(tela, cor_fundo, card, border_radius=10)
        pygame.draw.rect(tela, cor_borda, card, width=3 if selecionada else 1, border_radius=10)

        preview = pygame.transform.smoothscale(sprites_gatas[i], (NAVE_L, NAVE_A))
        tela.blit(preview, preview.get_rect(center=(x_card + largura_card // 2, y_card + 38)))

        txt_nome = fonte_hud.render(f"[{i + 1}] {nome}", True, (250, 250, 255))
        txt_estilo = fonte_texto.render(estilo, True, (210, 220, 245))
        tela.blit(txt_nome, txt_nome.get_rect(center=(x_card + largura_card // 2, y_card + 86)))
        tela.blit(txt_estilo, txt_estilo.get_rect(center=(x_card + largura_card // 2, y_card + 112)))
    # Botao SAIR (muda de cor quando o mouse passa por cima)
    mouse = pygame.mouse.get_pos()
    cor_botao = (200, 70, 80) if botao_sair.collidepoint(mouse) else (120, 45, 55)
    pygame.draw.rect(tela, cor_botao, botao_sair, border_radius=10)
    pygame.draw.rect(tela, (255, 215, 110), botao_sair, width=2, border_radius=10)
    txt_sair = fonte_hud.render("SAIR", True, (255, 255, 255))
    tela.blit(txt_sair, txt_sair.get_rect(center=botao_sair.center))

    # Texto dos controles exigido no menu
    comandos = [
        "COMANDOS DE CONTROLE:",
        "WASD ou Setas  -  Mover a nave",
        "SPACE  -  Atirar nos obstáculos",
        "CTRL  -  Modo rasante / abaixar nave",
        "1 / 2 / 3  -  Escolher gata   |   ENTER  -  Começar",
        "Q  -  Desistir   |   R  -  Reiniciar   |   ESC  -  Voltar ao Menu Principal",
    ]

    for i, linha in enumerate(comandos):
        cor = (255, 165, 185) if i == 0 else (235, 238, 245)
        txt = fonte_texto.render(linha, True, cor)
        tela.blit(txt, txt.get_rect(center=(LARGURA // 2, 272 + i * 44)))


# Desenha o jogo rolando
def desenhar_jogo():
    tela.fill((24, 26, 42))
    tela.blit(img_fundo, (0, 0))

    # Desenha os tiros usando a imagem
    for tiro in tiros:
        tela.blit(imgs_tiro[gata_escolhida], tiro.topleft)

    # Desenha os obstaculos
    for obs in obstaculos:
        tela.blit(img_obstaculo, obs.topleft)

    # Desenha o pote de petiscos no canto direito
    tela.blit(img_petiscos, ponto_petiscos.topleft)
    rotulo = fonte_hud.render("PETISCOS", True, (255, 220, 110))
    tela.blit(rotulo, rotulo.get_rect(center=(ponto_petiscos.centerx, ponto_petiscos.top - 14)))

    # Desenha a gata/nave e pisca se tomou dano recente
    if tempo_invencivel <= 0 or int(tempo_invencivel * 10) % 2 == 0:
        sprite = sprites_gatas[gata_escolhida]
        if modo_baixo:
            sprite = pygame.transform.smoothscale(sprite, (NAVE_L, NAVE_A_BAIXA))
        tela.blit(sprite, nave.topleft)

    # Placa de vidas e progresso no topo
    progresso = max(0, int(100 - distancia_petiscos))
    hud_texto = (
        f"Missão Petisco | {nome_gata} ({estilo_gata})   |   "
        f"Vidas: {vidas}   |   "
        f"Rumo aos petiscos: {progresso}%"
    )
    hud = fonte_hud.render(hud_texto, True, (250, 250, 255))
    tela.blit(hud, (16, 14))


# Desenha as telas de vitoria ou derrota/desistencia
def desenhar_fim(venceu):
    tela.fill((22, 48, 36) if venceu else (52, 22, 30))
    if venceu:
        msg = f"BOA! {nome_gata} chegou aos petiscos!"
    elif motivo_fim == "DESISTIU":
        msg = f"{nome_gata} desistiu da missão dos petiscos."
    else:
        msg = f"FIM DE JOGO! A nave de {nome_gata} caiu."

    cor = (140, 250, 175) if venceu else (255, 135, 145)

    txt_fim = fonte_fim.render(msg, True, cor)
    txt_acao = fonte_texto.render(
        "Pressione R para jogar de novo ou ESC para sair", True, (245, 245, 245)
    )
    tela.blit(txt_fim, txt_fim.get_rect(center=(LARGURA // 2, 240)))
    tela.blit(txt_acao, txt_acao.get_rect(center=(LARGURA // 2, 315)))


# Loop principal do jogo
while True:
    dt = relogio.tick(FPS) / 1000.0

    # Trata os cliques de teclado e fechar janela
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                if estado != "MENU":
                    estado = "MENU"
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                print("clique em", evento.pos, "| botao:", botao_sair, "| estado:", estado)
                if estado == "MENU" and botao_sair.collidepoint(evento.pos):
                    pygame.quit()
                    sys.exit()

            if estado == "MENU":
                if evento.key == pygame.K_1:
                    gata_escolhida = 0
                elif evento.key == pygame.K_2:
                    gata_escolhida = 1
                elif evento.key == pygame.K_3:
                    gata_escolhida = 2
                elif evento.key == pygame.K_LEFT:
                    gata_escolhida = (gata_escolhida - 1) % len(GATAS)
                elif evento.key == pygame.K_RIGHT:
                    gata_escolhida = (gata_escolhida + 1) % len(GATAS)
                elif evento.key == pygame.K_RETURN:
                    resetar_jogo()
                    estado = "JOGANDO"

            elif estado == "JOGANDO":
                if evento.key == pygame.K_SPACE and cooldown_tiro <= 0:
                    tiro_rect = pygame.Rect(nave.right, nave.centery - TIRO_A // 2, TIRO_L, TIRO_A)
                    tiros.append(tiro_rect)
                    cooldown_tiro = 0.25
                    if som_tiro:
                        som_tiro.play()
                elif evento.key == pygame.K_q:
                    # Desiste da partida e toca o som de desistir
                    motivo_fim = "DESISTIU"
                    estado = "DERROTA"
                    if som_desistir:
                        som_desistir.play()
                elif evento.key == pygame.K_r:
                    resetar_jogo()

            elif estado in ("VITORIA", "DERROTA"):
                if evento.key == pygame.K_r:
                    resetar_jogo()
                    estado = "JOGANDO"

    # Atualiza a tela de acordo com o estado do jogo
    if estado == "MENU":
        desenhar_menu()

    elif estado == "JOGANDO":
        if tempo_invencivel > 0:
            tempo_invencivel -= dt
        if cooldown_tiro > 0:
            cooldown_tiro -= dt

        teclas = pygame.key.get_pressed()

        # Encolhe a nave com CTRL
        quer_abaixar = teclas[pygame.K_LCTRL] or teclas[pygame.K_RCTRL]
        if quer_abaixar and not modo_baixo:
            base = nave.bottom
            nave.height = NAVE_A_BAIXA
            nave.bottom = base
            modo_baixo = True
        elif not quer_abaixar and modo_baixo:
            base = nave.bottom
            nave.height = NAVE_A
            nave.bottom = base
            modo_baixo = False

        # Movimento da nave
        dx = 0
        dy = 0
        if teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
            dx -= 1
        if teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
            dx += 1
        if teclas[pygame.K_w] or teclas[pygame.K_UP]:
            dy -= 1
        if teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
            dy += 1

        nave.x += int(dx * vel_nave * dt)
        nave.y += int(dy * vel_nave * dt)

        # Nao deixa a nave sair da janela
        nave.x = max(0, min(nave.x, LARGURA - nave.width))
        nave.y = max(40, min(nave.y, ALTURA - nave.height))

        # Avanca a distancia rumo aos petiscos e checa se chegou no pote
        distancia_petiscos = max(0.0, distancia_petiscos - 2.5 * dt)
        # O pote entra pela direita nos ultimos 10% do caminho
        if distancia_petiscos < 10:
            andou = (10 - distancia_petiscos) / 10
            destino = LARGURA - ponto_petiscos.width - 20
            ponto_petiscos.x = int(LARGURA - andou * (LARGURA - destino))
        else:
            ponto_petiscos.x = LARGURA + 50  # escondido fora da tela

        chegou_no_pote = distancia_petiscos < 10 and nave.colliderect(ponto_petiscos)
        if distancia_petiscos <= 0.0 or chegou_no_pote:
            estado = "VITORIA"
            if chegou_no_pote and som_pote:
                som_pote.play()
            elif som_vitoria:
                som_vitoria.play()

        # Move os tiros para a direita
        for tiro in tiros[:]:
            tiro.x += int(520 * dt)
            if tiro.left > LARGURA:
                tiros.remove(tiro)

        # Gera novos obstaculos
        tempo_spawn_obstaculo -= dt
        if tempo_spawn_obstaculo <= 0:
            obstaculos.append(criar_obstaculo())
            tempo_spawn_obstaculo = 1.1

        # Trata as colisoes dos obstaculos com tiros e com a nave
        for obs in obstaculos[:]:
            obs.x -= int(230 * dt)

            acertou_tiro = False
            for tiro in tiros[:]:
                if obs.colliderect(tiro):
                    tiros.remove(tiro)
                    obstaculos.remove(obs)
                    distancia_petiscos = max(0.0, distancia_petiscos - 5.0)
                    if som_explosao:
                        som_explosao.play()
                    acertou_tiro = True
                    break

            if acertou_tiro:
                continue

            if obs.right < 0:
                obstaculos.remove(obs)
                continue

            if tempo_invencivel <= 0 and nave.colliderect(obs):
                obstaculos.remove(obs)
                vidas -= 1
                tempo_invencivel = 1.2
                if som_explosao:
                    som_explosao.play()
                if vidas <= 0:
                    motivo_fim = "DERROTA"
                    estado = "DERROTA"
                    if som_derrota:
                        som_derrota.play()

        desenhar_jogo()

    elif estado == "VITORIA":
        desenhar_fim(True)

    elif estado == "DERROTA":
        desenhar_fim(False)

    pygame.display.flip()
