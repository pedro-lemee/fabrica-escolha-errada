"""Cenário da série O 1204: guarita de condomínio de madrugada.

Planos: guarita (mesa, monitores, janela para o portão), camera (CCTV do portão e do 12º andar),
caderno (regras do Seu Dito, sob a lanterna) e interfone (central da portaria, em close).

Paleta própria: verde de câmera de segurança, laranja de lâmpada de sódio, concreto esverdeado de
repartição e o branco frio da fluorescente velha. Tudo que é estático é desenhado e iluminado uma vez
no __init__; desenhar() só cola as camadas prontas e anima o que mexe.
"""
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from fabrica.visual import W, H, brilho, gradiente_vertical, fonte

VERDE = (61, 220, 132)
VERDE_ESC = (7, 20, 13)
SODIO = (255, 138, 31)
FRIO = (226, 246, 242)
CONTORNO = (8, 10, 9)
PAREDE = (118, 136, 124)
MADEIRA = (124, 84, 54)
UNIFORME = (50, 64, 58)
PELE = (172, 118, 84)
TINTA = (30, 42, 118)  # caneta azul do Seu Dito
CANETA_VERMELHA = (196, 30, 38)

REGRAS = {
    1: "Faça a ronda das 22h e das 2h.",
    2: "Anote toda entrada no livro.",
    3: "Não durma na guarita.",
    4: "Depois das 3h, ninguém entra. Nem morador.",
}

MONITORES = [(40, 640), (372, 640), (40, 888), (372, 888)]  # moldura 320x236, tela 288x184
TELA = (288, 184)
JANELA = (746, 306, 1034, 994)  # vidro da guarita
PAINEL = (230, 300, 960, 1500)  # central do interfone
FALAR = (737, 1365)
BOTAO_PORTAO = (452, 1365)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _pisca(t, bpm=100):
    """Fluorescente velha: acesa quase sempre, com rajadas de falha, mais frequentes quando o coração acelera."""
    periodo = max(3.2, 7.5 - max(0, bpm - 100) / 12)
    if t % periodo < 0.6:
        k = int(t * 20)
        r = ((k * 2654435761) & 0xFFFF) / 65535
        return 0.15 if r < 0.5 else 1.0
    return 1.0


def _luz(fontes, ambiente, esc=4):
    """Mapa de luz (H, W, 3): ambiente + fontes elípticas (cx, cy, rx, ry, cor, força, expoente)."""
    hs, ws = H // esc, W // esc
    y, x = np.mgrid[0:hs, 0:ws].astype(np.float32) * esc
    m = np.zeros((hs, ws, 3), np.float32) + np.array(ambiente, np.float32)
    for cx, cy, rx, ry, cor, forca, ex in fontes:
        dd = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
        m += (np.clip(1 - dd, 0, 1) ** ex * forca)[..., None] * np.array(cor, np.float32)
    canais = [np.asarray(Image.fromarray(np.ascontiguousarray(m[..., i])).resize((W, H), Image.BILINEAR))
              for i in range(3)]
    return np.stack(canais, axis=-1)


def _iluminar(img, luz):
    arr = np.asarray(img, np.float32) * luz
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _tex(img, caixa, forca, seed, sx=1, sy=1, poli=None):
    """Textura multiplicativa (reboco, madeira, metal escovado) numa região; sx/sy esticam o ruído."""
    x0, y0, x1, y1 = (int(v) for v in caixa)
    w, h = x1 - x0, y1 - y0
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((max(1, h // sy), max(1, w // sx))).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((w, h), Image.BILINEAR))
    n = n + rng.standard_normal((h, w)).astype(np.float32) * 0.35
    reg = np.asarray(img.crop((x0, y0, x1, y1)), np.float32) * (1 + forca * n)[..., None]
    reg = Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), img.mode)
    if poli is None:
        img.paste(reg, (x0, y0))
    else:
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon([(px - x0, py - y0) for px, py in poli], fill=255)
        img.paste(reg, (x0, y0), m)


def _radial(raio, ex=2.0, ry=None):
    ry = ry or raio
    y, x = np.mgrid[0:ry * 2, 0:raio * 2].astype(np.float32)
    d = np.sqrt(((x - raio) / raio) ** 2 + ((y - ry) / ry) ** 2)
    return Image.fromarray((np.clip(1 - d, 0, 1) ** ex * 255).astype(np.uint8), "L")


def _ganho(mascara, g):
    return mascara.point([int(v * g) for v in range(256)])


def _manuscrito(pagina, x0, y0, texto, tam, cor, seed, largura, entrelinha, fino=True, alfa=235):
    """Letra de mão: cada letra inclinada, girada e com altura levemente diferente. Devolve a última linha (y)."""
    rng = random.Random(seed)
    f = fonte("xb", tam)
    d0 = ImageDraw.Draw(pagina)
    x, y = x0, y0
    tw, th = int(tam * 1.5) + 12, int(tam * 1.6)
    k = 0.26
    for palavra in texto.split():
        larg = sum(d0.textlength(c, font=f) for c in palavra) * 0.95
        if x > x0 + 5 and x + larg > x0 + largura:
            x = x0 + rng.uniform(-4, 6)
            y += entrelinha
        dy_palavra = rng.uniform(-3, 3)
        for c in palavra:
            m = Image.new("L", (tw, th), 0)
            ImageDraw.Draw(m).text((tam * 0.3, tam * 0.12), c, font=f, fill=255)
            if fino:
                m = m.filter(ImageFilter.MinFilter(3))
            m = m.transform(m.size, Image.AFFINE, (1, k, -k * th * 0.8, 0, 1, 0), resample=Image.BICUBIC)
            m = m.rotate(rng.uniform(-6, 6), resample=Image.BICUBIC, center=(tw / 2, th * 0.7))
            e = rng.uniform(0.92, 1.08)
            m = m.resize((int(tw * e), int(th * e)), Image.BICUBIC)
            m = _ganho(m.filter(ImageFilter.GaussianBlur(0.5)), rng.uniform(0.78, 1.0) * alfa / 255)
            pagina.paste(cor + (255,), (int(x - tam * 0.3), int(y + dy_palavra + rng.uniform(-2, 2) - (e - 1) * th * 0.7)), m)
            x += d0.textlength(c, font=f) * rng.uniform(0.9, 0.99)
        x += d0.textlength(" ", font=f) * rng.uniform(1.0, 1.4)
    return y


def _rabisco(d, x0, y, x1, cor, seed, amp=4, larg=3):
    """Linha de escrita ilegível (assinaturas e registros antigos)."""
    rng = random.Random(seed)
    pts, x = [], x0
    while x < x1:
        pts.append((x, y + rng.uniform(-amp, amp) - (amp if rng.random() < 0.2 else 0)))
        x += rng.uniform(4, 9)
    if len(pts) > 1:
        d.line(pts, fill=cor, width=larg)


# ---------------------------------------------------------------- o homem do 1204
def _homem(s, fone=False, sombra=True):
    """Homem de uns 50 anos, casaco cinza comprido, parado, braços duros, rosto na penumbra.
    Desenhado em tons de cinza (L) com alfa. Pés em (w/2, 780*s). Contraluz pela esquerda."""
    w, h = int(760 * s), int(1240 * s)
    fx, fy = w / 2, 780 * s
    L = Image.new("L", (w, h), 0)
    A = Image.new("L", (w, h), 0)
    dl, da = ImageDraw.Draw(L), ImageDraw.Draw(A)
    lw = max(1, int(5 * s))

    def P(pts):
        return [(fx + x * s, fy + y * s) for x, y in pts]

    def poli(pts, v, a=255, cont=True):
        q = P(pts)
        dl.polygon(q, fill=v, outline=10 if cont else None, width=lw if cont else 0)
        da.polygon(q, fill=a, outline=a, width=lw)

    def elipse(x0, y0, x1, y1, v, a=255, cont=True):
        q = [fx + x0 * s, fy + y0 * s, fx + x1 * s, fy + y1 * s]
        dl.ellipse(q, fill=v, outline=10 if cont else None, width=lw if cont else 0)
        da.ellipse(q, fill=a)

    def linha(pts, v, larg):
        dl.line(P(pts), fill=v, width=max(1, int(larg * s)))

    if sombra:  # sombra comprida vindo para a câmera (o poste está atrás dele)
        poli([(-60, 0), (60, 0), (190, 400), (60, 430)], 8, 150, cont=False)
        elipse(40, 380, 220, 470, 8, 150, cont=False)
    # sapatos e calça
    elipse(-74, -24, -6, 8, 16)
    elipse(6, -24, 74, 8, 16)
    poli([(-60, -250), (-6, -250), (-10, -16), (-62, -16)], 32)
    poli([(6, -250), (60, -250), (62, -16), (10, -16)], 32)
    linha([(-34, -240), (-36, -30)], 24, 3)
    linha([(34, -240), (36, -30)], 24, 3)
    # braço de trás (o que segura o fone fica levantado)
    if fone:
        poli([(-104, -552), (-150, -500), (-168, -430), (-130, -418), (-112, -480)], 62)  # braço
        poli([(-168, -430), (-130, -418), (-70, -600), (-100, -626)], 62)  # antebraço subindo
        elipse(-112, -650, -62, -596, 84)  # mão na orelha
        poli([(-120, -700), (-92, -712), (-60, -604), (-88, -592)], 120)  # fone
    # casaco comprido
    poli([(-112, -560), (112, -560), (128, -500), (134, -232), (-134, -232), (-128, -500)], 74)
    linha([(0, -500), (0, -236)], 44, 4)  # abertura
    poli([(-10, -562), (-74, -562), (-42, -468), (-4, -420)], 90)  # lapelas
    poli([(10, -562), (74, -562), (42, -468), (4, -420)], 86)
    for by in (-440, -380, -320):
        for bx in (-28, 28):
            elipse(bx - 7, by - 7, bx + 7, by + 7, 118, cont=False)
    poli([(-130, -404), (130, -404), (130, -386), (-130, -386)], 58)  # cinto
    elipse(-14, -408, 14, -382, 110)
    linha([(-108, -330), (-56, -326)], 50, 7)  # bolsos
    linha([(56, -326), (108, -330)], 50, 7)
    linha([(-122, -300), (-112, -240)], 56, 3)  # vincos
    linha([(118, -300), (110, -240)], 56, 3)
    # braços pendurados, duros
    if not fone:
        poli([(-112, -556), (-152, -500), (-156, -300), (-120, -296), (-112, -500)], 66)
        poli([(-150, -300), (-122, -300), (-120, -226), (-152, -228)], 96)  # mão
        linha([(-150, -318), (-120, -316)], 50, 5)
    poli([(112, -556), (152, -500), (156, -300), (120, -296), (112, -500)], 64)
    poli([(150, -300), (122, -300), (120, -226), (152, -228)], 92)
    linha([(150, -318), (120, -316)], 50, 5)
    # gola levantada e pescoço
    poli([(-26, -604), (26, -604), (26, -556), (-26, -556)], 46)
    poli([(-62, -590), (-28, -546), (28, -546), (62, -590), (40, -604), (-40, -604)], 92)
    # cabeça levemente erguida, rosto na sombra
    elipse(-58, -690, -42, -646, 44)
    elipse(42, -690, 58, -646, 44)
    elipse(-50, -730, 50, -598, 50)
    elipse(-34, -640, 34, -598, 58, cont=False)  # queixo pegando um pouco de luz
    dl.chord(P([(-53, -738), (53, -650)])[0] + P([(-53, -738), (53, -650)])[1], 180, 360, fill=122)  # cabelo grisalho
    elipse(-28, -676, -12, -660, 240, cont=False)  # olhos refletindo o infravermelho
    elipse(12, -676, 28, -660, 240, cont=False)
    # contraluz na borda esquerda
    linha([(-112, -556), (-152, -500), (-156, -300)], 170, 6)
    linha([(-128, -500), (-134, -236)], 150, 5)
    dl.arc(P([(-52, -732), (52, -598)])[0] + P([(-52, -732), (52, -598)])[1], 120, 250, fill=176, width=max(1, int(6 * s)))
    if fone:  # fio espiral do fone até a parede de dentro, no escuro
        pts = [(-100, -598)]
        for k in range(1, 22):
            u = k / 21
            pts.append((-100 - 150 * u + (12 if k % 2 else -12), -598 + 130 * u + 60 * math.sin(u * math.pi)))
        linha(pts, 70, 4)
    return L, A, (int(fx), int(fy))


def _pixelar(img, caixa, fator):
    x0, y0, x1, y1 = (int(v) for v in caixa)
    reg = img.crop((x0, y0, x1, y1))
    pequeno = reg.resize((max(1, (x1 - x0) // fator), max(1, (y1 - y0) // fator)), Image.BOX)
    img.paste(pequeno.resize(reg.size, Image.NEAREST), (x0, y0))


class Cenario:
    Y_LEGENDA = {"guarita": 1700, "camera": 1640, "caderno": 1720, "interfone": 1650}
    BALANCO = 0.35
    PLANO_FINAL = "guarita"
    ESTADO_INICIAL = {"relogio": "02:47", "bpm": 90, "portao": 0.0, "porta_1204": False}
    MAOS = {"guarita": "baixas"}
    MAOS_CORES = {"pele": PELE, "manga": UNIFORME, "y_base": 1900}
    COR_FALA = {"morador": (150, 238, 178)}
    POEIRA = 34
    COR_POEIRA = (210, 236, 228)

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.brilho_led = {c: brilho(46, c, 0.9) for c in ((255, 60, 50), (90, 255, 150), (255, 170, 40))}
        self._prep_cctv()
        self._prep_guarita()
        self._caderno_cache = {}
        self.spot_r = 430
        self.spot = _radial(self.spot_r, 1.4)
        self.sombra_mariposa = _ganho(_radial(90, 1.0, 60), 0.5)
        self._prep_interfone()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        zumbido = np.sin(2 * np.pi * 60 * tt) * 0.05 + np.sin(2 * np.pi * 180 * tt) * 0.015  # reator da lâmpada
        ruido = np.convolve(rng.standard_normal(n), np.ones(80) / 80, "same") * 0.6
        grilos = np.sin(2 * np.pi * 4200 * tt) * 0.006 * ((tt * 18 % 1) < 0.25) * ((tt % 3) < 1.2)
        return zumbido + ruido + grilos

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        if beat.get("abrindo"):
            estado["portao"] = 1.0
        if beat.get("cam") == "andar12":
            estado["porta_1204"] = True

    # ================================================ CCTV
    def _prep_cctv(self):
        w, h = W // 2, H // 2
        self.cw, self.ch = w, h
        # câmera infravermelha: sombras levantadas, verde estourando nos claros
        self.lut = ([int(min(255, 8 + (v / 255) ** 0.72 * 150)) for v in range(256)],
                    [int(min(255, 22 + (v / 255) ** 0.72 * 250)) for v in range(256)],
                    [int(min(255, 14 + (v / 255) ** 0.72 * 170)) for v in range(256)])
        self.lut_faixa = [min(255, v + 24) for v in range(256)] * 3
        rng = np.random.default_rng(11)
        self.ruido_cc = []
        for _ in range(6):
            a = (np.clip(rng.random((h, w)) - 0.5, 0, 1) * 70).astype(np.uint8)
            linhas = rng.random(h) < 0.025
            a[linhas] = np.clip(a[linhas].astype(np.int16) + 26, 0, 255).astype(np.uint8)
            self.ruido_cc.append(Image.fromarray(a, "L"))
        self.estatica = [Image.fromarray((rng.random((h // 3, w // 3)) * 255).astype(np.uint8), "L").resize((w, h), Image.NEAREST)
                         for _ in range(3)]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
        fator = (1 - 0.09 * ((nx * 0.6) ** 2 + ny ** 2)) / (1 - 0.09 * 1.36)
        sx = np.clip(w / 2 + nx * fator * w / 2, 0, w - 1).astype(np.int32)
        sy = np.clip(h / 2 + ny * fator * h / 2, 0, h - 1).astype(np.int32)
        self.cc_idx = (sy * w + sx).ravel()
        scan = np.full((H, W, 3), 255, np.uint8)
        scan[2::4] = 178
        scan[3::4] = 205
        self.scan = Image.fromarray(scan, "RGB")
        self.farol = _radial(70, 1.6)
        self.inseto = _radial(36, 1.2)
        self.giro = _radial(150, 1.8)
        # portão
        self.cc_portao = self._cena_portao(True).resize((w, h), Image.LANCZOS)
        self.cc_portao_dim = self._cena_portao(False).resize((w, h), Image.LANCZOS)
        L, A, (fx, fy) = _homem(0.95)
        L = L.resize((L.width // 2, L.height // 2), Image.LANCZOS)
        A = A.resize(L.size, Image.LANCZOS)
        fx, fy = fx // 2, fy // 2
        _pixelar(L, (fx - 26, fy - 352, fx + 26, fy - 284), 4)  # rosto em baixa resolução
        self.homem_portao = (L, A, (563 // 2 - fx, 1330 // 2 - fy))
        # corredor do 12º
        cor = {}
        for porta in ("fechada", "aberta", "homem"):
            base = self._cena_corredor(porta != "fechada")
            if porta == "homem":
                L, A, (fx, fy) = _homem(0.75, fone=True, sombra=False)
                L = L.point(lambda v: min(255, int(v * 1.25)))
                base.paste(L, (560 - fx, 1292 - fy), A)
            base = base.resize((w, h), Image.LANCZOS)
            if porta == "homem":
                _pixelar(base, (258, 370, 302, 424), 4)  # rosto em baixa resolução
            cor[porta] = (base, base.point(lambda v: int(v * 0.62)))
        self.cc_corredor = cor
        # telas pequenas da guarita (mesmas cenas, recortadas em 4:3)
        def feed(Lp):
            rgb = Image.merge("RGB", [Lp.point(self.lut[i]) for i in range(3)])
            s = np.asarray(rgb).copy()
            s[1::3] = (s[1::3] * 0.7).astype(np.uint8)
            return Image.fromarray(s, "RGB")
        recorte_p = (30, 320, 510, 627)
        portao_mon = {}
        for abre in (0, 1):
            Lp = self.cc_portao.copy()
            hl, ha, pos = self.homem_portao
            Lp.paste(hl, pos, ha)
            self._grade(Lp, 330 * abre, 0.0)
            portao_mon[abre] = feed(Lp.crop(recorte_p).resize(TELA, Image.BILINEAR))
        recorte_c = (50, 260, 490, 541)
        self.feeds = {
            "portao": portao_mon,
            "corredor": {False: feed(cor["fechada"][0].crop(recorte_c).resize(TELA, Image.BILINEAR)),
                         True: feed(cor["homem"][0].crop(recorte_c).resize(TELA, Image.BILINEAR))},
            "garagem": feed(self._cena_garagem()),
            "hall": feed(self._cena_hall()),
        }
        rng = np.random.default_rng(3)
        self.ruido_mon = [Image.fromarray((np.clip(rng.random((TELA[1], TELA[0], 1)) - 0.6, 0, 1) * 90).repeat(3, 2).astype(np.uint8), "RGB")
                          for _ in range(4)]

    def _cena_portao(self, acesa):
        img = Image.new("L", (W, H), 16)
        d = ImageDraw.Draw(img)
        for y in range(0, 340, 4):
            d.rectangle((0, y, W, y + 4), fill=int(13 + y / 340 * 12))
        for y0, flecha in ((150, 50), (192, 40), (236, 64)):  # fios de poste
            d.line([(x, y0 + flecha * (1 - ((x - 540) / 560) ** 2)) for x in range(-20, W + 41, 40)], fill=46, width=3)
        r = random.Random(3)
        for (x0, y0, x1, y1, v) in ((0, 250, 320, 580, 30), (300, 190, 640, 580, 24), (620, 290, W, 580, 34)):
            d.rectangle((x0, y0, x1, y1), fill=v)
            d.rectangle((x0, y0, x1, y0 + 10), fill=v + 10)
            for yy in range(y0 + 30, y1 - 40, 56):
                for xx in range(x0 + 24, x1 - 40, 60):
                    d.rectangle((xx, yy, xx + 30, yy + 32), fill=120 if r.random() < 0.07 else r.choice((16, 19, 22)))
        for cx, cy, rr in ((900, 300, 120), (990, 250, 100), (820, 250, 90), (1050, 340, 110), (760, 330, 70)):
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=13)
        d.rectangle((0, 580, W, 622), fill=58)
        d.line((0, 622, W, 622), fill=84, width=4)
        d.rectangle((0, 624, W, 880), fill=40)
        for x in range(-40, W, 180):
            d.polygon([(x, 744), (x + 110, 744), (x + 116, 756), (x - 4, 756)], fill=84)
        # carro estacionado do outro lado
        d.rectangle((630, 540, 970, 604), fill=34, outline=10, width=4)
        d.polygon([(700, 542), (744, 494), (880, 494), (922, 542)], fill=30, outline=10)
        d.polygon([(714, 538), (752, 502), (806, 502), (806, 538)], fill=52)
        d.polygon([(816, 538), (816, 502), (872, 502), (906, 538)], fill=48)
        d.line((744, 494, 880, 494), fill=96, width=3)
        for wx in (690, 900):
            d.ellipse((wx - 28, 576, wx + 28, 630), fill=10)
            d.ellipse((wx - 12, 592, wx + 12, 614), fill=40)
        # calçada de lá do portão
        d.rectangle((0, 880, W, 1452), fill=64)
        for i in range(12):
            y = 880 + (i / 12) ** 1.4 * 572
            d.line((0, y, W, y), fill=56, width=3)
        for x in range(-400, W + 400, 110):
            d.line((540 + (x - 540) * 0.75, 880, x, 1452), fill=56, width=3)
        d.rectangle((0, 876, W, 890), fill=98)  # meio-fio
        d.ellipse((860, 1180, 930, 1230), fill=40)  # bueiro/tampa
        # poste
        d.rectangle((196, 220, 222, 902), fill=52, outline=10, width=3)
        d.line((208, 240, 300, 232), fill=52, width=10)
        d.polygon([(266, 224), (342, 224), (332, 252), (276, 252)], fill=255 if acesa else 140, outline=10)
        if acesa:
            img.paste(255, (304 - 280, 240 - 280), _ganho(_radial(280, 2.0), 0.6))
            img.paste(255, (60 - 0, 640), _ganho(_radial(300, 1.5, 300).resize((600, 560)), 0.2))
        # muro e pilares
        for x0 in (30, 950):
            d.rectangle((x0, 700, x0 + 100, 1500), fill=96, outline=10, width=5)
            d.rectangle((x0 - 10, 680, x0 + 110, 712), fill=118, outline=10, width=5)
            for yy in range(740, 1500, 46):
                d.line((x0 + 4, yy, x0 + 96, yy), fill=86, width=2)
        d.rounded_rectangle((972, 1040, 1028, 1124), radius=6, fill=146, outline=10, width=3)  # interfone do portão
        d.ellipse((990, 1086, 1010, 1106), fill=210)
        d.rectangle((976, 660, 1024, 684), fill=66, outline=10, width=3)  # giroflex
        d.ellipse((980, 626, 1020, 672), fill=104, outline=10, width=3)
        d.rectangle((130, 690, 950, 700), fill=30)  # trilho de cima no muro
        # chão de dentro: luz do poste entra pelo portão e some perto da câmera
        for y in range(1470, H, 6):
            u = (y - 1470) / (H - 1470)
            d.rectangle((0, y, W, y + 6), fill=int(60 * (1 - u) ** 1.6 + 12))
        for i in range(8):
            y = 1470 + (i / 8) ** 1.5 * 450
            d.line((0, y, W, y), fill=int(48 * (1 - i / 8) + 10), width=2)
        d.rectangle((120, 1452, 960, 1474), fill=40)  # trilho do chão
        if not acesa:
            img = img.point(lambda v: int(v * 0.7))
        return img

    def _grade(self, L, desloc, t, sombras=True):
        """Portão de grades de correr (em meia resolução). desloc em px da tela cheia."""
        S = 0.5
        d = ImageDraw.Draw(L)
        x0 = 130 + desloc
        if sombras:
            for k in range(11):
                x = x0 + 8 + k * 76
                if x < 950:
                    d.polygon([(x * S, 1474 * S), ((x + 14) * S, 1474 * S), ((x + 140) * S, H * S), ((x + 104) * S, H * S)], fill=14)
        for y0, y1 in ((760, 792), (1440, 1470)):
            d.rectangle((x0 * S, y0 * S, 950 * S, y1 * S), fill=28)
            d.line((x0 * S, y0 * S, 950 * S, y0 * S), fill=70, width=1)
        d.rectangle((x0 * S, 760 * S, (x0 + 24) * S, 1470 * S), fill=26)
        for k in range(11):
            x = x0 + 8 + k * 76
            if x + 14 < 950:
                d.rectangle((x * S, 792 * S, (x + 14) * S, 1440 * S), fill=22)
                d.line((x * S, 792 * S, x * S, 1440 * S), fill=74, width=1)
                d.polygon([(x * S, 760 * S), ((x + 7) * S, 736 * S), ((x + 14) * S, 760 * S)], fill=26)  # pontas de lança

    def _cena_corredor(self, aberta):
        img = Image.new("L", (W, H), 40)
        d = ImageDraw.Draw(img)
        B = (250, 480, 830, 1300)
        d.polygon([(0, 0), (W, 0), (830, 480), (250, 480)], fill=34)
        d.polygon([(0, 0), (250, 480), (250, 1300), (0, H)], fill=68)
        d.polygon([(W, 0), (830, 480), (830, 1300), (W, H)], fill=58)
        d.rectangle(B, fill=76)
        # piso xadrez em perspectiva
        vx, vy = 540, 890
        xs = [-1400 + k * 300 for k in range(14)]
        ys = [1300 + (H - 1300) * (i / 7) ** 1.6 for i in range(8)]

        def px(xb, y):
            return vx + (xb - vx) * (y - vy) / (H - vy)
        for i in range(7):
            for j in range(13):
                ya, yb = ys[i], ys[i + 1]
                q = [(px(xs[j], ya), ya), (px(xs[j + 1], ya), ya), (px(xs[j + 1], yb), yb), (px(xs[j], yb), yb)]
                d.polygon(q, fill=56 if (i + j) % 2 else 38)
        d.polygon([(0, H), (0, H - 60), (250, 1290), (250, 1300)], fill=30)  # rodapés
        d.polygon([(W, H), (W, H - 60), (830, 1290), (830, 1300)], fill=28)
        d.line((250, 1300, 830, 1300), fill=26, width=10)

        def parede(lado, u, v):  # ponto na parede lateral: u 0 perto, 1 fundo; v 0 teto, 1 chão
            xb = 0 if lado < 0 else W
            xf = 250 if lado < 0 else 830
            x = xb + (xf - xb) * u
            top, bot = 480 * u, H - 620 * u
            return (x, top + (bot - top) * v)
        for lado, u0, u1, num in ((-1, 0.42, 0.66, "1203"), (1, 0.38, 0.62, "1201")):
            q = [parede(lado, u0, 0.42), parede(lado, u1, 0.42), parede(lado, u1, 1.0), parede(lado, u0, 1.0)]
            d.polygon(q, fill=92, outline=12, width=4)
            q2 = [parede(lado, u0 + 0.02, 0.45), parede(lado, u1 - 0.02, 0.45), parede(lado, u1 - 0.02, 1.0), parede(lado, u0 + 0.02, 1.0)]
            d.polygon(q2, fill=70, outline=12, width=3)
            mx, my = parede(lado, u0 + 0.04, 0.68)
            d.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=160)
        q = [parede(1, 0.12, 0.44), parede(1, 0.22, 0.44), parede(1, 0.22, 0.62), parede(1, 0.12, 0.62)]
        d.polygon(q, fill=104, outline=12, width=4)  # caixa de extintor
        q = [parede(1, 0.14, 0.47), parede(1, 0.2, 0.47), parede(1, 0.2, 0.59), parede(1, 0.14, 0.59)]
        d.polygon(q, fill=58)
        # luminárias do teto
        for (x0, y0, x1, y1) in ((380, 60, 700, 104), (452, 300, 628, 326), (504, 420, 576, 436)):
            d.rectangle((x0, y0, x1, y1), fill=250, outline=12, width=3)
        img.paste(255, (540 - 300, 1500 - 260), _ganho(_radial(300, 1.6, 260), 0.18))
        img.paste(255, (540 - 300, 82 - 200), _ganho(_radial(300, 2.0, 200), 0.5))
        # placa de saída no fundo
        d.rectangle((470, 540, 610, 594), fill=228, outline=12, width=3)
        d.text((488, 546), "SAÍDA", font=fonte("black", 34), fill=40)
        # porta do 1204 no fundo
        d.rectangle((376, 680, 704, 1300), fill=122, outline=12, width=6)
        d.rectangle((400, 702, 680, 1300), fill=4 if aberta else 94)
        if aberta:
            d.polygon([(400, 702), (452, 742), (452, 1266), (400, 1300)], fill=50, outline=12)  # folha aberta para dentro
            d.ellipse((440, 1000, 452, 1012), fill=150)
        else:
            for (a, b, c, e) in ((430, 740, 650, 980), (430, 1020, 650, 1260)):
                d.rectangle((a, b, c, e), outline=74, width=6)
            d.ellipse((640, 1000, 662, 1022), fill=170)
            d.ellipse((534, 790, 546, 802), fill=20)
        d.polygon([(372, 1300), (708, 1300), (740, 1370), (340, 1370)], fill=26)  # capacho
        d.rectangle((722, 760, 818, 810), fill=30, outline=12, width=3)
        d.text((730, 762), "1204", font=fonte("black", 40), fill=214)
        return img

    def _cena_garagem(self):
        w, h = TELA
        img = Image.new("L", (w, h), 22)
        d = ImageDraw.Draw(img)
        d.polygon([(0, h), (w, h), (190, 70), (100, 70)], fill=36)
        d.rectangle((0, 0, w, 70), fill=26)
        for x0 in (40, 230):
            d.rectangle((x0, 20, x0 + 18, 160), fill=60)
            d.text((x0 + 2, 60), "G1" if x0 < 100 else "G2", font=fonte("xb", 10), fill=120)
        for (x0, y0, s) in ((60, 110, 1.0), (170, 96, 0.8)):
            d.rounded_rectangle((x0, y0, x0 + 90 * s, y0 + 40 * s), radius=8, fill=46, outline=10)
            d.polygon([(x0 + 14 * s, y0), (x0 + 26 * s, y0 - 20 * s), (x0 + 66 * s, y0 - 20 * s), (x0 + 80 * s, y0)], fill=56)
            d.ellipse((x0 + 8 * s, y0 + 30 * s, x0 + 26 * s, y0 + 48 * s), fill=10)
            d.ellipse((x0 + 64 * s, y0 + 30 * s, x0 + 82 * s, y0 + 48 * s), fill=10)
        d.rectangle((120, 8, 170, 14), fill=230)
        img.paste(255, (145 - 80, 10 - 40), _ganho(_radial(80, 2, 60), 0.35).crop((0, 20, 160, 140)).resize((160, 120)))
        for k in range(6):
            d.line((100 + k * 18 - 60, h, 140, 70), fill=30)
        return img

    def _cena_hall(self):
        w, h = TELA
        img = Image.new("L", (w, h), 30)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 120, w, h), fill=44)
        for k in range(8):
            d.line((0, 120 + k * k * 1.2, w, 120 + k * k * 1.2), fill=36)
        for r in range(3):  # caixas de correio
            for c in range(5):
                d.rectangle((20 + c * 22, 40 + r * 18, 38 + c * 22, 54 + r * 18), fill=70, outline=18)
        for k in range(7):  # escada
            d.rectangle((170 + k * 14, 130 - k * 14, 288, 144 - k * 14), fill=56 - k * 2, outline=20)
        d.line((170, 100, 270, 10), fill=120, width=2)
        d.ellipse((134, 120, 160, 140), fill=24)
        d.polygon([(140, 124), (130, 96), (147, 110), (152, 90), (156, 120)], fill=52)  # planta
        img.paste(255, (60, -40), _ganho(_radial(90, 2), 0.3))
        return img

    def _cctv(self, L, rotulo, t, lt, beat, estado):
        w, h = self.cw, self.ch
        L = ImageChops.add(L, self.ruido_cc[int(t * 15) % 6])
        if beat.get("sfx") in ("estatica", "susto") and lt < 0.7:
            L = Image.blend(L, self.estatica[int(t * 30) % 3], 0.7 * (1 - lt / 0.7))
        arr = np.asarray(L).reshape(-1)[self.cc_idx].reshape(h, w)
        rasgo = (t % 4.7) < 0.14 or (beat.get("sfx") in ("estatica", "susto") and lt < 0.5)
        if rasgo:
            arr = arr.copy()
            y0 = int((t * 997) % (h - 80))
            arr[y0:y0 + 46] = np.roll(arr[y0:y0 + 46], int(8 + 16 * math.sin(t * 50)), axis=1)
        L = Image.fromarray(np.ascontiguousarray(arr), "L")
        rgb = Image.merge("RGB", [L.point(self.lut[i]) for i in range(3)])
        img = ImageChops.multiply(rgb.resize((W, H), Image.BILINEAR), self.scan)
        fy = int((t * 230) % (H + 300)) - 150
        y0, y1 = max(0, fy), min(H, fy + 110)
        if y1 > y0:
            img.paste(img.crop((0, y0, W, y1)).point(self.lut_faixa), (0, y0))
        self._osd(img, rotulo, t, estado)
        return img

    def _osd(self, img, rotulo, t, estado):
        d = ImageDraw.Draw(img)
        branco = (226, 244, 232)
        sombra = (0, 0, 0)
        m, c = 46, 74
        for (x, y, sx, sy) in ((m, 236, 1, 1), (W - m, 236, -1, 1), (m, H - 56, 1, -1), (W - m, H - 56, -1, -1)):
            d.line((x, y, x + sx * c, y), fill=branco, width=5)
            d.line((x, y, x, y + sy * c), fill=branco, width=5)
        cam, lugar = rotulo
        f1, f2 = fonte("black", 52), fonte("xb", 34)
        wc = d.textlength(cam, font=f1)
        d.rectangle((72, 262, 72 + wc + 28, 328), fill=(0, 0, 0))
        d.text((86, 264), cam, font=f1, fill=branco)
        d.text((72 + wc + 44, 278), lugar, font=f2, fill=branco, stroke_width=3, stroke_fill=sombra)
        seg = int(t) % 60
        d.text((80, 346), f"20/12/2026  {estado.get('relogio', '02:47')}:{seg:02d}", font=f2, fill=branco,
               stroke_width=3, stroke_fill=sombra)
        if int(t * 1.6) % 2 == 0:
            d.ellipse((W - 222, 276, W - 190, 308), fill=(255, 60, 60))
        d.text((W - 176, 266), "REC", font=f1, fill=(255, 84, 84) if int(t * 1.6) % 2 == 0 else (150, 60, 60))
        # canto: canal e sinal (pequeno, fora da legenda)
        f3 = fonte("xb", 26)
        d.text((86, H - 104), "CH" + cam[-1].zfill(2) + "  IR AUTO", font=f3, fill=(150, 200, 165))
        for k in range(4):
            on = k < 3 or int(t * 3) % 2 == 0
            d.rectangle((W - 170 + k * 22, H - 80 - k * 10, W - 156 + k * 22, H - 76), fill=(150, 210, 170) if on else (40, 70, 50))

    def plano_camera(self, t, lt, beat, estado):
        S = 0.5
        cam = beat.get("cam", "portao")
        apagada = _pisca(t * 1.3 + 2.1, estado["bpm"]) < 0.5
        if cam == "portao":
            L = (self.cc_portao_dim if apagada else self.cc_portao).copy()
            # carro passando na rua, atrás dele
            fase = (t + 3.0) % 8.5
            if fase < 2.2:
                p = fase / 2.2
                x = -200 + p * 1500
                d = ImageDraw.Draw(L)
                d.rounded_rectangle(((x - 330) * S, 650 * S, x * S, 736 * S), radius=10, fill=20)
                d.polygon([((x - 280) * S, 652 * S), ((x - 240) * S, 610 * S), ((x - 110) * S, 610 * S), ((x - 60) * S, 652 * S)], fill=18)
                fm = self.farol
                L.paste(255, (int(x * S - 20), int(700 * S - 70)), fm)
                L.paste(255, (int(x * S + 40), int(700 * S - 70)), _ganho(fm, 0.7))
            if beat.get("figura", True):
                hl, ha, pos = self.homem_portao
                L.paste(hl, pos, ha)
            abre = _ease((lt - 0.5) / 5.0) if beat.get("abrindo") else 0.0
            self._grade(L, abre * 660, t)
            if beat.get("abrindo") and lt > 0.3:  # giroflex girando
                ang = t * 7
                k = 0.5 + 0.5 * math.cos(ang)
                L.paste(255, (int(1000 * S - 150), int(650 * S - 150)), _ganho(self.giro, 0.25 + 0.6 * k))
                ImageDraw.Draw(L).ellipse((980 * S, 626 * S, 1020 * S, 672 * S), fill=int(140 + 115 * k))
            rotulo = ("CAM 3", "PORTÃO")
        else:
            homem = beat.get("figura", True)
            base, dim = self.cc_corredor["homem" if homem else "aberta"]
            L = (dim if apagada else base).copy()
            if not apagada and int(t * 7) % 11 == 0:  # lâmpada do meio falhando
                ImageDraw.Draw(L).rectangle((452 * S, 300 * S, 628 * S, 326 * S), fill=70)
            rotulo = ("CAM 7", "12º ANDAR")
        fi = t % 6.3
        if fi < 0.9:  # inseto passando colado na lente
            ix = 80 + fi / 0.9 * 400 + 30 * math.sin(t * 17)
            iy = 300 + 120 * math.sin(fi * 5) + 20 * math.sin(t * 23)
            L.paste(230, (int(ix), int(iy)), _ganho(self.inseto, 0.8))
        return self._cctv(L, rotulo, t, lt, beat, estado)

    # ================================================ GUARITA
    def _prep_guarita(self):
        alb = self._albedo_guarita()
        fluor = (540, 200, 900, 1250, (0.95, 1.05, 1.05), 0.9, 1.2)
        verde = (370, 880, 720, 780, (0.18, 0.75, 0.42), 0.62, 1.5)
        sodio = (900, 640, 560, 980, (1.0, 0.55, 0.18), 0.7, 1.5)
        lit = _iluminar(alb, _luz([fluor, verde, sodio], (0.26, 0.28, 0.29)))
        dim = _iluminar(alb, _luz([verde, sodio, fluor[:5] + (0.08, 1.2)], (0.15, 0.17, 0.18)))
        del alb
        self.bezels = []
        for (x, y) in MONITORES:
            reg = np.asarray(lit.crop((x, y, x + 320, y + 236)).convert("RGBA")).copy()
            m = Image.new("L", (320, 236), 255)
            ImageDraw.Draw(m).rounded_rectangle((16, 14, 304, 198), radius=18, fill=0)
            a = np.asarray(m).copy()
            # vidro: vinheta escura nas bordas e um reflexo diagonal
            yy, xx = np.mgrid[0:236, 0:320]
            dd = np.sqrt(((xx - 160) / 150.0) ** 2 + ((yy - 106) / 96.0) ** 2)
            vid = (np.clip(dd - 0.7, 0, 1) * 300).clip(0, 150)
            faixa = ((xx + yy * 0.8) > 150) & ((xx + yy * 0.8) < 196)
            reg[..., 0][a == 0] = np.where(faixa[a == 0], 255, 0)
            reg[..., 1][a == 0] = np.where(faixa[a == 0], 255, 0)
            reg[..., 2][a == 0] = np.where(faixa[a == 0], 255, 0)
            a = np.where(a == 0, np.where(faixa, 18, vid), a).astype(np.uint8)
            reg[..., 3] = a
            self.bezels.append(Image.fromarray(reg, "RGBA"))
        self.guarita = {}
        for abre in (0, 1):
            fora = self._fora(abre)
            for nome, base in (("lit", lit), ("dim", dim)):
                b = base.copy()
                b.paste(fora if nome == "lit" else fora.point(lambda v: int(v * 0.85)), JANELA[:2])
                self._vidro(b)
                self.guarita[(nome, abre)] = b
        self.brilho_tubo = brilho(300, FRIO, 0.55).resize((900, 220))
        self.brilho_fora = brilho(260, (255, 196, 130), 0.3).resize((560, 900))
        self.varredura = brilho(260, (255, 214, 160), 0.22).resize((520, 1000))

    def _albedo_guarita(self):
        img = Image.new("RGB", (W, H), PAREDE)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 168), fill=(94, 102, 98))
        d.rectangle((0, 160, W, 178), fill=(72, 80, 76))
        _tex(img, (0, 178, W, 1150), 0.05, 1, 4, 4)
        d.ellipse((840, 140, 1120, 300), fill=(106, 120, 108))  # infiltração
        d.ellipse((880, 150, 1100, 260), fill=(98, 112, 100))
        d.line([(130, 180), (146, 228), (138, 262), (164, 300)], fill=(84, 96, 88), width=3)
        d.rectangle((0, 1000, W, 1150), fill=(86, 104, 94))  # barrado pintado
        d.line((0, 1000, W, 1000), fill=(60, 72, 66), width=6)
        # luminária
        d.rectangle((300, 170, 312, 184), fill=(80, 80, 80))
        d.rectangle((768, 170, 780, 184), fill=(80, 80, 80))
        d.rounded_rectangle((250, 182, 830, 248), radius=12, fill=(200, 204, 202), outline=CONTORNO, width=6)
        d.rectangle((268, 196, 812, 232), fill=(60, 64, 64))
        # conduíte até o interfone
        d.line((714, 176, 714, 532, 694, 532), fill=CONTORNO, width=18)
        d.line((714, 176, 714, 532, 694, 532), fill=(156, 160, 156), width=10)
        self._cortica(img, d)
        # relógio de parede (os ponteiros são animados)
        cx, cy, r = 450, 396, 78
        d.ellipse((cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10), fill=(40, 42, 44), outline=CONTORNO, width=6)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(228, 224, 208))
        for k in range(60):
            a = k / 60 * 2 * math.pi
            r0 = r - 16 if k % 5 == 0 else r - 8
            d.line((cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * (r - 3), cy - math.cos(a) * (r - 3)),
                   fill=(30, 30, 30), width=4 if k % 5 == 0 else 2)
        # quadro de chaves e interfone de parede
        d.rounded_rectangle((556, 286, 704, 436), radius=8, fill=(126, 90, 58), outline=CONTORNO, width=6)
        _tex(img, (560, 290, 700, 432), 0.12, 4, 30, 2)
        for hx in (586, 618, 650, 682):
            d.ellipse((hx - 6, 310, hx + 6, 322), fill=(186, 186, 176), outline=CONTORNO, width=2)
        d.rounded_rectangle((578, 456, 694, 606), radius=14, fill=(208, 200, 180), outline=CONTORNO, width=6)
        d.rounded_rectangle((588, 470, 618, 594), radius=12, fill=(186, 178, 160), outline=CONTORNO, width=4)
        for r_ in range(4):
            for c_ in range(3):
                d.rounded_rectangle((632 + c_ * 18, 512 + r_ * 20, 644 + c_ * 18, 524 + r_ * 20), radius=3, fill=(120, 120, 118))
        # janela (a rua entra depois da luz)
        d.rectangle((722, 282, 1058, 1018), fill=(150, 156, 158), outline=CONTORNO, width=8)
        d.rectangle(JANELA, fill=(0, 0, 0))
        d.rectangle((722, 1010, 1058, 1030), fill=(170, 174, 176), outline=CONTORNO, width=5)  # peitoril
        # estante dos monitores
        d.rectangle((24, 624, 708, 1146), fill=(58, 60, 62), outline=CONTORNO, width=6)
        for i, (x, y) in enumerate(MONITORES):
            d.rounded_rectangle((x, y, x + 320, y + 236), radius=16, fill=(50, 52, 54), outline=CONTORNO, width=6)
            d.rounded_rectangle((x + 12, y + 10, x + 308, y + 202), radius=20, fill=(30, 32, 34))
            d.rounded_rectangle((x + 16, y + 14, x + 304, y + 198), radius=18, fill=(0, 0, 0))
            for kx in (250, 280):
                d.ellipse((x + kx - 9, y + 208, x + kx + 9, y + 226), fill=(90, 92, 94), outline=CONTORNO, width=2)
            d.rectangle((x + 30, y + 214, x + 80, y + 220), fill=(80, 82, 84))
        d.polygon([(560, 846), (624, 842), (628, 884), (562, 888)], fill=(236, 214, 100), outline=CONTORNO)  # bilhete colado
        for k in range(3):
            d.line((568, 856 + k * 9, 618, 854 + k * 9), fill=(90, 80, 60), width=2)
        d.rectangle((16, 1126, 716, 1150), fill=(110, 112, 114), outline=CONTORNO, width=4)
        for cx_ in (150, 420, 560):  # cabos pendurados
            d.arc((cx_ - 40, 1110, cx_ + 40, 1200), 0, 180, fill=(22, 22, 24), width=6)
        # mesa
        d.rectangle((0, 1150, W, H), fill=MADEIRA)
        _tex(img, (0, 1150, W, H), 0.11, 3, sx=120, sy=3)
        rr = random.Random(8)
        for k in range(26):
            y0 = 1180 + k * 30 + rr.uniform(-8, 8)
            d.line([(x, y0 + 6 * math.sin(x / 140 + k)) for x in range(0, W + 40, 40)], fill=_tom(MADEIRA, 0.82), width=2)
        d.rectangle((0, 1150, W, 1170), fill=(156, 112, 76))
        d.line((0, 1171, W, 1171), fill=(70, 46, 30), width=4)
        sombra = _tom(MADEIRA, 0.6)
        # rádio
        d.rounded_rectangle((52, 1182, 262, 1286), radius=14, fill=sombra)
        d.rounded_rectangle((40, 1166, 250, 1272), radius=14, fill=(62, 58, 54), outline=CONTORNO, width=6)
        d.line((80, 1166, 120, 1140, 170, 1140, 210, 1166), fill=CONTORNO, width=8)
        for r_ in range(5):
            for c_ in range(6):
                d.ellipse((60 + c_ * 14, 1186 + r_ * 15, 68 + c_ * 14, 1194 + r_ * 15), fill=(26, 24, 22))
        d.rectangle((150, 1182, 238, 1212), fill=(20, 16, 12), outline=CONTORNO, width=3)
        for kx in (172, 216):
            d.ellipse((kx - 15, 1226, kx + 15, 1256), fill=(36, 34, 32), outline=CONTORNO, width=3)
            d.line((kx, 1230, kx, 1240), fill=(160, 160, 160), width=3)
        d.line((236, 1168, 330, 980), fill=CONTORNO, width=8)
        d.line((236, 1168, 330, 980), fill=(176, 178, 180), width=4)
        d.ellipse((324, 972, 338, 986), fill=(176, 178, 180), outline=CONTORNO, width=2)
        # ventilador (base e haste; a hélice gira por cima)
        d.ellipse((866, 1262, 1006, 1304), fill=sombra)
        d.ellipse((870, 1244, 990, 1290), fill=(70, 74, 78), outline=CONTORNO, width=5)
        d.rectangle((920, 1170, 940, 1262), fill=(84, 88, 92), outline=CONTORNO, width=4)
        # caneca de ágata
        d.ellipse((714, 1338, 834, 1376), fill=sombra)
        d.rectangle((726, 1268, 814, 1356), fill=(226, 226, 218), outline=CONTORNO, width=6)
        d.ellipse((726, 1338, 814, 1370), fill=(226, 226, 218), outline=CONTORNO, width=6)
        d.rectangle((732, 1300, 808, 1352), fill=(226, 226, 218))
        d.ellipse((802, 1284, 852, 1338), outline=CONTORNO, width=14)
        d.ellipse((806, 1288, 848, 1334), outline=(226, 226, 218), width=6)
        d.ellipse((726, 1250, 814, 1286), fill=(44, 62, 118), outline=CONTORNO, width=5)
        d.ellipse((736, 1256, 804, 1280), fill=(52, 30, 18))
        d.ellipse((750, 1260, 776, 1268), fill=(110, 76, 50))
        for (sx_, sy_) in ((740, 1300), (790, 1330), (760, 1344)):
            d.ellipse((sx_ - 5, sy_ - 4, sx_ + 5, sy_ + 4), fill=(40, 44, 60))  # esmalte lascado
        # livro de registro aberto
        d.polygon([(188, 1318), (668, 1310), (676, 1572), (196, 1584)], fill=sombra)
        esq = [(170, 1300), (412, 1286), (420, 1548), (180, 1562)]
        dir_ = [(412, 1286), (652, 1294), (658, 1552), (420, 1548)]
        for pg in (esq, dir_):
            d.polygon(pg, fill=(234, 228, 210), outline=CONTORNO, width=5)
        _tex(img, (170, 1286, 660, 1564), 0.04, 6, poli=esq + dir_[1:3])
        d = ImageDraw.Draw(img)
        for pg, seed in ((esq, 1), (dir_, 2)):
            (ax, ay), (bx, by), (cx2, cy2), (dx2, dy2) = pg
            for k in range(1, 12):
                u = k / 12
                d.line((ax + (dx2 - ax) * u, ay + (dy2 - ay) * u, bx + (cx2 - bx) * u, by + (cy2 - by) * u), fill=(170, 180, 200), width=2)
            for u in (0.28, 0.78):
                d.line((ax + (bx - ax) * u, ay + (by - ay) * u, dx2 + (cx2 - dx2) * u, dy2 + (cy2 - dy2) * u), fill=(200, 140, 140), width=2)
            for k in range(1, 9 if seed == 1 else 5):
                u = k / 12 + 0.04
                y = ay + (dy2 - ay) * u
                x0 = ax + (dx2 - ax) * u + 8
                _rabisco(d, x0, y - 6, x0 + 52, (40, 50, 110), seed * 50 + k)
                _rabisco(d, x0 + 70, y - 6, x0 + 150 + (k * 13) % 40, (40, 50, 110), seed * 90 + k)
                _rabisco(d, x0 + 190, y - 6, x0 + 222, (40, 50, 110), seed * 70 + k)
        d.line((412, 1286, 420, 1548), fill=(150, 140, 120), width=6)
        d.line((560, 1500, 696, 1420), fill=CONTORNO, width=20)
        d.line((560, 1500, 696, 1420), fill=(40, 70, 170), width=12)
        d.line((672, 1434, 696, 1420), fill=(220, 220, 220), width=12)
        return img

    def _cortica(self, img, d):
        x0, y0, x1, y1 = 40, 296, 334, 594
        d.rectangle((x0 - 10, y0 - 10, x1 + 10, y1 + 10), fill=(120, 86, 54), outline=CONTORNO, width=6)
        d.rectangle((x0, y0, x1, y1), fill=(178, 134, 86))
        _tex(img, (x0, y0, x1, y1), 0.18, 9)
        papeis = [(112, 392, 118, 150, -4, (234, 230, 216), "ESCALA"), (248, 360, 104, 92, 6, (236, 214, 112), ""),
                  (250, 500, 128, 112, -3, (220, 228, 234), "AVISO"), (110, 534, 100, 80, 8, (228, 196, 196), "RAMAIS")]
        for i, (cx, cy, w, h, ang, cor, titulo) in enumerate(papeis):
            p = Image.new("RGBA", (w, h), cor + (255,))
            pd = ImageDraw.Draw(p)
            pd.rectangle((0, 0, w - 1, h - 1), outline=CONTORNO, width=2)
            y = 10
            if titulo:
                pd.text((10, 6), titulo, font=fonte("black", 16), fill=(40, 40, 50))
                y = 32
            if titulo == "ESCALA":
                for k in range(6):
                    pd.line((8, y + k * 18, w - 8, y + k * 18), fill=(120, 120, 130), width=1)
                pd.line((44, y, 44, y + 90), fill=(120, 120, 130), width=1)
            for k in range(5 if titulo != "ESCALA" else 0):
                _rabisco(pd, 10, y + 6 + k * 14, w - 14 - (k * 17) % 30, (60, 60, 80), i * 20 + k, amp=2, larg=2)
            p = p.rotate(ang, expand=True, resample=Image.BICUBIC)
            img.paste((60, 40, 24), (cx - p.width // 2 + 5, cy - p.height // 2 + 6), p.split()[3].point(lambda v: v // 3))
            img.paste(p, (cx - p.width // 2, cy - p.height // 2), p)
            pc = ((210, 50, 50), (240, 180, 40), (60, 140, 90), (60, 90, 200))[i]
            d.ellipse((cx - 7, cy - h // 2 - 2, cx + 7, cy - h // 2 + 12), fill=pc, outline=CONTORNO, width=2)

    def _fora(self, abre):
        """A rua vista pelo vidro da guarita: poste de sódio, prédios, portão de grades."""
        w, h = JANELA[2] - JANELA[0], JANELA[3] - JANELA[1]
        img = gradiente_vertical(w, h, (12, 12, 20), (52, 34, 24))
        d = ImageDraw.Draw(img)
        r = random.Random(4)
        for (x0, y0, x1, y1, c) in ((0, 150, 120, 392, (22, 20, 26)), (110, 104, 288, 392, (18, 17, 22))):
            d.rectangle((x0, y0, x1, y1), fill=c)
            for yy in range(y0 + 16, y1 - 20, 30):
                for xx in range(x0 + 10, x1 - 16, 26):
                    if r.random() < 0.1:
                        d.rectangle((xx, yy, xx + 12, yy + 14), fill=(226, 170, 90))
        d.line([(0, 90), (144, 118), (288, 96)], fill=(34, 30, 32), width=2)
        d.line([(0, 120), (144, 146), (288, 126)], fill=(34, 30, 32), width=2)
        d.rectangle((206, 58, 216, 420), fill=(30, 26, 26))
        d.line((211, 68, 166, 62), fill=(30, 26, 26), width=6)
        g = brilho(130, SODIO, 0.8)
        img.paste(g, (158 - 130, 70 - 130), g)
        d.polygon([(146, 60), (190, 60), (184, 74), (152, 74)], fill=(255, 220, 160))
        d.rectangle((0, 392, w, 474), fill=(62, 46, 36))
        d.ellipse((40, 392, 300, 480), fill=(98, 66, 42))
        d.rectangle((0, 474, w, 500), fill=(96, 76, 60))
        d.rectangle((0, 610, w, h), fill=(54, 48, 42))
        d.rectangle((0, 296, 34, 640), fill=(46, 46, 44), outline=CONTORNO, width=3)
        x0 = 34 + abre * 170
        d.rectangle((x0, 330, w, 342), fill=(18, 16, 16))
        d.rectangle((x0, 598, w, 612), fill=(18, 16, 16))
        for k in range(12):
            x = x0 + 6 + k * 24
            if x < w:
                d.rectangle((x, 336, x + 7, 604), fill=(16, 14, 14))
                d.polygon([(x - 6, 612), (x + 13, 612), (x + 44, h), (x + 22, h)], fill=(40, 34, 30))
        return img

    def _vidro(self, img):
        x0, y0, x1, y1 = JANELA
        ov = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for (a, b, alfa) in ((40, 80, 26), (110, 130, 18), (190, 260, 22)):
            d.polygon([(a, 0), (b, 0), (b - 260, y1 - y0), (a - 260, y1 - y0)], fill=(230, 240, 255, alfa))
        d.rectangle((0, 0, x1 - x0, y1 - y0), outline=(0, 0, 0, 90), width=10)
        img.paste(ov, (x0, y0), ov)
        d = ImageDraw.Draw(img)
        d.rectangle((886, 300, 896, 1000), fill=(120, 124, 124), outline=CONTORNO, width=3)  # trilho da janela de correr
        d.rectangle(JANELA, outline=CONTORNO, width=4)

    def _monitor(self, img, i, feed, t, rotulo, hora):
        x, y = MONITORES[i]
        tela = ImageChops.add(feed, self.ruido_mon[(int(t * 12) + i) % 4])
        fy = int((t * 70 + i * 47) % (TELA[1] + 40)) - 20
        a, b = max(0, fy), min(TELA[1], fy + 18)
        if b > a:
            tela.paste(tela.crop((0, a, TELA[0], b)).point(self.lut_faixa), (0, a))
        d = ImageDraw.Draw(tela)
        f = fonte("xb", 17)
        d.text((10, 8), rotulo, font=f, fill=(210, 255, 220))
        d.text((TELA[0] - 92, TELA[1] - 26), f"{hora}:{int(t) % 60:02d}", font=f, fill=(170, 230, 190))
        if int(t * 1.6 + i) % 2 == 0:
            d.ellipse((TELA[0] - 26, 10, TELA[0] - 12, 24), fill=(255, 70, 70))
        img.paste(tela, (x + 16, y + 14))
        img.paste(self.bezels[i], (x, y), self.bezels[i])
        d2 = ImageDraw.Draw(img)
        d2.ellipse((x + 18, y + 208, x + 28, y + 218), fill=(90, 255, 150) if int(t * 2 + i) % 3 else (30, 90, 50))

    def plano_guarita(self, t, lt, beat, estado):
        abre = 1 if estado.get("portao", 0) > 0 else 0
        luz = _pisca(t, estado["bpm"])
        img = self.guarita[("lit", abre)].copy() if luz > 0.5 else self.guarita[("dim", abre)].copy()
        d = ImageDraw.Draw(img)
        # tubo fluorescente
        if luz > 0.5:
            img.paste(self.brilho_tubo, (90, 104), self.brilho_tubo)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((276, 202, 804, 226), radius=12, fill=(240, 252, 250))
        else:
            d.rounded_rectangle((276, 202, 804, 226), radius=12, fill=(104, 114, 114))
            d.rectangle((278, 204, 300, 224), fill=(255, 150, 90))
            d.rectangle((780, 204, 802, 224), fill=(255, 150, 90))
        # mariposa batendo na lâmpada
        bate = (t * 1.7) % 1.0 < 0.12
        mx = 540 + 250 * math.sin(t * 1.1) + 40 * math.sin(t * 5.3)
        my = (236 if bate else 272 + 34 * math.sin(t * 2.6) + 16 * math.sin(t * 7.9))
        asa = 12 + 10 * abs(math.sin(t * 38))
        cm = (44, 38, 32)
        d.polygon([(mx, my), (mx - asa * 1.6, my - asa * 0.6), (mx - asa * 1.2, my + asa * 0.7)], fill=cm)
        d.polygon([(mx, my), (mx + asa * 1.6, my - asa * 0.6), (mx + asa * 1.2, my + asa * 0.7)], fill=cm)
        d.ellipse((mx - 4, my - 9, mx + 4, my + 9), fill=(30, 26, 22))
        # carro passando na rua: faróis no vidro e a luz varrendo a parede
        fase = (t + 1.5) % 9.0
        if fase < 1.9:
            p = fase / 1.9
            trilho = img.crop((884, 300, 898, 1000))
            x0, y0 = JANELA[:2]
            cx = x0 - 90 + p * 480
            ov = Image.new("RGBA", (JANELA[2] - x0, JANELA[3] - y0), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            lx = cx - x0
            od.rectangle((lx - 110, 404, lx + 6, 446), fill=(14, 12, 12, 255))
            od.polygon([(lx + 4, 420), (lx + 170, 396), (lx + 170, 458), (lx + 4, 436)], fill=(255, 236, 190, 70))
            od.ellipse((lx - 6, 418, lx + 12, 434), fill=(255, 250, 230, 255))
            crop = img.crop(JANELA).convert("RGBA")
            img.paste(Image.alpha_composite(crop, ov).convert("RGB"), (x0, y0))
            img.paste(trilho, (884, 300))
            k = math.sin(p * math.pi)
            vx = int(760 - p * 900)
            img.paste(self.varredura, (vx - 260, 300), _ganho(self.varredura.split()[3], k))
            d = ImageDraw.Draw(img)
        # monitores
        portao = self.feeds["portao"][abre]
        corr = self.feeds["corredor"][bool(estado.get("porta_1204"))]
        for i, (feed, rot) in enumerate(((portao, "CAM 3"), (corr, "CAM 7"), (self.feeds["garagem"], "CAM 2"), (self.feeds["hall"], "CAM 5"))):
            self._monitor(img, i, feed, t, rot, estado.get("relogio", "02:47"))
        d = ImageDraw.Draw(img)
        # relógio de parede: hora do episódio, ponteiro dos segundos pulando
        try:
            hh, mm = (int(v) for v in estado.get("relogio", "02:47").split(":"))
        except ValueError:
            hh, mm = 2, 47
        ss = int(t) % 60
        cx, cy = 450, 396
        for ang, comp, larg, cor in (((hh % 12 + mm / 60) / 12, 40, 9, (24, 24, 24)), ((mm + ss / 60) / 60, 60, 6, (24, 24, 24)),
                                     (ss / 60, 66, 3, (200, 40, 40))):
            a = ang * 2 * math.pi
            d.line((cx - math.sin(a) * 12, cy + math.cos(a) * 12, cx + math.sin(a) * comp, cy - math.cos(a) * comp), fill=cor, width=larg)
        d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(200, 40, 40))
        # chaves balançando com o vento do ventilador
        metal = (150, 148, 132)
        for k, hx in enumerate((586, 618, 650, 682)):
            if k == 2:
                continue  # gancho vazio
            ang = 0.08 * math.sin(t * 1.4 + k * 1.7) + 0.05 * math.sin(t * 3.1 + k)
            for j, (comp, da, tag) in enumerate(((52, -0.25, None), (60, 0.05, ((170, 120, 40), (60, 110, 80), (150, 60, 60), (70, 80, 140))[k]), (46, 0.3, None))):
                a = ang + da
                x1, y1 = hx + math.sin(a) * comp, 318 + math.cos(a) * comp
                d.line((hx, 320, x1, y1), fill=CONTORNO, width=9)
                d.line((hx, 320, x1, y1), fill=metal, width=5)
                if tag:
                    d.rounded_rectangle((x1 - 9, y1 - 2, x1 + 9, y1 + 28), radius=4, fill=tag, outline=CONTORNO, width=2)
            d.ellipse((hx - 9, 316, hx + 9, 334), outline=metal, width=3)
        # interfone de parede: LED
        tocando = beat.get("sfx") == "interfone"
        on = int(t * 4) % 2 == 0
        cor_led = (255, 60, 50) if tocando and on else ((90, 255, 150) if not tocando else (90, 30, 28))
        if (tocando and on) or not tocando:
            g = self.brilho_led[(255, 60, 50) if tocando else (90, 255, 150)]
            img.paste(g, (668 - 46, 478 - 46), g)
            d = ImageDraw.Draw(img)
        d.ellipse((662, 472, 674, 484), fill=cor_led)
        # rádio: visor âmbar e LED
        d.text((158, 1184), "1040", font=fonte("xb", 22), fill=(255, 150, 40) if int(t * 9) % 13 else (150, 90, 30))
        d.ellipse((222, 1188, 232, 1198), fill=(80, 255, 120) if int(t * 1.3) % 2 else (20, 60, 30))
        self._ventilador(img, t)
        self._vapor(img, t, 770, 1250)
        return img

    def _ventilador(self, img, t):
        tam = 240
        sp = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
        d = ImageDraw.Draw(sp)
        c = tam / 2
        d.ellipse((c - 112, c - 112, c + 112, c + 112), fill=(150, 170, 186, 60))
        giro = t * 13
        for k in range(3):
            a = giro + k * 2 * math.pi / 3
            pts = []
            for j in range(16):
                u = j / 15 * math.pi
                rr = 96 * math.sin(u)
                da = (u - math.pi / 2) * 0.55
                pts.append((c + math.cos(a + da) * (14 + rr), c + math.sin(a + da) * (14 + rr)))
            d.polygon(pts, fill=(130, 156, 178, 150))
        d.ellipse((c - 22, c - 22, c + 22, c + 22), fill=(70, 74, 80, 255), outline=(10, 10, 10, 255), width=4)
        for rr in (44, 80, 112):
            d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=(36, 38, 42, 255), width=5 if rr == 112 else 3)
        for k in range(16):
            a = k / 16 * 2 * math.pi
            d.line((c + math.cos(a) * 24, c + math.sin(a) * 24, c + math.cos(a) * 112, c + math.sin(a) * 112), fill=(36, 38, 42, 255), width=2)
        f = 0.62 + 0.38 * abs(math.cos(t * 0.5))
        sp = sp.resize((max(20, int(tam * f)), tam), Image.BILINEAR)
        img.paste(sp, (int(930 - sp.width / 2), 1110 - tam // 2), sp)

    def _vapor(self, img, t, cx, base, escala=1.0):
        w, h = int(170 * escala), int(230 * escala)
        sp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(sp)
        for k in range(3):
            pts = []
            for j in range(14):
                u = j / 13
                y = h - u * h * 0.95
                x = w / 2 + (k - 1) * 22 * escala + math.sin(t * 1.8 + u * 5 + k * 2) * 22 * escala * (0.3 + u)
                pts.append((x, y))
            for j in range(13):
                a = int(70 * (1 - j / 13) * (0.6 + 0.4 * math.sin(t * 2 + k)))
                d.line((pts[j], pts[j + 1]), fill=(236, 242, 240, max(0, a)), width=int(12 * escala))
        sp = sp.filter(ImageFilter.GaussianBlur(4 * escala))
        img.paste(sp, (int(cx - w / 2), int(base - h)), sp)

    # ================================================ CADERNO
    def _pagina(self, alvo):
        """Folha do caderno de regras: papel com textura, pauta, espiral, letra do Seu Dito e manchas.
        Devolve (RGBA, caixa da regra alvo em coordenadas da folha)."""
        pw, ph = 860, 1260
        pag = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(pag)
        d.rectangle((0, 50, pw, ph), fill=(232, 224, 198, 255))
        rgb = pag.convert("RGB")
        _tex(rgb, (0, 50, pw, ph), 0.035, 31, 2, 2)
        arr = np.asarray(rgb, np.float32).copy()
        yy, xx = np.mgrid[0:ph, 0:pw]
        borda = np.minimum(np.minimum(xx, pw - xx), np.minimum(yy - 50, ph - yy)).astype(np.float32)
        amarelo = np.clip(1 - borda / 90, 0, 1)[..., None] * np.array([0.08, 0.14, 0.3], np.float32)
        arr *= (1 - amarelo)
        pag = Image.fromarray(np.dstack([np.clip(arr, 0, 255).astype(np.uint8), np.asarray(pag)[..., 3]]), "RGBA")
        d = ImageDraw.Draw(pag)
        rr = random.Random(12)
        for _ in range(160):  # fibras
            x, y = rr.uniform(0, pw), rr.uniform(60, ph)
            a = rr.uniform(0, math.pi)
            c = rr.choice(((200, 190, 166, 255), (244, 238, 220, 255)))
            d.line((x, y, x + math.cos(a) * 10, y + math.sin(a) * 10), fill=c, width=1)
        for y in range(230, ph, 74):
            d.line((20, y, pw - 10, y), fill=(150, 176, 206, 255), width=3)
        d.line((112, 60, 112, ph), fill=(216, 120, 120, 255), width=3)
        for x in range(46, pw - 20, 54):  # furos e espiral
            d.ellipse((x - 11, 70, x + 11, 92), fill=(40, 26, 18, 255))
            d.line([(x - 2, 84), (x + 6, 40), (x + 16, 6)], fill=(10, 10, 12, 255), width=14)
            d.line([(x - 2, 84), (x + 6, 40), (x + 16, 6)], fill=(170, 172, 178, 255), width=8)
            d.line([(x + 2, 70), (x + 8, 40)], fill=(230, 232, 236, 255), width=2)
        # título e regras
        _manuscrito(pag, 140, 96, "REGRAS DA PORTARIA", 48, TINTA, 1, 700, 74, fino=False)
        for k, dy in enumerate((0, 9)):
            _rabisco(d, 140, 160 + dy, 640 - k * 60, TINTA + (230,), 77 + k, amp=2, larg=3)
        y = 174
        caixa = None
        for n, txt in REGRAS.items():
            forte = n == alvo
            y0 = y
            y = _manuscrito(pag, 136, y, f"{n}. {txt}", 42, (16, 26, 96) if forte else TINTA, 10 + n, 680, 74, fino=not forte)
            if forte:
                caixa = (126, y0 + 8, 836, y + 64)
                _rabisco(d, 150, y + 66, 640, (16, 26, 96, 240), 91, amp=2, larg=4)
            y += 74
        # regra 5: borrada por água (ainda não pode ser lida)
        borr = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        _manuscrito(borr, 136, y, "5. Se o 1204 chamar, atenda. Faça o que", 42, TINTA, 15, 680, 74)
        borr = borr.filter(ImageFilter.GaussianBlur(5))
        pag.alpha_composite(borr)
        mancha = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        md = ImageDraw.Draw(mancha)
        for (cx, cy, rx, ry) in ((430, y + 50, 330, 90), (300, y + 20, 160, 70), (620, y + 80, 170, 60)):
            md.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(150, 120, 70, 34))
            md.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(130, 96, 50, 70), width=5)
        pag.alpha_composite(mancha.filter(ImageFilter.GaussianBlur(2)))
        y += 2 * 74
        # regra 6 riscada com força
        y6 = y
        _manuscrito(pag, 136, y, "6. Não olhe por muito tempo", 42, TINTA, 16, 680, 74)
        d = ImageDraw.Draw(pag)
        pts = [(130 + k * 22, y6 + 14 + (26 if k % 2 else 0)) for k in range(30)]
        d.line(pts, fill=(14, 20, 80, 255), width=6)
        d.line([(p[0] + 6, p[1] + 8) for p in pts], fill=(14, 20, 80, 255), width=5)
        # assinatura
        _manuscrito(pag, 160, y6 + 150, "— Dito", 46, TINTA, 99, 400, 74)
        # anel de café
        anel = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        ad = ImageDraw.Draw(anel)
        ad.ellipse((560, 880, 790, 1100), outline=(140, 92, 50, 110), width=12)
        ad.arc((572, 896, 800, 1110), 200, 470, fill=(120, 80, 40, 80), width=7)
        ad.ellipse((574, 894, 776, 1086), fill=(160, 110, 60, 26))
        pag.alpha_composite(anel.filter(ImageFilter.GaussianBlur(1.5)))
        d = ImageDraw.Draw(pag)
        # canto rasgado embaixo à direita e orelha embaixo à esquerda
        rr = random.Random(5)
        rasgo = [(pw, 1040)]
        x, yv = pw, 1040
        while x > 480:
            x -= rr.uniform(14, 30)
            yv += rr.uniform(10, 26)
            rasgo.append((x + rr.uniform(-6, 6), min(ph, yv + rr.uniform(-8, 8))))
        rasgo += [(rasgo[-1][0], ph), (pw, ph)]
        d.polygon(rasgo, fill=(0, 0, 0, 0))
        d.line(rasgo[:-2], fill=(250, 246, 234, 255), width=5)
        d.polygon([(0, 1170), (0, ph), (90, ph)], fill=(0, 0, 0, 0))
        d.polygon([(0, 1170), (90, ph), (90, 1170)], fill=(206, 196, 170, 255), outline=(120, 110, 90, 255))
        d.line((0, 1170, 90, ph), fill=(150, 140, 116, 255), width=3)
        return pag, caixa

    def _caderno(self, alvo):
        if alvo in self._caderno_cache:
            return self._caderno_cache[alvo]
        mesa = Image.new("RGB", (W, H), (104, 70, 46))
        _tex(mesa, (0, 0, W, H), 0.13, 21, sx=140, sy=3)
        d = ImageDraw.Draw(mesa)
        rr = random.Random(2)
        for k in range(60):
            y0 = k * 34 + rr.uniform(-10, 10)
            d.line([(x, y0 + 8 * math.sin(x / 160 + k * 0.7)) for x in range(0, W + 40, 40)], fill=(80, 52, 34), width=2)
        # caneca de ágata vista de cima, no canto
        cx, cy = 1000, 260
        d.ellipse((cx - 150, cy - 130, cx + 150, cy + 170), fill=(64, 42, 28))
        d.rounded_rectangle((cx - 250, cy + 30, cx - 120, cy + 84), radius=26, fill=(226, 226, 218), outline=CONTORNO, width=8)
        d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), fill=(226, 226, 218), outline=CONTORNO, width=8)
        d.ellipse((cx - 130, cy - 130, cx + 130, cy + 130), outline=(44, 62, 118), width=12)
        d.ellipse((cx - 116, cy - 116, cx + 116, cy + 116), fill=(46, 28, 18))
        d.ellipse((cx - 70, cy - 80, cx - 10, cy - 50), fill=(96, 66, 44))
        # livro de registro por baixo, à esquerda
        d.polygon([(-40, 200), (300, 160), (330, 520), (-20, 560)], fill=(60, 40, 26))
        d.polygon([(-60, 180), (280, 140), (310, 500), (-40, 540)], fill=(224, 216, 196), outline=CONTORNO, width=6)
        for k in range(1, 9):
            d.line((-50, 180 + k * 42, 290, 140 + k * 42), fill=(170, 180, 200), width=2)
        pag, caixa = self._pagina(alvo)
        ang = 2.2
        rot = pag.rotate(ang, expand=True, resample=Image.BICUBIC)
        centro = (540, 975)
        som = Image.new("L", rot.size, 0)
        som.paste(rot.split()[3].point(lambda v: v // 2), (0, 0))
        mesa.paste((20, 12, 8), (centro[0] - rot.width // 2 + 18, centro[1] - rot.height // 2 + 22), som.filter(ImageFilter.GaussianBlur(10)))
        mesa.paste(rot, (centro[0] - rot.width // 2, centro[1] - rot.height // 2), rot)
        a = math.radians(ang)

        def tela(px, py):
            vx, vy = px - pag.width / 2, py - pag.height / 2
            return (centro[0] + vx * math.cos(a) + vy * math.sin(a), centro[1] - vx * math.sin(a) + vy * math.cos(a))
        x0, y0, x1, y1 = caixa
        alvo_xy = tela((x0 + x1) / 2, (y0 + y1) / 2)
        lit = _iluminar(mesa, _luz([(540, 960, 900, 900, (0.12, 0.1, 0.02), 1.0, 1.0)], (1.04, 1.02, 0.96)))
        on = _iluminar(mesa, _luz([(540, -260, 1000, 1000, (0.12, 0.38, 0.22), 1.0, 1.4)], (0.36, 0.4, 0.42)))
        off = _iluminar(mesa, _luz([(540, -260, 1000, 1000, (0.1, 0.34, 0.2), 1.0, 1.4)], (0.2, 0.22, 0.24)))
        cad = {"lit": lit, "on": on, "off": off, "alvo": alvo_xy, "caixa": (x1 - x0, y1 - y0), "tela": tela,
               "centro_pag": tela((x0 + x1) / 2, (y0 + y1) / 2), "ang": a}
        self._caderno_cache[alvo] = cad
        return cad

    def _mao_caneta(self, img, ponta, t, luz):
        """Mão do POV segurando caneta vermelha; a ponta da caneta fica em `ponta`."""
        d = ImageDraw.Draw(img)
        px, py = ponta
        ux, uy = 0.36, 0.93
        pele = _tom(PELE, luz)
        pele_c = _tom(PELE, luz * 1.12)
        manga = _tom(UNIFORME, max(0.5, luz))

        def P(k, ox=0, oy=0):
            return (px + ux * k + ox, py + uy * k + oy)
        # manga
        d.line((P(300, 60, 30), P(1000, 60, 30)), fill=CONTORNO, width=196)
        d.line((P(300, 60, 30), P(1000, 60, 30)), fill=manga, width=176)
        d.line((P(300, -40, 90), P(300, 160, -30)), fill=_tom(manga, 0.7), width=26)
        # caneta
        d.line((P(0), P(250)), fill=CONTORNO, width=26)
        d.line((P(8), P(250)), fill=CANETA_VERMELHA, width=16)
        d.line((P(0), P(26)), fill=(220, 220, 214), width=10)
        d.line((P(200), P(250)), fill=(120, 20, 26), width=16)
        # palma e dedos
        cx, cy = P(190, 40, 0)
        d.ellipse((cx - 104, cy - 84, cx + 104, cy + 96), fill=pele, outline=CONTORNO, width=8)
        d.ellipse((cx - 60, cy - 40, cx + 50, cy + 40), fill=pele_c)
        for k in range(3):  # dedos dobrados por baixo da caneta
            q = P(120 + k * 30, -62 + k * 4, 30 + k * 14)
            d.ellipse((q[0] - 38, q[1] - 30, q[0] + 38, q[1] + 30), fill=pele, outline=CONTORNO, width=7)
            d.arc((q[0] - 22, q[1] - 18, q[0] + 22, q[1] + 18), 200, 300, fill=pele_c, width=5)
        d.line((P(60, 14, -18), P(170, 30, -26)), fill=CONTORNO, width=48)  # indicador por cima da caneta
        d.line((P(60, 14, -18), P(170, 30, -26)), fill=pele_c, width=34)
        ex, ey = P(58, 14, -18)
        d.ellipse((ex - 12, ey - 10, ex + 10, ey + 8), fill=_tom(PELE, luz * 1.3))

    def plano_caderno(self, t, lt, beat, estado):
        cad = self._caderno(beat.get("regra", 4))
        on = _pisca(t + 0.4, estado["bpm"]) > 0.5
        img = (cad["on"] if on else cad["off"]).copy()
        ax, ay = cad["alvo"]
        assenta = _ease(lt / 1.6)
        sx = ax + (1 - assenta) * (-240 + 90 * math.sin(t * 1.3)) + 16 * math.sin(t * 3.1) + 6 * math.sin(t * 17)
        sy = ay + (1 - assenta) * (-320 + 60 * math.cos(t * 1.1)) + 12 * math.sin(t * 2.3) + 5 * math.sin(t * 13)
        r = self.spot_r
        bx, by = int(sx - r), int(sy - r)
        box = (bx, by, bx + 2 * r, by + 2 * r)
        img.paste(cad["lit"].crop(box), box[:2], self.spot)
        # círculo de caneta vermelha em volta da regra, desenhado aos poucos
        largura, altura = cad["caixa"]
        rx, ry = largura / 2 + 26, altura / 2 + 30
        cx, cy = cad["centro_pag"]
        a = cad["ang"]
        p = _ease((lt - 0.7) / 1.5)

        def no_circulo(th, volta):
            rr = 1 + 0.03 * math.sin(3 * th) + 0.05 * volta
            ex, ey = math.cos(th) * rx * rr, math.sin(th) * ry * rr
            return (cx + ex * math.cos(a) + ey * math.sin(a), cy - ex * math.sin(a) + ey * math.cos(a))
        total = 2 * math.pi * 1.08
        th0 = math.radians(50) - total  # termina embaixo à direita: a mão não cobre a regra
        d = ImageDraw.Draw(img)
        if p > 0:
            n = max(2, int(80 * p))
            pts = [no_circulo(th0 + total * p * k / (n - 1), p * k / (n - 1)) for k in range(n)]
            d.line(pts, fill=CANETA_VERMELHA, width=8, joint="curve")
        inicio = no_circulo(th0, 0)
        if lt < 0.7:
            q = _ease(lt / 0.7)
            ponta = (inicio[0] + (1 - q) * 500, inicio[1] + (1 - q) * 700)
        else:
            ponta = no_circulo(th0 + total * p, p)
        tensao = max(0.0, (estado["bpm"] - 100) / 50)
        ponta = (ponta[0] + math.sin(t * 29) * 3 * tensao, ponta[1] + math.cos(t * 23) * 3 * tensao)
        dist = math.hypot(ponta[0] + 120 - sx, ponta[1] + 200 - sy)
        self._mao_caneta(img, ponta, t, 0.42 + 0.58 * max(0.0, 1 - dist / 620))
        self._vapor(img, t, 1000, 200, escala=1.3)
        fm = (t + 1.0) % 5.5
        if fm < 0.7:  # sombra da mariposa passando entre a lâmpada e o papel
            mx = int(-200 + fm / 0.7 * 1500)
            my = int(1300 - fm / 0.7 * 900 + 40 * math.sin(t * 20))
            img.paste((10, 10, 8), (mx - 90, my - 60), self.sombra_mariposa)
        return img

    # ================================================ INTERFONE
    def _prep_interfone(self):
        alb = Image.new("RGB", (W, H), (80, 88, 84))
        d = ImageDraw.Draw(alb)
        rr = random.Random(7)
        t_ = 150
        for row in range(-1, H // t_ + 1):
            for col in range(-1, W // t_ + 1):
                x0, y0 = col * t_ + 18, row * t_ + 6
                f = rr.uniform(0.93, 1.05)
                d.rectangle((x0 + 4, y0 + 4, x0 + t_ - 4, y0 + t_ - 4), fill=_tom((150, 172, 160), f))
                d.line((x0 + 14, y0 + 40, x0 + 40, y0 + 14), fill=_tom((196, 214, 204), f), width=6)  # brilho do esmalte
        _tex(alb, (0, 0, W, H), 0.03, 17, 3, 3)
        d = ImageDraw.Draw(alb)
        for (x0, y0) in ((18 + 150 * 5, 6 + 150 * 9), (18, 6 + 150 * 2)):
            d.line([(x0 + 10, y0 + 30), (x0 + 60, y0 + 70), (x0 + 80, y0 + 66), (x0 + 140, y0 + 120)], fill=(70, 78, 74), width=3)
        d.polygon([(18 + 150 * 6 + 4, 6 + 150 * 6 + 4), (18 + 150 * 6 + 70, 6 + 150 * 6 + 4), (18 + 150 * 6 + 4, 6 + 150 * 6 + 60)], fill=(96, 98, 94))
        # conduíte entrando por cima do painel
        d.rectangle((560, 0, 600, 304), fill=CONTORNO)
        d.rectangle((566, 0, 594, 304), fill=(170, 174, 170))
        d.rectangle((554, 120, 606, 140), fill=(130, 134, 130), outline=CONTORNO, width=4)
        # suporte do fone
        d.rounded_rectangle((70, 560, 200, 1060), radius=20, fill=(60, 62, 64), outline=CONTORNO, width=8)
        d.rounded_rectangle((96, 580, 176, 610), radius=8, fill=(40, 40, 42))
        # painel de metal escovado
        x0, y0, x1, y1 = PAINEL
        d.rounded_rectangle((x0 + 14, y0 + 18, x1 + 14, y1 + 18), radius=44, fill=(34, 38, 36))
        d.rounded_rectangle(PAINEL, radius=40, fill=(176, 180, 184))
        _tex(alb, PAINEL, 0.07, 23, sx=90, sy=1)
        d = ImageDraw.Draw(alb)
        d.rounded_rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), radius=34, outline=(214, 218, 222), width=5)
        d.line((x0 + 40, y1 - 10, x1 - 40, y1 - 10), fill=(110, 114, 118), width=8)
        d.line((x1 - 10, y0 + 40, x1 - 10, y1 - 40), fill=(120, 124, 128), width=8)
        d.rounded_rectangle(PAINEL, radius=40, outline=CONTORNO, width=12)
        for (sx, sy) in ((x0 + 36, y0 + 36), (x1 - 36, y0 + 36), (x0 + 36, y1 - 36), (x1 - 36, y1 - 36)):
            d.ellipse((sx - 16, sy - 16, sx + 16, sy + 16), fill=(150, 152, 156), outline=CONTORNO, width=4)
            a = rr.uniform(0, math.pi)
            for da in (0, math.pi / 2):
                d.line((sx - math.cos(a + da) * 10, sy - math.sin(a + da) * 10, sx + math.cos(a + da) * 10, sy + math.sin(a + da) * 10),
                       fill=(60, 62, 66), width=4)
            d.arc((sx - 12, sy - 12, sx + 12, sy + 12), 200, 290, fill=(220, 222, 226), width=2)
        f = fonte("xb", 26)
        txt = "CENTRAL DE PORTARIA"
        wt = d.textlength(txt, font=f)
        d.text(((x0 + x1) / 2 - wt / 2 + 1, y0 + 30), txt, font=f, fill=(220, 224, 228))
        d.text(((x0 + x1) / 2 - wt / 2, y0 + 29), txt, font=f, fill=(90, 94, 98))
        for r_ in range(4):  # grade do alto-falante
            for c_ in range(12):
                hx, hy = 330 + c_ * 48, 410 + r_ * 38
                d.ellipse((hx - 11, hy - 11, hx + 11, hy + 11), fill=(36, 38, 40))
                d.arc((hx - 11, hy - 11, hx + 11, hy + 11), 20, 120, fill=(214, 218, 222), width=2)
        d.rounded_rectangle((300, 568, 890, 802), radius=20, fill=(46, 48, 50), outline=CONTORNO, width=8)
        d.line((310, 800, 880, 800), fill=(214, 218, 222), width=3)
        fr = fonte("xb", 22)
        for x, rot in ((400, "LINHA"), (595, "CHAMADA"), (790, "PORTÃO")):
            d.ellipse((x - 20, 822, x + 20, 862), fill=(60, 62, 64), outline=CONTORNO, width=4)
            wr = d.textlength(rot, font=fr)
            d.text((x - wr / 2, 868), rot, font=fr, fill=(70, 74, 78))
        letras = ["", "ABC", "DEF", "GHI", "JKL", "MNO", "PQRS", "TUV", "WXYZ", "", "", ""]
        fk, fl = fonte("black", 44), fonte("xb", 16)
        for i, rot in enumerate(["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"]):
            bx, by = 340 + (i % 3) * 175, 920 + (i // 3) * 92
            d.rounded_rectangle((bx + 4, by + 8, bx + 164, by + 82), radius=18, fill=(70, 72, 74))
            d.rounded_rectangle((bx, by, bx + 160, by + 74), radius=18, fill=(78, 80, 84), outline=CONTORNO, width=5)
            d.line((bx + 20, by + 10, bx + 140, by + 10), fill=(120, 122, 126), width=4)
            wk = d.textlength(rot, font=fk)
            d.text((bx + 60 - wk / 2, by + 8), rot, font=fk, fill=(224, 226, 222))
            if letras[i]:
                d.text((bx + 100, by + 30), letras[i], font=fl, fill=(170, 172, 168))
        for (cx, rot) in ((BOTAO_PORTAO[0], "PORTÃO"), (FALAR[0], "FALAR")):
            d.rounded_rectangle((cx - 122, 1300, cx + 122, 1430), radius=26, fill=(60, 62, 64), outline=CONTORNO, width=6)
            d.rounded_rectangle((cx - 108, 1312, cx + 108, 1416), radius=20, fill=(150, 152, 150), outline=CONTORNO, width=4)
        # impressões digitais e arranhões perto do FALAR
        for k in range(5):
            ex, ey = FALAR[0] + rr.uniform(-60, 60), FALAR[1] + rr.uniform(-40, 30)
            d.ellipse((ex - 14, ey - 18, ex + 14, ey + 18), outline=(130, 134, 132), width=2)
        for k in range(10):
            sx, sy = rr.uniform(x0 + 60, x1 - 60), rr.uniform(y0 + 60, y1 - 60)
            d.line((sx, sy, sx + rr.uniform(-30, 30), sy + rr.uniform(-6, 6)), fill=(200, 204, 208), width=1)
        # fita crepe com etiqueta na lateral
        d.polygon([(x1 - 260, y0 + 84), (x1 - 70, y0 + 70), (x1 - 66, y0 + 114), (x1 - 256, y0 + 128)], fill=(222, 206, 160), outline=(150, 136, 100))
        luz_on = _luz([(540, -150, 1100, 1500, (0.95, 1.05, 1.05), 0.95, 1.15),
                       (1180, 760, 760, 1200, (1.0, 0.55, 0.18), 0.55, 1.5),
                       (595, 690, 420, 330, (0.15, 0.6, 0.3), 0.45, 1.6)], (0.24, 0.26, 0.27))
        luz_off = _luz([(540, -150, 1100, 1500, (0.95, 1.05, 1.05), 0.12, 1.15),
                        (1180, 760, 760, 1200, (1.0, 0.55, 0.18), 0.55, 1.5),
                        (595, 690, 420, 330, (0.15, 0.6, 0.3), 0.45, 1.6)], (0.14, 0.15, 0.16))
        self.if_lit = _iluminar(alb, luz_on)
        self.if_dim = _iluminar(alb, luz_off)
        manuscrito = Image.new("RGBA", (200, 70), (0, 0, 0, 0))
        _manuscrito(manuscrito, 14, 6, "PORTARIA", 30, TINTA, 4, 190, 40)
        mr = manuscrito.rotate(4, expand=True, resample=Image.BICUBIC)
        for im in (self.if_lit, self.if_dim):
            im.paste(mr, (x1 - 250, y0 + 66), mr)
        del alb, luz_on, luz_off
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).rounded_rectangle((12, 12, x1 - x0 - 12, y1 - y0 - 12), radius=34, fill=255)
        self.if_mascara = m
        # fone (cor manual, já iluminado)
        fone = Image.new("RGBA", (150, 520), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fone)
        bege, bege_c, bege_e = (178, 170, 152), (214, 206, 188), (120, 114, 100)
        fd.rounded_rectangle((44, 90, 106, 430), radius=26, fill=bege, outline=CONTORNO, width=7)
        fd.rounded_rectangle((4, 4, 146, 120), radius=40, fill=bege, outline=CONTORNO, width=7)
        fd.rounded_rectangle((4, 400, 146, 516), radius=40, fill=bege, outline=CONTORNO, width=7)
        fd.line((22, 30, 22, 96), fill=bege_c, width=8)
        fd.line((22, 426, 22, 490), fill=bege_c, width=8)
        fd.line((62, 120, 62, 400), fill=bege_c, width=8)
        fd.line((96, 120, 96, 400), fill=bege_e, width=6)
        for k in range(3):
            fd.line((50 + k * 20, 30, 50 + k * 20, 90), fill=bege_e, width=4)
        self.fone = fone
        f = fonte("anton", 118)
        g = Image.new("L", (560, 180), 0)
        ImageDraw.Draw(g).text((280, 90), "APTO 1204", font=f, fill=255, anchor="mm")
        self.lcd_brilho = g.filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, int(v * 1.6)))
        self.lcd_texto = g
        self.brilho_botao = {"v": brilho(150, (90, 255, 150), 0.5), "a": brilho(150, (255, 170, 40), 0.5)}

    def _fio(self, d, p0, p1, p2, n=46):
        pts = []
        for k in range(n + 1):
            u = k / n
            x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0]
            y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]
            pts.append((x, y))
        for k, (x, y) in enumerate(pts):
            d.ellipse((x - 17, y - 10, x + 17, y + 10), outline=CONTORNO, width=7)
        for k, (x, y) in enumerate(pts):
            d.arc((x - 15, y - 8, x + 15, y + 8), 180, 360, fill=(60, 62, 66), width=4)
            d.arc((x - 15, y - 8, x + 15, y + 8), 0, 180, fill=(34, 36, 38), width=4)

    def _mao_dedo(self, img, ponta, luz=1.0):
        """Mão do POV vinda de baixo à direita, indicador esticado."""
        d = ImageDraw.Draw(img)
        px, py = ponta
        ux, uy = 0.45, 0.89
        pele, pele_c = _tom(PELE, luz), _tom(PELE, luz * 1.14)
        manga = _tom(UNIFORME, luz)

        def P(k, ox=0, oy=0):
            return (px + ux * k + ox, py + uy * k + oy)
        d.line((P(300, 30), P(1100, 30)), fill=CONTORNO, width=246)
        d.line((P(300, 30), P(1100, 30)), fill=manga, width=226)
        d.line((P(310, -90, 50), P(310, 150, -70)), fill=_tom(manga, 0.7), width=30)
        cx, cy = P(210, 10)
        d.ellipse((cx - 110, cy - 96, cx + 110, cy + 100), fill=pele, outline=CONTORNO, width=8)
        for k in range(3):  # dedos dobrados
            q = P(150 + k * 26, -70 - k * 4, 40 + k * 10)
            d.ellipse((q[0] - 36, q[1] - 30, q[0] + 36, q[1] + 30), fill=pele, outline=CONTORNO, width=7)
        d.line((P(0), P(150)), fill=CONTORNO, width=60)
        d.line((P(4), P(150)), fill=pele, width=44)
        d.ellipse((px - 30, py - 30, px + 30, py + 30), fill=CONTORNO)
        d.ellipse((px - 22, py - 22, px + 22, py + 22), fill=pele)
        d.ellipse((px - 12, py - 14, px + 12, py + 6), fill=pele_c)  # unha
        d.line((P(80, -12), P(80, 12)), fill=_tom(PELE, luz * 0.75), width=4)
        q = P(190, 90, -40)  # polegar
        d.line((q, P(110, 70, -30)), fill=CONTORNO, width=56)
        d.line((q, P(110, 70, -30)), fill=pele, width=40)
        d.ellipse((cx - 50, cy - 30, cx + 40, cy + 30), fill=pele_c)

    def plano_interfone(self, t, lt, beat, estado):
        tocando = beat.get("sfx") == "interfone"
        falando = beat.get("tipo") == "fala"
        luz = _pisca(t + 0.9, estado["bpm"])
        img = (self.if_lit if luz > 0.5 else self.if_dim).copy()
        toque = tocando and (t % 0.5) < 0.3 and lt < 3.5
        x0, y0, x1, y1 = PAINEL
        if toque:
            dx = int(math.sin(t * 90) * 4)
            box = (x0 - 30, y0 - 30, x1 + 40, y1 + 40)
            img.paste(img.crop(box), (box[0] + dx, box[1]))
        d = ImageDraw.Draw(img)
        # visor LCD
        d.rounded_rectangle((320, 588, 870, 782), radius=10, fill=(12, 36, 20))
        ghost = (22, 56, 32)
        d.text((595, 668), "8888 8888", font=fonte("anton", 118), fill=ghost, anchor="mm")
        mostra = (not tocando) or (int(t * 3) % 3 != 2)
        if mostra:
            img.paste(VERDE, (595 - 280, 668 - 90), self.lcd_brilho)
            img.paste((170, 255, 200), (595 - 280, 668 - 90), self.lcd_texto)
        d = ImageDraw.Draw(img)
        fs = fonte("xb", 24)
        if tocando:
            status = "CHAMANDO" + "." * (int(t * 3) % 4)
        elif falando:
            status = f"EM LINHA  00:{int(lt) % 60:02d}"
        else:
            status = "EM ESPERA"
        d.text((340, 744), status, font=fs, fill=VERDE)
        if falando:
            for k in range(10):
                hh = 4 + 22 * abs(math.sin(t * (9 + k * 1.3) + k)) * abs(math.sin(t * 4.1))
                d.rectangle((700 + k * 15, 770 - hh, 710 + k * 15, 770), fill=VERDE)
        for yy in range(590, 782, 4):
            d.line((322, yy, 868, yy), fill=(6, 24, 12), width=1)
        d.line((330, 596, 520, 596), fill=(90, 130, 100), width=3)  # reflexo no vidro
        # LEDs
        leds = [(400, (90, 255, 150), falando), (595, (255, 60, 50), tocando and int(t * 4) % 2 == 0),
                (790, (255, 170, 40), estado.get("portao", 0) > 0 and int(t * 2.5) % 2 == 0)]
        for x, cor, aceso in leds:
            if aceso:
                g = self.brilho_led[cor]
                img.paste(g, (x - 46, 842 - 46), g)
            ImageDraw.Draw(img).ellipse((x - 13, 829, x + 13, 855), fill=cor if aceso else _tom(cor, 0.3))
        d = ImageDraw.Draw(img)
        # botões grandes: PORTÃO pisca âmbar com o portão abrindo, FALAR acende verde na ligação
        portao_aceso = estado.get("portao", 0) > 0 and int(t * 2.5) % 2 == 0
        for (cx, cy), rot, aceso, chave in ((BOTAO_PORTAO, "PORTÃO", portao_aceso, "a"), (FALAR, "FALAR", falando, "v")):
            if aceso:
                g = self.brilho_botao[chave]
                img.paste(g, (cx - 150, cy - 150), g)
                d = ImageDraw.Draw(img)
            fundo = ((255, 196, 90) if chave == "a" else (150, 250, 180)) if aceso else (150, 152, 150)
            afunda = 4 if (aceso and chave == "v") else 0
            d.rounded_rectangle((cx - 108, 1312 + afunda, cx + 108, 1416), radius=20, fill=fundo, outline=CONTORNO, width=4)
            fb = fonte("black", 34)
            wb = d.textlength(rot, font=fb)
            d.text((cx - wb / 2 + 22, 1346 + afunda), rot, font=fb, fill=(30, 32, 34))
            ix, iy = cx - wb / 2 - 14, 1364 + afunda
            if chave == "a":
                for k in range(4):
                    d.line((ix - 18 + k * 10, iy - 16, ix - 18 + k * 10, iy + 16), fill=(30, 32, 34), width=4)
                d.line((ix - 22, iy - 16, ix + 16, iy - 16), fill=(30, 32, 34), width=4)
            else:
                d.arc((ix - 20, iy - 22, ix + 16, iy + 22), 110, 250, fill=(30, 32, 34), width=8)
        # ondas de som saindo da grade quando ele fala; marcas de vibração quando toca
        if falando:
            for lado, bx in ((-1, 300), (1, 890)):
                for k in range(3):
                    fase = (t * 1.6 + k / 3) % 1.0
                    r_ = 30 + fase * 90
                    cor = _tom((170, 240, 196), 1 - fase)
                    ang0 = 120 if lado < 0 else -60
                    d.arc((bx - r_, 466 - r_, bx + r_, 466 + r_), ang0, ang0 + 120, fill=cor, width=6)
        if toque:
            for (vx, vy, sx_) in ((x0 - 20, y0 + 60, -1), (x1 + 20, y0 + 60, 1), (x0 - 20, y1 - 80, -1), (x1 + 20, y1 - 80, 1)):
                for k in range(3):
                    d.line((vx + sx_ * k * 16, vy - 30 + k * 4, vx + sx_ * k * 16, vy + 30 - k * 4), fill=(236, 240, 238), width=6)
        # reflexo passando pelo metal
        fase = (t % 6.5) / 6.5
        bx = -400 + fase * 1600
        mr = Image.new("L", self.if_mascara.size, 0)
        ImageDraw.Draw(mr).polygon([(bx, 0), (bx + 110, 0), (bx - 190, y1 - y0), (bx - 300, y1 - y0)], fill=34)
        img.paste((255, 255, 255), (x0, y0), ImageChops.multiply(mr, self.if_mascara))
        # fone no gancho (chacoalha quando toca) e fio espiral balançando
        fx, fy = 60, 552
        if toque:
            fx += int(math.sin(t * 70) * 4)
            fy += int(math.cos(t * 55) * 3)
        d = ImageDraw.Draw(img)
        self._fio(d, (fx + 75, fy + 510), (150 + 40 * math.sin(t * 1.2), 1700 + 20 * math.sin(t * 0.9)), (300, 1488))
        img.paste(self.fone, (fx, fy), self.fone)
        # mão do POV
        tensao = max(0.0, (estado["bpm"] - 100) / 50)
        tremor = (math.sin(t * 29) * 4 + math.sin(t * 2.1) * 6) * (0.4 + tensao)
        alvo = FALAR
        if falando:
            ponta = (alvo[0] + tremor * 0.3, alvo[1] + 6)
        elif tocando and beat.get("relogio") is None and estado.get("portao", 0) > 0:
            ponta = (alvo[0] - 40 + tremor, alvo[1] + 70 + math.sin(t * 1.4) * 20 + tremor)  # hesita
        elif tocando:
            q = _ease((lt - 0.6) / 2.2)
            ponta = (1120 - (1120 - alvo[0] - 20) * q + tremor, 2100 - (2100 - alvo[1] - 80) * q + tremor)
        else:
            ponta = None
        if ponta is not None:
            self._mao_dedo(img, ponta, 0.95 if luz > 0.5 else 0.6)
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
