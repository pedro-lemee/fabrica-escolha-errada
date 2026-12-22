"""Cenário da série Câmera da Sala: sala de apartamento às 23h50, sofá, câmera de segurança com visão noturna
na prateleira em cima da TV e o app da câmera no celular.

Planos: app (o celular na mão com a imagem ao vivo da sala), tela_cheia (a imagem noturna da câmera em tela
cheia, com zoom), sofa (o lugar vazio do seu lado, olhando pela sala) e camera (a câmera na prateleira, com o
alto-falante, os LEDs infravermelhos e a placa "SORRIA").

Paleta própria: vinho-noite da sala (#1C0E15), vermelho dos LEDs infravermelhos (#FF2D55), cinza-lilás da
imagem noturna (#CFC4DC) e o azul de "SEM SINAL" da TV (#3A48D8). A Coisa só existe na imagem da câmera:
no sofá de verdade só aparece a almofada afundando.

Tudo o que é estático (sala, sofá, imagem noturna, celular, prateleira) é pintado uma vez no __init__;
desenhar() só cola as camadas prontas e anima por cima (ventilador, LEDs, ruído da câmera, cabeça virando).
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte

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
    Y_LEGENDA = {"app": 300, "tela_cheia": 1700, "sofa": 1745, "camera": 1660}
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

    # ------------------------------------------------------------------
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
