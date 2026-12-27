"""Cenário da série Câmera da Sala: sala de apartamento às 23h50, sofá, câmera de segurança com visão noturna
na prateleira em cima da TV e o app da câmera no celular.

Planos: app (o celular na mão com a imagem ao vivo da sala), tela_cheia (a imagem noturna da câmera em tela
cheia, com zoom), sofa (o lugar vazio do seu lado, olhando pela sala) e camera (a câmera na prateleira, com o
alto-falante, os LEDs infravermelhos e a placa "SORRIA").

Planos novos para as Partes 2 a 5 (a história sai do sofá):
- mundo real, com as mãos do POV: corredor (lanterna do celular; "porta_abre": true abre a porta do fundo),
  porta_quarto (mão na maçaneta do quarto da Mãe; "abrindo", "sombra" = pés passando por baixo, "frio"),
  cozinha ("geladeira": true abre a geladeira), varanda (o app na mão; "mini": "seu_lugar" | "vazio"),
  area_servico (quadro de luz e varal; "disjuntor": true puxa a luz, "sem_luz": true já escuro; a caixinha da
  internet continua piscando) e porta_entrada (fechadura digital; "mae": "chegando" | true = a Mãe na fresta
  da corrente; "fechadura": "trancada" | "aberta" | "desconhecida").
- outras câmeras do app, cada uma com o seu carimbo de hora ("hora_cam" e "data_cam" trocam; "gravacao": true
  mostra uma gravação antiga com barra de tempo): cam_sala_lado (CAM 01 girada para o corredor e a porta da rua;
  "moca" / "voce": "meio" | "seu_lugar" | "sofa" | "em_pe" | "corredor" | "porta"; "fechadura": "aberta"),
  cam_quarto (CAM 02, quarto da Mãe, preto e branco; "pose": "deitada" | "sentada" | "vazia"), cam_cozinha
  (CAM 03 em cima da geladeira, olho de peixe; "voce": true | "frente", "moca": "porta" | "mesa" | "atras") e
  cam_portaria (câmera do térreo do prédio; "mae": true | "parada", "moca": "porta" | "escada" | "atras").

Paleta própria: vinho-noite da sala (#1C0E15), vermelho dos LEDs infravermelhos (#FF2D55), cinza-lilás da
imagem noturna (#CFC4DC) e o azul de "SEM SINAL" da TV (#3A48D8). A Coisa só existe na imagem da câmera:
no sofá de verdade só aparece a almofada afundando.

Tudo o que é estático (sala, sofá, imagem noturna, celular, prateleira) é pintado uma vez no __init__;
desenhar() só cola as camadas prontas e anima por cima (ventilador, LEDs, ruído da câmera, cabeça virando).
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte, personagem

# ------------------------------------------------------------------ paleta
VINHO = (28, 14, 21)
PAREDE = (52, 27, 38)
PAREDE_CL = (60, 32, 44)
TETO = (20, 10, 15)
CONTORNO = (10, 5, 8)
IR = (255, 45, 85)
LILAS = (207, 196, 220)
SEM_SINAL = (58, 72, 216)
SOFA = (74, 60, 76)
SOFA_CL = (94, 78, 96)
SOFA_ESC = (52, 41, 54)
MOSTARDA = (190, 138, 54)
AMARELO_PLACA = (242, 196, 44)
MADEIRA = (92, 58, 44)
PELE = (176, 122, 92)
MANGA = (60, 44, 58)
UI = (18, 15, 22)
UI_2 = (30, 26, 36)
VERDE_OK = (70, 214, 150)

FEED_Y0 = 520  # recorte da imagem noturna que aparece no app (o resto só na tela cheia)
FEED_W, FEED_H = 800, 880
# caixas (coordenadas da imagem noturna) para as marcações do app
CAIXA_FIG = (468, 596, 656, 1240)
CAIXA_FIG_OMBRO = (590, 612, 790, 1240)
CAIXA_VOCE = (708, 600, 934, 1130)

# câmeras novas do app (Partes 2 a 5): cada uma com o seu carimbo de hora (formato, segundos e canto próprios)
CAMS = {
    "cam_sala_lado": {"nome": "CAM 01 · SALA", "extra": "PTZ 70°", "data": "22-12-2026", "seg0": 7, "canto": "topo"},
    "cam_quarto": {"nome": "CAM 02 · QUARTO DA MÃE", "extra": "P&B", "data": "2026/12/22", "seg0": 31, "canto": "topo"},
    "cam_cozinha": {"nome": "CAM 03 · COZINHA", "extra": "IR", "data": "22.12.2026 TER", "seg0": 48, "canto": "baixo"},
    "cam_portaria": {"nome": "PORTARIA · TÉRREO", "extra": "DVR CH4", "data": "22/12/26", "seg0": 3, "canto": "baixo"},
    "cam_entrada": {"nome": "CAM 04 · ENTRADA", "extra": "IR", "data": "22/12/2026", "seg0": 12, "canto": "baixo"},
}


def _idx_barril(k=0.08):
    """Índices da lente olho de peixe das câmeras de canto (calculados uma vez; os cantos ficam pretos)."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = (x - W / 2) / (W / 2), (y - H / 2) / (W / 2)
    f = (1 + k * (nx * nx + ny * ny)) / (1 + k * (H / W) ** 2)
    sx = (W / 2 + (x - W / 2) * f).astype(np.int32)
    sy = (H / 2 + (y - H / 2) * f).astype(np.int32)
    fora = (sx < 0) | (sx >= W) | (sy < 0) | (sy >= H)
    return np.clip(sy, 0, H - 1), np.clip(sx, 0, W - 1), fora


def _luz_ir(L, cx, cy, rx, ry, minimo=0.24, ganho=1.22):
    """Luz do infravermelho da câmera: centro claro, bordas escuras."""
    arr = np.asarray(L).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    arr *= np.clip(ganho - dist * 0.8, minimo, 1.15)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.2))


def _spr_em_pe(quem, passo=0):
    """Pessoa de pé vista pela câmera (tons de cinza, 260x700, pés embaixo no centro).
    quem: "moca" (a Moça, olhos brilhando), "voce" (de frente, celular aceso), "voce_costas", "mae" (uniforme)."""
    spr = Image.new("RGBA", (260, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    c = 130
    g = _cinza
    if quem == "moca":
        pe = g(206)
        d.rounded_rectangle((c - 34, 500, c - 14, 676), radius=9, fill=g(168))
        d.rounded_rectangle((c + 14, 500, c + 34, 676), radius=9, fill=g(168))
        d.ellipse((c - 42, 664, c - 6, 690), fill=pe)
        d.ellipse((c + 6, 664, c + 42, 690), fill=pe)
        d.polygon([(c - 44, 150), (c + 44, 150), (c + 66, 540), (c - 66, 540)], fill=g(178))
        for x in (-22, 0, 22):
            d.line((c + x, 180, c + x * 1.5, 530), fill=g(158), width=4)
        d.line((c - 42, 160, c - 60, 340, c - 56, 500), fill=g(196), width=16, joint="curve")
        d.line((c + 42, 160, c + 60, 340, c + 56, 500), fill=g(196), width=16, joint="curve")
        for k in range(4):  # dedos compridos
            d.line((c - 64 + k * 5, 496, c - 68 + k * 7, 550), fill=pe, width=4)
            d.line((c + 48 + k * 5, 496, c + 46 + k * 7, 550), fill=pe, width=4)
        d.polygon([(c - 58, 40), (c + 58, 40), (c + 64, 320), (c + 34, 330), (c + 20, 150), (c - 20, 150),
                   (c - 34, 330), (c - 64, 320)], fill=g(34))
        d.rectangle((c - 10, 120, c + 10, 160), fill=pe)
        d.ellipse((c - 40, 22, c + 40, 136), fill=pe)
        d.chord((c - 56, 0, c + 56, 100), 180, 360, fill=g(34))
        d.polygon([(c - 56, 30), (c - 12, 18), (c - 30, 96), (c - 50, 160)], fill=g(34))  # mecha no rosto
        for lado in (-1, 1):
            ex = c + lado * 18 + 4
            d.ellipse((ex - 12, 70, ex + 12, 90), fill=g(110))
            d.ellipse((ex - 6, 74, ex + 6, 86), fill=g(255))
        d.line((c - 8, 116, c + 14, 118), fill=g(120), width=3)
    elif quem in ("voce", "voce_costas"):
        d.rounded_rectangle((c - 40, 420, c - 6, 670), radius=14, fill=g(80))  # calça de moletom
        d.rounded_rectangle((c + 6, 420, c + 40, 670), radius=14, fill=g(80))
        d.ellipse((c - 50, 656, c - 2, 686), fill=g(140))  # chinelos
        d.ellipse((c + 2, 656, c + 50, 686), fill=g(140))
        d.rounded_rectangle((c - 70, 150, c + 70, 450), radius=50, fill=g(108))  # moletom
        d.rectangle((c - 12, 130, c + 12, 160), fill=g(150))
        if quem == "voce":
            d.line((c, 170, c, 300), fill=g(96), width=4)
            d.polygon([(c - 66, 190), (c - 40, 180), (c - 6, 330), (c - 26, 344)], fill=g(100))
            d.polygon([(c + 66, 190), (c + 40, 180), (c + 6, 330), (c + 26, 344)], fill=g(100))
            d.rounded_rectangle((c - 22, 300, c + 22, 344), radius=6, fill=g(252))  # celular aceso
            d.ellipse((c - 38, 44, c + 38, 146), fill=g(196))  # rosto iluminado pelo celular
            d.chord((c - 46, 16, c + 46, 120), 180, 360, fill=g(60))
            for lado in (-1, 1):  # olhos arregalados, sobrancelha de medo
                d.ellipse((c + lado * 17 - 8, 92, c + lado * 17 + 8, 106), fill=g(250))
                d.ellipse((c + lado * 17 - 3, 96, c + lado * 17 + 3, 102), fill=g(30))
                d.line((c + lado * 6, 80, c + lado * 28, 86), fill=g(70), width=4)
            d.ellipse((c - 6, 120, c + 6, 134), fill=g(80))
        else:
            d.rounded_rectangle((c - 90, 172, c - 58, 420), radius=14, fill=g(100))
            d.rounded_rectangle((c + 58, 172, c + 90, 420), radius=14, fill=g(100))
            d.chord((c - 62, 136, c + 62, 230), 180, 360, fill=g(92))  # capuz
            d.ellipse((c - 46, 18, c + 46, 144), fill=g(60))  # cabeça de costas: só cabelo
            d.arc((c - 40, 24, c + 40, 120), 200, 300, fill=g(84), width=5)
            d.rounded_rectangle((c + 60, 300, c + 92, 350), radius=6, fill=g(240))  # luz do celular na mão
    elif quem == "mae":
        p = 8 if passo else -8
        d.rounded_rectangle((c - 38 + p, 420, c - 6 + p, 670), radius=12, fill=g(176))  # calça do uniforme
        d.rounded_rectangle((c + 6 - p, 420, c + 38 - p, 670), radius=12, fill=g(176))
        d.ellipse((c - 48 + p, 656, c - 2 + p, 686), fill=g(232))
        d.ellipse((c + 2 - p, 656, c + 48 - p, 686), fill=g(232))
        d.rounded_rectangle((c - 66, 150, c + 66, 450), radius=40, fill=g(192))  # blusa do uniforme
        d.polygon([(c - 20, 150), (c + 20, 150), (c, 196)], fill=g(150))
        d.polygon([(c - 72, 160), (c - 40, 150), (c - 44, 446), (c - 76, 436)], fill=g(112))  # casaco aberto
        d.polygon([(c + 72, 160), (c + 40, 150), (c + 44, 446), (c + 76, 436)], fill=g(112))
        d.line((c - 50, 156, c + 46, 330), fill=g(60), width=8)  # alça da bolsa
        d.rounded_rectangle((c + 40, 300, c + 106, 404), radius=14, fill=g(84))
        d.rectangle((c - 34, 232, c - 6, 254), fill=g(244))  # crachá
        d.rectangle((c - 10, 118, c + 10, 156), fill=g(180))
        d.ellipse((c - 40, 30, c + 40, 140), fill=g(198))
        d.chord((c - 44, 20, c + 44, 104), 180, 360, fill=g(44))
        d.ellipse((c - 20, 0, c + 20, 36), fill=g(44))  # coque
        for lado in (-1, 1):  # olhar preocupado pra câmera
            d.ellipse((c + lado * 16 - 7, 78, c + lado * 16 + 7, 92), fill=g(36))
            d.line((c + lado * 6, 66, c + lado * 28, 72), fill=g(50), width=4)
        d.arc((c - 12, 110, c + 12, 126), 200, 340, fill=g(90), width=3)
    return spr


def _colar_l(L, spr, pe_x, pe_y, esc, escurece=1.0, ate_y=None):
    """Cola um sprite em pé (cinza) na imagem noturna L com os pés em (pe_x, pe_y) e escala esc.
    ate_y corta o que fica abaixo dessa linha (pessoa atrás de uma mesa)."""
    w, h = max(1, int(spr.width * esc)), max(1, int(spr.height * esc))
    s = spr.resize((w, h), Image.BILINEAR)
    x0, y0 = int(pe_x - w / 2), int(pe_y - h * 0.985)
    if ate_y is not None and ate_y - y0 < h:
        s = s.crop((0, 0, w, max(1, int(ate_y - y0))))
    cinza = s.convert("L")
    if escurece < 1.0:
        cinza = cinza.point(lambda v: int(v * escurece))
    L.paste(cinza, (x0, y0), s.getchannel("A"))


# ------------------------------------------------------------------ auxiliares
def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


_LUTS = [[int(v * k / 20) for v in range(256)] for k in range(21)]


def _colar(img, spr, pos, k=1.0):
    """Cola um sprite RGBA com a opacidade multiplicada por k (0..1)."""
    k = max(0.0, min(1.0, k))
    if k > 0.97:
        img.paste(spr, pos, spr)
    elif k > 0.03:
        img.paste(spr, pos, spr.getchannel("A").point(_LUTS[int(round(k * 20))]))


def _texto_c(d, cx, y, txt, fnt, cor, **kw):
    w = d.textlength(txt, font=fnt)
    d.text((cx - w / 2, y), txt, font=fnt, fill=cor, **kw)


def _quebrar(d, palavras, fnt, largura):
    linhas, atual = [], []
    for p in palavras:
        teste = " ".join(atual + [p])
        if atual and d.textlength(teste, font=fnt) > largura:
            linhas.append(atual)
            atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(atual)
    return [" ".join(l) for l in linhas]


def _sprite(desenho, tam=(W, H)):
    """Desenha numa camada RGBA do tamanho do quadro e devolve (recorte, posição) só da parte usada."""
    spr = Image.new("RGBA", tam, (0, 0, 0, 0))
    desenho(ImageDraw.Draw(spr), spr)
    caixa = spr.getbbox() or (0, 0, 1, 1)
    return spr.crop(caixa), caixa[:2]


def _cinza(v):
    return (v, v, v, 255)


# ------------------------------------------------------------------ cenário
class Cenario:
    Y_LEGENDA = {"app": 300, "tela_cheia": 1700, "sofa": 1745, "camera": 1660,
                 "corredor": 1300, "porta_quarto": 1010, "cozinha": 1560, "varanda": 1170, "area_servico": 1790,
                 "porta_entrada": 1640, "cam_sala_lado": 1720, "cam_quarto": 1720, "cam_cozinha": 1720,
                 "cam_portaria": 1720, "cam_entrada": 1720, "gravacoes": 1800}
    PLANOS_DE_TEXTO = ("cam_", "porta_entrada", "gravacoes")  # imagem de câmera com carimbo e a tela da fechadura: close leve
    LUGAR = {"app": "sala", "tela_cheia": "sala", "sofa": "sala", "camera": "sala", "cam_sala_lado": "sala",
             "corredor": "corredor", "porta_quarto": "corredor", "cam_quarto": "quarto", "cozinha": "cozinha",
             "cam_cozinha": "cozinha", "varanda": "varanda", "area_servico": "area de servico",
             "porta_entrada": "entrada", "cam_portaria": "portaria", "cam_entrada": "entrada",
             "gravacoes": "sala"}
    BALANCO = 0.4  # sentado no sofá, celular na mão
    PLANO_FINAL = "camera"
    MAOS = {}  # as mãos do POV são desenhadas aqui (segurando o celular)
    COR_POEIRA = (230, 200, 220)
    GRAO = 6.5
    POEIRA = 22
    ESTADO_INICIAL = {"relogio": "23:50", "bpm": 90, "eventos": [], "fig": "frente", "rotulo": None,
                      "afunda": 0.0, "mira": 0.0, "offline": False}

    def __init__(self):
        self._plano_atual, self._plano_ant = None, None
        self._ult_girando = False
        self._ult_afunda = False
        self._congelado = {}
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        alfa = (np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255
        self.vinheta = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), alfa.astype(np.uint8)]), "RGBA")
        del y, x, dist, alfa
        self.brilho_ir = brilho(60, IR, 0.9)
        self.brilho_ir_grande = brilho(320, IR, 0.32)
        self.brilho_tela = brilho(420, LILAS, 0.3)
        self.brilho_tv = brilho(700, SEM_SINAL, 0.38).resize((1100, 1700))
        self.brilho_verde = brilho(18, VERDE_OK, 0.9)
        # imagem noturna: cor da visão infravermelha (cinza-lilás)
        v = np.arange(256) / 255.0
        self.lut = (list((10 + 226 * v).astype(int)) + list((8 + 218 * v ** 1.06).astype(int))
                    + list((14 + 234 * v ** 0.92).astype(int)))
        self._montar_feed()
        self.base_sofa = self._base_sofa()
        self.mancha_afunda = self._mancha_afunda()
        self.base_camera = self._base_camera()
        self._montar_app()
        self._montar_novos()

    # ------------------------------------------------ som ambiente
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        marrom = np.cumsum(ruido)
        marrom = marrom - np.convolve(marrom, np.ones(6000) / 6000, "same")
        marrom /= (np.abs(marrom).max() + 1e-6)
        geladeira = np.sin(2 * np.pi * 60 * tt) * 0.035 + np.sin(2 * np.pi * 180 * tt) * 0.01
        # ventilador de teto: sopro que vai e volta
        chiado = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(40) / 40, "same")
        ventilador = chiado * (0.5 + 0.5 * np.sin(2 * np.pi * 1.6 * tt)) * 0.18
        # zumbido fino da câmera ligada
        zumbido = np.sin(2 * np.pi * 15600 * tt) * 0.004
        return (marrom * 0.1 + geladeira + ventilador + zumbido).astype(np.float32)

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        self._plano_ant, self._plano_atual = self._plano_atual, beat.get("plano")
        fig = beat.get("figura")
        if fig:
            estado["fig"] = fig
        elif estado.get("fig") == "virando":
            estado["fig"] = "virada"
        if beat.get("rotulo"):
            estado["rotulo"] = beat["rotulo"]
        if self._ult_girando:
            estado["mira"] = 1.0
        self._ult_girando = bool(beat.get("girando"))
        if self._ult_afunda:
            estado["afunda"] = 1.0
        self._ult_afunda = bool(beat.get("afunda"))
        if beat.get("offline"):
            estado["offline"] = True
        tela = beat.get("tela")
        if tela:
            ev = dict(tela, hora=estado.get("relogio", "23:50"), _id=id(tela))
            estado["eventos"] = ([ev] + estado.get("eventos", []))[:5]

    # ================================================================== IMAGEM NOTURNA (feed da câmera)
    def _montar_feed(self):
        L = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(L)
        rng = np.random.default_rng(12)
        # parede do fundo (papel listrado), parede da esquerda em perspectiva, teto e piso
        d.rectangle((0, 0, W, 1010), fill=96)
        for x in range(160, W, 64):
            d.rectangle((x, 0, x + 30, 1010), fill=101)
        d.polygon([(0, 0), (160, 50), (160, 1010), (0, 1120)], fill=74)
        d.polygon([(0, 0), (W, 0), (W, 50), (160, 50)], fill=58)
        d.line((160, 50, 160, 1010), fill=60, width=4)
        d.rectangle((160, 980, W, 1012), fill=128)  # rodapé
        d.polygon([(0, 1120), (160, 1012), (W, 1012), (W, H), (0, H)], fill=64)
        for k in range(14):  # tábuas do piso fugindo pro canto
            xb = -600 + k * 150
            d.line((160 + (xb - 160) * 0.08, 1012, xb, H), fill=54, width=3)
        for y in (1080, 1180, 1320, 1500, 1720):
            d.line((0, y, W, y), fill=58, width=2)
        # janela com persiana na parede da esquerda (o vidro devolve o infravermelho)
        d.polygon([(22, 190), (132, 222), (132, 760), (22, 806)], fill=40)
        for k in range(22):
            yy = 200 + k * 26
            d.line((26, yy, 128, yy + 26), fill=88, width=6)
        d.line((22, 190, 132, 222, 132, 760, 22, 806, 22, 190), fill=30, width=8)
        # quadro de paisagem em cima do sofá
        d.rectangle((380, 290, 704, 520), fill=34)
        d.rectangle((396, 306, 688, 504), fill=118)
        d.polygon([(396, 504), (470, 400), (540, 470), (610, 380), (688, 470), (688, 504)], fill=80)
        d.ellipse((600, 326, 650, 376), fill=170)
        # relógio de parede (ponteiros mexem a cada quadro)
        d.ellipse((860, 230, 1000, 370), fill=36)
        d.ellipse((870, 240, 990, 360), fill=168)
        for k in range(12):
            a = k / 12 * 2 * math.pi
            d.line((930 + math.cos(a) * 48, 300 + math.sin(a) * 48, 930 + math.cos(a) * 56, 300 + math.sin(a) * 56),
                   fill=60, width=4)
        # mesinha com abajur desligado, à esquerda
        d.rectangle((20, 1000, 150, 1030), fill=110)
        d.rectangle((34, 1030, 136, 1240), fill=78)
        d.line((34, 1130, 136, 1130), fill=60, width=3)
        d.polygon([(40, 850), (130, 850), (156, 960), (14, 960)], fill=150)
        d.rectangle((80, 960, 90, 1000), fill=70)
        # sofá de três lugares
        d.rounded_rectangle((110, 610, 990, 900), radius=40, fill=88)  # encosto
        for x0 in (150, 420, 690):
            d.rounded_rectangle((x0, 630, x0 + 264, 890), radius=34, fill=104)
            d.line((x0 + 20, 650, x0 + 244, 650), fill=122, width=6)
        d.rounded_rectangle((84, 760, 190, 1210), radius=40, fill=100)  # braços
        d.rounded_rectangle((910, 760, 1016, 1210), radius=40, fill=100)
        d.line((96, 780, 176, 780), fill=124, width=8)
        d.line((922, 780, 1004, 780), fill=124, width=8)
        d.rectangle((150, 1046, 950, 1206), fill=72)  # base
        for x0 in (170, 432, 694):
            d.rounded_rectangle((x0, 880, x0 + 252, 1066), radius=26, fill=118)  # assentos
            d.line((x0 + 16, 896, x0 + 236, 896), fill=140, width=6)
        for x in (180, 920):
            d.rectangle((x, 1206, x + 24, 1240), fill=40)
        # almofada estampada e manta no braço direito
        d.rounded_rectangle((196, 740, 340, 884), radius=24, fill=132)
        for k in range(4):
            d.line((206, 760 + k * 32, 330, 748 + k * 32), fill=104, width=8)
        d.polygon([(900, 740), (1020, 760), (1030, 1180), (930, 1200)], fill=126)
        for k in range(6):
            d.line((906 + k * 3, 800 + k * 66, 1026, 800 + k * 66), fill=104, width=5)
        # tapete, mesa de centro com pipoca, controle e caneca; chinelos; vaso de espada-de-são-jorge
        d.ellipse((60, 1270, 1020, 1840), fill=76)
        d.ellipse((110, 1310, 970, 1800), outline=92, width=14)
        d.ellipse((170, 1360, 910, 1750), outline=70, width=6)
        d.polygon([(280, 1380), (800, 1380), (850, 1530), (230, 1530)], fill=106)
        d.rectangle((230, 1530, 850, 1556), fill=74)
        for x in (250, 810):
            d.rectangle((x, 1556, x + 22, 1650), fill=52)
        d.ellipse((330, 1400, 470, 1470), fill=150)  # tigela de pipoca
        for k in range(26):
            px, py = rng.uniform(345, 455), rng.uniform(1388, 1440)
            d.ellipse((px - 9, py - 8, px + 9, py + 8), fill=int(rng.uniform(190, 230)))
        d.rounded_rectangle((540, 1440, 650, 1470), radius=10, fill=40)  # controle
        for k in range(4):
            d.ellipse((556 + k * 22, 1449, 566 + k * 22, 1459), fill=90)
        d.ellipse((700, 1404, 760, 1430), fill=60)  # caneca
        d.rectangle((700, 1417, 760, 1470), fill=150)
        d.ellipse((700, 1458, 760, 1482), fill=150)
        d.arc((750, 1424, 786, 1460), 270, 90, fill=150, width=8)
        for (cx, cy, a) in ((250, 1700, -12), (330, 1716, 8)):  # chinelos
            c = Image.new("L", (70, 150), 0)
            dc = ImageDraw.Draw(c)
            dc.rounded_rectangle((4, 4, 66, 146), radius=30, fill=140)
            dc.line((14, 40, 35, 70, 56, 40), fill=60, width=8)
            c = c.rotate(a, expand=True)
            L.paste(c, (cx - c.width // 2, cy - c.height // 2), c.point(lambda v: 255 if v else 0))
        d.polygon([(950, 1300), (1060, 1300), (1046, 1430), (964, 1430)], fill=84)
        for k in range(7):
            bx = 966 + k * 14
            topo = 1000 + (k * 53) % 120
            d.polygon([(bx, 1302), (bx + 14, 1302), (bx + 10 + (k % 3 - 1) * 16, topo)], fill=70 + (k % 2) * 30)
        # luz do infravermelho: centro claro, bordas escuras, e o brilho no vidro da janela
        arr = np.asarray(L).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.sqrt(((xx - 560) / 760) ** 2 + ((yy - 980) / 900) ** 2)
        arr *= np.clip(1.22 - dist * 0.8, 0.22, 1.15)
        reflexo = np.exp(-(((xx - 80) / 30) ** 2 + ((yy - 470) / 60) ** 2)) * 200
        arr = np.clip(arr + reflexo, 0, 255)
        del yy, xx, dist, reflexo
        self.feed_base = Image.fromarray(arr.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.3))
        # pessoas: você (lado direito) e a Coisa (do seu lado), em 8 ângulos de cabeça e encostada no ombro
        self.voce = self._spr_voce()
        self.fig = [self._spr_fig(k / 7) for k in range(8)]
        self.fig_ombro = self._spr_fig_ombro()
        rng = np.random.default_rng(3)
        self.ruidos = [Image.fromarray(rng.integers(0, 34, (H // 2, W // 2), dtype=np.uint8), "L").resize((W, H))
                       for _ in range(4)]
        faixa = np.exp(-((np.arange(140) - 70) / 30.0) ** 2) * 34
        self.faixa = Image.fromarray(np.repeat(faixa[:, None], W, 1).astype(np.uint8), "L")

    def _spr_voce(self):
        def des(d, spr):
            d.rounded_rectangle((732, 962, 904, 1120), radius=50, fill=_cinza(96))  # pernas
            d.polygon([(724, 1000), (912, 990), (930, 1130), (716, 1140)], fill=_cinza(128))  # manta
            for k in range(4):
                d.line((728, 1020 + k * 30, 918, 1012 + k * 30), fill=_cinza(108), width=6)
            d.rounded_rectangle((728, 744, 906, 1006), radius=56, fill=_cinza(108))  # tronco (moletom)
            d.line((818, 760, 818, 990), fill=_cinza(96), width=4)
            d.polygon([(738, 790), (768, 776), (806, 930), (782, 944)], fill=_cinza(100))  # braços
            d.polygon([(896, 790), (868, 778), (834, 930), (858, 944)], fill=_cinza(100))
            d.ellipse((780, 916, 820, 952), fill=_cinza(176))  # mãos
            d.ellipse((820, 916, 860, 952), fill=_cinza(176))
            d.rounded_rectangle((790, 890, 850, 936), radius=6, fill=_cinza(252))  # celular aceso
            d.ellipse((746, 628, 878, 760), fill=_cinza(60))  # cabeça baixa: cabelo
            d.chord((758, 670, 866, 770), 0, 180, fill=_cinza(196))  # rosto iluminado pelo celular
            d.ellipse((792, 732, 832, 744), fill=_cinza(150))
        return _sprite(des)

    def _spr_fig(self, a):
        """A Coisa sentada no assento do meio. a=0 olha pra câmera; a=1 virou a cabeça pra você."""
        def des(d, spr):
            pe = _cinza(206)
            d.polygon([(500, 990), (622, 990), (628, 1100), (494, 1100)], fill=_cinza(170))  # colo
            d.rounded_rectangle((506, 1090, 536, 1236), radius=12, fill=_cinza(168))  # canelas finas
            d.rounded_rectangle((586, 1090, 616, 1236), radius=12, fill=_cinza(168))
            d.ellipse((496, 1222, 546, 1246), fill=pe)
            d.ellipse((576, 1222, 626, 1246), fill=pe)
            d.polygon([(508, 756), (612, 756), (636, 1000), (486, 1000)], fill=_cinza(178))  # camisola
            for x in (530, 560, 590):
                d.line((x, 790, x + (x - 560) * 0.3, 990), fill=_cinza(158), width=4)
            d.rectangle((548, 720, 572, 770), fill=pe)  # pescoço
            # braços compridos até os joelhos, dedos longos
            d.line((512, 770, 498, 900, 512, 1060), fill=_cinza(196), width=18, joint="curve")
            d.line((608, 770, 622, 900, 606, 1060), fill=_cinza(196), width=18, joint="curve")
            for k in range(4):
                d.line((506 + k * 6, 1060, 500 + k * 9, 1112), fill=pe, width=5)
                d.line((600 + k * 6, 1060, 598 + k * 9, 1112), fill=pe, width=5)
            # cabelo comprido escuro atrás e caindo nos ombros
            hx = 560 + 10 * a
            d.polygon([(hx - 64, 650), (hx + 64, 650), (hx + 74, 900), (hx + 40, 910), (hx + 22, 760),
                       (hx - 22, 760), (hx - 44, 910), (hx - 78, 900)], fill=_cinza(34))
            # rosto: vai virando para a direita (para você)
            fx = 560 + 20 * a
            d.ellipse((fx - 50, 626, fx + 50, 756), fill=pe)
            # mecha cobrindo o lado de fora do rosto (cresce quando vira)
            d.polygon([(hx - 62, 640), (fx - 6 + 26 * a, 624), (fx - 30 + 40 * a, 700), (hx - 52, 790)], fill=_cinza(34))
            d.chord((hx - 64, 600, hx + 64, 700), 180, 360, fill=_cinza(34))
            # olhos que brilham no infravermelho
            for k, lado in enumerate((-1, 1)):
                ex = fx + lado * 22 + 14 * a
                if lado == -1 and a > 0.75:
                    continue  # de perfil, o olho de fora some atrás do cabelo
                d.ellipse((ex - 14, 672, ex + 14, 696), fill=_cinza(110))
                d.ellipse((ex - 7, 677, ex + 7, 691), fill=_cinza(255))
            d.line((fx - 14 + 10 * a, 730, fx + 14 + 10 * a, 732), fill=_cinza(120), width=4)
        return _sprite(des)

    def _spr_fig_ombro(self):
        """A Coisa colada em você, com a cabeça no seu ombro esquerdo."""
        spr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        s, (x, y) = self._spr_fig(1.0)
        spr.paste(s, (x, y), s)
        baixo = spr.crop((0, 990, W, H))
        cima = spr.crop((0, 0, W, 1000)).rotate(-19, resample=Image.BICUBIC, center=(560, 990))
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.paste(cima, (76, 0), cima)
        out.paste(baixo, (70, 990), baixo)
        caixa = out.getbbox()
        return out.crop(caixa), caixa[:2]

    def _feed(self, t, lt, beat, estado):
        """Imagem noturna (L, tamanho do quadro) do instante t."""
        L = self.feed_base.copy()
        d = ImageDraw.Draw(L)
        # ponteiros do relógio de parede
        hh, mm = (int(v) for v in estado.get("relogio", "23:50").split(":"))
        seg = (t * 1.0) % 60
        for ang, comp, larg in (((hh % 12 + mm / 60) / 12, 30, 7), ((mm + seg / 60) / 60, 44, 5), (seg / 60, 50, 2)):
            a = ang * 2 * math.pi - math.pi / 2
            d.line((930, 300, 930 + math.cos(a) * comp, 300 + math.sin(a) * comp), fill=40, width=larg)
        # você respirando
        sv, pv = self.voce
        resp = int(round(math.sin(t * 1.9) * 3))
        L.paste(sv.convert("L"), (pv[0], pv[1] + resp), sv.getchannel("A"))
        # a Coisa: parada demais
        fig = estado.get("fig", "frente")
        if fig != "nenhuma":
            if fig == "ombro":
                sf, pf = self.fig_ombro
            else:
                if fig == "virando":
                    a = _ease(lt / max(0.8, estado.get("dur_beat", 3.0) * 0.8))
                else:
                    a = 1.0 if fig == "virada" else 0.0
                sf, pf = self.fig[int(round(a * 7))]
            L.paste(sf.convert("L"), pf, sf.getchannel("A"))
        # faixa clara rolando e chiado da câmera
        yf = int((t * 420) % (H + 600)) - 300
        L.paste(255, (0, yf), self.faixa)
        L = ImageChops.add(L, self.ruidos[int(t * 15) % 4], 1.0, -16)
        return L

    def _colorir(self, L):
        return L.convert("RGB").point(self.lut)

    def _marcar(self, d, caixa, rotulo, cor, mapa, t, esp=4, embaixo=False):
        x0, y0 = mapa(caixa[0], caixa[1])
        x1, y1 = mapa(caixa[2], caixa[3])
        c = 30
        for (ax, ay, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            d.line((ax, ay, ax + sx * c, ay), fill=cor, width=esp + 2)
            d.line((ax, ay, ax, ay + sy * c), fill=cor, width=esp + 2)
        d.rectangle((x0, y0, x1, y1), outline=cor, width=max(2, esp - 2))
        f = fonte("black", 30 if esp <= 4 else 40)
        w = d.textlength(rotulo, font=f)
        if embaixo:
            d.rectangle((x1 - w - 24, y1, x1, y1 + f.size + 16), fill=cor)
            d.text((x1 - w - 12, y1 + 6), rotulo, font=f, fill=(12, 10, 14))
        else:
            d.rectangle((x0, y0 - f.size - 16, x0 + w + 24, y0), fill=cor)
            d.text((x0 + 12, y0 - f.size - 10), rotulo, font=f, fill=(12, 10, 14))

    def _rotulos(self, img, estado, mapa, t, esp=4):
        rot = estado.get("rotulo")
        if not rot:
            return
        d = ImageDraw.Draw(img)
        caixa_fig = CAIXA_FIG_OMBRO if estado.get("fig") == "ombro" else CAIXA_FIG
        if rot == "pessoa":
            if int(t * 2.5) % 5:  # a caixa pisca de vez em quando, como no app
                self._marcar(d, caixa_fig, "PESSOA 97%", (255, 214, 64), mapa, t, esp)
        else:
            self._marcar(d, caixa_fig, "VOCÊ", VERDE_OK, mapa, t, esp)
            if rot == "ambos":
                cor = IR if int(t * 3) % 2 else (200, 30, 60)
                self._marcar(d, CAIXA_VOCE, "DESCONHECIDO", cor, mapa, t, esp, embaixo=True)

    def _osd(self, d, caixa, estado, t, f):
        """Texto da câmera por cima da imagem: data, hora com segundos, nome e REC."""
        x0, y0, x1, y1 = caixa
        seg = int(7 + t) % 60
        hora = f"22-12-2026  {estado.get('relogio', '23:50')}:{seg:02d}"
        d.text((x0 + 18, y0 + 12), hora, font=f, fill=(236, 230, 244), stroke_width=3, stroke_fill=(0, 0, 0))
        d.text((x0 + 18, y1 - f.size - 18), "CAM 01 · SALA", font=f, fill=(236, 230, 244), stroke_width=3,
               stroke_fill=(0, 0, 0))
        w = d.textlength("REC", font=f)
        if int(t * 2) % 2 == 0:
            d.ellipse((x1 - w - 54, y0 + 18, x1 - w - 30, y0 + 42), fill=IR)
        d.text((x1 - w - 18, y0 + 12), "REC", font=f, fill=(236, 230, 244), stroke_width=3, stroke_fill=(0, 0, 0))
        wi = d.textlength("IR", font=f)
        d.text((x1 - wi - 18, y1 - f.size - 18), "IR", font=f, fill=IR, stroke_width=3, stroke_fill=(0, 0, 0))

    # ================================================================== TELA CHEIA (imagem noturna ampliada)
    def plano_tela_cheia(self, t, lt, beat, estado):
        L = self._feed(t, lt, beat, estado)
        dur = max(1.0, estado.get("dur_beat", 3.0))
        z = 1.0 + 0.16 * _ease(lt / dur)
        cx, cy = (690, 860) if estado.get("fig") == "ombro" else (590, 860)
        cw, ch = W / z, H / z
        x0 = min(max(0, cx - cw / 2 - (cx - W / 2) / z), W - cw)
        y0 = min(max(0, cy - ch / 2 - (cy - H / 2) / z), H - ch)
        if z > 1.001:
            L = L.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        img = self._colorir(L)
        # reconexão: a imagem chega em blocos tortos
        if beat.get("sfx") == "susto" and lt < 0.45:
            rng = np.random.default_rng(int(lt * 30))
            for _ in range(9):
                yb = int(rng.uniform(0, H - 120))
                hb = int(rng.uniform(30, 120))
                dx = int(rng.uniform(-90, 90))
                faixa = img.crop((0, yb, W, yb + hb))
                img.paste(faixa, (dx, yb))
        d = ImageDraw.Draw(img)

        def mapa(x, y):
            return ((x - x0) * z, (y - y0) * z)

        self._rotulos(img, estado, mapa, t, esp=6)
        # moldura da câmera: cantos e textos (abaixo do HUD do canal)
        f = fonte("xb", 34)
        self._osd(d, (30, 220, W - 30, 1520), estado, t, f)
        d.text((48, 1410), f"ZOOM {z * 2:.1f}x", font=f, fill=(236, 230, 244), stroke_width=3, stroke_fill=(0, 0, 0))
        for (ax, ay, sx, sy) in ((30, 214, 1, 1), (W - 30, 214, -1, 1), (30, 1530, 1, -1), (W - 30, 1530, -1, -1)):
            d.line((ax, ay, ax + sx * 70, ay), fill=(236, 230, 244), width=6)
            d.line((ax, ay, ax, ay + sy * 70), fill=(236, 230, 244), width=6)
        return img

    # ================================================================== SOFÁ (POV: o lugar do seu lado)
    def _base_sofa(self):
        rng = np.random.default_rng(31)
        img = gradiente_vertical(W, H, (44, 22, 32), (24, 12, 18)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # parede do fundo com listras e sanca
        for x in range(260, W, 70):
            d.rectangle((x, 150, x + 32, 1000), fill=PAREDE_CL)
        d.rectangle((0, 0, W, 150), fill=TETO)
        d.rectangle((0, 150, W, 172), fill=(64, 36, 48))
        d.line((0, 172, W, 172), fill=CONTORNO, width=5)
        # parede da esquerda em perspectiva com a janela e a cortina
        d.polygon([(0, 150), (260, 220), (260, 1060), (0, 1200)], fill=(36, 18, 27))
        d.line((260, 220, 260, 1060), fill=CONTORNO, width=6)
        d.polygon([(40, 300), (222, 346), (222, 860), (40, 930)], fill=(18, 18, 40), outline=CONTORNO, width=8)
        for k in range(20):  # persiana com luz de poste passando entre as lâminas
            yy = 318 + k * 28
            d.line((44, yy, 218, yy + 44), fill=(62, 54, 92) if k % 3 else (96, 84, 130), width=7)
        # calendário com o plantão marcado (placa 1)
        cal = Image.new("RGBA", (300, 380), (0, 0, 0, 0))
        dc = ImageDraw.Draw(cal)
        dc.rectangle((0, 0, 299, 379), fill=(214, 204, 198), outline=CONTORNO, width=5)
        dc.rectangle((0, 0, 299, 70), fill=(150, 34, 54), outline=CONTORNO, width=5)
        _texto_c(dc, 150, 14, "DEZEMBRO", fonte("black", 38), BRANCO)
        f_n = fonte("xb", 22)
        for i in range(31):
            col, lin = (i + 1) % 7, (i + 1) // 7
            x, y = 20 + col * 39, 86 + lin * 40
            dc.text((x, y), str(i + 1), font=f_n, fill=(60, 50, 56))
            if i + 1 == 22:
                dc.ellipse((x - 10, y - 8, x + 36, y + 32), outline=(200, 20, 40), width=4)
        dc.text((24, 316), "PLANTÃO MÃE", font=fonte("black", 32), fill=(200, 20, 40))
        cal = cal.rotate(2, resample=Image.BICUBIC, expand=True)
        img.paste(cal, (330, 330), cal)
        d = ImageDraw.Draw(img)
        d.ellipse((474, 314, 490, 330), fill=(120, 120, 130))  # prego
        # prateleira alta no canto com a câmera e a placa "SORRIA"
        d.rectangle((800, 330, W, 352), fill=MADEIRA, outline=CONTORNO, width=4)
        d.rounded_rectangle((900, 270, 1000, 332), radius=14, fill=(222, 220, 226), outline=CONTORNO, width=5)
        d.ellipse((906, 196, 994, 284), fill=(232, 230, 236), outline=CONTORNO, width=5)
        d.ellipse((928, 220, 972, 264), fill=(20, 18, 24))
        self.leds_sofa = [(950 + math.cos(k / 8 * 2 * math.pi) * 32, 242 + math.sin(k / 8 * 2 * math.pi) * 32)
                          for k in range(8)]
        placa = Image.new("RGBA", (280, 150), (0, 0, 0, 0))
        dp = ImageDraw.Draw(placa)
        dp.rounded_rectangle((0, 0, 279, 149), radius=12, fill=AMARELO_PLACA, outline=CONTORNO, width=5)
        _texto_c(dp, 140, 10, "SORRIA,", fonte("black", 44), (20, 16, 10))
        _texto_c(dp, 140, 64, "VOCÊ ESTÁ SENDO", fonte("black", 26), (20, 16, 10))
        _texto_c(dp, 140, 100, "FILMADO", fonte("black", 30), (20, 16, 10))
        placa = placa.rotate(-3, resample=Image.BICUBIC, expand=True)
        img.paste(placa, (790, 380), placa)
        d = ImageDraw.Draw(img)
        # mesinha com abajur desligado lá no fundo
        d.rectangle((300, 860, 440, 1040), fill=(48, 28, 30), outline=CONTORNO, width=5)
        d.polygon([(318, 720), (422, 720), (446, 820), (294, 820)], fill=(120, 96, 88), outline=CONTORNO)
        d.rectangle((364, 820, 376, 860), fill=(40, 30, 30))
        # encosto do sofá: perto (direita) mais alto, longe (esquerda) mais baixo
        d.polygon([(0, 1000), (1080, 860), (1080, 1270), (0, 1270)], fill=SOFA_ESC, outline=CONTORNO)
        d.polygon([(0, 1020), (520, 950), (520, 1250), (0, 1260)], fill=SOFA, outline=CONTORNO)
        d.polygon([(530, 948), (1080, 876), (1080, 1250), (530, 1250)], fill=SOFA, outline=CONTORNO)
        d.line((0, 1020, 520, 950), fill=SOFA_CL, width=10)
        d.line((530, 948, 1080, 876), fill=SOFA_CL, width=10)
        for x0, x1 in ((0, 520), (530, 1080)):
            for k in range(3):
                xx = x0 + (x1 - x0) * (0.25 + k * 0.25)
                d.line((xx, 1000 - (xx / 1080) * 120, xx - 10, 1240), fill=_tom(SOFA, 0.85), width=3)
        # almofada mostarda no canto de lá
        d.rounded_rectangle((40, 930, 250, 1140), radius=40, fill=MOSTARDA, outline=CONTORNO, width=6)
        for k in range(4):
            d.line((60, 960 + k * 44, 230, 950 + k * 44), fill=_tom(MOSTARDA, 0.8), width=6)
        d.rounded_rectangle((-20, 1080, 90, 1440), radius=40, fill=SOFA_CL, outline=CONTORNO, width=6)  # braço
        # assento do meio, bem do seu lado
        d.polygon([(70, 1236), (880, 1236), (930, 1590), (30, 1590)], fill=SOFA_CL, outline=CONTORNO)
        d.line((70, 1236, 880, 1236), fill=_tom(SOFA_CL, 1.2), width=10)
        d.line((30, 1590, 930, 1590), fill=CONTORNO, width=8)
        d.polygon([(30, 1590), (930, 1590), (940, 1700), (20, 1700)], fill=SOFA_ESC)
        for k in range(6):  # tecido
            xx = 120 + k * 140
            d.line((xx, 1246, xx - 20 + k * 6, 1580), fill=_tom(SOFA_CL, 0.93), width=3)
        # luz do poste entrando pela persiana: faixas lilases na parede e no assento (camada de luz)
        faixas = Image.new("L", (W, H), 0)
        df = ImageDraw.Draw(faixas)
        for k in range(7):
            y = 1120 + k * 70
            df.polygon([(200, y), (900, y + 140), (900, y + 172), (200, y + 26)], fill=46)
        for k in range(5):
            y = 560 + k * 64
            df.polygon([(262, y), (640, y + 120), (640, y + 140), (262, y + 22)], fill=26)
        faixas = faixas.filter(ImageFilter.GaussianBlur(6))
        img.paste(Image.new("RGBA", (W, H), (190, 170, 230, 255)), (0, 0), faixas)
        d = ImageDraw.Draw(img)
        # controle remoto e carregador esquecidos no assento
        d.rounded_rectangle((640, 1440, 800, 1486), radius=14, fill=(24, 22, 28), outline=CONTORNO, width=4)
        for k in range(5):
            d.ellipse((656 + k * 26, 1455, 670 + k * 26, 1469), fill=(80, 76, 90) if k else (190, 40, 50))
        d.line((120, 1500, 260, 1470, 380, 1520, 470, 1490), fill=(200, 196, 206), width=5, joint="curve")
        d.rounded_rectangle((90, 1484, 130, 1522), radius=6, fill=(210, 206, 214), outline=CONTORNO, width=3)
        # seu assento (embaixo de você) e a manta de crochê no seu colo
        d.polygon([(880, 1236), (1080, 1236), (1080, 1700), (930, 1700)], fill=SOFA_ESC)
        manta = [(300, H), (470, 1660), (720, 1600), (1080, 1560), (1080, H)]
        d.polygon(manta, fill=(80, 36, 46), outline=CONTORNO)
        cores = [(150, 60, 70), MOSTARDA, (70, 104, 90), (190, 170, 150)]
        for i in range(12):
            for j in range(5):
                x = 360 + i * 64 + j * 18
                y = 1640 + j * 60 - i * 6
                if y > 1560 + (1080 - x) * 0.08 and x < W + 20:
                    d.rectangle((x, y, x + 52, y + 50), fill=_tom(cores[(i + j) % 4], 0.75), outline=(40, 18, 24), width=3)
                    d.rectangle((x + 16, y + 15, x + 36, y + 35), fill=_tom(cores[(i + j + 2) % 4], 0.7))
        d.line(manta[:4], fill=CONTORNO, width=8)
        # mão segurando o celular (a tela mostra a imagem da câmera)
        d.rounded_rectangle((690, 1430, 910, 1860), radius=34, fill=(10, 10, 14), outline=(70, 70, 84), width=5)
        self.sofa_tela = (704, 1470, 896, 1820)
        d.rounded_rectangle((620, 1700, 760, 1920), radius=50, fill=_tom(PELE, 0.8), outline=CONTORNO, width=7)
        for k in range(3):
            fy = 1560 + k * 66
            d.rounded_rectangle((866, fy, 950, fy + 58), radius=28, fill=_tom(PELE, 0.8), outline=CONTORNO, width=7)
        d.line((700, 1880, 742, 1760), fill=CONTORNO, width=64)
        d.line((700, 1880, 742, 1760), fill=_tom(PELE, 0.86), width=48)
        d.ellipse((714, 1730, 770, 1786), fill=_tom(PELE, 0.86), outline=CONTORNO, width=6)
        # miniaturas da imagem da câmera para a tela do celular
        tw, th = self.sofa_tela[2] - self.sofa_tela[0], self.sofa_tela[3] - self.sofa_tela[1]
        self.sofa_mini = {}
        for fig in ("frente", "ombro"):
            L = self._feed(0.0, 5.0, {}, {"relogio": "23:50", "fig": fig})
            self.sofa_mini[fig] = self._colorir(L.crop((260, 420, 1000, 1450)).resize((tw, th)))
        self.ventilador_pos = (560, 64)
        return img

    def _mancha_afunda(self):
        m = Image.new("L", (640, 320), 0)
        dm = ImageDraw.Draw(m)
        dm.ellipse((40, 30, 600, 290), fill=150)
        dm.ellipse((150, 90, 490, 240), fill=210)
        m = m.filter(ImageFilter.GaussianBlur(34))
        spr = Image.new("RGBA", m.size, (14, 8, 14, 0))
        spr.putalpha(m)
        return spr

    def _ventilador(self, d, t, cx, cy, esc=1.0):
        d.line((cx, 0, cx, cy - 10), fill=(30, 20, 24), width=int(12 * esc))
        for k in range(4):
            a = t * 3.1 + k * math.pi / 2
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for (r, w) in ((30, 18), (260, 46), (300, 30), (300, -30), (260, -46), (30, -18)):
                px = cx + (ca * r - sa * w) * esc
                py = cy + (sa * r + ca * w) * 0.22 * esc
                pts.append((px, py))
            d.polygon(pts, fill=(56, 34, 40), outline=CONTORNO)
        d.ellipse((cx - 42 * esc, cy - 24 * esc, cx + 42 * esc, cy + 24 * esc), fill=(70, 46, 52), outline=CONTORNO,
                  width=4)

    def plano_sofa(self, t, lt, beat, estado):
        img = self.base_sofa.copy()
        d = ImageDraw.Draw(img)
        self._ventilador(d, t, *self.ventilador_pos)
        # LEDs infravermelhos da câmera lá no alto
        p = 0.6 + 0.4 * math.sin(t * 2.4)
        for (lx, ly) in self.leds_sofa:
            d.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=_mix((90, 20, 30), IR, p))
        _colar(img, self.brilho_ir_grande.resize((300, 300)), (800, 92), 0.5 + 0.4 * p)
        # o assento afundando (devagar), mais perto de você quando ela encosta
        ombro = estado.get("fig") == "ombro"
        k = estado.get("afunda", 0.0)
        if beat.get("afunda"):
            k = max(k, _ease((lt - 0.3) / max(1.0, estado.get("dur_beat", 3.0) * 0.7)))
        if ombro:
            k = 1.0
        if k > 0.02:
            pos = (420, 1250) if ombro else (170, 1260)
            _colar(img, self.mancha_afunda, pos, k)
            d = ImageDraw.Draw(img)
            cx = pos[0] + 320
            for j in range(3):  # vincos puxados pro centro da marca
                for lado in (-1, 1):
                    x0 = cx + lado * (130 + j * 60)
                    d.line((x0, 1250 + j * 30, cx + lado * (40 + j * 20), 1400 + j * 10), fill=_tom(SOFA_ESC, 0.85),
                           width=int(2 + 3 * k))
            d.arc((cx - 260, 1180 + 30 * (1 - k), cx + 260, 1300), 200, 340, fill=_tom(SOFA_CL, 1.18), width=6)
        # luz da TV piscando ("SEM SINAL") vinda da direita
        fl = 0.55 + 0.2 * math.sin(t * 5.3) * math.sin(t * 1.7) + 0.1 * ((t * 7) % 1 < 0.15)
        _colar(img, self.brilho_tv, (W - 520, 300), fl)
        # tela do celular no colo, com a imagem da câmera
        mini = self.sofa_mini["ombro" if ombro else "frente"]
        img.paste(mini, self.sofa_tela[:2])
        _colar(img, self.brilho_tela.resize((520, 520)), (540, 1380), 0.55 + 0.1 * math.sin(t * 3))
        d = ImageDraw.Draw(img)
        if int(t * 2) % 2 == 0:
            d.ellipse((self.sofa_tela[2] - 30, self.sofa_tela[1] + 12, self.sofa_tela[2] - 14, self.sofa_tela[1] + 28),
                      fill=IR)
        # respiração fazendo fumaça no frio
        if beat.get("frio") or ombro:
            for j in range(4):
                fase = (t * 0.6 + j * 0.25) % 1.0
                r = 40 + fase * 120
                cx = 520 - fase * 200 + math.sin(t + j) * 20
                cy = 1640 - fase * 520
                a = int(70 * math.sin(fase * math.pi))
                camada = Image.new("RGBA", (int(2 * r), int(1.4 * r)), (0, 0, 0, 0))
                ImageDraw.Draw(camada).ellipse((0, 0, 2 * r - 1, 1.4 * r - 1), fill=(220, 214, 230, a))
                camada = camada.filter(ImageFilter.GaussianBlur(14))
                img.paste(camada, (int(cx - r), int(cy - 0.7 * r)), camada)
        return img

    # ================================================================== CÂMERA (a câmera na prateleira)
    def _base_camera(self):
        rng = np.random.default_rng(44)
        img = gradiente_vertical(W, H, (50, 26, 36), (30, 15, 22)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(0, W, 84):
            d.rectangle((x, 0, x + 40, 1180), fill=(56, 30, 41))
        for _ in range(30):  # manchas de umidade
            cx, cy, r = rng.uniform(0, W), rng.uniform(0, 1150), rng.uniform(10, 50)
            d.ellipse((cx - r, cy - r * 0.6, cx + r, cy + r * 0.6), fill=(46, 24, 34))
        # placa "SORRIA" (placa 2)
        placa = Image.new("RGBA", (720, 300), (0, 0, 0, 0))
        dp = ImageDraw.Draw(placa)
        dp.rounded_rectangle((0, 0, 719, 299), radius=24, fill=AMARELO_PLACA, outline=CONTORNO, width=8)
        dp.rounded_rectangle((16, 16, 703, 283), radius=16, outline=(30, 24, 10), width=4)
        _texto_c(dp, 420, 30, "SORRIA,", fonte("anton", 110), (20, 16, 10))
        _texto_c(dp, 420, 176, "VOCÊ ESTÁ SENDO FILMADO", fonte("black", 40), (20, 16, 10))
        dp.rounded_rectangle((46, 90, 166, 170), radius=12, fill=(20, 16, 10))  # ícone de câmera
        dp.polygon([(166, 110), (214, 84), (214, 176), (166, 150)], fill=(20, 16, 10))
        dp.ellipse((86, 106, 126, 146), fill=AMARELO_PLACA)
        placa = placa.rotate(-2, resample=Image.BICUBIC, expand=True)
        img.paste(placa, (180, 190), placa)
        d = ImageDraw.Draw(img)
        for (x, y) in ((196, 206), (890, 212), (198, 476), (886, 482)):
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(150, 150, 160), outline=CONTORNO, width=2)
        # bilhete da mãe colado na parede (placa 3)
        bil = Image.new("RGBA", (280, 270), (0, 0, 0, 0))
        db = ImageDraw.Draw(bil)
        db.rectangle((0, 0, 279, 269), fill=(250, 226, 110), outline=CONTORNO, width=4)
        db.rectangle((90, 0, 190, 22), fill=(210, 210, 200))  # fita
        f_b = fonte("black", 38)
        for i, lin in enumerate(("NÃO", "DESLIGA A", "CÂMERA!")):
            _texto_c(db, 140, 40 + i * 52, lin, f_b, (150, 20, 40))
        db.text((120, 200), "— Mãe", font=fonte("xb", 34), fill=(60, 40, 30))
        bil = bil.rotate(5, resample=Image.BICUBIC, expand=True)
        img.paste(bil, (34, 640), bil)
        d = ImageDraw.Draw(img)
        # prateleira
        d.rectangle((0, 1180, W, 1236), fill=MADEIRA, outline=CONTORNO, width=6)
        d.line((0, 1192, W, 1192), fill=_tom(MADEIRA, 1.3), width=4)
        for x in (120, 960):
            d.polygon([(x, 1236), (x + 30, 1236), (x + 30, 1330), (x, 1290)], fill=_tom(MADEIRA, 0.7), outline=CONTORNO)
        # roteador com antenas (LEDs piscam por cima)
        d.rounded_rectangle((40, 1060, 330, 1182), radius=16, fill=(30, 28, 34), outline=CONTORNO, width=6)
        for x, a in ((80, -14), (185, 0), (290, 14)):
            d.line((x, 1066, x + a * 6, 900), fill=CONTORNO, width=26)
            d.line((x, 1066, x + a * 6, 900), fill=(44, 42, 50), width=16)
        self.leds_roteador = [(90 + k * 40, 1150) for k in range(6)]
        # porta-retrato: você pequeno e sua mãe, sorrindo
        d.rectangle((774, 880, 1024, 1182), fill=(120, 84, 56), outline=CONTORNO, width=6)
        d.rectangle((796, 902, 1002, 1160), fill=(150, 176, 196))
        d.rectangle((796, 1060, 1002, 1160), fill=(90, 140, 90))
        d.ellipse((930, 920, 970, 960), fill=(250, 220, 120))
        retrato = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(retrato)
        for (cx, cy, es, cab, roupa, longo) in ((860, 1010, 0.24, (50, 32, 26), (160, 60, 80), True),
                                                 (944, 1050, 0.17, (30, 22, 20), (60, 90, 150), False)):
            s = es
            dr.rounded_rectangle((cx - 160 * s, cy + 140 * s, cx + 160 * s, cy + 460 * s), radius=int(90 * s),
                                 fill=roupa, outline=CONTORNO, width=3)
            if longo:
                dr.rounded_rectangle((cx - 140 * s, cy - 110 * s, cx + 140 * s, cy + 220 * s), radius=int(100 * s),
                                     fill=cab)
            dr.ellipse((cx - 120 * s, cy - 140 * s, cx + 120 * s, cy + 140 * s), fill=PELE, outline=CONTORNO, width=3)
            dr.chord((cx - 126 * s, cy - 156 * s, cx + 126 * s, cy + 20 * s), 180, 360, fill=cab)
            for lado in (-1, 1):
                dr.ellipse((cx + lado * 46 * s - 9 * s, cy - 6 * s, cx + lado * 46 * s + 9 * s, cy + 14 * s), fill=CONTORNO)
            dr.arc((cx - 50 * s, cy + 30 * s, cx + 50 * s, cy + 100 * s), 20, 160, fill=CONTORNO, width=3)
        ret_m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(ret_m).rectangle((796, 902, 1002, 1160), fill=255)
        img.paste(retrato, (0, 0), ImageChops.multiply(retrato.getchannel("A"), ret_m))
        d = ImageDraw.Draw(img)
        d.line((800, 906, 900, 1150), fill=(200, 210, 220), width=6)  # reflexo no vidro
        # TV embaixo da prateleira (a tela "SEM SINAL" mexe por cima)
        d.rounded_rectangle((40, 1340, 1040, 1960), radius=18, fill=(14, 12, 16), outline=CONTORNO, width=8)
        self.tv_tela = (64, 1364, 1016, 1940)
        # base da câmera: suporte, alto-falante, LED azul
        cx = 560
        d.polygon([(cx - 150, 1182), (cx + 150, 1182), (cx + 120, 1100), (cx - 120, 1100)], fill=(214, 212, 220),
                  outline=CONTORNO)
        d.line((cx - 150, 1182, cx + 150, 1182), fill=CONTORNO, width=6)
        for i in range(5):
            for j in range(2):
                x, y = cx - 72 + i * 36, 1124 + j * 26
                d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(90, 88, 98))
        self.falante = (cx, 1140)
        d.rectangle((cx - 40, 1060, cx + 40, 1104), fill=(190, 188, 198), outline=CONTORNO, width=5)
        self.cam_centro = (cx, 860)
        return img

    def plano_camera(self, t, lt, beat, estado):
        img = self.base_camera.copy()
        d = ImageDraw.Draw(img)
        # TV ligada no "SEM SINAL" com o letreiro quicando
        x0, y0, x1, y1 = self.tv_tela
        fl = 0.85 + 0.15 * math.sin(t * 6.1) * math.sin(t * 2.3)
        d.rectangle(self.tv_tela, fill=_tom((26, 32, 104), fl))
        for k in range(0, y1 - y0, 8):
            d.line((x0, y0 + k, x1, y0 + k), fill=_tom((22, 28, 92), fl), width=2)
        f_s = fonte("black", 44)
        ws = d.textlength("SEM SINAL", font=f_s)
        px = x0 + abs(((t * 90) % (2 * (x1 - x0 - ws - 40))) - (x1 - x0 - ws - 40)) + 20
        py = y0 + 18 + abs(((t * 40) % (2 * 46)) - 46)
        d.rounded_rectangle((px - 14, py - 6, px + ws + 14, py + 58), radius=10, fill=_tom(SEM_SINAL, fl * 0.8))
        d.text((px, py), "SEM SINAL", font=f_s, fill=(200, 204, 245))
        # LEDs do roteador (piscam rápido = internet)
        for k, (lx, ly) in enumerate(self.leds_roteador):
            on = ((t * (3 + k)) % 1) < 0.6 if k < 4 else True
            d.ellipse((lx - 7, ly - 7, lx + 7, ly + 7), fill=VERDE_OK if on else (20, 50, 36))
            if on and k < 3:
                _colar(img, self.brilho_verde, (lx - 18, ly - 18), 0.8)
        d = ImageDraw.Draw(img)
        # cabeça da câmera: lente mirando o sofá (m=0) ou você (m=1)
        m = estado.get("mira", 0.0)
        if beat.get("girando"):
            m = max(m, _ease((lt - 0.2) / 1.3))
        tremor = (math.sin(lt * 60) * 4 if beat.get("girando") and 0.2 < lt < 1.6 else 0)
        cx, cy = self.cam_centro[0] + tremor, self.cam_centro[1]
        d.ellipse((cx - 200, cy - 200, cx + 200, cy + 200), fill=(226, 224, 232), outline=CONTORNO, width=8)
        d.chord((cx - 200, cy - 200, cx + 200, cy + 200), 20, 160, fill=(196, 194, 204))
        d.arc((cx - 170, cy - 180, cx + 150, cy + 120), 200, 280, fill=(250, 250, 255), width=14)
        ox, oy = (-96 + 96 * m), (70 - 70 * m)
        lx, ly = cx + ox, cy + oy
        sq = 0.62 + 0.38 * m  # lente de lado fica achatada
        d.ellipse((lx - 150 * sq, ly - 150, lx + 150 * sq, ly + 150), fill=(30, 28, 36), outline=CONTORNO, width=6)
        p = 0.55 + 0.45 * math.sin(t * 2.4 + (lt * 8 if beat.get("girando") else 0))
        if beat.get("girando") or m > 0.9:
            p = max(p, 0.85)
        _colar(img, self.brilho_ir_grande, (int(lx - 320), int(ly - 320)), (0.35 + 0.5 * p) * (0.5 + 0.5 * m))
        d = ImageDraw.Draw(img)
        for k in range(8):
            a = k / 8 * 2 * math.pi + 0.4
            ex, ey = lx + math.cos(a) * 112 * sq, ly + math.sin(a) * 112
            d.ellipse((ex - 15 * sq, ey - 15, ex + 15 * sq, ey + 15), fill=_mix((80, 16, 30), IR, p), outline=CONTORNO, width=3)
            _colar(img, self.brilho_ir, (int(ex - 60), int(ey - 60)), p * 0.8)
        d = ImageDraw.Draw(img)
        d.ellipse((lx - 74 * sq, ly - 74, lx + 74 * sq, ly + 74), fill=(8, 8, 12), outline=(70, 70, 84), width=6)
        d.ellipse((lx - 46 * sq, ly - 46, lx + 46 * sq, ly + 46), fill=(26, 20, 40))
        d.ellipse((lx - 18 * sq + 10, ly - 30, lx + 4 * sq + 10, ly - 10), fill=(220, 220, 255))  # brilho da lente
        d.ellipse((lx - 22 * sq, ly + 12, lx - 12 * sq, ly + 22), fill=(130, 120, 200))
        d.ellipse((cx + 130, cy - 120, cx + 146, cy - 104), fill=(60, 140, 255) if int(t * 1.5) % 2 else (30, 60, 120))
        # alto-falante: ondas quando a voz sai dele
        if beat.get("tipo") == "fala":
            fx, fy = self.falante
            for j in range(3):
                fase = (lt * 1.6 + j / 3) % 1.0
                r = 60 + fase * 260
                cor = _mix((255, 200, 220), (60, 30, 40), fase)
                d.arc((fx - r, fy - r * 0.6, fx + r, fy + r * 0.6), 200, 340, fill=cor, width=6)
            ImageDraw.Draw(img).ellipse((fx - 100, fy - 24, fx + 100, fy + 24), outline=(255, 140, 170), width=3)
        # poeira girando no facho do infravermelho
        rng = np.random.default_rng(9)
        for _ in range(18):
            ang, rr, vel = rng.uniform(0, 6.3), rng.uniform(220, 520), rng.uniform(0.1, 0.3)
            a = ang + t * vel
            x, y = lx + math.cos(a) * rr, ly + math.sin(a) * rr * 0.7
            br = 0.5 + 0.5 * math.sin(t * 2 + ang * 4)
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=_mix((70, 30, 40), (255, 150, 170), br * 0.7))
        return img

    # ================================================================== APP (o celular com a câmera ao vivo)
    def _montar_app(self):
        self.ax, self.ay = 122, 412
        cw, ch = 836, 1560
        spr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch + 80), radius=78, fill=(8, 8, 11), outline=(74, 76, 90), width=5)
        d.rounded_rectangle((-2, 260, 4, 380), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((cw - 5, 300, cw + 2, 400), radius=3, fill=(60, 62, 74))
        sx, sy = 18, 18
        d.rounded_rectangle((sx, sy, cw - 18, ch + 60), radius=62, fill=UI)
        d.ellipse((sx + 386, sy + 18, sx + 414, sy + 46), fill=(4, 4, 6))
        # cabeçalho do app
        d.line((sx + 46, sy + 120, sx + 28, sy + 140, sx + 46, sy + 160), fill=BRANCO, width=6, joint="curve")
        d.text((sx + 80, sy + 96), "Sala", font=fonte("black", 50), fill=BRANCO)
        d.text((sx + 82, sy + 156), "Câmera Casa · 1 câmera", font=fonte("xb", 26), fill=CINZA)
        # controles embaixo da imagem
        fy = sy + 260 + FEED_H
        self.app_ctrl_y = fy
        d.rectangle((sx, fy, cw - 18, fy + 130), fill=UI_2)
        f_c = fonte("xb", 24)
        for i, nome in enumerate(("Falar", "Foto", "Gravar", "Sirene")):
            bx = sx + 100 + i * 200
            d.ellipse((bx - 34, fy + 14, bx + 34, fy + 82), fill=(46, 40, 56))
            _texto_c(d, bx, fy + 90, nome, f_c, CINZA)
            if i == 0:  # microfone
                d.rounded_rectangle((bx - 9, fy + 28, bx + 9, fy + 56), radius=9, fill=BRANCO)
                d.arc((bx - 17, fy + 38, bx + 17, fy + 66), 0, 180, fill=BRANCO, width=4)
            elif i == 1:
                d.rounded_rectangle((bx - 20, fy + 34, bx + 20, fy + 64), radius=6, outline=BRANCO, width=4)
                d.ellipse((bx - 8, fy + 41, bx + 8, fy + 57), outline=BRANCO, width=3)
            elif i == 2:
                d.ellipse((bx - 14, fy + 34, bx + 14, fy + 62), fill=IR)
            else:
                d.pieslice((bx - 20, fy + 30, bx + 20, fy + 70), 180, 360, fill=(255, 170, 60))
                d.rectangle((bx - 22, fy + 50, bx + 22, fy + 58), fill=(255, 170, 60))
        d.text((sx + 30, fy + 150), "Eventos de hoje", font=fonte("black", 32), fill=BRANCO)
        self.app = spr
        self.app_topo = spr.crop((0, 0, cw, sy + 256))
        # fundo: o sofá desfocado e escuro
        estado_f = {"relogio": "23:50", "fig": "frente", "afunda": 0.0}
        fundo = self.plano_sofa(0.0, 5.0, {}, estado_f).convert("RGB").filter(ImageFilter.GaussianBlur(16))
        self.fundo_app = Image.blend(fundo, Image.new("RGB", fundo.size, (8, 4, 8)), 0.45)
        self.halo_app = brilho(560, LILAS, 0.2).resize((1300, 1700))
        m = Image.new("L", (360, 1700), 0)
        ImageDraw.Draw(m).polygon([(120, 0), (240, 0), (240, 1700), (120, 1700)], fill=18)
        m = m.filter(ImageFilter.GaussianBlur(30)).rotate(-24, expand=False)
        self.reflexo = Image.new("RGBA", m.size, (255, 255, 255, 0))
        self.reflexo.putalpha(m)

    def _maos_app(self, d, ox, oy, t, fundo):
        pele = _mix(PELE, (190, 170, 230), 0.2)
        cla = _tom(pele, 1.12)
        if fundo:
            d.polygon([(-20 + ox, H + 40), (-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=MANGA)
            d.line([(-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((60 + ox, 1560 + oy, 200 + ox, 1830 + oy), fill=_tom(pele, 0.85), outline=CONTORNO, width=8)
            d.polygon([(W + 20 + ox, H + 40), (W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=MANGA)
            d.line([(W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((870 + ox, 1480 + oy, 1060 + ox, 1800 + oy), fill=pele, outline=CONTORNO, width=8)
            return
        d.line((100 + ox, 1800 + oy, 150 + ox, 1700 + oy), fill=CONTORNO, width=70)
        d.ellipse((115 + ox, 1665 + oy, 185 + ox, 1735 + oy), fill=CONTORNO)
        d.line((100 + ox, 1800 + oy, 150 + ox, 1700 + oy), fill=pele, width=54)
        d.ellipse((123 + ox, 1673 + oy, 177 + ox, 1727 + oy), fill=pele)
        d.ellipse((134 + ox, 1680 + oy, 160 + ox, 1708 + oy), fill=cla)
        for k in range(3):
            fy = 1470 + k * 74 + oy + math.sin(t * 1.5 + k) * 2
            d.rounded_rectangle((922 + ox, fy, 1000 + ox, fy + 64), radius=30, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((930 + ox, fy + 14, 954 + ox, fy + 44), radius=10, fill=cla)

    def _feed_app(self, t, lt, beat, estado):
        """Imagem do app (800x880, RGB). Travada: o mesmo quadro do começo do beat, escurecido."""
        if beat.get("carregando"):
            chave = id(beat)
            if chave not in self._congelado:
                L = self._feed(t - lt, 0.0, beat, estado)
                L = L.resize((FEED_W, FEED_H), Image.BILINEAR, box=(0, FEED_Y0, W, FEED_Y0 + FEED_H * W / FEED_W))
                self._congelado = {chave: Image.blend(self._colorir(L), Image.new("RGB", (FEED_W, FEED_H), (0, 0, 0)), 0.45)}
            return self._congelado[chave].copy()
        L = self._feed(t, lt, beat, estado)
        L = L.resize((FEED_W, FEED_H), Image.BILINEAR, box=(0, FEED_Y0, W, FEED_Y0 + FEED_H * W / FEED_W))
        return self._colorir(L)

    def plano_app(self, t, lt, beat, estado):
        img = self.fundo_app.copy()
        vem_de_fora = self._plano_ant != "app"
        subida = _ease(lt / 0.3) if vem_de_fora else 1.0
        ox = 0
        if beat.get("sfx") == "vibra" and lt < 1.0 and (lt % 0.35) < 0.22:
            ox = int(math.sin(lt * 110) * 7)
        oy = int((1 - subida) * 520 + math.sin(t * 1.3) * 5)
        _colar(img, self.halo_app, (W // 2 - 650 + ox, 330 + oy), 0.9)
        d = ImageDraw.Draw(img)
        self._maos_app(d, ox, oy, t, True)
        px, py = self.ax + ox, self.ay + oy
        img.paste(self.app, (px, py), self.app)
        sx, sy = px + 18, py + 18
        fx, fy = sx, sy + 260
        # imagem ao vivo
        feed = self._feed_app(t, lt, beat, estado)
        img.paste(feed, (fx, fy))
        d = ImageDraw.Draw(img)
        esc = FEED_W / W

        def mapa(x, y):
            return (fx + x * esc, fy + (y - FEED_Y0) * esc)

        if not beat.get("carregando"):
            self._rotulos(img, estado, mapa, t, esp=4)
        d = ImageDraw.Draw(img)
        self._osd(d, (fx, fy, fx + FEED_W, fy + FEED_H), estado, t, fonte("xb", 26))
        if beat.get("carregando"):
            cxs, cys = fx + FEED_W / 2, fy + FEED_H / 2
            a0 = (t * 400) % 360
            d.arc((cxs - 60, cys - 60, cxs + 60, cys + 60), a0, a0 + 270, fill=BRANCO, width=12)
            _texto_c(d, cxs, cys + 90, "Reconectando...", fonte("black", 44), BRANCO, stroke_width=4, stroke_fill=(0, 0, 0))
            _texto_c(d, cxs, cys + 150, "conexão fraca", fonte("xb", 32), CINZA, stroke_width=3, stroke_fill=(0, 0, 0))
        # cabeçalho por cima: hora, sinal, AO VIVO e quem está assistindo
        img.paste(self.app_topo.crop((18, 18, 818, 256)), (sx, sy))
        d = ImageDraw.Draw(img)
        d.text((sx + 40, sy + 14), estado.get("relogio", "23:50"), font=fonte("xb", 34), fill=BRANCO)
        barras = 1 if beat.get("carregando") else 3
        for k in range(4):
            hb = 8 + k * 6
            d.rectangle((sx + 610 + k * 12, sy + 48 - hb, sx + 618 + k * 12, sy + 48), fill=BRANCO if k < barras else (80, 80, 90))
        if beat.get("carregando") and int(t * 3) % 2:
            d.text((sx + 670, sy + 14), "!", font=fonte("black", 36), fill=IR)
        d.rounded_rectangle((sx + 722, sy + 26, sx + 770, sy + 48), radius=5, outline=BRANCO, width=3)
        d.rectangle((sx + 726, sy + 30, sx + 744, sy + 44), fill=BRANCO)
        ao_vivo = "AO VIVO" if not beat.get("carregando") else "TRAVADO"
        f_v = fonte("black", 30)
        wv = d.textlength(ao_vivo, font=f_v)
        d.rounded_rectangle((sx + 760 - wv - 60, sy + 106, sx + 770, sy + 152), radius=23, fill=IR if not beat.get("carregando") else (90, 88, 100))
        if int(t * 2) % 2 == 0:
            d.ellipse((sx + 760 - wv - 44, sy + 121, sx + 760 - wv - 28, sy + 137), fill=BRANCO)
        d.text((sx + 770 - wv - 16, sy + 110), ao_vivo, font=f_v, fill=BRANCO)
        # quem está assistindo junto (a mãe, do plantão)
        cy_c = sy + 200
        off = estado.get("offline")
        cor_c = (90, 24, 40) if off else (30, 56, 48)
        txt_c = "Mãe · offline desde 23:40" if off else "Mãe está assistindo ao vivo"
        f_cc = fonte("xb", 30)
        wc = d.textlength(txt_c, font=f_cc)
        d.rounded_rectangle((sx + 28, cy_c, sx + 120 + wc, cy_c + 50), radius=25, fill=cor_c)
        d.ellipse((sx + 40, cy_c + 9, sx + 72, cy_c + 41), fill=IR if off else VERDE_OK)
        if not off:  # olho
            d.ellipse((sx + 46, cy_c + 18, sx + 66, cy_c + 32), fill=(20, 40, 30))
        d.text((sx + 86, cy_c + 8), txt_c, font=f_cc, fill=(255, 190, 200) if off else (190, 245, 220))
        # eventos de hoje (os mais novos em cima)
        ye = sy + 260 + FEED_H + 200
        f_e, f_h = fonte("xb", 30), fonte("xb", 26)
        for ev in estado.get("eventos", [])[:1]:
            novo = ev.get("_id") == id(beat.get("tela"))
            d.rounded_rectangle((sx + 24, ye, sx + 776, ye + 66), radius=18, fill=(70, 20, 34) if novo else UI_2)
            d.text((sx + 44, ye + 16), ev.get("hora", ""), font=f_h, fill=CINZA)
            d.text((sx + 140, ye + 14), ev["texto"], font=f_e, fill=BRANCO)
            ye += 78
        # notificação nova descendo por cima do cabeçalho
        tela = beat.get("tela")
        if tela:
            ent = _ease((lt - 0.15) / 0.3)
            if ent > 0:
                bx0, bx1 = sx + 16, sx + 784
                f_n = fonte("black", 44)
                linhas = _quebrar(d, tela["texto"].split(), f_n, 560)
                alt = 96 + 56 * len(linhas)
                by0 = sy + 14 - (1 - ent) * (alt + 40)
                d.rounded_rectangle((bx0, by0, bx1, by0 + alt), radius=34, fill=(40, 30, 44), outline=IR, width=4)
                d.rounded_rectangle((bx0 + 24, by0 + 24, bx0 + 104, by0 + 104), radius=20, fill=IR)
                d.rounded_rectangle((bx0 + 40, by0 + 48, bx0 + 78, by0 + 80), radius=6, fill=BRANCO)
                d.polygon([(bx0 + 78, by0 + 56), (bx0 + 92, by0 + 48), (bx0 + 92, by0 + 80), (bx0 + 78, by0 + 72)], fill=BRANCO)
                d.text((bx0 + 126, by0 + 22), "CÂMERA CASA · agora", font=fonte("xb", 26), fill=CINZA)
                yy = by0 + 58
                for ln in linhas:
                    d.text((bx0 + 126, yy), ln, font=f_n, fill=BRANCO)
                    yy += 56
        # reflexo no vidro e dedos por cima
        rx = int(((t * 70) % 1500) - 500)
        caixa = (sx, sy, sx + 800, min(H, sy + 1540))
        reg = img.crop(caixa)
        reg.paste(self.reflexo, (rx, -60), self.reflexo)
        img.paste(reg, caixa[:2])
        d = ImageDraw.Draw(img)
        self._maos_app(d, ox, oy, t, False)
        return img

    # ================================================================== PLANOS NOVOS (Partes 2 a 5)
    # A história sai do sofá. Mundo real (colorido, com as mãos do POV): corredor, porta_quarto, cozinha,
    # varanda, area_servico. Outras câmeras do app, cada uma com o seu carimbo de hora: cam_sala_lado (a CAM 01
    # girada, olhando o corredor e a porta da rua), cam_quarto (CAM 02, quarto da Mãe, preto e branco),
    # cam_cozinha (CAM 03, lente olho de peixe em cima da geladeira) e cam_portaria (câmera do térreo do prédio).
    # A Moça continua só existindo na lente: nos planos do mundo real ela nunca aparece.

    def _montar_novos(self):
        v = np.arange(256) / 255.0
        self.lut_pb = list((8 + 240 * np.clip(v ** 1.15 * 1.06, 0, 1)).astype(int)) * 3
        self.barril = _idx_barril(0.08)
        self.pessoas = {q: _spr_em_pe(q) for q in ("moca", "voce", "voce_costas")}
        self.pessoas["mae"] = _spr_em_pe("mae", 0)
        self.pessoas["mae_2"] = _spr_em_pe("mae", 1)
        self.base_quarto = self._base_cam_quarto()
        self.base_cozinha_cam = self._base_cam_cozinha()
        self.base_portaria = self._base_cam_portaria()
        self.base_sala_lado = self._base_cam_sala_lado()
        self._base_corredor()
        self.base_porta_quarto = self._base_porta_quarto()
        self.base_cozinha = self._base_cozinha()
        self._base_varanda()
        self.base_area = self._base_area_servico()
        self._base_porta_entrada()
        self.base_entrada = self._base_cam_entrada()

    # ------------------------------------------------ comum às câmeras novas
    def _cctv(self, L, t, lt, beat, olho=False, pb=False):
        """Faixa rolando, chiado, lente olho de peixe (opcional) e a cor da visão noturna (lilás ou P&B)."""
        yf = int((t * 380) % (H + 600)) - 300
        L.paste(255, (0, yf), self.faixa)
        L = ImageChops.add(L, self.ruidos[int(t * 15) % 4], 1.0, -12 if pb else -16)
        if olho:
            sy, sx, fora = self.barril
            a = np.asarray(L)[sy, sx]
            a[fora] = 0
            L = Image.fromarray(a, "L")
        img = L.convert("RGB").point(self.lut_pb if pb else self.lut)
        if beat.get("sfx") == "susto" and lt < 0.45:  # a imagem chega em blocos tortos
            rng = np.random.default_rng(int(lt * 30) + 7)
            for _ in range(9):
                yb = int(rng.uniform(0, H - 120))
                hb = int(rng.uniform(30, 120))
                img.paste(img.crop((0, yb, W, yb + hb)), (int(rng.uniform(-90, 90)), yb))
        return img

    def _moldura_cam(self, img, plano, estado, beat, t, lt):
        """Carimbo de hora próprio de cada câmera, nome, REC (ou GRAVAÇÃO antiga com barra) e cantos."""
        d = ImageDraw.Draw(img)
        cam = CAMS[plano]
        f = fonte("xb", 34)
        x0, y0, x1, y1 = 30, 220, W - 30, 1530
        hora = beat.get("hora_cam") or estado.get("relogio", "23:50")
        data = beat.get("data_cam") or cam["data"]
        carimbo = f"{data}  {hora}:{int(cam['seg0'] + t) % 60:02d}"
        kw = {"font": f, "fill": (236, 230, 244), "stroke_width": 3, "stroke_fill": (0, 0, 0)}
        yb = y1 - f.size - 18
        if cam["canto"] == "topo":
            d.text((x0 + 18, y0 + 12), carimbo, **kw)
            d.text((x0 + 18, yb), cam["nome"], **kw)
            d.text((x1 - d.textlength(cam["extra"], font=f) - 18, yb), cam["extra"], **kw)
        else:
            d.text((x0 + 18, y0 + 12), cam["nome"], **kw)
            d.text((x1 - d.textlength(carimbo, font=f) - 18, yb), carimbo, **kw)
            d.text((x0 + 18, yb), cam["extra"], **kw)
        grav = beat.get("gravacao")
        rot = "GRAVAÇÃO" if grav else "REC"
        w = d.textlength(rot, font=f)
        if grav:  # gravação antiga: ícone de play e barra de tempo andando
            d.polygon([(x1 - w - 56, y0 + 16), (x1 - w - 30, y0 + 30), (x1 - w - 56, y0 + 44)], fill=(236, 230, 244),
                      outline=(0, 0, 0))
            p = min(1.0, 0.12 + 0.85 * lt / max(1.0, estado.get("dur_beat", 3.0)))
            d.rectangle((x0 + 18, y1 + 14, x1 - 18, y1 + 24), fill=(70, 62, 80))
            d.rectangle((x0 + 18, y1 + 14, x0 + 18 + (x1 - x0 - 36) * p, y1 + 24), fill=IR)
        elif int(t * 2) % 2 == 0:
            d.ellipse((x1 - w - 54, y0 + 18, x1 - w - 30, y0 + 42), fill=IR)
        d.text((x1 - w - 18, y0 + 12), rot, **kw)
        for (ax, ay, sx, sy) in ((30, 214, 1, 1), (W - 30, 214, -1, 1), (30, 1530, 1, -1), (W - 30, 1530, -1, -1)):
            d.line((ax, ay, ax + sx * 70, ay), fill=(236, 230, 244), width=6)
            d.line((ax, ay, ax, ay + sy * 70), fill=(236, 230, 244), width=6)
        return img

    # ================================================================== CAM 02: QUARTO DA MÃE (P&B)
    def _base_cam_quarto(self):
        L = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(L)
        # câmera alta no canto: parede do fundo, parede da esquerda, teto e piso de tacos
        d.rectangle((0, 0, W, 820), fill=90)
        for x in range(240, W, 90):
            d.line((x, 90, x, 820), fill=84, width=2)
        d.polygon([(0, 0), (240, 90), (240, 860), (0, 1000)], fill=66)
        d.polygon([(0, 0), (W, 0), (W, 90), (240, 90)], fill=50)
        d.line((240, 90, 240, 860), fill=46, width=4)
        d.polygon([(0, 1000), (240, 860), (W, 820), (W, H), (0, H)], fill=62)
        for k in range(14):
            d.line((240 + k * 70, 830, -500 + k * 170, H), fill=54, width=3)
        d.rectangle((240, 806, W, 826), fill=112)  # rodapé
        # janela com a luz da rua (a cortina mexe por cima)
        d.rectangle((800, 170, 1040, 600), fill=156)
        d.line((920, 170, 920, 600), fill=60, width=8)
        d.line((800, 385, 1040, 385), fill=60, width=8)
        d.rectangle((790, 160, 1050, 610), outline=40, width=10)
        d.rectangle((770, 140, 1070, 156), fill=70)  # varão
        # guarda-roupa com o uniforme da Mãe no cabide
        d.polygon([(20, 150), (230, 200), (230, 1040), (20, 1120)], fill=98)
        d.line((125, 176, 125, 1080), fill=70, width=5)
        for x in (112, 140):
            d.ellipse((x - 7, 600, x + 7, 614), fill=150)
        d.line((150, 300, 175, 268, 200, 300), fill=170, width=4)
        d.polygon([(132, 300), (218, 300), (228, 560), (122, 560)], fill=200)
        d.polygon([(160, 300), (190, 300), (175, 340)], fill=150)
        d.rectangle((140, 360, 164, 382), fill=120)  # crachá
        # cabeceira capitonê e criados-mudos
        d.rounded_rectangle((330, 520, 850, 800), radius=30, fill=84)
        for i in range(6):
            for j in range(2):
                d.ellipse((380 + i * 80 - 6, 580 + j * 80 - 6, 380 + i * 80 + 6, 580 + j * 80 + 6), fill=64)
        d.rectangle((880, 690, 1030, 900), fill=94)
        d.line((880, 780, 1030, 780), fill=70, width=4)
        d.ellipse((945, 730, 965, 750), fill=140)
        d.rounded_rectangle((896, 632, 1000, 690), radius=10, fill=36)  # despertador (os números acendem por cima)
        d.polygon([(946, 520), (1010, 520), (1024, 600), (932, 600)], fill=132)  # abajur
        d.rectangle((972, 600, 982, 634), fill=80)
        d.rectangle((250, 700, 326, 900), fill=94)  # criado-mudo da esquerda com porta-retrato
        d.rectangle((262, 640, 310, 700), fill=120)
        d.rectangle((268, 646, 304, 694), fill=170)
        # cama de casal
        d.polygon([(320, 780), (860, 780), (980, 1500), (200, 1500)], fill=132)
        d.polygon([(200, 1500), (980, 1500), (980, 1580), (200, 1580)], fill=82)
        for k in range(7):
            d.line((320 + k * 90, 900, 200 + k * 130, 1500), fill=124, width=4)
        d.rounded_rectangle((350, 750, 580, 870), radius=40, fill=186)
        d.rounded_rectangle((600, 750, 830, 870), radius=40, fill=178)
        # tapete e os chinelos da Mãe
        d.rounded_rectangle((330, 1620, 860, 1860), radius=30, fill=74)
        d.rounded_rectangle((350, 1640, 840, 1840), radius=24, outline=88, width=8)
        for (cx, cy) in ((560, 1720), (620, 1730)):
            d.rounded_rectangle((cx - 22, cy - 50, cx + 22, cy + 50), radius=20, fill=150)
        # ventilador de pé (a cabeça vai e volta por cima)
        d.line((120, 1180, 120, 1560), fill=70, width=14)
        d.ellipse((50, 1540, 190, 1590), fill=60)
        bases = {}
        for pose in ("deitada", "sentada", "vazia"):
            P = L.copy()
            dp = ImageDraw.Draw(P)
            if pose == "deitada":  # alguém deitado do lado da Mãe, virado pra parede; só o cabelo no travesseiro
                dp.ellipse((400, 790, 540, 880), fill=36)  # nuca coberta de cabelo
                for k in range(9):  # cabelo comprido espalhado no travesseiro
                    x0 = 404 + k * 16
                    dp.line((x0, 820, x0 - 30 + k * 4, 900 + (k % 3) * 26, x0 - 50 + k * 10, 950 + (k % 2) * 30),
                            fill=34, width=6, joint="curve")
                dp.polygon([(360, 900), (470, 870), (590, 920), (600, 1180), (560, 1420), (380, 1420), (340, 1160)],
                           fill=148)  # corpo de lado embaixo da colcha (ombro, quadril, pernas)
                dp.arc((330, 880, 610, 1060), 190, 350, fill=178, width=8)
                dp.arc((360, 1080, 610, 1260), 200, 340, fill=170, width=7)
                dp.line((380, 1000, 560, 1060), fill=134, width=5)
                dp.line((390, 1270, 560, 1320), fill=134, width=5)
            elif pose == "sentada":  # sentada na cama, de frente pra câmera
                s, (x, y) = self.fig[0]
                parte = s.crop((0, 0, s.width, 420))
                parte = parte.resize((int(parte.width * 0.86), int(parte.height * 0.86)))
                P.paste(parte.convert("L"), (466 - parte.width // 2, 640), parte.getchannel("A"))
                dp = ImageDraw.Draw(P)
                dp.polygon([(320, 990), (620, 990), (640, 1420), (300, 1420)], fill=156)  # colcha no colo
                dp.arc((320, 960, 620, 1060), 180, 360, fill=184, width=8)
            else:  # vazia: a colcha jogada e o lençol afundado
                dp.polygon([(330, 900), (600, 880), (640, 1000), (340, 1040)], fill=176)
                dp.ellipse((380, 1060, 580, 1360), fill=112)
                dp.ellipse((420, 1120, 540, 1300), fill=100)
            bases[pose] = _luz_ir(P, 560, 1000, 780, 900)
        return bases

    def plano_cam_quarto(self, t, lt, beat, estado):
        L = self.base_quarto.get(beat.get("pose", "deitada"), self.base_quarto["deitada"]).copy()
        d = ImageDraw.Draw(L)
        # cortina mexendo com o vento do ventilador
        for lado, xb in ((1, 784), (-1, 1056)):
            o = math.sin(t * 1.4 + lado) * 16
            xi = xb + lado * 70
            d.polygon([(xb, 150), (xi + o, 150), (xi + o * 1.8 + lado * 10, 620), (xb, 632)], fill=104)
            for k in range(3):
                xx = xb + lado * (16 + k * 18)
                d.line((xx, 156, xx + o * (0.5 + k * 0.4), 616), fill=88, width=4)
        # cabeça do ventilador indo e voltando
        a = math.sin(t * 0.8) * 1.0
        rx = 84 * (0.35 + 0.65 * abs(math.cos(a)))
        cx = 120 + math.sin(a) * 30
        d.ellipse((cx - rx * 0.5 - 30 * math.sin(a), 1110, cx + rx * 0.5 - 30 * math.sin(a), 1210), fill=56)  # motor
        d.ellipse((cx - rx, 1076, cx + rx, 1244), fill=96)
        for k in range(3):
            ang = t * 16 + k * 2.09
            d.line((cx, 1160, cx + math.cos(ang) * rx * 0.85, 1160 + math.sin(ang) * 72), fill=140, width=14)
        d.ellipse((cx - rx, 1076, cx + rx, 1244), outline=60, width=5)
        for k in range(1, 4):
            d.ellipse((cx - rx * k / 4, 1160 - 84 * k / 4, cx + rx * k / 4, 1160 + 84 * k / 4), outline=72, width=2)
        # despertador com a hora acesa
        d.text((906, 640), estado.get("relogio", "00:00"), font=fonte("xb", 34), fill=236)
        img = self._cctv(L, t, lt, beat, olho=False, pb=True)
        return self._moldura_cam(img, "cam_quarto", estado, beat, t, lt)

    # ================================================================== CAM 03: COZINHA (olho de peixe, em cima da geladeira)
    def _base_cam_cozinha(self):
        L = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(L)
        d.rectangle((0, 0, W, 720), fill=92)  # parede do fundo
        for y in range(300, 720, 60):  # azulejos
            d.line((200, y, W, y), fill=80, width=3)
        for x in range(200, W, 60):
            d.line((x, 300, x, 720), fill=80, width=3)
        # janela com grade em cima da pia (prédio da frente lá fora)
        d.rectangle((420, 70, 720, 300), fill=150)
        for k in range(3):
            for j in range(2):
                d.rectangle((450 + k * 90, 110 + j * 80, 500 + k * 90, 150 + j * 80), fill=200 if (k + j) % 2 else 120)
        for x in range(420, 721, 50):
            d.line((x, 70, x, 300), fill=60, width=7)
        d.rectangle((410, 60, 730, 310), outline=46, width=10)
        # porta pro corredor na parede da esquerda (breu)
        d.polygon([(0, 0), (200, 40), (200, 740), (0, 900)], fill=70)
        d.polygon([(40, 150), (166, 182), (166, 720), (40, 790)], fill=14)
        d.line((40, 150, 166, 182, 166, 720), fill=120, width=6)
        # bancada: tampo, frente com portas, pia, fogão
        d.rectangle((200, 520, W, 560), fill=136)
        d.rectangle((200, 560, W, 730), fill=82)
        for x in range(200, W, 160):
            d.rectangle((x + 8, 572, x + 150, 720), outline=66, width=4)
            d.rectangle((x + 130, 620, x + 138, 660), fill=140)
        d.rounded_rectangle((440, 524, 640, 556), radius=8, fill=58)  # pia
        d.line((540, 524, 540, 470, 580, 470, 580, 500), fill=170, width=8)  # torneira
        for k, cx in enumerate((790, 870, 950, 1030)):  # fogão
            d.ellipse((cx - 30, 526, cx + 30, 552), fill=60)
            d.ellipse((cx - 14, 532, cx + 14, 546), fill=110)
        d.rounded_rectangle((260, 470, 330, 524), radius=8, fill=150)  # micro-ondas (o relógio acende por cima)
        d.rectangle((210, 440, 250, 524), fill=120)  # garrafa térmica
        # piso quadriculado em perspectiva (câmera olhando de cima)
        vx, vy = 640, 150
        d.polygon([(0, 900), (200, 730), (W, 730), (W, H), (0, H)], fill=66)
        ys = [730, 790, 870, 975, 1110, 1290, 1530, 1850, 2300]
        xs = [-1400 + k * 230 for k in range(16)]
        for i in range(len(ys) - 1):
            for j in range(len(xs) - 1):
                if (i + j) % 2:
                    continue
                def px(xb, y):
                    return vx + (xb - vx) * (y - vy) / (H - vy)
                pts = [(px(xs[j], ys[i]), ys[i]), (px(xs[j + 1], ys[i]), ys[i]),
                       (px(xs[j + 1], ys[i + 1]), ys[i + 1]), (px(xs[j], ys[i + 1]), ys[i + 1])]
                d.polygon(pts, fill=84)
        d.polygon([(0, 0), (200, 40), (200, 740), (0, 900)], outline=50)
        # mesa com toalha listrada, duas cadeiras e a marmita da Mãe
        d.polygon([(380, 1120), (720, 1120), (790, 1380), (310, 1380)], fill=150)
        for k in range(6):
            d.line((380 + k * 68, 1120, 310 + k * 96, 1380), fill=134, width=6)
        d.rectangle((310, 1380, 790, 1410), fill=96)
        for x in (330, 760):
            d.rectangle((x, 1410, x + 20, 1560), fill=70)
        d.rounded_rectangle((480, 1180, 600, 1250), radius=10, fill=196)  # marmita
        d.line((480, 1206, 600, 1206), fill=150, width=4)
        d.ellipse((640, 1170, 700, 1210), fill=110)  # caneca
        d.rounded_rectangle((420, 1430, 680, 1600), radius=20, fill=104)  # cadeira da frente (encosto)
        d.rounded_rectangle((440, 1450, 660, 1500), radius=14, fill=120)
        d.rounded_rectangle((440, 1040, 660, 1118), radius=14, fill=96)  # cadeira do fundo
        # lateral da geladeira (onde está a câmera) entrando no quadro
        d.polygon([(960, 820), (W, 760), (W, H), (930, H)], fill=150)
        d.line((970, 1000, 990, 1400), fill=190, width=10)
        return _luz_ir(L, 560, 900, 720, 820, minimo=0.26)

    def plano_cam_cozinha(self, t, lt, beat, estado):
        L = self.base_cozinha_cam.copy()
        d = ImageDraw.Draw(L)
        # relógio do micro-ondas piscando e a gota da torneira brilhando no infravermelho
        if int(t * 2) % 2 == 0:
            d.text((268, 482), estado.get("relogio", "00:00"), font=fonte("xb", 22), fill=240)
        fase = (t * 0.9) % 1.0
        d.ellipse((576, 500 + fase * 30, 584, 510 + fase * 30), fill=230 if fase < 0.85 else 0)
        voce = beat.get("voce")
        moca = beat.get("moca")
        if moca == "porta":
            _colar_l(L, self.pessoas["moca"], 104, 770, 0.74)
        elif moca == "mesa":
            _colar_l(L, self.pessoas["moca"], 550, 1360, 0.86, ate_y=1124)
        if voce:
            _colar_l(L, self.pessoas["voce_costas" if voce != "frente" else "voce"], 560, 900, 0.72)
        if moca == "atras":
            _colar_l(L, self.pessoas["moca"], 410, 1040, 0.84)
        img = self._cctv(L, t, lt, beat, olho=True)
        return self._moldura_cam(img, "cam_cozinha", estado, beat, t, lt)

    # ================================================================== PORTARIA DO PRÉDIO (câmera do térreo)
    def _base_cam_portaria(self):
        L = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(L)
        d.rectangle((0, 0, W, 900), fill=94)  # parede do fundo
        d.polygon([(0, 0), (W, 0), (W, 60), (220, 60)], fill=56)  # teto
        d.ellipse((470, 20, 610, 52), fill=210)  # luminária
        # porta de vidro da entrada, com a rua lá fora (poste e calçada)
        d.rectangle((310, 170, 770, 900), fill=150)
        d.rectangle((320, 180, 540, 890), fill=118)
        d.rectangle((548, 180, 760, 890), fill=112)
        d.rectangle((320, 700, 760, 890), fill=90)  # calçada lá fora
        d.line((420, 180, 420, 690), fill=70, width=10)  # poste
        d.line((300, 170, 300, 900), fill=40, width=8)
        d.rectangle((300, 160, 780, 176), fill=60)
        d.line((544, 176, 544, 900), fill=60, width=10)
        d.rectangle((510, 470, 530, 560), fill=200)  # puxadores
        d.rectangle((558, 470, 578, 560), fill=200)
        d.rounded_rectangle((330, 520, 450, 560), radius=8, fill=200)  # adesivo PUXE
        d.text((352, 522), "PUXE", font=fonte("black", 30), fill=60)
        # interfone e placa
        d.rectangle((806, 470, 870, 640), fill=60)
        for i in range(3):
            for j in range(4):
                d.ellipse((818 + i * 18, 520 + j * 26, 828 + i * 18, 530 + j * 26), fill=150)
        d.rounded_rectangle((330, 60, 750, 150), radius=10, fill=196)
        _texto_c(d, 540, 66, "MANTENHA O PORTÃO", fonte("black", 34), 40)
        _texto_c(d, 540, 106, "SEMPRE FECHADO", fonte("black", 34), 40)
        # caixas de correio na parede da esquerda
        d.polygon([(0, 0), (220, 60), (220, 920), (0, 1060)], fill=78)
        for i in range(3):
            for j in range(6):
                x0, x1 = 20 + i * 66, 74 + i * 66
                yt0 = 160 + j * 90 + (x0 * 0.27)
                d.polygon([(x0, yt0), (x1, yt0 + 14), (x1, yt0 + 82), (x0, yt0 + 70)], fill=108)
                d.line((x0 + 10, yt0 + 18, x1 - 10, yt0 + 30), fill=50, width=5)
        # escada subindo à direita, com corrimão e placa
        for k in range(10):
            y = 900 - k * 64
            d.rectangle((880 + k * 8, y - 64, W, y), fill=100 + (k % 2) * 16)
            d.line((880 + k * 8, y - 64, W, y - 64), fill=130, width=4)
        d.line((870, 860, 1060, 240), fill=150, width=10)
        d.rounded_rectangle((900, 130, 1060, 190), radius=8, fill=190)
        _texto_c(d, 980, 140, "ESCADA", fonte("black", 34), 40)
        # piso de granito em placas
        d.polygon([(0, 1060), (220, 920), (W, 900), (W, H), (0, H)], fill=104)
        for y in (960, 1040, 1150, 1300, 1500, 1760):
            d.line((0, y, W, y), fill=88, width=4)
        for k in range(12):
            d.line((540 + (k - 6) * 60, 900, 540 + (k - 6) * 300, H), fill=88, width=4)
        d.rounded_rectangle((380, 920, 700, 1010), radius=10, fill=70)  # capacho
        # vaso de palmeira ao lado da porta
        d.polygon([(200, 900), (290, 900), (278, 1010), (212, 1010)], fill=80)
        for k in range(7):
            a = -2.6 + k * 0.36
            d.line((245, 900, 245 + math.cos(a) * 150, 900 + math.sin(a) * 210), fill=60 + (k % 2) * 20, width=12)
        # guarita na frente da câmera: balcão, caderno de visitas aberto e a cadeira vazia do porteiro
        d.polygon([(0, 1330), (560, 1420), (520, 1470), (0, 1380)], fill=150)
        d.polygon([(0, 1380), (520, 1470), (520, H), (0, H)], fill=108)
        d.polygon([(120, 1350), (300, 1380), (290, 1420), (110, 1390)], fill=220)
        d.line((205, 1366, 196, 1406), fill=150, width=3)
        for k in range(4):
            d.line((128, 1360 + k * 8, 196, 1372 + k * 8), fill=170, width=2)
        d.rounded_rectangle((360, 1290, 470, 1390), radius=8, fill=50)  # monitor do porteiro (de costas)
        d.rounded_rectangle((600, 1560, 800, 1660), radius=30, fill=80)  # cadeira vazia
        d.rounded_rectangle((620, 1440, 780, 1570), radius=24, fill=70)
        return _luz_ir(L, 540, 900, 820, 960, minimo=0.3, ganho=1.25)

    def plano_cam_portaria(self, t, lt, beat, estado):
        L = self.base_portaria.copy()
        d = ImageDraw.Draw(L)
        # poste lá fora piscando e a trava magnética da porta (LED)
        pisca = 0.75 + 0.25 * math.sin(t * 9) * math.sin(t * 2.3)
        d.ellipse((390, 170, 450, 210), fill=int(255 * pisca))
        d.ellipse((520, 440, 534, 454), fill=250 if beat.get("mae") or int(t * 1.5) % 2 else 90)
        dur = max(1.0, estado.get("dur_beat", 3.0))
        moca = beat.get("moca")
        if moca == "porta":  # do lado de fora do vidro, escura
            _colar_l(L, self.pessoas["moca"], 660, 880, 0.62, escurece=0.55)
        elif moca == "escada":
            _colar_l(L, self.pessoas["moca"], 960, 452, 0.46)
        mae = beat.get("mae")
        if mae:
            p = 0.55 if mae == "parada" else _ease(lt / dur)
            mx, my = 560 + 60 * p, 930 + 460 * p
            esc = 0.62 + 0.38 * p
            passo = int(t * 3.4) % 2 if mae != "parada" else 0
            if moca == "atras":
                _colar_l(L, self.pessoas["moca"], mx - 100, my - 40, esc * 0.96)
            _colar_l(L, self.pessoas["mae_2" if passo else "mae"], mx, my, esc)
        elif moca == "atras":
            _colar_l(L, self.pessoas["moca"], 540, 1200, 0.8)
        img = self._cctv(L, t, lt, beat, olho=True)
        return self._moldura_cam(img, "cam_portaria", estado, beat, t, lt)

    # ================================================================== CAM 01 GIRADA: SALA, CORREDOR E PORTA DA RUA
    def _base_cam_sala_lado(self):
        L = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(L)
        d.rectangle((0, 0, W, 990), fill=96)  # parede listrada (a mesma da sala)
        for x in range(0, W, 64):
            d.rectangle((x, 0, x + 30, 990), fill=101)
        d.rectangle((0, 960, W, 992), fill=128)
        d.polygon([(0, 0), (W, 0), (W, 40), (0, 40)], fill=56)
        # vão do corredor (breu) com a porta do quarto da Mãe lá no fundo
        d.rectangle((380, 320, 610, 990), fill=20)
        d.polygon([(380, 320), (450, 440), (450, 900), (380, 990)], fill=34)
        d.polygon([(610, 320), (540, 440), (540, 900), (610, 990)], fill=28)
        d.rectangle((462, 560, 530, 900), fill=46)
        d.rectangle((370, 310, 620, 324), fill=130)
        d.line((372, 320, 372, 992), fill=130, width=10)
        d.line((618, 320, 618, 992), fill=130, width=10)
        # porta da rua com fechadura digital, olho mágico e corrente
        d.rectangle((690, 290, 930, 990), fill=118)
        d.rectangle((680, 280, 940, 296), fill=140)
        d.rectangle((712, 330, 908, 620), outline=104, width=6)
        d.rectangle((712, 660, 908, 960), outline=104, width=6)
        d.ellipse((800, 420, 818, 438), fill=40)
        d.rounded_rectangle((870, 560, 912, 700), radius=8, fill=60)
        d.line((760, 520, 800, 560, 840, 540), fill=170, width=4)
        # sapateira e o guarda-chuva da Mãe
        d.rectangle((950, 820, 1070, 990), fill=86)
        d.line((950, 900, 1070, 900), fill=70, width=4)
        d.line((990, 600, 1010, 820), fill=60, width=8)
        # janela com persiana na esquerda (a mesma da sala)
        d.rectangle((40, 220, 300, 760), fill=40)
        for k in range(20):
            d.line((44, 232 + k * 26, 296, 250 + k * 26), fill=88, width=6)
        d.rectangle((40, 220, 300, 760), outline=30, width=8)
        # piso de tacos
        d.rectangle((0, 992, W, H), fill=64)
        for k in range(16):
            d.line((540 + (k - 8) * 40, 992, 540 + (k - 8) * 200, H), fill=54, width=3)
        d.ellipse((-200, 1480, 700, 2000), fill=76)  # tapete
        # mesa de centro com a tigela de pipoca (embaixo, à esquerda)
        d.polygon([(40, 1560), (430, 1560), (470, 1680), (0, 1680)], fill=106)
        d.ellipse((120, 1574, 250, 1630), fill=150)
        for k in range(16):
            px, py = 140 + (k * 37) % 90, 1572 + (k * 13) % 30
            d.ellipse((px - 9, py - 8, px + 9, py + 8), fill=210)
        # o sofá visto de lado: encosto, dois assentos (o do meio e o seu), braço e a manta
        d.polygon([(400, 1090), (W, 1010), (W, 1320), (400, 1330)], fill=88)
        d.polygon([(380, 1320), (W, 1290), (W, 1560), (340, 1580)], fill=116)
        d.line((700, 1306, 700, 1570), fill=96, width=6)
        d.line((380, 1320, W, 1290), fill=140, width=6)
        d.rounded_rectangle((330, 1180, 450, 1700), radius=40, fill=100)
        d.polygon([(340, 1580), (W, 1560), (W, 1700), (340, 1700)], fill=72)
        d.polygon([(900, 1040), (W, 1030), (W, 1500), (960, 1520)], fill=126)  # manta
        for k in range(6):
            d.line((906, 1080 + k * 70, W, 1074 + k * 70), fill=104, width=5)
        return _luz_ir(L, 640, 1000, 760, 880)

    def plano_cam_sala_lado(self, t, lt, beat, estado):
        L = self.base_sala_lado.copy()
        d = ImageDraw.Draw(L)
        # ventilador de teto girando bem perto da lente
        for k in range(4):
            a = t * 3.1 + k * math.pi / 2
            ca, sa = math.cos(a), math.sin(a)
            pts = [(540 + (ca * r - sa * w) * 1.4, 120 + (sa * r + ca * w) * 0.22 * 1.4)
                   for (r, w) in ((30, 18), (260, 46), (300, 30), (300, -30), (260, -46), (30, -18))]
            d.polygon(pts, fill=34)
        d.ellipse((500, 96, 580, 144), fill=50)
        # a luz da TV (atrás da câmera) piscando no chão e o teclado da fechadura aceso
        fl = int(14 * (0.5 + 0.5 * math.sin(t * 5.3) * math.sin(t * 1.7)))
        L = ImageChops.add(L, Image.new("L", (W, H), fl))
        d = ImageDraw.Draw(L)
        aberta = beat.get("fechadura") == "aberta"
        for j in range(4):
            d.rectangle((878, 574 + j * 28, 904, 590 + j * 28), fill=240 if aberta or int(t * 2 + j) % 3 else 140)
        if aberta:
            d.rectangle((690, 290, 712, 990), fill=10)  # a porta descolou do batente
        voce = beat.get("voce")
        moca = beat.get("moca")
        if moca == "corredor":
            _colar_l(L, self.pessoas["moca"], 496, 990, 0.62)
        elif moca == "porta":
            _colar_l(L, self.pessoas["moca"], 800, 1000, 0.7)
        if voce == "em_pe":
            _colar_l(L, self.pessoas["voce"], 240, 1500, 0.86)
        elif voce == "corredor":
            _colar_l(L, self.pessoas["voce_costas"], 496, 990, 0.6)
        if voce == "sofa":
            sv, pv = self.voce
            L.paste(sv.convert("L"), (pv[0] + 42, pv[1] + 340 + int(math.sin(t * 1.9) * 3)), sv.getchannel("A"))
        if moca in ("meio", "seu_lugar"):
            sf, pf = self.fig[0]
            dx = 0 if moca == "meio" else 300
            L.paste(sf.convert("L"), (pf[0] + dx, pf[1] + 340), sf.getchannel("A"))
            if moca == "seu_lugar":  # pegou um celular igual ao seu: a luz acende o rosto de baixo
                d = ImageDraw.Draw(L)
                d.rounded_rectangle((836, 1350, 884, 1400), radius=6, fill=252)
        img = self._cctv(L, t, lt, beat, olho=True)
        if moca == "seu_lugar":
            _colar(img, self.brilho_tela.resize((300, 300)), (710, 1220), 0.6 + 0.1 * math.sin(t * 3))
        return self._moldura_cam(img, "cam_sala_lado", estado, beat, t, lt)

    # ================================================================== CORREDOR (POV com a lanterna do celular)
    def _base_corredor(self):
        img = gradiente_vertical(W, H, (46, 24, 34), (26, 13, 19))
        d = ImageDraw.Draw(img)
        vx0, vy0, vx1, vy1 = 400, 600, 680, 1120  # parede do fundo

        def esq(x, f):  # ponto na parede da esquerda (f: 0 = teto, 1 = chão)
            yt, yb = x * 1.5, H - 2 * x
            return (x, yt + (yb - yt) * f)

        def dir_(x, f):
            u = W - x
            yt, yb = u * 1.5, H - 2 * u
            return (x, yt + (yb - yt) * f)

        d.polygon([(0, 0), (W, 0), (vx1, vy0), (vx0, vy0)], fill=TETO, outline=CONTORNO)
        d.polygon([(0, 0), (vx0, vy0), (vx0, vy1), (0, H)], fill=PAREDE, outline=CONTORNO)
        d.polygon([(W, 0), (vx1, vy0), (vx1, vy1), (W, H)], fill=_tom(PAREDE, 0.82), outline=CONTORNO)
        for k in range(1, 12):  # listras do papel de parede fugindo pro fundo
            x = vx0 - vx0 / (1 + 0.42 * k)
            d.line((esq(x, 0), esq(x, 1)), fill=PAREDE_CL, width=max(2, int(14 / (1 + 0.3 * k))))
            x = vx1 + (W - vx1) / (1 + 0.42 * k)
            d.line((dir_(x, 0), dir_(x, 1)), fill=_tom(PAREDE_CL, 0.85), width=max(2, int(14 / (1 + 0.3 * k))))
        d.rectangle((vx0, vy0, vx1, vy1), fill=PAREDE_CL, outline=CONTORNO, width=4)
        # piso de tacos e passadeira
        d.polygon([(0, H), (vx0, vy1), (vx1, vy1), (W, H)], fill=(64, 40, 36), outline=CONTORNO)
        for k in range(-7, 8):
            d.line((540 + k * 20, vy1, 540 + k * 150, H), fill=(52, 32, 30), width=3)
        for y in (1150, 1200, 1270, 1370, 1510, 1710):
            hw = 140 + (y - vy1) * 0.5
            d.line((540 - hw, y, 540 + hw, y), fill=(52, 32, 30), width=3)
        d.polygon([(350, H), (482, 1150), (598, 1150), (730, H)], fill=(104, 38, 50), outline=CONTORNO)
        for y in (1190, 1290, 1450, 1700):
            hw = 58 + (y - 1150) * 0.247
            d.line((540 - hw + 10, y, 540 + hw - 10, y), fill=_tom(MOSTARDA, 0.7), width=max(3, int((y - 1100) / 50)))
        # plafon apagado
        d.ellipse((480, 250, 600, 290), fill=(70, 50, 60), outline=CONTORNO, width=4)
        # porta do banheiro (esquerda), fechada
        d.polygon([esq(150, 0.24), esq(330, 0.24), esq(330, 0.99), esq(150, 0.99)], fill=(120, 104, 116),
                  outline=CONTORNO, width=8)
        d.polygon([esq(170, 0.3), esq(310, 0.3), esq(310, 0.58), esq(170, 0.58)], outline=(96, 82, 94), width=5)
        x, y = esq(300, 0.62)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(170, 160, 150), outline=CONTORNO, width=3)
        # porta-retratos da família (direita) e o interruptor
        for (xa, xb, f0, f1) in ((720, 790, 0.30, 0.42), (840, 960, 0.27, 0.45)):
            d.polygon([dir_(xa, f0), dir_(xb, f0), dir_(xb, f1), dir_(xa, f1)], fill=MADEIRA, outline=CONTORNO, width=4)
            d.polygon([dir_(xa + 8, f0 + 0.02), dir_(xb - 8, f0 + 0.02), dir_(xb - 8, f1 - 0.02), dir_(xa + 8, f1 - 0.02)],
                      fill=(130, 150, 170))
            cx, cy = dir_((xa + xb) / 2, (f0 + f1) / 2)
            r = (xb - xa) * 0.14
            for dx, rr in ((-r * 1.1, r), (r * 1.1, r * 0.75)):
                d.ellipse((cx + dx - rr, cy - rr * 1.6, cx + dx + rr, cy - rr * 0.2), fill=PELE)
                d.rectangle((cx + dx - rr * 1.2, cy - rr * 0.2, cx + dx + rr * 1.2, cy + rr * 1.6), fill=(150, 60, 80))
        d.polygon([dir_(1000, 0.45), dir_(1030, 0.45), dir_(1030, 0.5), dir_(1000, 0.5)], fill=(190, 184, 180),
                  outline=CONTORNO, width=3)
        # porta do quarto da Mãe no fundo, com a plaquinha
        d.rectangle((440, 700, 640, vy1), fill=(116, 74, 58), outline=CONTORNO, width=5)
        for (a, b, c_, e) in ((462, 724, 618, 900), (462, 930, 618, 1100)):
            d.rectangle((a, b, c_, e), outline=(92, 58, 46), width=4)
        d.ellipse((610, 900, 626, 916), fill=(190, 170, 130), outline=CONTORNO, width=2)
        d.rectangle((486, 760, 594, 810), fill=(236, 226, 206), outline=CONTORNO, width=3)
        _texto_c(d, 540, 772, "SILÊNCIO", fonte("black", 22), (170, 24, 44))
        self.cor_lit = img.point(lambda v: min(255, int(v * 1.55 + 6)))
        self.cor_dark = Image.blend(img, Image.new("RGB", (W, H), (8, 4, 7)), 0.55)
        m = Image.new("L", (800, 800), 0)
        ImageDraw.Draw(m).ellipse((120, 120, 680, 680), fill=255)
        self.facho = m.filter(ImageFilter.GaussianBlur(70))
        # mão segurando o celular de costas, com o flash aceso
        def mao(d, spr):
            d.polygon([(1100, H), (1100, 1600), (930, 1690), (860, H)], fill=MANGA, outline=CONTORNO)
            d.line((1100, 1600, 930, 1690, 860, H), fill=CONTORNO, width=8)
            d.rounded_rectangle((640, 1430, 870, 1880), radius=34, fill=(34, 30, 40), outline=(84, 80, 96), width=6)
            d.rounded_rectangle((664, 1454, 780, 1590), radius=26, fill=(20, 18, 26), outline=CONTORNO, width=4)
            for (lx, ly) in ((696, 1490), (696, 1552), (746, 1490)):
                d.ellipse((lx - 20, ly - 20, lx + 20, ly + 20), fill=(10, 10, 14), outline=(90, 90, 110), width=4)
            d.ellipse((738, 1540, 758, 1560), fill=(255, 250, 230))
            d.rounded_rectangle((820, 1640, 1000, 1900), radius=60, fill=_tom(PELE, 0.86), outline=CONTORNO, width=7)
            for k in range(3):
                fy = 1500 + k * 72
                d.rounded_rectangle((590, fy, 680, fy + 60), radius=28, fill=_tom(PELE, 0.8), outline=CONTORNO, width=7)
            d.line((900, 1700, 860, 1580), fill=CONTORNO, width=60)
            d.line((900, 1700, 860, 1580), fill=_tom(PELE, 0.9), width=44)
        self.mao_lanterna = _sprite(mao)
        self.flash = (748, 1550)
        self.brilho_flash = brilho(60, (255, 250, 230), 1.0)

    def plano_corredor(self, t, lt, beat, estado):
        tre = 1 + max(0.0, (estado.get("bpm", 90) - 100) / 40)
        jx = math.sin(t * 0.9) * 70 + math.sin(t * 7.3) * 6 * tre
        jy = math.sin(t * 0.7 + 1) * 46 + math.sin(t * 6.1) * 5 * tre
        cx, cy = 540 + jx, 900 + jy
        mask = Image.new("L", (W, H), 0)
        mask.paste(self.facho, (int(cx - 400), int(cy - 400)))
        img = Image.composite(self.cor_lit, self.cor_dark, mask)
        d = ImageDraw.Draw(img)
        # a porta do fundo: rangendo entreaberta, ou abrindo devagar ("porta_abre")
        dur = max(1.0, estado.get("dur_beat", 3.0))
        k = _ease(lt / dur) if beat.get("porta_abre") else 0.12 + 0.06 * math.sin(t * 0.8)
        g = int(6 + 120 * k)
        p = 0.55 + 0.45 * math.sin(t * 2.4)
        d.rectangle((640 - g, 702, 638, 1118), fill=(10, 4, 8))
        d.rectangle((640 - g + 4, 1000, 640 - g + 10 + g * 0.3, 1118), fill=_mix((60, 10, 20), IR, p * 0.5))
        d.line((444, 1118, 636, 1118), fill=_mix((90, 20, 30), IR, p), width=5)  # luz vermelha da CAM 02 por baixo
        _colar(img, self.brilho_ir_grande.resize((420, 160)), (330, 1050), 0.4 + 0.4 * p)
        # facho de luz saindo do flash (camadas, para a borda ficar macia)
        ox = int(math.sin(t * 6.1) * 3 * tre)
        oy = int(math.sin(t * 1.1) * 6 + math.sin(t * 7.7) * 3 * tre)
        fx, fy = self.flash[0] + ox, self.flash[1] + oy
        cone = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dc = ImageDraw.Draw(cone)
        for r, a in ((260, 10), (190, 10), (120, 12)):
            dc.polygon([(fx - 10, fy), (fx + 10, fy), (cx + r, cy), (cx - r, cy)], fill=(255, 240, 220, a))
        img.paste(cone, (0, 0), cone)
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(5)  # poeira no facho
        for _ in range(16):
            a0, rr, vel = rng.uniform(0, 6.3), rng.uniform(40, 260), rng.uniform(0.2, 0.5)
            px, py = cx + math.cos(a0 + t * vel) * rr, cy + math.sin(a0 + t * vel * 0.7) * rr * 0.8
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(230, 210, 200))
        spr, pos = self.mao_lanterna
        img.paste(spr, (pos[0] + ox, pos[1] + oy), spr)
        _colar(img, self.brilho_flash, (fx - 60, fy - 60), 1.0)
        return img

    # ================================================================== PORTA DO QUARTO DA MÃE (close, mão na maçaneta)
    def _base_porta_quarto(self):
        img = gradiente_vertical(W, H, (40, 20, 30), (22, 11, 17)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(0, W, 70):
            d.rectangle((x, 0, x + 32, 1780), fill=(46, 23, 34))
        d.rectangle((120, 60, 960, 1790), fill=_tom(MADEIRA, 0.8), outline=CONTORNO, width=8)
        d.rectangle((160, 100, 920, 1782), fill=(104, 66, 52), outline=CONTORNO, width=6)
        for (x0, y0, x1, y1) in ((220, 170, 520, 820), (580, 170, 860, 820), (220, 900, 520, 1700), (580, 900, 860, 1700)):
            d.rectangle((x0, y0, x1, y1), fill=(96, 60, 48), outline=CONTORNO, width=4)
            d.line((x0 + 6, y0 + 6, x1 - 6, y0 + 6), fill=(130, 86, 66), width=6)
            d.line((x0 + 6, y0 + 6, x0 + 6, y1 - 6), fill=(126, 82, 62), width=6)
            d.line((x0 + 6, y1 - 6, x1 - 6, y1 - 6), fill=(70, 42, 34), width=6)
        d.rectangle((0, 1790, W, H), fill=(54, 34, 30))
        for x in range(-100, W, 150):
            d.line((x, 1790, x - 60, H), fill=(44, 28, 26), width=3)
        # plaquinha pendurada num prego
        d.ellipse((364, 200, 380, 216), fill=(150, 150, 160), outline=CONTORNO, width=2)
        pl = Image.new("RGBA", (400, 230), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pl)
        dp.rounded_rectangle((0, 0, 399, 229), radius=18, fill=(236, 226, 206), outline=CONTORNO, width=6)
        _texto_c(dp, 200, 14, "SILÊNCIO", fonte("black", 66), (170, 24, 44))
        _texto_c(dp, 200, 104, "MÃE DE PLANTÃO", fonte("black", 38), (40, 30, 34))
        _texto_c(dp, 200, 160, "dormindo até as 14h", fonte("xb", 32), (90, 70, 70))
        pl = pl.rotate(-4, resample=Image.BICUBIC, expand=True)
        img.paste(pl, (176, 270), pl)
        d = ImageDraw.Draw(img)
        d.line((372, 210, 200, 290), fill=(200, 190, 170), width=4)
        d.line((372, 210, 560, 280), fill=(200, 190, 170), width=4)
        # jaleco da Mãe no gancho da porta, com o crachá
        d.ellipse((714, 190, 742, 218), fill=(160, 160, 170), outline=CONTORNO, width=3)
        d.line((728, 210, 728, 250, 640, 290, 820, 290, 728, 250), fill=(170, 170, 180), width=5)
        d.polygon([(632, 296), (824, 296), (850, 880), (606, 880)], fill=(196, 190, 206), outline=CONTORNO)
        d.line((632, 296, 824, 296, 850, 880, 606, 880, 632, 296), fill=CONTORNO, width=6)
        d.polygon([(700, 296), (756, 296), (728, 420)], fill=(150, 144, 164), outline=CONTORNO)
        d.line((728, 420, 728, 876), fill=(160, 154, 176), width=4)
        d.rectangle((640, 620, 712, 690), outline=(150, 144, 164), width=4)  # bolso
        d.rounded_rectangle((748, 470, 828, 560), radius=8, fill=BRANCO, outline=CONTORNO, width=3)
        d.rectangle((758, 482, 786, 516), fill=(150, 170, 190))
        d.text((758, 522), "ENF.", font=fonte("black", 26), fill=(40, 60, 120))
        # maçaneta (a mão fica por cima) e o espelho com o buraco da chave
        d.rounded_rectangle((790, 1220, 850, 1440), radius=14, fill=(150, 140, 126), outline=CONTORNO, width=5)
        d.ellipse((812, 1380, 828, 1396), fill=(10, 4, 8))
        d.rectangle((816, 1392, 824, 1414), fill=(10, 4, 8))
        # sombra em cima e luz lilás fraca da janela do corredor (camadas)
        sombra = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sombra).polygon([(0, 0), (W, 0), (W, 360), (0, 600)], fill=90)
        img.paste(Image.new("RGBA", (W, H), (8, 4, 8, 255)), (0, 0), sombra.filter(ImageFilter.GaussianBlur(60)))
        _colar(img, self.brilho_tela.resize((900, 900)), (-420, 500), 0.5)
        return img

    def plano_porta_quarto(self, t, lt, beat, estado):
        img = self.base_porta_quarto.copy()
        d = ImageDraw.Draw(img)
        p = 0.55 + 0.45 * math.sin(t * 2.4)
        # luz vermelha da câmera do quarto vazando por baixo e pelo buraco da chave
        d.line((164, 1786, 916, 1786), fill=_mix((90, 20, 30), IR, p), width=7)
        _colar(img, self.brilho_ir_grande.resize((1000, 300)), (40, 1660), 0.45 + 0.35 * p)
        _colar(img, self.brilho_ir.resize((70, 70)), (785, 1362), 0.5 + 0.5 * p)
        d = ImageDraw.Draw(img)
        d.ellipse((814, 1382, 826, 1394), fill=_mix((90, 20, 30), IR, p))
        if beat.get("sombra"):  # dois pés passando do outro lado (cortam a luz)
            sx = 260 + (lt * 90) % 560
            sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ds = ImageDraw.Draw(sombra)
            for k in (0, 1):  # cada pé corta a luz e joga uma sombra comprida no piso de cá
                x0 = sx + k * 110
                ds.rectangle((x0, 1776, x0 + 70, 1794), fill=(6, 2, 4, 255))
                ds.polygon([(x0, 1794), (x0 + 70, 1794), (x0 + 130, H), (x0 - 60, H)], fill=(6, 2, 4, 190))
            img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(5)))
            d = ImageDraw.Draw(img)
        # mão na maçaneta: gira quando "abrindo"
        dur = max(1.0, estado.get("dur_beat", 3.0))
        tre = max(0.0, (estado.get("bpm", 90) - 100) / 40)
        rot = _ease((lt - 0.3) / dur) if beat.get("abrindo") else 0.0
        ox = math.sin(t * 23) * 3 * tre
        oy = math.sin(t * 1.3) * 4 + rot * 26
        pele, cla = _tom(PELE, 0.86), _tom(PELE, 1.05)
        d.polygon([(1100, H), (1100, 1420), (960, 1360 + oy), (860, H)], fill=MANGA, outline=CONTORNO)
        d.line((1100, 1420, 960, 1360 + oy, 860, H), fill=CONTORNO, width=8)
        d.ellipse((780 + ox, 1250 + oy, 960 + ox, 1400 + oy), fill=pele, outline=CONTORNO, width=7)  # punho
        for k in range(4):  # dedos enrolados na maçaneta
            fy = 1262 + k * 32 + oy + rot * k * 6
            d.rounded_rectangle((736 + ox + k * 4, fy, 846 + ox, fy + 34), radius=16, fill=pele, outline=CONTORNO, width=6)
            d.rounded_rectangle((744 + ox + k * 4, fy + 8, 770 + ox + k * 4, fy + 26), radius=8, fill=cla)
        d.line((900 + ox, 1300 + oy, 820 + ox, 1240 + oy - rot * 20), fill=CONTORNO, width=50)  # polegar
        d.line((900 + ox, 1300 + oy, 820 + ox, 1240 + oy - rot * 20), fill=pele, width=36)
        # respiração no frio
        if beat.get("frio"):
            for j in range(3):
                fase = (t * 0.6 + j * 0.33) % 1.0
                r = 40 + fase * 110
                bx, by = 540 + math.sin(t + j) * 30, 1500 - fase * 500
                a = int(60 * math.sin(fase * math.pi))
                cam = Image.new("RGBA", (int(2 * r), int(1.4 * r)), (0, 0, 0, 0))
                ImageDraw.Draw(cam).ellipse((0, 0, 2 * r - 1, 1.4 * r - 1), fill=(220, 214, 230, a))
                cam = cam.filter(ImageFilter.GaussianBlur(14))
                img.paste(cam, (int(bx - r), int(by - 0.7 * r)), cam)
        return img

    # ================================================================== COZINHA (POV, de madrugada)
    def _base_cozinha(self):
        rng = np.random.default_rng(71)
        img = gradiente_vertical(W, H, (44, 24, 34), (26, 13, 20)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for y in range(0, 1100, 96):  # azulejos
            for x in range(0, W, 96):
                d.rectangle((x + 3, y + 3, x + 93, y + 93), fill=(58, 34, 44))
        for x in range(0, W, 96):  # faixa de azulejo decorado
            d.rectangle((x + 3, 771, x + 93, 861), fill=(72, 40, 54))
            d.polygon([(x + 48, 780), (x + 88, 816), (x + 48, 852), (x + 8, 816)], fill=(96, 50, 64))
            d.ellipse((x + 38, 806, x + 58, 826), fill=_tom(MOSTARDA, 0.6))
        # janela com grade e o prédio da frente
        d.rectangle((380, 200, 780, 640), fill=(26, 20, 44), outline=CONTORNO, width=10)
        d.rectangle((430, 300, 690, 640), fill=(38, 26, 46))
        self.jan_coz = [(450 + i * 60, 330 + j * 70) for i in range(4) for j in range(4)]
        for (wx, wy) in self.jan_coz:
            d.rectangle((wx, wy, wx + 34, wy + 40), fill=(22, 16, 28))
        for x in range(400, 780, 50):
            d.line((x, 210, x, 632), fill=(30, 20, 26), width=7)
        d.line((388, 420, 772, 420), fill=(30, 20, 26), width=7)
        d.rectangle((360, 640, 800, 672), fill=(90, 70, 74), outline=CONTORNO, width=4)
        d.polygon([(690, 570), (750, 570), (742, 640), (698, 640)], fill=(150, 80, 56), outline=CONTORNO)
        for k in range(6):
            a = -2.4 + k * 0.32
            d.line((720, 572, 720 + math.cos(a) * 70, 572 + math.sin(a) * 90), fill=(70, 104, 90), width=10)
        # geladeira com bilhete e a câmera da cozinha em cima
        d.rectangle((0, 360, 300, H), fill=(150, 144, 160), outline=CONTORNO, width=8)
        d.line((0, 760, 300, 760), fill=CONTORNO, width=6)
        for (y0, y1) in ((420, 700), (820, 1200)):
            d.rounded_rectangle((262, y0, 282, y1), radius=8, fill=(206, 202, 216), outline=CONTORNO, width=3)
        bil = Image.new("RGBA", (230, 240), (0, 0, 0, 0))
        db = ImageDraw.Draw(bil)
        db.rectangle((0, 0, 229, 239), fill=(250, 226, 110), outline=CONTORNO, width=4)
        for i, lin in enumerate(("FILHO,", "JANTA NO", "POTE AZUL.")):
            _texto_c(db, 115, 18 + i * 50, lin, fonte("black", 34), (40, 40, 110))
        db.text((96, 178), "Bj, Mãe", font=fonte("xb", 30), fill=(60, 40, 30))
        bil = bil.rotate(-4, resample=Image.BICUBIC, expand=True)
        img.paste(bil, (24, 860), bil)
        d = ImageDraw.Draw(img)
        for (mx, my, c) in ((140, 866, (200, 40, 60)), (60, 1150, MOSTARDA), (200, 1240, (70, 104, 90))):
            d.ellipse((mx - 16, my - 16, mx + 16, my + 16), fill=c, outline=CONTORNO, width=3)
        d.rounded_rectangle((100, 330, 200, 362), radius=6, fill=(214, 212, 220), outline=CONTORNO, width=4)
        d.ellipse((108, 250, 192, 334), fill=(228, 226, 232), outline=CONTORNO, width=5)
        d.ellipse((130, 270, 170, 310), fill=(16, 14, 20))
        self.leds_coz = [(150 + math.cos(k / 6 * 2 * math.pi) * 30, 290 + math.sin(k / 6 * 2 * math.pi) * 30) for k in range(6)]
        # bancada de granito, armários, pia, torneira, escorredor, garrafa térmica e micro-ondas
        d.rectangle((300, 1100, W, 1170), fill=(120, 112, 118), outline=CONTORNO, width=6)
        for _ in range(140):
            x, y = rng.uniform(306, W - 6), rng.uniform(1106, 1164)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(90, 84, 92) if rng.random() < 0.5 else (150, 142, 150))
        d.rectangle((300, 1170, W, H), fill=(70, 40, 46))
        for (x0, x1) in ((320, 560), (580, 820), (840, 1060)):
            d.rectangle((x0, 1200, x1, 1900), fill=(78, 46, 52), outline=CONTORNO, width=5)
            d.rectangle((x1 - 40, 1240, x1 - 26, 1340), fill=(170, 160, 150), outline=CONTORNO, width=2)
        d.rounded_rectangle((420, 1104, 720, 1150), radius=12, fill=(50, 48, 56), outline=CONTORNO, width=4)
        d.line((600, 1104, 600, 960), fill=CONTORNO, width=22)
        d.line((600, 1104, 600, 960), fill=(180, 180, 192), width=12)
        d.arc((600, 940, 680, 1020), 180, 360, fill=CONTORNO, width=22)
        d.arc((600, 940, 680, 1020), 180, 360, fill=(180, 180, 192), width=12)
        d.line((680, 980, 680, 1010), fill=(180, 180, 192), width=12)
        self.gota_coz = (680, 1014)
        for k in range(4):  # pratos no escorredor
            d.ellipse((740 + k * 26, 990, 780 + k * 26, 1104), fill=(196, 190, 200), outline=CONTORNO, width=3)
        d.rounded_rectangle((330, 960, 400, 1100), radius=14, fill=(150, 34, 54), outline=CONTORNO, width=5)
        d.rounded_rectangle((344, 930, 386, 966), radius=8, fill=(60, 50, 56), outline=CONTORNO, width=4)
        d.rectangle((860, 900, 1070, 1100), fill=(40, 36, 44), outline=CONTORNO, width=6)
        d.rectangle((876, 920, 1000, 1080), fill=(18, 16, 22), outline=CONTORNO, width=3)
        d.line((886, 930, 930, 1070), fill=(60, 56, 70), width=6)
        d.rectangle((1006, 930, 1062, 962), fill=(10, 14, 12))
        for k in range(4):
            d.ellipse((1024, 980 + k * 26, 1044, 1000 + k * 26), fill=(80, 76, 90))
        # luz da janela no tampo (camada de luz)
        luz = Image.new("L", (W, H), 0)
        ImageDraw.Draw(luz).polygon([(400, 640), (780, 640), (900, 1170), (300, 1170)], fill=34)
        img.paste(Image.new("RGBA", (W, H), (190, 170, 230, 255)), (0, 0), luz.filter(ImageFilter.GaussianBlur(24)))
        self.brilho_morno = brilho(500, (255, 220, 160), 0.5)
        return img

    def plano_cozinha(self, t, lt, beat, estado):
        img = self.base_cozinha.copy()
        d = ImageDraw.Draw(img)
        # janelas do prédio da frente acendendo e apagando, uma com TV
        for i, (wx, wy) in enumerate(self.jan_coz):
            on = (i * 7 + int(t / 2.7 + i * 0.37)) % 5 == 0
            if i == 6:
                d.rectangle((wx, wy, wx + 34, wy + 40), fill=_tom(SEM_SINAL, 0.6 + 0.4 * math.sin(t * 7) * math.sin(t * 2.2)))
            elif on:
                d.rectangle((wx, wy, wx + 34, wy + 40), fill=(220, 170, 90))
        # relógio do micro-ondas (dois pontos piscando)
        hora = estado.get("relogio", "00:00").replace(":", ":" if int(t * 2) % 2 else " ")
        d.text((1010, 932), hora, font=fonte("xb", 22), fill=VERDE_OK)
        _colar(img, self.brilho_verde.resize((120, 80)), (976, 906), 0.6)
        # LEDs da câmera em cima da geladeira
        p = 0.6 + 0.4 * math.sin(t * 2.4)
        d = ImageDraw.Draw(img)
        for (lx, ly) in self.leds_coz:
            d.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=_mix((90, 20, 30), IR, p))
        _colar(img, self.brilho_ir_grande.resize((260, 260)), (20, 160), 0.4 + 0.4 * p)
        # gota pingando da torneira
        d = ImageDraw.Draw(img)
        gx, gy = self.gota_coz
        fase = (t * 0.85) % 1.0
        if fase < 0.7:
            yy = gy + (fase / 0.7) ** 2 * 100
            d.ellipse((gx - 7, yy - 9, gx + 7, yy + 9), fill=(200, 210, 240), outline=CONTORNO, width=2)
        else:
            r = (fase - 0.7) * 160
            d.arc((gx - r, 1116 - r * 0.25, gx + r, 1116 + r * 0.25), 180, 360, fill=(180, 190, 220), width=3)
        # pano de prato balançando no puxador
        a = math.sin(t * 1.6) * 10
        d.polygon([(500, 1240), (560, 1240), (566 + a, 1420), (494 + a, 1420)], fill=(200, 190, 180), outline=CONTORNO)
        for k in range(3):
            d.line((498 + a * (0.3 + k * 0.2), 1300 + k * 36, 562 + a * (0.3 + k * 0.2), 1300 + k * 36), fill=(170, 40, 56),
                   width=6)
        # geladeira aberta: luz quente saindo e a porta com as prateleiras
        if beat.get("geladeira"):
            k = _ease(lt / 0.6)
            d.rectangle((8, 368, 292, 752), fill=_mix((150, 144, 160), (250, 236, 200), k))
            d.rectangle((8, 768, 292, H), fill=_mix((150, 144, 160), (250, 236, 200), k))
            for y in (520, 900, 1100, 1300):
                d.line((8, y, 292, y), fill=(200, 190, 170), width=6)
            d.rounded_rectangle((60, 1030, 200, 1100), radius=10, fill=(60, 110, 200), outline=CONTORNO, width=4)
            d.polygon([(300, 360), (300 + 70 * k, 330), (300 + 70 * k, H + 40), (300, H)], fill=(170, 166, 180),
                      outline=CONTORNO)
            _colar(img, self.brilho_morno, (-350, 500), 0.8 * k)
        return img

    # ================================================================== VARANDA (POV: a cidade e o app na mão)
    def _base_varanda(self):
        rng = np.random.default_rng(83)
        img = gradiente_vertical(W, H, (20, 10, 20), (70, 34, 52)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for _ in range(40):
            x, y = rng.uniform(0, W), rng.uniform(0, 500)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(200, 190, 220))
        _colar(img, brilho(600, (230, 140, 150), 0.25), (-60, 900), 1.0)
        # prédio da frente com caixa d'água e antena
        d.rectangle((300, 70, 430, 170), fill=(34, 20, 30), outline=CONTORNO, width=5)
        d.line((780, 170, 780, 20), fill=CONTORNO, width=6)
        d.line((740, 60, 820, 60), fill=CONTORNO, width=5)
        d.rectangle((120, 170, 880, 1500), fill=(42, 24, 36), outline=CONTORNO, width=8)
        d.rectangle((100, 160, 900, 190), fill=(54, 32, 44), outline=CONTORNO, width=5)
        self.jan_var = [(170 + i * 140, 240 + j * 120) for j in range(9) for i in range(5)]
        for (wx, wy) in self.jan_var:
            d.rectangle((wx, wy, wx + 84, wy + 72), fill=(20, 14, 24), outline=CONTORNO, width=4)
            d.line((wx + 42, wy, wx + 42, wy + 72), fill=CONTORNO, width=3)
        d.rectangle((900, 420, W, 1500), fill=(30, 16, 26), outline=CONTORNO, width=6)
        # porta de vidro da sala (esquerda), com a luz da TV lá dentro
        d.rectangle((0, 560, 190, 1260), fill=(24, 22, 52), outline=(70, 50, 60), width=14)
        d.line((96, 560, 96, 1260), fill=(70, 50, 60), width=10)
        # grade da varanda, mureta de pastilha
        d.rectangle((0, 1240, W, 1272), fill=(110, 96, 104), outline=CONTORNO, width=5)
        for x in range(20, W, 56):
            d.rectangle((x, 1272, x + 12, 1700), fill=(90, 78, 88), outline=CONTORNO, width=2)
        d.rectangle((0, 1700, W, H), fill=(60, 36, 44), outline=CONTORNO, width=5)
        for x in range(0, W, 40):
            for y in range(1704, H, 40):
                d.rectangle((x + 2, y + 2, x + 38, y + 38), fill=(66, 40, 50))
        # cadeira de plástico e o vaso de samambaia (as folhas mexem por cima)
        d.rounded_rectangle((850, 1330, 1060, 1440), radius=20, fill=(110, 104, 108), outline=CONTORNO, width=6)
        for k in range(4):
            d.line((870 + k * 50, 1350, 870 + k * 50, 1430), fill=(90, 84, 90), width=8)
        d.polygon([(850, 1500), (1060, 1500), (1080, 1540), (830, 1540)], fill=(120, 114, 118), outline=CONTORNO)
        d.line((870, 1440, 860, 1500), fill=CONTORNO, width=14)
        d.line((1040, 1440, 1050, 1500), fill=CONTORNO, width=14)
        d.polygon([(200, 1150), (340, 1150), (326, 1244), (214, 1244)], fill=(150, 80, 56), outline=CONTORNO)
        self.base_varanda = img
        # minis da câmera da sala para a tela do celular (a Moça no seu lugar, com você fora)
        self.var_tela = (400, 1390, 680, 1830)
        tw, th = self.var_tela[2] - self.var_tela[0], self.var_tela[3] - self.var_tela[1]
        L = self.feed_base.copy()
        sf, pf = self.fig[0]
        L.paste(sf.convert("L"), (pf[0] + 258, pf[1]), sf.getchannel("A"))
        self.var_mini = {"seu_lugar": self._colorir(L.crop((300, 420, 1040, 1450)).resize((tw, th)))}
        self.var_mini["vazio"] = self._colorir(self.feed_base.crop((300, 420, 1040, 1450)).resize((tw, th)))

    def plano_varanda(self, t, lt, beat, estado):
        img = self.base_varanda.copy()
        d = ImageDraw.Draw(img)
        for i, (wx, wy) in enumerate(self.jan_var):
            est = (i * 13 + int(t / 3.1 + i * 0.29)) % 9
            if i == 17:
                d.rectangle((wx + 4, wy + 4, wx + 80, wy + 68), fill=_tom(SEM_SINAL, 0.5 + 0.4 * math.sin(t * 6.3)))
            elif est == 0:
                d.rectangle((wx + 4, wy + 4, wx + 80, wy + 68), fill=(220, 170, 96))
            elif est == 4 and i % 3 == 0:
                d.rectangle((wx + 4, wy + 4, wx + 80, wy + 68), fill=(120, 96, 140))
        # farol de carro passando lá embaixo, varrendo o prédio
        fx = ((t * 260) % 2400) - 600
        _colar(img, self.brilho_tela.resize((600, 300)), (int(fx), 1250), 0.5)
        # luz da TV na porta de vidro da sala
        fl = 0.5 + 0.3 * math.sin(t * 5.3) * math.sin(t * 1.7)
        _colar(img, self.brilho_tv.resize((400, 700)), (-200, 560), fl)
        d = ImageDraw.Draw(img)
        # samambaia no vento
        for k in range(9):
            a = -2.9 + k * 0.33 + math.sin(t * 1.5 + k) * 0.08
            comp = 150 + (k % 3) * 40
            x1, y1 = 270 + math.cos(a) * comp, 1150 + math.sin(a) * comp * 0.8 + 60 * abs(math.cos(a))
            d.line((270, 1150, x1, y1), fill=(70, 104, 90), width=12)
            for j in range(4):
                u = 0.3 + j * 0.18
                bx, by = 270 + (x1 - 270) * u, 1150 + (y1 - 1150) * u
                d.line((bx, by, bx + 14, by + 16), fill=(80, 124, 100), width=6)
        # celular nas mãos com a sala ao vivo
        x0, y0, x1, y1 = self.var_tela
        d.rounded_rectangle((x0 - 20, y0 - 50, x1 + 20, y1 + 50), radius=40, fill=(10, 10, 14), outline=(70, 70, 84), width=5)
        img.paste(self.var_mini.get(beat.get("mini", "seu_lugar"), self.var_mini["seu_lugar"]), (x0, y0))
        d = ImageDraw.Draw(img)
        f = fonte("xb", 22)
        d.text((x0 + 10, y0 + 8), "CAM 01 · SALA", font=f, fill=(236, 230, 244), stroke_width=2, stroke_fill=(0, 0, 0))
        if int(t * 2) % 2 == 0:
            d.ellipse((x1 - 28, y0 + 12, x1 - 12, y0 + 28), fill=IR)
        if beat.get("mini", "seu_lugar") == "seu_lugar":
            cx = x0 + int((818 - 300) / 740 * (x1 - x0))
            d.rectangle((cx - 40, y0 + 120, cx + 40, y0 + 330), outline=VERDE_OK, width=4)
            d.rectangle((cx - 40, y0 + 92, cx + 30, y0 + 120), fill=VERDE_OK)
            d.text((cx - 34, y0 + 92), "VOCÊ", font=fonte("black", 22), fill=(12, 10, 14))
        _colar(img, self.brilho_tela.resize((600, 600)), (240, 1310), 0.5 + 0.1 * math.sin(t * 3))
        d = ImageDraw.Draw(img)
        pele = _tom(PELE, 0.85)
        d.rounded_rectangle((300, 1700, 440, 1940), radius=50, fill=pele, outline=CONTORNO, width=7)
        d.line((380, 1880, 420, 1740), fill=CONTORNO, width=60)
        d.line((380, 1880, 420, 1740), fill=pele, width=44)
        for k in range(3):
            fy = 1540 + k * 70 + math.sin(t * 1.4 + k) * 2
            d.rounded_rectangle((664, fy, 750, fy + 60), radius=28, fill=pele, outline=CONTORNO, width=7)
        return img

    # ================================================================== ÁREA DE SERVIÇO (quadro de luz, varal, cobogó)
    def _base_area_servico(self):
        img = gradiente_vertical(W, H, (58, 34, 46), (30, 16, 24)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 900, W, 1650), fill=(70, 58, 70))  # azulejo branco no escuro
        for x in range(0, W, 80):
            for y in range(900, 1650, 80):
                d.rectangle((x + 3, y + 3, x + 77, y + 77), fill=(96, 84, 98))
        d.rectangle((0, 1650, W, H), fill=(52, 38, 44))
        for k in range(-6, 14):
            d.line((k * 120, 1650, k * 120 - 300, H), fill=(44, 30, 36), width=3)
        # cobogó na parede: a luz da rua passa pelos furos
        d.rectangle((620, 160, 1040, 620), fill=(40, 26, 34), outline=CONTORNO, width=6)
        self.furos = []
        for i in range(4):
            for j in range(4):
                x0, y0 = 630 + i * 102, 170 + j * 112
                d.rectangle((x0, y0, x0 + 98, y0 + 108), fill=(120, 110, 118), outline=CONTORNO, width=4)
                for (a, b) in ((24, 26), (74, 26), (24, 82), (74, 82)):
                    self.furos.append((x0 + a, y0 + b))
                    d.ellipse((x0 + a - 18, y0 + b - 18, x0 + a + 18, y0 + b + 18), fill=(150, 130, 190), outline=CONTORNO, width=3)
        # quadro de luz aberto, com a fita da Mãe embaixo
        d.rectangle((300, 520, 520, 860), fill=(150, 146, 156), outline=CONTORNO, width=6)
        d.polygon([(300, 520), (226, 540), (226, 840), (300, 860)], fill=(170, 166, 176), outline=CONTORNO)
        d.rectangle((318, 540, 502, 842), fill=(40, 38, 46))
        self.disj = []
        for j in range(2):
            for k in range(5):
                x, y = 330 + k * 34, 570 + j * 130
                d.rectangle((x, y, x + 26, y + 80), fill=(200, 200, 206), outline=CONTORNO, width=3)
                self.disj.append((x, y))
        d.rectangle((330 + 4 * 34, 570 + 130 + 84, 330 + 4 * 34 + 26, 570 + 130 + 104), fill=(200, 30, 50))
        fita = Image.new("RGBA", (340, 90), (0, 0, 0, 0))
        df = ImageDraw.Draw(fita)
        df.rectangle((0, 0, 339, 89), fill=(222, 206, 160), outline=(150, 130, 100), width=2)
        _texto_c(df, 170, 8, "CÂMERA:", fonte("black", 30), (180, 20, 40))
        _texto_c(df, 170, 44, "NÃO DESLIGA!", fonte("black", 32), (30, 30, 40))
        fita = fita.rotate(3, resample=Image.BICUBIC, expand=True)
        img.paste(fita, (240, 872), fita)
        d = ImageDraw.Draw(img)
        # caixinha da internet ao lado (os LEDs continuam piscando sem luz)
        d.rounded_rectangle((540, 640, 600, 840), radius=10, fill=(30, 28, 34), outline=CONTORNO, width=5)
        self.leds_net = [(570, 670 + k * 34) for k in range(5)]
        d.line((570, 840, 580, 1000), fill=CONTORNO, width=6)
        # máquina de lavar com porta redonda
        d.rounded_rectangle((40, 1050, 420, 1700), radius=20, fill=(176, 172, 184), outline=CONTORNO, width=7)
        d.rectangle((40, 1050, 420, 1150), fill=(150, 146, 160), outline=CONTORNO, width=5)
        d.ellipse((330, 1072, 386, 1128), fill=(120, 116, 130), outline=CONTORNO, width=4)
        d.rectangle((90, 1080, 200, 1118), fill=(14, 16, 18))
        d.ellipse((90, 1250, 370, 1530), fill=(140, 136, 150), outline=CONTORNO, width=7)
        d.ellipse((120, 1280, 340, 1500), fill=(30, 30, 44), outline=CONTORNO, width=5)
        d.chord((130, 1380, 330, 1490), 0, 180, fill=(150, 60, 80))  # roupa lá dentro
        d.arc((140, 1300, 300, 1460), 200, 260, fill=(200, 200, 220), width=8)
        # tanque de cimento com esfregador, torneira, balde e rodo
        d.rectangle((600, 1160, 1040, 1360), fill=(128, 122, 126), outline=CONTORNO, width=7)
        d.rectangle((630, 1150, 1010, 1190), fill=(70, 66, 72), outline=CONTORNO, width=4)
        for k in range(8):
            d.line((640, 1210 + k * 16, 760, 1210 + k * 16), fill=(104, 98, 104), width=5)
        d.rectangle((640, 1360, 680, 1650), fill=(110, 104, 110), outline=CONTORNO, width=5)
        d.rectangle((960, 1360, 1000, 1650), fill=(110, 104, 110), outline=CONTORNO, width=5)
        d.line((900, 1150, 900, 1020, 860, 1020), fill=CONTORNO, width=20)
        d.line((900, 1150, 900, 1020, 860, 1020), fill=(180, 180, 190), width=10)
        self.gota_area = (860, 1030)
        d.polygon([(700, 1560), (860, 1560), (840, 1760), (720, 1760)], fill=(58, 72, 150), outline=CONTORNO)
        d.arc((700, 1500, 860, 1620), 180, 360, fill=CONTORNO, width=5)
        d.line((1050, 1000, 1010, 1800), fill=(150, 110, 70), width=14)
        d.rounded_rectangle((950, 1780, 1080, 1820), radius=8, fill=(60, 60, 70), outline=CONTORNO, width=4)
        # fio da lâmpada e o varal
        d.line((540, 0, 540, 130), fill=CONTORNO, width=6)
        d.line((0, 250, W, 290), fill=(150, 146, 156), width=4)
        d.line((0, 330, W, 370), fill=(150, 146, 156), width=4)
        self.brilho_lampada = brilho(520, (255, 210, 150), 0.45)
        self.luz_furos = brilho(40, (190, 170, 240), 0.8)
        return img

    def plano_area_servico(self, t, lt, beat, estado):
        img = self.base_area.copy()
        d = ImageDraw.Draw(img)
        dur = max(1.0, estado.get("dur_beat", 3.0))
        k = _ease((lt - 0.7) / 0.25) if beat.get("disjuntor") else 0.0  # puxou o disjuntor: a luz cai
        if beat.get("sem_luz"):
            k = 1.0
        # roupa no varal balançando (o uniforme branco da Mãe, toalhas)
        for (x, w, h, cor, linha) in ((80, 150, 300, (196, 192, 212), 0), (260, 120, 220, MOSTARDA, 0),
                                      (430, 160, 360, (196, 192, 212), 1), (640, 130, 240, (70, 104, 90), 1),
                                      (820, 90, 120, (150, 60, 70), 0)):
            ya = 250 + x * 40 / W + linha * 80
            a = math.sin(t * 1.3 + x * 0.01) * 16
            d.polygon([(x, ya), (x + w, ya + 6), (x + w + a, ya + h), (x + a, ya + h)], fill=cor, outline=CONTORNO)
            d.line((x, ya, x + w, ya + 6, x + w + a, ya + h, x + a, ya + h, x, ya), fill=CONTORNO, width=5)
            for px in (x + 14, x + w - 14):
                d.rectangle((px - 5, ya - 14, px + 5, ya + 10), fill=(200, 60, 80), outline=CONTORNO, width=2)
        # lâmpada pendurada balançando
        bx = 540 + math.sin(t * 0.9) * 10
        d.line((540, 120, bx, 140), fill=CONTORNO, width=5)
        d.ellipse((bx - 30, 130, bx + 30, 200), fill=_mix((255, 230, 180), (60, 50, 50), k), outline=CONTORNO, width=4)
        if k < 1.0:
            _colar(img, self.brilho_lampada, (int(bx - 520), -350), 1.0 - k)
        # gota do tanque
        d = ImageDraw.Draw(img)
        gx, gy = self.gota_area
        fase = (t * 0.8) % 1.0
        yy = gy + (fase ** 2) * 120
        if fase < 0.9:
            d.ellipse((gx - 6, yy - 8, gx + 6, yy + 8), fill=(200, 210, 240), outline=CONTORNO, width=2)
        # mão puxando o disjuntor geral (o primeiro; o da fita vermelha fica), vindo da esquerda: não tapa a fita
        if beat.get("disjuntor"):
            alc = _ease(lt / 0.6)
            dx, dy = self.disj[0]
            alavanca = 14 if lt < 0.7 else 50
            hx, hy = dx + 13 - (1 - alc) * 520, dy + alavanca + 10
            pele = _tom(PELE, 0.86)
            d.polygon([(-60, hy + 70), (-60, hy + 250), (hx - 50, hy + 90), (hx - 60, hy - 10)], fill=MANGA,
                      outline=CONTORNO)
            d.line((-60, hy + 70, hx - 60, hy - 10), fill=CONTORNO, width=8)
            d.line((-60, hy + 250, hx - 50, hy + 90), fill=CONTORNO, width=8)
            d.ellipse((hx - 110, hy - 30, hx + 10, hy + 100), fill=pele, outline=CONTORNO, width=7)  # punho
            d.rectangle((dx + 4, dy + alavanca, dx + 22, dy + alavanca + 20), fill=CONTORNO)  # alavanca
            d.rounded_rectangle((hx - 40, hy - 20, hx + 26, hy + 12), radius=14, fill=pele, outline=CONTORNO, width=6)
            d.rounded_rectangle((hx - 46, hy + 14, hx + 18, hy + 44), radius=14, fill=pele, outline=CONTORNO, width=6)
        # escurece tudo quando a luz cai (cobogó e caixinha da internet continuam)
        if k > 0:
            img = Image.blend(img, Image.new("RGBA", (W, H), (6, 3, 6, 255)), 0.72 * k)
        fl = 0.7 + 0.3 * math.sin(t * 8.1) * math.sin(t * 1.9)
        for i, (fx, fy) in enumerate(self.furos[::3]):
            _colar(img, self.luz_furos, (int(fx - 40), int(fy - 40)), fl * (0.35 + 0.65 * k))
        d = ImageDraw.Draw(img)
        for i, (lx, ly) in enumerate(self.leds_net):
            on = ((t * (2.3 + i)) % 1) < 0.55 if i > 1 else True
            d.ellipse((lx - 7, ly - 7, lx + 7, ly + 7), fill=VERDE_OK if on else (20, 50, 36))
            if on:
                _colar(img, self.brilho_verde, (lx - 18, ly - 18), 0.7 + 0.3 * k)
        return img

    # ================================================================== PORTA DE ENTRADA (a Mãe chegando do plantão)
    def _base_porta_entrada(self):
        img = gradiente_vertical(W, H, (40, 20, 30), (20, 10, 16)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(0, W, 70):
            d.rectangle((x, 0, x + 32, 1800), fill=(46, 23, 34))
        d.rectangle((0, 1800, W, H), fill=(54, 34, 30))
        for x in range(-100, W, 150):
            d.line((x, 1800, x - 60, H), fill=(44, 28, 26), width=3)
        d.rectangle((150, 70, 940, 1800), fill=_tom(MADEIRA, 0.8), outline=CONTORNO, width=8)
        # hall do prédio lá fora (luz fria de corredor), só aparece pela fresta
        hall = gradiente_vertical(710, 1690, (100, 96, 126), (54, 48, 66))
        dh = ImageDraw.Draw(hall)
        dh.rectangle((420, 0, 710, 1690), fill=(70, 64, 88))  # porta do vizinho da frente
        dh.rectangle((440, 60, 690, 1690), outline=(50, 44, 64), width=6)
        dh.rectangle((0, 1500, 710, 1690), fill=(80, 74, 90))
        img.paste(hall, (190, 110))
        # chinelos e o tapete de dentro
        d.rounded_rectangle((260, 1810, 860, 1900), radius=20, fill=(104, 38, 50), outline=CONTORNO, width=5)
        self.base_porta_entrada = img
        self.porta_dir = img.crop((900, 0, W, H))
        # a porta (fica por cima da Mãe): abre só até a corrente
        porta = Image.new("RGBA", (730, 1690), (0, 0, 0, 0))
        dp = ImageDraw.Draw(porta)
        dp.rectangle((0, 0, 710, 1689), fill=(98, 60, 50), outline=CONTORNO, width=6)
        for (a, b, c_, e) in ((50, 60, 540, 720), (50, 800, 540, 1620)):
            dp.rectangle((a, b, c_, e), fill=(90, 56, 46), outline=CONTORNO, width=4)
            dp.line((a + 6, b + 6, c_ - 6, b + 6), fill=(124, 80, 62), width=6)
            dp.line((a + 6, b + 6, a + 6, e - 6), fill=(120, 76, 58), width=6)
        dp.ellipse((282, 330, 314, 362), fill=(20, 14, 18), outline=(150, 150, 160), width=5)  # olho mágico
        dp.rounded_rectangle((580, 740, 690, 1090), radius=14, fill=(26, 24, 30), outline=CONTORNO, width=5)
        for i in range(3):
            for j in range(4):
                dp.ellipse((594 + i * 30, 880 + j * 48, 612 + i * 30, 898 + j * 48), fill=(90, 90, 110))
        dp.rectangle((560, 600, 600, 640), fill=(150, 150, 160), outline=CONTORNO, width=3)  # trinco da corrente
        dp.rectangle((710, 0, 729, 1689), fill=(60, 36, 30), outline=CONTORNO, width=3)
        self.porta_spr = porta
        self.tela_fech = (592, 760, 678, 846)
        self.brilho_hall = brilho(300, (200, 196, 240), 0.5)
        self.brilho_fech = {c: brilho(90, c, 0.6) for c in (VERDE_OK, IR, (120, 130, 200))}

    def plano_porta_entrada(self, t, lt, beat, estado):
        img = self.base_porta_entrada.copy()
        mae = beat.get("mae")
        k = (_ease(lt / 0.9) if mae == "chegando" else 1.0) if mae else 0.0
        w = int(730 * (1 - 0.42 * k))
        if mae:  # a Mãe na fresta, com a corrente passada
            gx = 190 + w + (710 - w) / 2
            _colar(img, self.brilho_hall, (int(gx - 300), 300), 0.6)
            personagem(img, gx + 10, 700, 0.95, t, pele=(196, 140, 108), cabelo=(40, 26, 22), roupa=(176, 196, 206),
                       falando=beat.get("voz") == "mae", olhar=(-0.7, 0.1), expressao="medo", cabelo_longo=True)
            img.paste(self.porta_dir, (900, 0))
        porta = self.porta_spr if w >= 730 else self.porta_spr.resize((w, 1690), Image.BILINEAR)
        img.paste(porta, (190, 110), porta)
        d = ImageDraw.Draw(img)
        e = w / 730
        if mae:
            cx0, cy0 = 190 + 580 * e, 730
            meio = (cx0 + 900) / 2
            d.line((cx0, cy0, meio, cy0 + 40 + math.sin(t * 2) * 4, 900, cy0), fill=(190, 186, 200), width=8)
        # luz do hall entrando por baixo da porta (a minuteria do prédio falha) e o olho mágico brilhando
        fl = 0.55 + 0.45 * math.sin(t * 1.7) * math.sin(t * 5.3 + 1.0)
        d.line((196, 1797, 190 + w - 6, 1797), fill=_mix((60, 50, 70), (210, 206, 240), fl), width=6)
        _colar(img, self.brilho_hall.resize((700, 140)), (int(190 + w / 2 - 350), 1730), 0.25 + 0.35 * fl)
        d = ImageDraw.Draw(img)
        ox, oy = 190 + 298 * e, 110 + 346
        d.ellipse((ox - 7, oy - 7, ox + 7, oy + 7), fill=_mix((40, 36, 50), (220, 216, 250), fl))
        # tela da fechadura: o que ela reconheceu
        x0, y0, x1, y1 = self.tela_fech
        x0, x1 = 190 + x0 * e, 190 + x1 * e
        y0, y1 = 110 + y0, 110 + y1
        msg = beat.get("fechadura", "trancada")
        cor = {"aberta": VERDE_OK, "desconhecida": IR}.get(msg, (120, 130, 200))
        if msg != "desconhecida" or int(t * 3) % 2:
            d.rectangle((x0, y0, x1, y1), fill=_tom(cor, 0.55), outline=CONTORNO, width=3)
            f = fonte("black", max(12, int(22 * e)))
            for i, ln in enumerate({"aberta": ("ABERTA",), "desconhecida": ("ROSTO", "???")}.get(msg, ("TRAN-", "CADA"))):
                _texto_c(d, (x0 + x1) / 2, y0 + 14 + i * 30, ln, f, BRANCO)
        _colar(img, self.brilho_fech[cor], (int((x0 + x1) / 2 - 90), int((y0 + y1) / 2 - 90)), 0.55 + 0.25 * math.sin(t * 2.2))
        return img

    # ================================================================== CAM 04: ENTRADA (Parte 3, gravações de março)
    # A câmera do teto olha o corredor da porta da rua até o sofá. "passo" (0 a 4) é onde a Moça está:
    # 0 = parada na porta, 4 = ao lado do sofá. Cada gravação de uma noite mostra um passo mais perto.
    PASSOS_ENTRADA = ((540, 872, 0.30), (536, 980, 0.40), (528, 1130, 0.54), (516, 1330, 0.70), (470, 1580, 0.92))

    def _base_cam_entrada(self):
        L = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(L)
        vx, vy = 540, 700
        d.polygon([(0, 0), (W, 0), (W, H), (0, H)], fill=70)
        d.polygon([(0, 0), (430, 560), (430, 880), (0, 1500)], fill=88)  # parede da esquerda
        d.polygon([(W, 0), (650, 560), (650, 880), (W, 1500)], fill=82)  # parede da direita
        d.polygon([(0, 0), (W, 0), (650, 560), (430, 560)], fill=48)  # teto
        d.polygon([(430, 880), (650, 880), (W, 1500), (W, H), (0, H), (0, 1500)], fill=62)  # piso
        for k in range(-6, 7):  # tacos fugindo
            d.line((540 + k * 14, 884, 540 + k * 190, H), fill=54, width=3)
        for y in (930, 1010, 1130, 1300, 1540, 1850):
            fx = (y - 880) / (H - 880)
            d.line((540 - (110 + 430 * fx * 1.35), y, 540 + (110 + 430 * fx * 1.35), y), fill=54, width=3)
        # porta da rua no fundo com a faixa de luz da escada por baixo
        d.rectangle((452, 562, 628, 882), fill=122)
        d.rectangle((464, 580, 616, 700), outline=104, width=5)
        d.rectangle((464, 722, 616, 868), outline=104, width=5)
        d.rectangle((452, 872, 628, 884), fill=235)
        d.ellipse((534, 640, 546, 652), fill=40)
        d.rounded_rectangle((596, 730, 612, 770), radius=3, fill=56)
        # quadro e bilhete pregados na parede, cabideiro com a bolsa da Mãe
        d.rectangle((112, 380, 300, 640), fill=104, outline=60, width=6)
        d.polygon([(150, 560), (210, 470), (262, 560)], fill=70)
        d.ellipse((222, 420, 262, 460), fill=70)
        d.rectangle((790, 520, 960, 570), fill=96)
        for k in range(3):
            d.line((810 + k * 60, 570, 810 + k * 60, 620), fill=70, width=6)
        d.rounded_rectangle((820, 618, 900, 700), radius=14, fill=76)
        # tapete do corredor e o sofá entrando no quadro, embaixo à direita
        d.polygon([(500, 900), (580, 900), (760, 1700), (300, 1700)], fill=76)
        d.polygon([(640, 1500), (W, 1380), (W, 1920), (640, 1920)], fill=104)
        d.polygon([(640, 1500), (W, 1380), (W, 1440), (680, 1560)], fill=130)
        d.rounded_rectangle((600, 1440, 700, 1920), radius=34, fill=116)
        d.rectangle((0, 1700, 170, 1760), fill=96)  # ponta da sapateira
        return _luz_ir(L, 540, 1000, 760, 980, minimo=0.24)

    def plano_cam_entrada(self, t, lt, beat, estado):
        L = self.base_entrada.copy()
        d = ImageDraw.Draw(L)
        # poeira passando na frente do infravermelho
        for k in range(14):
            fase = (t * 0.11 + k * 0.37) % 1
            x, y = 80 + (k * 211) % 920, 240 + fase * 1300
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=210)
        passo = max(0, min(4, int(beat.get("passo", 0))))
        px, py, esc = self.PASSOS_ENTRADA[passo]
        if beat.get("moca", True):
            bal = math.sin(t * 0.8) * 2
            _colar_l(L, self.pessoas["moca"], px + bal, py, esc)
        if passo == 0:  # o brilho da luz da escada oscila sob a porta
            d.rectangle((452, 872, 628, 884), fill=int(200 + 40 * math.sin(t * 3)))
        img = self._cctv(L, t, lt, beat, olho=True)
        return self._moldura_cam(img, "cam_entrada", estado, beat, t, lt)

    # ================================================================== GRAVAÇÕES (lista do app, Parte 3)
    GRAV_LINHAS = (("14/03", "03:12", "Porta de entrada"), ("21/03", "03:12", "Entrada"), ("28/03", "03:12", "Corredor"),
                   ("20/12", "03:12", "Corredor"), ("22/12", "23:41", "Sofá"))

    def plano_gravacoes(self, t, lt, beat, estado):
        img = Image.new("RGB", (W, H), UI)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 400), fill=UI_2)
        d.text((W - 190, 110), estado.get("relogio", "23:59"), font=fonte("xb", 38), fill=BRANCO)
        d.text((60, 250), "Gravações", font=fonte("black", 78), fill=BRANCO)
        d.text((62, 345), "Câmera Casa · todas as câmeras · desde 14/03", font=fonte("xb", 30), fill=CINZA)
        passo = max(0, min(4, int(beat.get("passo", 0))))
        n_ver = int(beat.get("linhas", 5))
        y = 420
        for i, (dia, hora, onde) in enumerate(self.GRAV_LINHAS[:n_ver]):
            ativo = i == passo
            d.rounded_rectangle((40, y, W - 40, y + 206), radius=28, fill=(70, 20, 34) if ativo else UI_2,
                                outline=IR if ativo else None, width=5)
            th = Image.new("L", (300, 190), 40)
            dt = ImageDraw.Draw(th)
            dt.polygon([(110, 0), (190, 0), (300, 190), (0, 190)], fill=64)
            dt.rectangle((120, 30, 180, 80), fill=118)
            px, py, esc = self.PASSOS_ENTRADA[i]
            _colar_l(th, self.pessoas["moca"], 150 - (540 - px) * 0.2, 28 + (py - 872) * 0.28 + 40, esc * 0.22)
            tc = th.convert("RGB").point(self.lut)
            img.paste(tc, (62, y + 8))
            d.text((400, y + 14), f"{dia}  {hora}", font=fonte("black", 48), fill=BRANCO)
            d.text((400, y + 74), onde, font=fonte("xb", 34), fill=CINZA)
            d.rounded_rectangle((400, y + 134, 690, y + 184), radius=25, fill=(120, 34, 56))
            d.text((424, y + 140), "Pessoa detectada", font=fonte("xb", 28), fill=BRANCO)
            if ativo:
                d.polygon([(W - 130, y + 75), (W - 130, y + 135), (W - 80, y + 105)], fill=BRANCO)
            y += 222
        # aviso do rosto salvo à meia-noite, piscando perto da hora
        pisca = 0.6 + 0.4 * math.sin(t * 5)
        cor = (int(60 + 120 * pisca), 24, 50)
        d.rounded_rectangle((40, 1545, W - 40, 1675), radius=30, fill=cor)
        d.text((80, 1563), "00:00 · salvar rostos da casa", font=fonte("black", 42), fill=BRANCO)
        d.text((80, 1621), "Rostos atuais: VOCÊ · VOCÊ", font=fonte("xb", 30), fill=(255, 200, 210))
        return img

    # ------------------------------------------------------------------
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
