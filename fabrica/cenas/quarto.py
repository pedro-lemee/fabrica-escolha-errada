"""Cenário da série Não Abre: quarto escuro de apartamento, porta com a luz quente do corredor vazando por baixo,
conversa no celular.

Paleta própria (roxo-noite + laranja de corredor + branco frio da tela) para não repetir o ônibus.
A Voz atrás da porta nunca aparece: só a luz embaixo da porta e a maçaneta. Sem sombra de pé (regra da série).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, TEAL, brilho, gradiente_vertical, fonte

ROXO = (22, 15, 36)
CONTORNO = (10, 8, 14)
LUZ = (255, 154, 60)
LUZ_CLARA = (255, 206, 140)
MADEIRA = (64, 45, 80)
PAREDE = (36, 27, 56)
PISO = (34, 24, 42)
TELA = (170, 190, 255)
LUA = (150, 170, 255)
PELE = (184, 128, 94)
MANGA = (58, 62, 86)
CORTINA = (66, 42, 88)
LATAO = (150, 128, 92)
# conversa da noite anterior (só cenário: dá vida ao app e some quando as mensagens novas sobem)
HISTORICO = [{"de": "mae", "texto": "Chegou bem?", "hora": "23:04"},
             {"de": "eu", "texto": "cheguei. vou dormir", "hora": "23:10"},
             {"de": "mae", "texto": "Boa noite, filho. Tranca a porta.", "hora": "23:11"}]


# ------------------------------------------------------------------ auxiliares
def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _rgba(alfa, cor):
    """Array de alfa (0..255, float) -> sprite RGBA de cor única."""
    h, w = alfa.shape
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = cor
    arr[..., 3] = np.clip(alfa, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


_LUTS = [[int(v * k / 20) for v in range(256)] for k in range(21)]


def _colar(img, spr, pos, k=1.0):
    """Cola um sprite RGBA com a opacidade multiplicada por k (0..1)."""
    k = max(0.0, min(1.0, k))
    if k > 0.97:
        img.paste(spr, pos, spr)
    elif k > 0.03:
        img.paste(spr, pos, spr.getchannel("A").point(_LUTS[int(round(k * 20))]))


def _veios(d, caixa, base, rng, n=14, vertical=True, amp=5.0, nos=True):
    """Veios de madeira: linhas onduladas que somem e voltam, mais alguns nós."""
    x0, y0, x1, y1 = caixa
    esc, cla = _tom(base, 0.84), _tom(base, 1.12)
    for _ in range(n):
        cor = esc if rng.random() < 0.7 else cla
        larg = int(rng.integers(2, 5))
        fase, per, a = rng.uniform(0, 6.3), rng.uniform(70, 260), rng.uniform(1.5, amp)
        if vertical:
            c = rng.uniform(x0 + 6, x1 - 6)
            pts = [(min(x1 - 3, max(x0 + 3, c + a * math.sin(v / per + fase))), v) for v in np.arange(y0 + 4, y1 - 3, 10.0)]
        else:
            c = rng.uniform(y0 + 6, y1 - 6)
            pts = [(v, min(y1 - 3, max(y0 + 3, c + a * math.sin(v / per + fase)))) for v in np.arange(x0 + 4, x1 - 3, 10.0)]
        k0, k1 = int(len(pts) * rng.uniform(0, 0.3)), int(len(pts) * rng.uniform(0.7, 1.0))
        if k1 - k0 > 1:
            d.line(pts[k0:k1], fill=cor, width=larg)
    if nos and (x1 - x0) > 80 and (y1 - y0) > 80:
        for _ in range(max(1, n // 12)):
            cx, cy = rng.uniform(x0 + 30, x1 - 30), rng.uniform(y0 + 40, y1 - 40)
            for r in (16, 10, 5):
                if vertical:
                    d.ellipse((cx - r * 0.6, cy - r * 1.7, cx + r * 0.6, cy + r * 1.7), outline=esc, width=2)
                else:
                    d.ellipse((cx - r * 1.7, cy - r * 0.6, cx + r * 1.7, cy + r * 0.6), outline=esc, width=2)


def _painel(d, caixa, base, rng, b=22):
    """Almofada da porta com chanfro: topo e esquerda claros, base e direita escuros."""
    x0, y0, x1, y1 = caixa
    d.polygon([(x0, y0), (x1, y0), (x1 - b, y0 + b), (x0 + b, y0 + b)], fill=_tom(base, 1.18))
    d.polygon([(x0, y0), (x0 + b, y0 + b), (x0 + b, y1 - b), (x0, y1)], fill=_tom(base, 1.06))
    d.polygon([(x0, y1), (x0 + b, y1 - b), (x1 - b, y1 - b), (x1, y1)], fill=_tom(base, 0.66))
    d.polygon([(x1, y0), (x1, y1), (x1 - b, y1 - b), (x1 - b, y0 + b)], fill=_tom(base, 0.76))
    d.rectangle((x0 + b, y0 + b, x1 - b, y1 - b), fill=_tom(base, 0.96))
    _veios(d, (x0 + b + 4, y0 + b + 4, x1 - b - 4, y1 - b - 4), _tom(base, 0.96), rng, n=int((x1 - x0) / 34))
    d.rectangle((x0 + b, y0 + b, x1 - b, y1 - b), outline=_tom(base, 0.62), width=3)
    d.rectangle(caixa, outline=CONTORNO, width=6)


def _papel_parede(d, caixa, base, rng):
    """Papel de parede listrado com losangos miúdos, gasto."""
    x0, y0, x1, y1 = caixa
    d.rectangle(caixa, fill=base)
    fx = _tom(base, 1.07)
    for x in range(x0, x1, 72):
        d.rectangle((x, y0, x + 34, y1), fill=fx)
    mot = _tom(base, 1.2)
    for j, y in enumerate(range(y0 + 40, y1 - 10, 96)):
        for x in range(x0 + (36 if j % 2 else 0) + 17, x1, 72):
            d.polygon([(x, y - 9), (x + 6, y), (x, y + 9), (x - 6, y)], fill=mot)


def _desgaste(img, caixas, rng, cor=(70, 58, 90)):
    """Manchas de tinta gasta e de infiltração (camada translúcida desfocada)."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for (x0, y0, x1, y1, n) in caixas:
        for _ in range(n):
            cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
            rx, ry = rng.uniform(20, 70), rng.uniform(14, 50)
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=cor + (int(rng.uniform(14, 30)),))
    img.alpha_composite(camada.filter(ImageFilter.GaussianBlur(10)))


def _infiltracao(d, cx, cy, esc=1.0):
    """Mancha de infiltração no canto do teto: contornos irregulares concêntricos."""
    for k, (r, cor) in enumerate(((120, (44, 34, 58)), (86, (48, 37, 62)), (52, (52, 40, 66)))):
        pts = []
        for i in range(18):
            a = i / 18 * 2 * math.pi
            rr = r * esc * (0.8 + 0.25 * math.sin(a * 3 + k) + 0.1 * math.cos(a * 5))
            pts.append((cx + math.cos(a) * rr * 1.4, cy + math.sin(a) * rr * 0.7))
        d.polygon(pts, fill=cor)
        d.line(pts + [pts[0]], fill=_tom(cor, 0.8), width=3)


def _piso(d, caixa, vp, base, rng, passo=150):
    """Piso de tacos em perspectiva, com juntas desencontradas e veios."""
    x0, y0, x1, y1 = caixa
    d.rectangle(caixa, fill=base)
    vx, vy = vp

    def x_em(xb, y):
        return vx + (xb - vx) * (y - vy) / (y1 - vy)

    xs = list(range(-2400, 3500, passo))
    linhas = [y0 + (y1 - y0) * f for f in (0.06, 0.16, 0.3, 0.5, 0.76)]
    esc = _tom(base, 0.62)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        d.polygon([(x_em(a, y0), y0), (x_em(b, y0), y0), (b, y1), (a, y1)], fill=_tom(base, 0.9 + 0.16 * rng.random()))
        for k in range(2):  # veio dentro da tábua
            f = rng.uniform(0.25, 0.75)
            d.line((x_em(a + (b - a) * f, y0), y0, a + (b - a) * f, y1), fill=_tom(base, 1.12), width=2)
        for r, yj in enumerate(linhas):
            if (i * 2 + r) % 3 == 0:
                d.line((x_em(a, yj), yj, x_em(b, yj), yj), fill=esc, width=3 + r)
    for xb in xs:
        d.line((x_em(xb, y0), y0, xb, y1), fill=esc, width=3)


def _sprite_rot(spr, ang, piv):
    """Gira um sprite em volta de um pivô (coordenadas dentro do sprite)."""
    return spr.rotate(ang, resample=Image.BICUBIC, center=piv)


# ------------------------------------------------------------------ cenário
class Cenario:
    Y_LEGENDA = {"porta": 1190, "fresta": 560, "macaneta": 1650, "quarto": 1740, "celular": 300}
    BALANCO = 0.45  # câmera na mão, sem o balanço do ônibus
    PLANO_FINAL = "porta"
    MAOS = {"fresta": "baixas"}
    MAOS_CORES = {"pele": (160, 104, 76), "manga": (44, 46, 66)}  # mãos no chão, na penumbra
    COR_POEIRA = (255, 214, 170)
    GRAO = 6.5
    ESTADO_INICIAL = {"chat": [], "relogio": "03:12", "bpm": 90}

    def __init__(self):
        self._plano_atual, self._plano_ant = None, None
        self.brilho_luz = brilho(420, LUZ, 0.55)
        self.brilho_tela = brilho(500, (150, 170, 255), 0.22)
        self.brilho_led = brilho(26, (90, 255, 140), 0.9)
        self.brilho_vermelho = brilho(30, (255, 60, 60), 0.9)
        self._glows = {}
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        alfa = (np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255
        del y, x, dist
        self.vinheta = _rgba(alfa, (0, 0, 0))
        del alfa
        self.farol = self._farol()
        self.hoodie = self._hoodie()
        self._maos_hora = {}
        self.base_porta = self._base_porta()
        self._montar_janela()
        self.base_quarto = self._base_quarto()
        self.base_fresta = self._base_fresta()
        self.base_macaneta = self._base_macaneta()
        self._montar_celular()

    # ------------------------------------------------ som ambiente
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        marrom = np.cumsum(ruido)
        marrom = marrom - np.convolve(marrom, np.ones(6000) / 6000, "same")
        marrom /= (np.abs(marrom).max() + 1e-6)
        geladeira = np.sin(2 * np.pi * 60 * tt) * 0.04 + np.sin(2 * np.pi * 120 * tt) * 0.02
        # rangidos esparsos do prédio
        rangido = np.zeros(n, dtype=np.float32)
        for k in range(int(tt[-1] // 9)):
            i = int((5 + k * 9 + rng.uniform(0, 3)) * 44100)
            m = min(n - i, 22050)
            if m > 0:
                f = 180 + 60 * np.sin(np.arange(m) / 900)
                rangido[i:i + m] = np.sin(2 * np.pi * np.cumsum(f) / 44100) * np.exp(-np.arange(m) / 9000) * 0.05
        return marrom * 0.12 + geladeira + rangido

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        self._plano_ant, self._plano_atual = self._plano_atual, beat.get("plano")
        tela = beat.get("tela")
        if tela and "de" in tela:
            msg = dict(tela, hora=estado.get("relogio", "03:12"), _id=id(tela))
            estado["chat"] = (estado.get("chat", []) + [msg])[-6:]

    # ------------------------------------------------ luz que pisca (comum aos planos)
    def _pisca(self, t, lt, beat, estado):
        """Intensidade da lâmpada do corredor: zumbido leve, quedas raras, mais instável com a tensão."""
        bpm = estado.get("bpm", 90)
        instavel = max(0.0, (bpm - 110) / 40)
        p = 0.92 + 0.06 * math.sin(t * 9) * math.sin(t * 3.3)
        ciclo = (t * 1.0) % 6.1
        if ciclo < 0.09 or 0.18 < ciclo < 0.24:
            p *= 0.55  # a lâmpada falha um instante
        if instavel and (t * 13) % 1 < 0.18 * instavel:
            p *= 0.8
        if beat.get("tipo") == "fala":  # quando a Voz fala, a luz "respira"
            p *= 0.9 + 0.1 * math.sin(lt * 2.6)
        if beat.get("sfx") == "susto" and lt < 0.6:
            p *= 0.25 + 0.75 * (lt / 0.6) * (0.6 + 0.4 * ((lt * 20) % 2 > 1))
        return max(0.0, min(1.0, p))

    def _glow(self, w, h):
        chave = (int(w), int(h))
        if chave not in self._glows:
            self._glows[chave] = self.brilho_luz.resize(chave)
        return self._glows[chave]

    def _faixa_luz(self, img, y, x0, x1, alt, sombra, t, p):
        """Faixa de luz da fresta embaixo da porta, com brilho. sombra=True desenha dois vultos de pé."""
        d = ImageDraw.Draw(img)
        d.rectangle((x0, y, x1, y + alt), fill=_mix((60, 26, 10), LUZ, p))
        d.rectangle((x0, y + alt * 0.35, x1, y + alt * 0.65), fill=_mix((80, 40, 20), LUZ_CLARA, p))
        g = self._glow((x1 - x0) * 1.3, alt * 6 + 200)
        _colar(img, g, (int((x0 + x1) / 2 - g.width / 2), int(y + alt / 2 - g.height / 2)), p)
        if sombra:
            d = ImageDraw.Draw(img)
            meio, larg = (x0 + x1) / 2, (x1 - x0) * 0.13
            for lado in (-1, 1):
                cx = meio + lado * (x1 - x0) * 0.12 + math.sin(t * 1.3 + lado) * 3
                d.rounded_rectangle((cx - larg / 2, y - 2, cx + larg / 2, y + alt + 2), radius=int(alt / 3), fill=(30, 16, 10))

    def _poeira_feixe(self, d, caixa, t, n, seed, cor=(255, 214, 160)):
        x0, y0, x1, y1 = caixa
        rng = np.random.default_rng(seed)
        for _ in range(n):
            px, py, v, f, r = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(4, 20), rng.uniform(0, 6.3), rng.uniform(1.5, 4)
            x = x0 + (px * (x1 - x0) + t * v + math.sin(t * 0.7 + f) * 12) % (x1 - x0)
            y = y0 + (py * (y1 - y0) - t * v * 0.6 + math.cos(t * 0.5 + f) * 10) % (y1 - y0)
            br = 0.5 + 0.5 * math.sin(t * 1.7 + f * 3)
            c = _mix((70, 50, 50), cor, 0.4 + 0.6 * br)
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)

    def _farol(self):
        """Faixa de luz de farol de carro (vem pela janela e varre a parede)."""
        m = Image.new("L", (520, H), 0)
        ImageDraw.Draw(m).polygon([(180, 0), (340, 0), (300, H), (120, H)], fill=62)
        m = m.filter(ImageFilter.GaussianBlur(40))
        spr = Image.new("RGBA", m.size, (210, 220, 255, 0))
        spr.putalpha(m)
        return spr

    def _farol_passando(self, img, t, periodo=8.7, fase=0.0, y=0):
        p = ((t + fase) % periodo) / 2.4
        if p < 1:
            x = int(-520 + p * (W + 520))
            k = math.sin(p * math.pi)
            _colar(img, self.farol, (x, y), k)

    # ================================================================== PORTA (plano aberto)
    def _hoodie(self):
        """Moletom pendurado no gancho da porta (sprite com o gancho no ponto (130, 14))."""
        spr = Image.new("RGBA", (260, 470), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        cor, esc, cla = (86, 40, 62), (64, 28, 46), (110, 56, 82)
        d.polygon([(40, 120), (220, 120), (246, 446), (14, 446)], fill=cor, outline=CONTORNO, width=7)  # corpo
        d.rounded_rectangle((0, 130, 52, 430), radius=24, fill=esc, outline=CONTORNO, width=6)  # mangas caídas
        d.rounded_rectangle((208, 130, 260, 430), radius=24, fill=esc, outline=CONTORNO, width=6)
        d.rectangle((6, 400, 46, 428), fill=_tom(esc, 0.8))
        d.rectangle((214, 400, 254, 428), fill=_tom(esc, 0.8))
        d.ellipse((66, 0, 194, 150), fill=cor, outline=CONTORNO, width=7)  # capuz
        d.ellipse((92, 30, 168, 130), fill=esc)
        d.rounded_rectangle((70, 300, 190, 390), radius=20, fill=esc, outline=CONTORNO, width=5)  # bolso canguru
        for x in (110, 150):  # cordões
            d.line((x, 140, x - 4, 250), fill=(200, 190, 200), width=5)
            d.ellipse((x - 9, 248, x + 3, 262), fill=(200, 190, 200))
        for x in (60, 100, 160, 200):  # dobras
            d.line((x, 170, x + (x - 130) * 0.15, 440), fill=esc, width=4)
        d.line((40, 122, 220, 122), fill=cla, width=4)
        d.rectangle((16, 438, 244, 446), fill=esc)  # barra
        d.ellipse((120, 4, 140, 24), fill=(170, 150, 110), outline=CONTORNO, width=3)  # gancho
        return spr

    def _mao_celular(self, relogio="03:12"):
        """Mão direita do POV segurando o celular, embaixo à direita (já inclinado). Tela de bloqueio com a hora."""
        spr = Image.new("RGBA", (460, 700), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        pele, pe_esc, pe_cla = _mix(PELE, (140, 150, 230), 0.18), _tom(PELE, 0.72), _tom(PELE, 1.12)
        # manga do moletom
        d.rounded_rectangle((150, 520, 420, 760), radius=60, fill=MANGA, outline=CONTORNO, width=8)
        d.rounded_rectangle((150, 520, 420, 566), radius=20, fill=_tom(MANGA, 0.7), outline=CONTORNO, width=6)
        # palma atrás do aparelho
        d.rounded_rectangle((140, 330, 400, 560), radius=90, fill=pele, outline=CONTORNO, width=8)
        # celular: tela de bloqueio (papel de parede roxo, hora grande, nenhuma mensagem ainda)
        d.rounded_rectangle((100, 20, 360, 520), radius=40, fill=(10, 10, 14), outline=(70, 72, 86), width=5)
        tela = gradiente_vertical(232, 472, (40, 44, 90), (70, 40, 90)).convert("RGBA")
        dt = ImageDraw.Draw(tela)
        dt.ellipse((120, 250, 300, 430), fill=(90, 56, 110))
        dt.ellipse((-60, 330, 150, 540), fill=(56, 40, 96))
        f = fonte("black", 62)
        w = dt.textlength(relogio, font=f)
        dt.text(((232 - w) / 2, 70), relogio, font=f, fill=(236, 238, 255))
        dt.rounded_rectangle((90, 448, 142, 454), radius=3, fill=(200, 200, 220))
        m = Image.new("L", tela.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, 231, 471), radius=30, fill=255)
        spr.paste(tela, (114, 34), m)
        d.ellipse((222, 40, 238, 56), fill=(6, 6, 8))
        d.line((150, 40, 340, 470), fill=(120, 126, 170), width=8)  # reflexo no vidro
        # dedos dobrados na borda esquerda e polegar na direita
        for k in range(3):
            fy = 300 + k * 66
            d.rounded_rectangle((70, fy, 140, fy + 58), radius=28, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((80, fy + 12, 104, fy + 40), radius=10, fill=pe_cla)
        d.line((380, 520, 352, 390), fill=CONTORNO, width=74)
        d.ellipse((316, 352, 388, 424), fill=CONTORNO)
        d.line((380, 520, 352, 390), fill=pele, width=58)
        d.ellipse((324, 360, 380, 416), fill=pele)
        d.ellipse((334, 366, 360, 394), fill=pe_cla)
        d.ellipse((200, 470, 330, 540), fill=pe_esc)
        return spr.rotate(14, resample=Image.BICUBIC, expand=True)

    def _base_porta(self):
        rng = np.random.default_rng(21)
        img = gradiente_vertical(W, H, (30, 22, 46), (22, 16, 34)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # teto e sanca
        d.rectangle((0, 0, W, 118), fill=(16, 12, 26))
        d.rectangle((0, 118, W, 152), fill=(46, 36, 68))
        d.line((0, 118, W, 118), fill=CONTORNO, width=4)
        d.line((0, 152, W, 152), fill=CONTORNO, width=6)
        _papel_parede(d, (0, 155, W, 1400), PAREDE, rng)
        _infiltracao(d, 60, 200, 0.9)
        # rodapé
        d.rectangle((0, 1400, W, 1462), fill=(44, 32, 58))
        d.rectangle((0, 1404, W, 1414), fill=(62, 48, 80))
        d.line((0, 1400, W, 1400), fill=CONTORNO, width=5)
        _piso(d, (0, 1462, W, H), (540, 760), PISO, rng)
        d.line((0, 1462, W, 1462), fill=CONTORNO, width=6)
        # batente com moldura
        d.rectangle((150, 200, 930, 1462), fill=(40, 28, 52), outline=CONTORNO, width=10)
        d.rectangle((172, 222, 908, 1462), fill=(54, 40, 68), outline=CONTORNO, width=6)
        _veios(d, (176, 226, 196, 1458), (54, 40, 68), rng, n=3, nos=False)
        _veios(d, (884, 226, 904, 1458), (54, 40, 68), rng, n=3, nos=False)
        d.rectangle((194, 244, 886, 1462), fill=(14, 10, 18))
        # porta
        x0, y0, x1, y1 = 200, 260, 880, 1432
        d.rectangle((x0, y0, x1, y1), fill=MADEIRA)
        _veios(d, (x0, y0, x1, y1), MADEIRA, rng, n=46)
        _painel(d, (258, 330, 760, 830), MADEIRA, rng)
        _painel(d, (258, 900, 760, 1370), _tom(MADEIRA, 0.9), rng)
        d.rectangle((x0, y0, x1, y1), outline=CONTORNO, width=10)
        for hy in (330, 820, 1300):  # dobradiças
            d.rectangle((190, hy, 212, hy + 76), fill=(118, 98, 72), outline=CONTORNO, width=4)
            d.line((201, hy + 8, 201, hy + 68), fill=(84, 68, 50), width=3)
        # espelho e maçaneta
        d.rounded_rectangle((790, 860, 852, 1090), radius=22, fill=LATAO, outline=CONTORNO, width=6)
        d.line((800, 880, 800, 1070), fill=(196, 176, 130), width=4)
        d.ellipse((810, 1030, 832, 1052), fill=(16, 12, 14))
        d.polygon([(815, 1046), (827, 1046), (830, 1072), (812, 1072)], fill=(16, 12, 14))
        d.line((821, 930, 676, 944), fill=CONTORNO, width=40)
        d.line((821, 930, 676, 944), fill=(178, 156, 112), width=26)
        d.line((812, 922, 690, 934), fill=(226, 206, 160), width=5)
        d.ellipse((790, 900, 852, 962), fill=(170, 150, 108), outline=CONTORNO, width=6)
        d.ellipse((808, 918, 834, 944), fill=(120, 100, 74))
        # pôster colado com fita (ilustração de lua e mar, sem marca)
        pos = Image.new("RGBA", (240, 320), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pos)
        dp.rectangle((0, 0, 239, 319), fill=(150, 140, 160), outline=CONTORNO, width=5)
        dp.rectangle((14, 14, 225, 260), fill=(30, 34, 70))
        dp.ellipse((120, 40, 190, 110), fill=(236, 200, 120))
        for k in range(5):
            yy = 170 + k * 18
            dp.line([(14 + i * 10, yy + 6 * math.sin(i * 0.9 + k)) for i in range(22)], fill=(70, 90, 150), width=5)
        dp.rectangle((40, 274, 200, 286), fill=(70, 62, 84))
        dp.rectangle((70, 296, 170, 304), fill=(90, 82, 104))
        for (tx, ty) in ((-10, -6), (200, -6)):
            dp.rectangle((tx + 10, ty + 6, tx + 50, ty + 26), fill=(200, 190, 150, 150))
        pos = pos.rotate(-3, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(pos, (300, 380))
        # parede direita: calendário e interruptor
        d.rectangle((946, 470, 1064, 650), fill=(150, 142, 166), outline=CONTORNO, width=5)
        d.rectangle((946, 470, 1064, 512), fill=(140, 58, 70), outline=CONTORNO, width=5)
        d.text((980, 476), "DEZ", font=fonte("black", 26), fill=(230, 220, 230))
        for i in range(5):
            for j in range(4):
                c = (120, 112, 136) if (i + j * 5) != 19 else (180, 60, 70)
                d.rectangle((956 + i * 21, 524 + j * 30, 970 + i * 21, 544 + j * 30), fill=c)
        d.ellipse((998, 452, 1012, 466), fill=(200, 60, 60), outline=CONTORNO, width=3)
        d.rounded_rectangle((966, 880, 1022, 966), radius=8, fill=(104, 94, 124), outline=CONTORNO, width=5)
        d.rounded_rectangle((980, 896, 1008, 950), radius=6, fill=(84, 76, 102), outline=CONTORNO, width=3)
        d.rectangle((984, 900, 1004, 920), fill=(124, 114, 144))
        # parede esquerda: quadrinho, tomada com carregador
        d.rectangle((24, 480, 128, 640), fill=(70, 56, 52), outline=CONTORNO, width=6)
        d.rectangle((38, 494, 114, 626), fill=(40, 46, 76))
        d.polygon([(38, 626), (60, 560), (82, 600), (100, 570), (114, 626)], fill=(56, 70, 96))
        d.ellipse((88, 506, 106, 524), fill=(200, 180, 130))
        d.rounded_rectangle((40, 1300, 104, 1368), radius=8, fill=(104, 94, 124), outline=CONTORNO, width=5)
        d.rounded_rectangle((56, 1314, 92, 1354), radius=6, fill=(220, 220, 228), outline=CONTORNO, width=4)
        d.line([(74, 1354), (70, 1400), (90, 1440), (150, 1470), (120, 1560), (20, 1640), (-10, 1700)], fill=(200, 200, 210), width=6)
        # tênis perto da porta e camiseta no chão
        for (sx, sy, e) in ((236, 1478, 1.0), (330, 1508, 1.1)):
            d.rounded_rectangle((sx, sy + 30 * e, sx + 150 * e, sy + 66 * e), radius=int(18 * e), fill=(150, 146, 164), outline=CONTORNO, width=5)
            d.chord((sx + 6, sy, sx + 150 * e, sy + 90 * e), 180, 360, fill=(64, 60, 92), outline=CONTORNO, width=5)
            for k in range(3):
                d.line((sx + 50 * e + k * 16, sy + 16 * e, sx + 62 * e + k * 16, sy + 30 * e), fill=(200, 196, 210), width=3)
            d.line((sx + 30, sy + 10 * e, sx + 120 * e, sy + 6 * e), fill=(255, 170, 90), width=3)  # luz da fresta no topo
        cam = [(40, 1720), (110, 1690), (150, 1712), (200, 1700), (290, 1730), (270, 1770), (232, 1760), (240, 1840),
               (70, 1850), (80, 1770), (30, 1772)]
        d.polygon(cam, fill=(58, 80, 92))
        d.line(cam + [cam[0]], fill=CONTORNO, width=6)
        d.arc((120, 1680, 190, 1724), 0, 180, fill=CONTORNO, width=5)  # gola
        for pts in (((100, 1790), (170, 1770), (220, 1800)), ((90, 1830), (180, 1820))):
            d.line(pts, fill=(44, 62, 72), width=5)
        # gancho do moletom
        d.line((690, 340, 690, 366), fill=(150, 130, 94), width=8)
        # ---- luz (camadas translúcidas)
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        for (px0, py0, px1, py1) in ((-40, 330, 150, 560), (170, 380, 360, 610), (-40, 590, 150, 820), (170, 640, 360, 870)):
            dl.polygon([(px0, py0), (px1, py0 + 40), (px1, py1 + 40), (px0, py1)], fill=LUA + (34,))
        luz = luz.filter(ImageFilter.GaussianBlur(5))
        img.alpha_composite(luz)
        # sombra no alto da porta e bounce quente embaixo
        ys = np.arange(H, dtype=np.float32)[:, None]
        a = np.clip((700 - ys) / 440, 0, 1) * 110 * np.ones((1, W))
        a[:200] = 0
        img.alpha_composite(_rgba(a, (6, 4, 12)))
        a2 = np.clip((ys - 1250) / 182, 0, 1) ** 2 * 70 * np.ones((1, W))
        a2[1433:] = 0
        a2[:, :196] = 0
        a2[:, 884:] = 0
        img.alpha_composite(_rgba(a2, LUZ))
        del a, a2
        # luz vazando pela lateral (lado da fechadura) e pelo alto da porta
        d = ImageDraw.Draw(img)
        d.line((883, 262, 883, 1432), fill=(200, 110, 50), width=4)
        d.line((202, 252, 880, 252), fill=(120, 66, 34), width=3)
        lat = _rgba(np.tile(np.clip(1 - np.abs(np.arange(60) - 30) / 30, 0, 1)[None, :] ** 2 * 60, (1170, 1)), LUZ)
        img.alpha_composite(lat, (853, 262))
        # leque de luz no piso (fixo; a faixa pisca por cima)
        hh = H - 1458
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        meia = 340 + 300 * v
        borda = np.clip((meia - np.abs(xx - 540)) / (20 + 90 * v), 0, 1)
        self.leque_porta = _rgba(200 * np.exp(-v * 2.6) * borda, LUZ)
        del yy, xx, v, meia, borda
        # luz do celular na mão (embaixo à direita)
        g = brilho(520, TELA, 0.2)
        img.alpha_composite(g, (W - 700, H - 640))
        return img.convert("RGB")

    def plano_porta(self, t, lt, beat, estado):
        img = self.base_porta.copy()
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.leque_porta, (0, 1458), 0.35 + 0.65 * p)
        self._faixa_luz(img, 1432, 200, 880, 28, beat.get("sombra", False), t, p)
        d = ImageDraw.Draw(img)
        self._poeira_feixe(d, (220, 1300, 860, 1600), t, 22, 11)
        # moletom balançando no gancho (mais forte quando batem)
        bate = beat.get("sfx") == "porta"
        ang = 1.3 * math.sin(t * 0.9) + (7 * math.exp(-lt * 1.6) * math.sin(lt * 9) if bate else 0)
        img.paste(*self._rot_cache(ang))
        # batidas sacodem só a porta
        if bate and lt < 1.0:
            tremor = math.sin(lt * 70) * 7 * math.exp(-((lt * 3.6) % 1) * 3)
            if abs(tremor) > 0.5:
                reg = img.crop((196, 256, 884, 1436))
                img.paste(reg, (196 + int(tremor), 256))
                # pó caindo do batente
                d = ImageDraw.Draw(img)
                rng = np.random.default_rng(int(lt * 3.6))
                for _ in range(14):
                    x = rng.uniform(200, 880)
                    y = 250 + ((lt * 3.6) % 1) * rng.uniform(80, 260)
                    d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(150, 130, 150))
        # LED do carregador e farol passando pela parede
        d = ImageDraw.Draw(img)
        led = 0.5 + 0.5 * math.sin(t * 2.2)
        d.ellipse((69, 1322, 79, 1332), fill=_mix((20, 60, 30), (110, 255, 150), led))
        _colar(img, self.brilho_led, (74 - 26, 1327 - 26), led)
        self._farol_passando(img, t, 8.7, 2.0)
        # celular na mão, respirando junto
        dy = int(math.sin(t * 1.4) * 6 + math.sin(t * 17) * max(0.0, (estado.get("bpm", 90) - 110) / 40) * 3)
        _colar(img, self.brilho_tela, (W - 760, H - 620), 0.75 + 0.1 * math.sin(t * 3))
        hora = estado.get("relogio", "03:12")
        if hora not in self._maos_hora:
            self._maos_hora[hora] = self._mao_celular(hora)
        mc = self._maos_hora[hora]
        img.paste(mc, (W - mc.width + 60, H - mc.height + 140 + dy), mc)
        return img

    def _rot_cache(self, ang):
        """Moletom girado (cache por décimo de grau) -> args de paste."""
        a = round(ang, 1)
        if not hasattr(self, "_rots"):
            self._rots = {}
        if a not in self._rots:
            if len(self._rots) > 200:
                self._rots.clear()
            self._rots[a] = _sprite_rot(self.hoodie, a, (130, 14))
        spr = self._rots[a]
        return spr, (690 - 130, 352 - 14), spr

    # ================================================================== QUARTO (plano aberto do quarto)
    def _montar_janela(self):
        """Peças da janela: céu, nuvens (faixa que se repete), prédios com janelas acesas."""
        jw, jh = 350, 570
        self.jan_caixa = (80, 410)
        ceu = gradiente_vertical(jw, jh, (16, 18, 46), (44, 32, 72)).convert("RGBA")
        d = ImageDraw.Draw(ceu)
        rng = np.random.default_rng(8)
        for _ in range(40):
            x, y = rng.uniform(0, jw), rng.uniform(0, 260)
            r = rng.uniform(0.8, 2.2)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(200, 200, 240))
        ceu.alpha_composite(brilho(90, (220, 220, 255), 0.45), (280 - 90, 80 - 90))
        d.ellipse((258, 58, 302, 102), fill=(232, 228, 206), outline=CONTORNO, width=4)
        d.ellipse((266, 66, 282, 82), fill=(210, 206, 186))
        d.ellipse((284, 82, 294, 92), fill=(210, 206, 186))
        self.jan_ceu = ceu
        per = 700
        nuv = Image.new("RGBA", (per + jw, 300), (0, 0, 0, 0))
        dn = ImageDraw.Draw(nuv)
        for k in range(7):
            cx, cy = rng.uniform(0, per), rng.uniform(40, 240)
            for _ in range(5):
                ox, oy, rx, ry = rng.uniform(-60, 60), rng.uniform(-14, 14), rng.uniform(40, 80), rng.uniform(14, 26)
                for dx in (0, per):
                    dn.ellipse((cx + ox - rx + dx, cy + oy - ry, cx + ox + rx + dx, cy + oy + ry), fill=(66, 56, 96, 150))
        self.jan_nuvens = nuv.filter(ImageFilter.GaussianBlur(4))
        self.jan_per = per
        pr = Image.new("RGBA", (jw, jh), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pr)
        self.janelas_tv = []
        x = -20
        while x < jw:  # fundo
            w = rng.uniform(50, 90)
            topo = rng.uniform(250, 400)
            dp.rectangle((x, topo, x + w, jh), fill=(32, 28, 56))
            if rng.random() < 0.4:
                dp.rectangle((x + w * 0.3, topo - 26, x + w * 0.6, topo), fill=(32, 28, 56))
            x += w + rng.uniform(0, 8)
        self.antena = (220, 222)
        dp.rectangle((190, 250, 260, jh), fill=(32, 28, 56))
        dp.line((220, 250, 220, 222), fill=(32, 28, 56), width=4)
        x = -10
        while x < jw:  # frente, com janelas
            w = rng.uniform(70, 120)
            topo = rng.uniform(340, 470)
            dp.rectangle((x, topo, x + w, jh), fill=(20, 17, 36), outline=(12, 10, 20), width=3)
            if rng.random() < 0.5:  # caixa d'água
                dp.rectangle((x + 14, topo - 30, x + 50, topo), fill=(20, 17, 36))
                dp.ellipse((x + 14, topo - 38, x + 50, topo - 24), fill=(26, 22, 44))
            for yy in np.arange(topo + 16, jh - 10, 30):
                for xx in np.arange(x + 10, x + w - 14, 22):
                    r = rng.random()
                    if r < 0.18:
                        dp.rectangle((xx, yy, xx + 10, yy + 14), fill=(255, 206, 120))
                    elif r < 0.24:
                        dp.rectangle((xx, yy, xx + 10, yy + 14), fill=(130, 150, 210))
                    elif r < 0.26:
                        self.janelas_tv.append((xx, yy))
                    else:
                        dp.rectangle((xx, yy, xx + 10, yy + 14), fill=(28, 24, 46))
            x += w + rng.uniform(2, 10)
        self.jan_predios = pr

    def _janela(self, t):
        jan = self.jan_ceu.copy()
        off = int(t * 7) % self.jan_per
        nuv = self.jan_nuvens.crop((off, 0, off + jan.width, 300))
        jan.alpha_composite(nuv, (0, 30))
        jan.alpha_composite(self.jan_predios)
        d = ImageDraw.Draw(jan)
        if (t % 1.6) < 0.8:  # luz vermelha da antena
            ax, ay = self.antena
            d.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(255, 60, 60))
            jan.alpha_composite(self.brilho_vermelho, (ax - 30, ay - 30))
        for i, (xx, yy) in enumerate(self.janelas_tv):  # televisão ligada em algum apartamento
            k = 0.5 + 0.5 * math.sin(t * (7 + i) + i * 2) * math.sin(t * 2.3 + i)
            d.rectangle((xx, yy, xx + 10, yy + 14), fill=_mix((40, 50, 110), (170, 200, 255), k))
        return jan.convert("RGB")

    def _cortina(self, d, x_fixo, x_borda, y0, y1, t, lado, fase):
        pts = []
        for y in range(y0, y1 + 1, 24):
            k = (y - y0) / (y1 - y0)
            pts.append((x_borda + (6 + 22 * k) * math.sin(t * 1.1 + y / 130 + fase) * lado, y))
        poli = [(x_fixo, y0)] + pts + [(x_fixo, y1)]
        d.polygon(poli, fill=CORTINA)
        for j in (1, 2, 3):  # pregas acompanham o balanço
            f = j / 4
            dobra = [(x_fixo + (px - x_fixo) * f, py) for (px, py) in pts]
            d.line(dobra, fill=_tom(CORTINA, 0.72), width=6)
            d.line([(x + 8, y) for (x, y) in dobra], fill=_tom(CORTINA, 1.15), width=3)
        d.line(pts, fill=(120, 120, 180), width=5)  # luar na borda
        d.line(poli + [poli[0]], fill=CONTORNO, width=6)

    def _base_quarto(self):
        rng = np.random.default_rng(3)
        img = gradiente_vertical(W, H, (16, 12, 28), (10, 8, 18)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # teto, sanca, parede
        d.rectangle((0, 0, W, 252), fill=(18, 13, 30))
        d.rectangle((0, 252, W, 278), fill=(44, 34, 66))
        d.line((0, 252, W, 252), fill=CONTORNO, width=4)
        d.line((0, 278, W, 278), fill=CONTORNO, width=5)
        _papel_parede(d, (0, 280, W, 1150), _tom(PAREDE, 0.92), rng)
        _infiltracao(d, 1000, 300, 0.8)
        # grade do duto de ventilação, alta na parede
        d.rectangle((500, 306, 640, 372), fill=(30, 24, 42), outline=CONTORNO, width=6)
        for k in range(5):
            yy = 318 + k * 11
            d.line((510, yy, 630, yy), fill=(12, 10, 18), width=5)
            d.line((510, yy - 3, 630, yy - 3), fill=(60, 52, 78), width=2)
        for (sx, sy) in ((508, 314), (632, 314), (508, 364), (632, 364)):
            d.ellipse((sx - 3, sy - 3, sx + 3, sy + 3), fill=(90, 84, 110))
        # rodapé e piso
        d.rectangle((0, 1150, W, 1182), fill=(40, 30, 54))
        d.line((0, 1150, W, 1150), fill=CONTORNO, width=4)
        _piso(d, (0, 1182, W, H), (540, 560), (30, 22, 38), rng, passo=120)
        d.line((0, 1182, W, 1182), fill=CONTORNO, width=5)
        # janela: batente, peitoril (o miolo é colado a cada quadro)
        d.rectangle((58, 388, 452, 1002), fill=(52, 40, 70), outline=CONTORNO, width=10)
        d.rectangle((40, 992, 472, 1030), fill=(64, 50, 84), outline=CONTORNO, width=6)
        # vaso com suculenta e caneca no peitoril
        d.polygon([(110, 940), (170, 940), (162, 992), (118, 992)], fill=(140, 70, 50), outline=CONTORNO)
        for k, (ox, h) in enumerate(((-18, 40), (0, 54), (18, 36), (-8, 30), (10, 44))):
            d.ellipse((140 + ox - 12, 940 - h, 140 + ox + 12, 944), fill=(60, 110, 90), outline=CONTORNO, width=3)
        d.rounded_rectangle((360, 946, 410, 992), radius=6, fill=(170, 160, 190), outline=CONTORNO, width=4)
        d.arc((396, 956, 426, 982), 270, 90, fill=CONTORNO, width=6)
        # varão da cortina
        d.line((16, 378, 500, 378), fill=(110, 96, 80), width=10)
        for x in (16, 500):
            d.ellipse((x - 12, 366, x + 12, 390), fill=(130, 114, 92), outline=CONTORNO, width=4)
        # pôster entre a janela e a porta
        pos = Image.new("RGBA", (130, 200), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pos)
        dp.rectangle((0, 0, 129, 199), fill=(120, 110, 140), outline=CONTORNO, width=4)
        dp.rectangle((10, 10, 119, 150), fill=(70, 40, 60))
        dp.ellipse((30, 30, 100, 100), fill=(230, 140, 70))
        dp.polygon([(10, 150), (50, 90), (80, 130), (119, 80), (119, 150)], fill=(40, 26, 46))
        dp.rectangle((24, 164, 106, 174), fill=(60, 52, 72))
        img.alpha_composite(pos.rotate(4, resample=Image.BICUBIC, expand=True), (482, 440))
        # cadeira com roupas
        d.rectangle((486, 760, 610, 1010), fill=(56, 40, 50), outline=CONTORNO, width=7)
        d.rectangle((500, 780, 596, 830), fill=(70, 50, 62))
        d.rectangle((470, 1000, 630, 1040), fill=(64, 46, 58), outline=CONTORNO, width=7)
        for x in (482, 610):
            d.rectangle((x, 1040, x + 14, 1200), fill=(46, 32, 42), outline=CONTORNO, width=4)
        pano = [(474, 776), (622, 768), (630, 880), (606, 868), (596, 930), (570, 900), (548, 940), (520, 896), (494, 920), (480, 860)]
        d.polygon(pano, fill=(54, 66, 100))
        d.line(pano + [pano[0]], fill=CONTORNO, width=6)
        manga = [(480, 840), (510, 846), (500, 1080), (472, 1076)]
        d.polygon(manga, fill=(48, 58, 90))
        d.line(manga + [manga[0]], fill=CONTORNO, width=5)
        for x in (520, 560, 596):
            d.line((x, 790, x - 6, 880), fill=(40, 50, 80), width=4)
        d.line((478, 780, 620, 772), fill=(84, 98, 140), width=4)
        d.polygon([(466, 980), (560, 960), (640, 990), (620, 1030), (480, 1030)], fill=(130, 70, 70), outline=CONTORNO)
        d.line([(500, 990), (600, 985)], fill=(100, 50, 52), width=4)
        # porta do quarto
        x0, y0, x1, y1 = 650, 420, 930, 1172
        d.rectangle((630, 402, 950, 1182), fill=(40, 28, 52), outline=CONTORNO, width=8)
        d.rectangle((x0, y0, x1, y1), fill=MADEIRA)
        _veios(d, (x0, y0, x1, y1), MADEIRA, rng, n=20)
        _painel(d, (682, 470, 898, 760), MADEIRA, rng, b=14)
        _painel(d, (682, 810, 898, 1120), MADEIRA, rng, b=14)
        d.rectangle((x0, y0, x1, y1), outline=CONTORNO, width=8)
        d.rounded_rectangle((880, 800, 906, 900), radius=10, fill=LATAO, outline=CONTORNO, width=4)
        d.line((893, 826, 836, 832), fill=CONTORNO, width=20)
        d.line((893, 826, 836, 832), fill=(178, 156, 112), width=10)
        d.line((932, 424, 932, 1170), fill=(200, 110, 50), width=3)
        lat = _rgba(np.tile(np.clip(1 - np.abs(np.arange(40) - 20) / 20, 0, 1)[None, :] ** 2 * 50, (750, 1)), LUZ)
        img.alpha_composite(lat, (912, 422))
        # mochila pendurada na porta
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((700, 500, 820, 680), radius=34, fill=(46, 84, 84), outline=CONTORNO, width=6)
        d.rounded_rectangle((716, 590, 804, 664), radius=16, fill=(36, 66, 66), outline=CONTORNO, width=4)
        d.line((716, 600, 804, 600), fill=(150, 150, 160), width=3)
        d.arc((730, 470, 790, 530), 180, 360, fill=CONTORNO, width=8)
        # interruptor e tomada com carregador
        d.rounded_rectangle((962, 760, 998, 826), radius=6, fill=(98, 88, 118), outline=CONTORNO, width=4)
        d.rectangle((972, 774, 988, 812), fill=(80, 72, 98))
        d.rounded_rectangle((980, 1090, 1024, 1138), radius=6, fill=(98, 88, 118), outline=CONTORNO, width=4)
        d.rounded_rectangle((988, 1098, 1016, 1128), radius=5, fill=(210, 210, 220), outline=CONTORNO, width=3)
        self.led_quarto = (1002, 1104)
        d.line([(1002, 1128), (1000, 1170), (960, 1220), (930, 1260)], fill=(200, 200, 210), width=5)
        # tapete em perspectiva
        tap = [(250, 1240), (820, 1240), (930, 1420), (150, 1420)]
        d.polygon(tap, fill=(74, 40, 62))
        for k in range(1, 6):
            f = k / 6
            ya = 1240 + 180 * f
            xa = 250 - 100 * f
            xb = 820 + 110 * f
            d.line((xa, ya, xb, ya), fill=(92, 54, 76), width=6)
        d.line(tap + [tap[0]], fill=CONTORNO, width=6)
        for k in range(16):  # franja
            x = 150 + k * 52
            d.line((x, 1420, x - 4, 1440), fill=(150, 120, 120), width=3)
        # luar da janela projetado no piso
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        for (a, b, c, e) in (((90, 1200), (250, 1200), (330, 1310), (140, 1310)), ((270, 1200), (430, 1200), (520, 1310), (350, 1310)),
                             ((150, 1330), (340, 1330), (430, 1440), (200, 1440)), ((360, 1330), (530, 1330), (630, 1440), (450, 1440))):
            dl.polygon([a, b, c, e], fill=LUA + (36,))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(6)))
        # leque de luz do corredor no piso (sprite: a faixa pisca)
        hh = 330
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        meia = 140 + 220 * v
        borda = np.clip((meia - np.abs(xx - 790)) / (14 + 60 * v), 0, 1)
        self.leque_quarto = _rgba(140 * np.exp(-v * 3.0) * borda, LUZ)
        del yy, xx, v, meia, borda
        # tênis no tapete
        d = ImageDraw.Draw(img)
        for (sx, sy) in ((300, 1300), (380, 1320)):
            d.rounded_rectangle((sx, sy + 20, sx + 90, sy + 42), radius=10, fill=(140, 136, 156), outline=CONTORNO, width=4)
            d.chord((sx + 4, sy, sx + 90, sy + 56), 180, 360, fill=(60, 56, 88), outline=CONTORNO, width=4)
        # criado-mudo com abajur, livros, copo, relógio
        d.rectangle((830, 1212, 1090, 1246), fill=(66, 50, 80), outline=CONTORNO, width=7)
        d.rectangle((846, 1246, 1090, 1560), fill=(50, 36, 62), outline=CONTORNO, width=7)
        d.line((846, 1390, 1090, 1390), fill=CONTORNO, width=5)
        for yy in (1310, 1460):
            d.rounded_rectangle((940, yy, 1000, yy + 16), radius=8, fill=(150, 130, 96), outline=CONTORNO, width=3)
        _veios(d, (852, 1250, 1084, 1554), (50, 36, 62), rng, n=8, vertical=False)
        d.polygon([(860, 1212), (930, 1212), (920, 1196), (870, 1196)], fill=(76, 66, 86), outline=CONTORNO)
        d.line((895, 1196, 895, 1110), fill=(90, 80, 100), width=8)
        d.polygon([(850, 1112), (940, 1112), (918, 1030), (872, 1030)], fill=(96, 84, 106), outline=CONTORNO)
        d.line([(850, 1112), (940, 1112), (918, 1030), (872, 1030), (850, 1112)], fill=CONTORNO, width=6)
        for k, (cor, h) in enumerate((((110, 60, 70), 22), ((60, 90, 110), 18), ((150, 130, 90), 20))):
            yb = 1212 - sum((22, 18, 20)[:k + 1])
            d.rectangle((950 - k * 4, yb, 1040 + k * 3, yb + h), fill=cor, outline=CONTORNO, width=3)
        d.rectangle((1046, 1150, 1076, 1212), fill=(120, 130, 170), outline=CONTORNO, width=3)  # copo d'água
        d.rectangle((1049, 1172, 1073, 1209), fill=(80, 100, 160))
        d.line((1052, 1156, 1052, 1205), fill=(200, 210, 240), width=3)
        d.rounded_rectangle((960, 1090, 1052, 1130), radius=8, fill=(20, 16, 22), outline=CONTORNO, width=4)  # despertador
        # cama em primeiro plano (o POV está deitado): edredom com dobras
        cob = [(0, 1560), (120, 1490), (330, 1458), (620, 1450), (860, 1480), (1080, 1540), (1080, H), (0, H)]
        d.polygon(cob, fill=(44, 32, 70))
        for pts in (((60, 1600), (300, 1540), (560, 1560)), ((520, 1520), (760, 1520), (1000, 1600)),
                    ((0, 1720), (260, 1660), (460, 1700), (700, 1660)), ((640, 1760), (900, 1700), (1080, 1720)),
                    ((100, 1860), (380, 1820), (640, 1860))):
            d.line(pts, fill=(34, 24, 56), width=10)
            d.line([(x, y - 7) for (x, y) in pts], fill=(58, 44, 90), width=4)
        d.line(cob[:6], fill=(76, 62, 120), width=6)  # luz do luar na borda
        d.line(cob[:6], fill=CONTORNO, width=4)
        # luz do celular, embaixo
        img.alpha_composite(brilho(520, TELA, 0.18), (W // 2 - 520, H - 560))
        return img.convert("RGB")

    def plano_quarto(self, t, lt, beat, estado):
        img = self.base_quarto.copy()
        img.paste(self._janela(t), self.jan_caixa)
        d = ImageDraw.Draw(img)
        d.line((255, 410, 255, 980), fill=CONTORNO, width=12)
        d.line((80, 690, 430, 690), fill=CONTORNO, width=12)
        d.line((259, 410, 259, 980), fill=(80, 66, 100), width=3)
        self._cortina(d, 20, 136, 384, 1066, t, 1, 0.0)
        self._cortina(d, 494, 384, 384, 1066, t, -1, 1.7)
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.leque_quarto, (0, 1182), 0.35 + 0.65 * p)
        self._faixa_luz(img, 1172, 650, 930, 10, beat.get("sombra", False), t, p)
        d = ImageDraw.Draw(img)
        # despertador com a hora do estado (dois pontos piscando)
        hora = estado.get("relogio", "03:12")
        if int(t * 2) % 2:
            hora = hora.replace(":", " ")
        d.text((968, 1094), hora, font=fonte("black", 28), fill=(235, 60, 60))
        # LED do carregador
        led = 0.5 + 0.5 * math.sin(t * 2.2)
        lx, ly = self.led_quarto
        d.ellipse((lx - 4, ly - 4, lx + 4, ly + 4), fill=_mix((20, 60, 30), (110, 255, 150), led))
        _colar(img, self.brilho_led, (lx - 26, ly - 26), led)
        # farol de carro varrendo o teto e a parede
        self._farol_passando(img, t, 7.3, 1.0, y=-300)
        return img

    # ================================================================== FRESTA (rente ao chão, olhando por baixo)
    def _base_fresta(self):
        rng = np.random.default_rng(11)
        img = gradiente_vertical(W, H, (12, 9, 20), (8, 6, 12)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # base da porta, enorme: travessa inferior e o fim da almofada
        d.rectangle((0, 0, W, 1000), fill=_tom(MADEIRA, 0.85))
        _veios(d, (0, 0, W, 300), _tom(MADEIRA, 0.85), rng, n=10, amp=8)
        _painel(d, (-40, -200, 900, 300), _tom(MADEIRA, 0.8), rng, b=40)
        _veios(d, (0, 310, W, 1000), _tom(MADEIRA, 0.85), rng, n=34, vertical=False, amp=10)
        d.line((0, 1000, W, 1000), fill=CONTORNO, width=10)
        # sombra no alto (atrás da legenda) e luz quente refletida perto do chão
        ys = np.arange(1000, dtype=np.float32)[:, None]
        a = np.clip((760 - ys) / 760, 0, 1) * 95 * np.ones((1, W))
        img.alpha_composite(_rgba(a, (6, 4, 10)))
        a2 = np.clip((ys - 760) / 240, 0, 1) ** 2 * 90 * np.ones((1, W))
        img.alpha_composite(_rgba(a2, LUZ))
        del a, a2
        # piso do quarto, rente ao olho
        d = ImageDraw.Draw(img)
        _piso(d, (0, 1110, W, H), (540, 1000), (28, 20, 34), rng, passo=140)
        d.line((0, 1110, W, 1110), fill=CONTORNO, width=6)
        # cabo do carregador atravessando o chão, com a luz da fresta no contorno
        cabo = [(-20, 1500), (120, 1420), (260, 1400), (360, 1330), (420, 1250), (520, 1200), (600, 1170)]
        d.line(cabo, fill=(14, 10, 18), width=14, joint="curve")
        d.line([(x, y - 4) for (x, y) in cabo], fill=(200, 120, 70), width=3, joint="curve")
        d.rounded_rectangle((590, 1158, 640, 1180), radius=6, fill=(20, 16, 24), outline=(200, 120, 70), width=2)
        # corredor visto pela fresta: faixa pronta, recortada a cada quadro conforme a altura da fresta
        cor = Image.new("RGB", (W, 140), (0, 0, 0))
        dc = ImageDraw.Draw(cor)
        dc.rectangle((0, 0, W, 34), fill=(196, 110, 52))  # parede do outro lado do corredor
        dc.rectangle((0, 34, W, 46), fill=(120, 60, 28))  # rodapé
        dc.rectangle((620, 0, 800, 40), fill=(70, 34, 20))  # porta do banheiro, fechada
        dc.line((620, 41, 800, 41), fill=(150, 170, 220), width=3)  # luz fria embaixo dela
        dc.rectangle((0, 46, W, 140), fill=(214, 124, 60))
        for k in range(1, 5):  # rejunte da cerâmica em perspectiva, discreto
            y = 46 + (k ** 1.7) * 6
            dc.line((0, y, W, y), fill=(196, 110, 52), width=2)
        for xb in range(-1400, 2600, 340):
            dc.line((540 + (xb - 540) * 0.1, 46, xb, 140), fill=(196, 110, 52), width=2)
        piso = Image.new("RGBA", (W, 94), (0, 0, 0, 0))
        a = np.tile(np.linspace(0, 1, 94)[:, None] * 0.35, (1, W))
        piso = _rgba(a * 255, (255, 220, 160))
        cor_rgba = cor.convert("RGBA")
        cor_rgba.alpha_composite(piso, (0, 46))
        cor_rgba.alpha_composite(brilho(160, LUZ_CLARA, 0.7).resize((900, 140)), (60, -10))
        self.corredor = cor_rgba.convert("RGB")
        # leque de luz no piso, vindo da fresta até a câmera
        hh = H - 1100
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        raios = 0.75 + 0.25 * np.sin((xx - 540) / (40 + 400 * v) * 3.0)
        self.leque_fresta = _rgba(190 * np.exp(-v * 2.4) * raios, LUZ)
        del yy, xx, v, raios
        self.nevoa = brilho(300, LUZ, 0.4).resize((1400, 260))
        return img.convert("RGB")

    def plano_fresta(self, t, lt, beat, estado):
        img = self.base_fresta.copy()
        p = self._pisca(t, lt, beat, estado)
        empurra = _ease(lt / 3)
        alt = int(96 + 18 * empurra)
        img.paste(self.corredor.crop((0, 0, W, alt)), (0, 1004))
        if p < 0.97:
            img.paste((0, 0, 0), (0, 1004, W, 1004 + alt), Image.new("L", (W, alt), int((1 - p) * 200)))
        d = ImageDraw.Draw(img)
        if beat.get("sombra", False):
            for lado in (-1, 1):
                cx = 540 + lado * 130 + math.sin(t * 1.3 + lado) * 3
                d.rounded_rectangle((cx - 70, 1004, cx + 70, 1004 + alt), radius=20, fill=(30, 16, 10))
        _colar(img, self.leque_fresta, (0, 1004 + alt), 0.4 + 0.6 * p)
        _colar(img, self.nevoa, (W // 2 - 700, 1004 + alt // 2 - 130), 0.6 * p)
        d = ImageDraw.Draw(img)
        d.line((0, 1004 + alt, W, 1004 + alt), fill=CONTORNO, width=4)
        # tufo de pó tremendo com a corrente de ar da fresta
        tx = 790 + math.sin(t * 5) * 3 + math.sin(t * 1.3) * 6
        ty = 1004 + alt + 22
        for k in range(7):
            a = k / 7 * 2 * math.pi + t * 0.8
            r = 22 + 6 * math.sin(t * 7 + k)
            d.ellipse((tx + math.cos(a) * r * 0.7 - 16, ty + math.sin(a) * r * 0.4 - 12,
                       tx + math.cos(a) * r * 0.7 + 16, ty + math.sin(a) * r * 0.4 + 12), fill=(96, 84, 100))
        d.ellipse((tx - 20, ty - 14, tx + 20, ty + 10), fill=(124, 110, 124))
        self._poeira_feixe(d, (0, 900, W, 1420), t, 34, 5)
        return img

    # ================================================================== MAÇANETA (close)
    def _base_macaneta(self):
        rng = np.random.default_rng(31)
        img = Image.new("RGBA", (W, H), MADEIRA + (255,))
        d = ImageDraw.Draw(img)
        _veios(d, (0, 0, 880, H), MADEIRA, rng, n=40, amp=9)
        # canto das almofadas à esquerda
        _painel(d, (-200, -100, 230, 520), _tom(MADEIRA, 0.92), rng, b=34)
        _painel(d, (-200, 640, 230, 2100), _tom(MADEIRA, 0.92), rng, b=34)
        # espessura da porta, fresta com luz e batente
        d.rectangle((872, 0, 900, H), fill=_tom(MADEIRA, 0.7))
        d.line((872, 0, 872, H), fill=CONTORNO, width=8)
        d.rectangle((916, 0, W, H), fill=(40, 28, 52))
        d.rectangle((960, 0, 1010, H), fill=(48, 34, 62))
        d.line((960, 0, 960, H), fill=CONTORNO, width=4)
        d.line((1010, 0, 1010, H), fill=CONTORNO, width=4)
        d.line((916, 0, 916, H), fill=CONTORNO, width=6)
        # sombra do espelho projetada na porta
        som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(som).rounded_rectangle((540, 586, 784, 1350), radius=44, fill=(8, 4, 12, 130))
        img.alpha_composite(som.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(img)
        # espelho (placa) com chanfro, parafusos e buraco da chave
        d.rounded_rectangle((520, 560, 760, 1320), radius=40, fill=LATAO, outline=CONTORNO, width=12)
        d.rounded_rectangle((538, 578, 742, 1302), radius=32, fill=(140, 118, 84))
        d.line((548, 610, 548, 1270), fill=(206, 186, 140), width=8)
        d.line((734, 610, 734, 1270), fill=(104, 86, 60), width=8)
        for sy in (620, 1260):
            d.ellipse((622, sy - 18, 658, sy + 18), fill=(176, 156, 116), outline=CONTORNO, width=5)
            d.line((628, sy - 6, 652, sy + 6), fill=(80, 64, 44), width=5)
        d.ellipse((610, 1130, 670, 1190), fill=(20, 16, 18), outline=CONTORNO, width=4)
        d.polygon([(624, 1170), (656, 1170), (664, 1240), (616, 1240)], fill=(20, 16, 18))
        d.arc((606, 1126, 674, 1194), 200, 300, fill=(206, 186, 140), width=4)
        # roseta
        d.ellipse((546, 746, 734, 934), fill=(160, 138, 100), outline=CONTORNO, width=10)
        d.ellipse((574, 774, 706, 906), fill=(176, 154, 112), outline=(110, 92, 66), width=4)
        d.arc((560, 760, 720, 920), 150, 260, fill=(220, 200, 152), width=6)
        # luz azul do celular vindo de baixo à esquerda
        img.alpha_composite(brilho(700, TELA, 0.16), (-500, H - 900))
        # brilho quente da fresta lateral (fixo; a fresta pisca por cima)
        xs = np.arange(W, dtype=np.float32)[None, :]
        a = np.exp(-np.abs(xs - 908) / 70) * 120 * np.ones((H, 1), dtype=np.float32)
        self.glow_lateral = _rgba(a[:, 600:], LUZ)
        del a
        return img.convert("RGB")

    def plano_macaneta(self, t, lt, beat, estado):
        img = self.base_macaneta.copy()
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.glow_lateral, (600, 0), 0.4 + 0.6 * p)
        d = ImageDraw.Draw(img)
        d.rectangle((900, 0, 916, H), fill=_mix((70, 30, 10), LUZ, p))
        d.rectangle((905, 0, 911, H), fill=_mix((80, 40, 20), LUZ_CLARA, p))
        self._poeira_feixe(d, (840, 0, 1000, H), t, 18, 23)
        # gira devagar, com trancos
        ang = 0.62 * _ease((lt - 0.4) / 3.2) + 0.03 * math.sin(lt * 30) * (lt > 0.4) * (lt < 3.8)
        cx, cy, comp, esp = 640, 840, 380, 60
        x2, y2 = cx - comp * math.cos(ang), cy + comp * math.sin(ang)
        # sombra projetada da alavanca
        d.line((cx + 22, cy + 30, x2 + 22, y2 + 30), fill=(30, 20, 38), width=esp)
        d.ellipse((x2 + 22 - esp / 2, y2 + 30 - esp / 2, x2 + 22 + esp / 2, y2 + 30 + esp / 2), fill=(30, 20, 38))
        # alavanca: contorno, corpo, brilho quente no topo e escuro embaixo
        d.line((cx, cy, x2, y2), fill=CONTORNO, width=esp + 24)
        d.ellipse((x2 - esp / 2 - 12, y2 - esp / 2 - 12, x2 + esp / 2 + 12, y2 + esp / 2 + 12), fill=CONTORNO)
        d.line((cx, cy, x2, y2), fill=(180, 158, 114), width=esp)
        d.ellipse((x2 - esp / 2, y2 - esp / 2, x2 + esp / 2, y2 + esp / 2), fill=(180, 158, 114))
        nx, ny = -math.sin(ang), -math.cos(ang)  # normal "para cima" da alavanca
        d.line((cx + nx * 18, cy + ny * 18, x2 + nx * 18, y2 + ny * 18), fill=(236, 214, 164), width=10)
        d.line((cx - nx * 20, cy - ny * 20, x2 - nx * 20, y2 - ny * 20), fill=(120, 100, 70), width=10)
        # reflexo que corre pela alavanca
        g = (t * 0.5) % 1.0
        gx, gy = cx + (x2 - cx) * g, cy + (y2 - cy) * g
        d.ellipse((gx + nx * 16 - 10, gy + ny * 16 - 6, gx + nx * 16 + 10, gy + ny * 16 + 6), fill=(255, 244, 210))
        d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=(176, 154, 112), outline=CONTORNO, width=10)
        d.ellipse((cx - 36, cy - 36, cx + 36, cy + 36), fill=(130, 110, 80))
        d.arc((cx - 60, cy - 60, cx + 60, cy + 60), 190, 260, fill=(236, 214, 164), width=6)
        # linhas de movimento enquanto gira
        vel = abs(0.62 * (_ease((lt - 0.38) / 3.2) - _ease((lt - 0.42) / 3.2)) / 0.04)
        if vel > 0.05:
            for k in range(3):
                r = comp + 40 + k * 26
                a0 = math.degrees(ang) - 14 - k * 4
                d.arc((cx - r, cy - r, cx + r, cy + r), 180 - math.degrees(ang) - 2, 180 - a0 + 10,
                      fill=(230, 220, 200), width=5)
        # clique: tracinhos de impacto em volta da roseta
        if beat.get("sfx") == "clique" and lt < 0.35:
            k = 1 - lt / 0.35
            for i in range(7):
                a = i / 7 * 2 * math.pi + 0.3
                r0, r1 = 110 + (1 - k) * 30, 150 + (1 - k) * 50
                d.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1),
                       fill=(255, 236, 200), width=7)
        return img

    # ================================================================== CELULAR (tela do app "Conversa")
    def _montar_celular(self):
        self.cel_x, self.cel_y = 122, 412  # canto do aparelho
        cw, ch = 836, 1560
        self.cel_tela = (18, 18, 818, ch)  # tela dentro do sprite
        spr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch + 80), radius=78, fill=(8, 8, 11), outline=(74, 76, 90), width=5)
        d.rounded_rectangle((-2, 260, 4, 380), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((cw - 5, 300, cw + 2, 400), radius=3, fill=(60, 62, 74))
        sx, sy = 18, 18
        d.rounded_rectangle((sx, sy, cw - 18, ch + 60), radius=62, fill=(16, 15, 24))
        # fundo do chat com desenhinhos discretos
        rng = np.random.default_rng(4)
        cor_d = (25, 24, 36)
        for gy in range(sy + 230, ch, 104):
            for gx in range(sx + 30, cw - 40, 104):
                x, y = gx + rng.uniform(-14, 14), gy + rng.uniform(-14, 14)
                tipo = rng.integers(0, 4)
                if tipo == 0:
                    d.ellipse((x, y, x + 22, y + 22), outline=cor_d, width=3)
                elif tipo == 1:
                    d.polygon([(x + 11, y), (x + 14, y + 8), (x + 22, y + 10), (x + 14, y + 13), (x + 11, y + 22),
                               (x + 8, y + 13), (x, y + 10), (x + 8, y + 8)], outline=cor_d)
                elif tipo == 2:
                    d.arc((x, y, x + 24, y + 24), 60, 300, fill=cor_d, width=3)
                else:
                    d.line((x, y + 20, x + 10, y + 4, x + 20, y + 20), fill=cor_d, width=3)
        # cabeçalho
        d.rounded_rectangle((sx, sy, cw - 18, sy + 214), radius=62, fill=(28, 26, 40))
        d.rectangle((sx, sy + 80, cw - 18, sy + 214), fill=(28, 26, 40))
        d.line((sx, sy + 214, cw - 18, sy + 214), fill=(40, 38, 54), width=2)
        d.ellipse((sx + 386, sy + 18, sx + 414, sy + 46), fill=(4, 4, 6))  # câmera frontal
        # sinal, wi-fi e bateria fraca
        for k in range(4):
            h = 8 + k * 6
            d.rectangle((sx + 610 + k * 12, sy + 48 - h, sx + 618 + k * 12, sy + 48), fill=BRANCO if k < 2 else (90, 90, 100))
        for k, r in enumerate((24, 16, 8)):
            d.pieslice((sx + 686 - r, sy + 50 - r, sx + 686 + r, sy + 50 + r), 225, 315, fill=BRANCO if k else (120, 120, 130))
            if k < 2:
                r2 = r - 4
                d.pieslice((sx + 686 - r2, sy + 50 - r2, sx + 686 + r2, sy + 50 + r2), 225, 315, fill=(28, 26, 40))
        d.rounded_rectangle((sx + 722, sy + 26, sx + 770, sy + 48), radius=5, outline=BRANCO, width=3)
        d.rectangle((sx + 771, sy + 32, sx + 775, sy + 42), fill=BRANCO)
        d.rectangle((sx + 726, sy + 30, sx + 734, sy + 44), fill=(232, 72, 85))
        # seta de voltar, avatar (flor, sem rosto), nome
        d.line((sx + 52, sy + 116, sx + 34, sy + 136, sx + 52, sy + 156), fill=BRANCO, width=6, joint="curve")
        ax, ay = sx + 120, sy + 136
        d.ellipse((ax - 48, ay - 48, ax + 48, ay + 48), fill=(214, 128, 160))
        for k in range(6):
            a = k / 6 * 2 * math.pi
            px, py = ax + math.cos(a) * 20, ay + math.sin(a) * 20
            d.ellipse((px - 14, py - 14, px + 14, py + 14), fill=(250, 236, 240))
        d.ellipse((ax - 11, ay - 11, ax + 11, ay + 11), fill=(250, 196, 80))
        d.text((sx + 186, sy + 92), "Mãe", font=fonte("black", 46), fill=BRANCO)
        # ícones: vídeo, ligar, menu
        d.rounded_rectangle((sx + 590, sy + 122, sx + 634, sy + 152), radius=7, fill=BRANCO)
        d.polygon([(sx + 636, sy + 137), (sx + 656, sy + 124), (sx + 656, sy + 150)], fill=BRANCO)
        d.arc((sx + 676, sy + 112, sx + 724, sy + 160), 100, 260, fill=BRANCO, width=10)
        for k in range(3):
            d.ellipse((sx + 752, sy + 118 + k * 14, sx + 762, sy + 128 + k * 14), fill=BRANCO)
        # barra de digitar
        iy = sy + 1290
        self.cel_input = iy
        d.rectangle((sx, iy - 26, cw - 18, ch + 60), fill=(20, 19, 30))
        d.rounded_rectangle((sx + 24, iy, sx + 660, iy + 92), radius=46, fill=(38, 36, 52))
        d.ellipse((sx + 48, iy + 24, sx + 92, iy + 68), outline=CINZA, width=4)
        d.ellipse((sx + 60, iy + 38, sx + 66, iy + 44), fill=CINZA)
        d.ellipse((sx + 74, iy + 38, sx + 80, iy + 44), fill=CINZA)
        d.arc((sx + 58, iy + 40, sx + 82, iy + 60), 20, 160, fill=CINZA, width=3)
        d.line((sx + 560, iy + 30, sx + 580, iy + 62), fill=CINZA, width=5)  # clipe
        d.rounded_rectangle((sx + 598, iy + 32, sx + 638, iy + 62), radius=6, outline=CINZA, width=4)  # câmera
        d.ellipse((sx + 610, iy + 39, sx + 626, iy + 55), outline=CINZA, width=3)
        self.cel = spr
        self.cel_topo = spr.crop((0, 0, cw, sy + 216))
        self.cel_base = spr.crop((0, iy - 26, cw, ch))
        # reflexo diagonal no vidro
        m = Image.new("L", (360, 1700), 0)
        ImageDraw.Draw(m).polygon([(120, 0), (240, 0), (240, 1700), (120, 1700)], fill=20)
        m = m.filter(ImageFilter.GaussianBlur(30)).rotate(-24, expand=False)
        self.reflexo = Image.new("RGBA", m.size, (255, 255, 255, 0))
        self.reflexo.putalpha(m)
        # fundo: o quarto desfocado e escurecido
        estado_f = {"relogio": "03:12", "bpm": 90}
        fundo = self.plano_quarto(0.0, 5.0, {}, estado_f).filter(ImageFilter.GaussianBlur(16))
        self.fundo_celular = Image.blend(fundo, Image.new("RGB", fundo.size, (6, 4, 12)), 0.4)
        self.halo_tela = brilho(560, TELA, 0.24).resize((1300, 1700))
        self.glow_porta_desf = brilho(200, LUZ, 0.5).resize((520, 160))

    def _maos_celular(self, d, ox, oy, t, fundo):
        """Mãos segurando o celular: palmas atrás (fundo=True) ou dedos por cima (fundo=False)."""
        pele = _mix(PELE, (150, 160, 240), 0.22)
        cla = _tom(pele, 1.12)
        if fundo:
            d.polygon([(-20 + ox, H + 40), (-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=MANGA, outline=CONTORNO)
            d.line([(-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((60 + ox, 1560 + oy, 200 + ox, 1830 + oy), fill=_tom(pele, 0.85), outline=CONTORNO, width=8)
            d.polygon([(W + 20 + ox, H + 40), (W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=MANGA)
            d.line([(W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((870 + ox, 1480 + oy, 1060 + ox, 1800 + oy), fill=pele, outline=CONTORNO, width=8)
            return
        # polegar esquerdo sobre a borda
        d.line((100 + ox, 1800 + oy, 150 + ox, 1660 + oy), fill=CONTORNO, width=70)
        d.ellipse((115 + ox, 1625 + oy, 185 + ox, 1695 + oy), fill=CONTORNO)
        d.line((100 + ox, 1800 + oy, 150 + ox, 1660 + oy), fill=pele, width=54)
        d.ellipse((123 + ox, 1633 + oy, 177 + ox, 1687 + oy), fill=pele)
        d.ellipse((134 + ox, 1640 + oy, 160 + ox, 1668 + oy), fill=cla)
        # dedos da mão direita dobrados na lateral
        for k in range(3):
            fy = 1420 + k * 74 + oy + math.sin(t * 1.5 + k) * 2
            d.rounded_rectangle((922 + ox, fy, 1000 + ox, fy + 64), radius=30, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((930 + ox, fy + 14, 954 + ox, fy + 44), radius=10, fill=cla)

    def plano_celular(self, t, lt, beat, estado):
        img = self.fundo_celular.copy()
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.glow_porta_desf, (530, 1100), 0.5 + 0.5 * p)
        # entrada (só quando vem de outro plano) e vibração
        vem_de_fora = self._plano_ant != "celular" or beat.get("tela") is None
        subida = _ease(lt / 0.3) if vem_de_fora else 1.0
        ox = 0
        if beat.get("sfx") == "vibra" and lt < 1.0 and (lt % 0.35) < 0.22:
            ox = int(math.sin(lt * 110) * 7)
        oy = int((1 - subida) * 520 + math.sin(t * 1.3) * 5)
        _colar(img, self.halo_tela, (W // 2 - 650 + ox, 330 + oy), 0.9)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, True)
        px, py = self.cel_x + ox, self.cel_y + oy
        img.paste(self.cel, (px, py), self.cel)
        d = ImageDraw.Draw(img)
        sx, sy = px + 18, py + 18
        x0, x1 = sx, sx + 800
        # --- linha do tempo da mensagem nova
        tela = beat.get("tela") or {}
        nova_mae = tela.get("de") == "mae"
        nova_eu = tela.get("de") == "eu"
        T_DIG = 0.8
        n_txt = len(tela.get("texto", ""))
        T_ENV = 0.2 + n_txt / 30 + 0.25
        msgs = estado.get("chat", [])
        f, f_h = fonte("xb", 40), fonte("xb", 24)
        blocos = [("selo", "ONTEM")] + [(m, self._quebrar(d, m["texto"].split(), f, 540), False, 1.0, True) for m in HISTORICO]
        blocos.append(("selo", "HOJE"))
        for m in msgs:
            ultimo = m.get("_id") == id(beat.get("tela"))
            if ultimo and nova_mae and lt < T_DIG:
                continue
            if ultimo and nova_eu and lt < T_ENV:
                continue
            entra = 1.0
            if ultimo:
                entra = _ease((lt - (T_DIG if nova_mae else T_ENV)) / 0.2)
            lido = not (ultimo and nova_eu and lt < T_ENV + 0.7)
            blocos.append((m, self._quebrar(d, m["texto"].split(), f, 540), ultimo, entra, lido))
        digitando = nova_mae and lt < T_DIG
        y = sy + self.cel_input - 18 - 30
        if digitando:  # balão com três pontinhos
            y -= 84
            d.rounded_rectangle((x0 + 36, y, x0 + 176, y + 84), radius=34, fill=(52, 50, 68))
            for k in range(3):
                pulo = max(0.0, math.sin(t * 9 - k * 0.8)) * 10
                c = _mix((110, 110, 130), (220, 220, 235), pulo / 10)
                d.ellipse((x0 + 66 + k * 30 - 9, y + 42 - pulo - 9, x0 + 66 + k * 30 + 9, y + 42 - pulo + 9), fill=c)
            y -= 22
        f_selo = fonte("xb", 26)
        for bloco in reversed(blocos):
            if bloco[0] == "selo":
                y -= 64
                if y < sy + 200:
                    break
                ws = d.textlength(bloco[1], font=f_selo)
                d.rounded_rectangle((x0 + 400 - ws / 2 - 26, y, x0 + 400 + ws / 2 + 26, y + 42), radius=20, fill=(34, 32, 46))
                d.text((x0 + 400 - ws / 2, y + 6), bloco[1], font=f_selo, fill=CINZA)
                y -= 22
                continue
            m, linhas, ultimo, entra, lido = bloco
            alt = max(1, len(linhas)) * 52 + 74
            y -= alt
            if y < sy + 200:
                break
            dy = (1 - entra) * 40
            larg = max([d.textlength(" ".join(l), font=f) for l in linhas] + [150]) + 64
            if m["de"] == "eu":
                bx1 = x1 - 36
                bx0, cor = bx1 - larg, (22, 104, 98)
            else:
                bx0 = x0 + 36
                bx1, cor = bx0 + larg, (52, 50, 68)
                if ultimo:
                    cor = (122, 38, 50)  # mensagem nova da mãe em vermelho escuro
            yb = y + dy
            d.rounded_rectangle((bx0, yb, bx1, yb + alt - 16), radius=30, fill=cor)
            if m["de"] == "eu":
                d.polygon([(bx1 - 24, yb + alt - 16), (bx1 + 12, yb + alt - 10), (bx1 - 4, yb + alt - 40)], fill=cor)
            else:
                d.polygon([(bx0 + 24, yb + alt - 16), (bx0 - 12, yb + alt - 10), (bx0 + 4, yb + alt - 40)], fill=cor)
            yy = yb + 18
            for l in linhas:
                d.text((bx0 + 30, yy), " ".join(l), font=f, fill=BRANCO)
                yy += 52
            hora = m.get("hora", "03:12")
            wh = d.textlength(hora, font=f_h)
            if m["de"] == "eu":
                d.text((bx1 - 30 - wh - 44, yb + alt - 50), hora, font=f_h, fill=(170, 210, 204))
                cv = (80, 180, 255) if lido else (150, 170, 170)
                for k in (0, 12):  # visto duplo
                    xv, yv = bx1 - 64 + k, yb + alt - 36
                    d.line((xv, yv, xv + 7, yv + 8, xv + 20, yv - 8), fill=cv, width=4)
            else:
                d.text((bx1 - 26 - wh, yb + alt - 50), hora, font=f_h, fill=(190, 180, 196))
            y -= 22
        # cabeçalho por cima dos balões que sobem
        img.paste(self.cel_topo, (px, py), self.cel_topo)
        img.paste(self.cel_base, (px, py + self.cel_input - 8), self.cel_base)
        d = ImageDraw.Draw(img)
        d.text((sx + 40, sy + 14), estado.get("relogio", "03:12"), font=fonte("xb", 34), fill=BRANCO)
        mae_dig = digitando or (nova_eu and lt > T_ENV + 1.0)
        if mae_dig:
            status = "digitando" + "." * (int(t * 3) % 4)
        else:
            status = "online"
        d.text((sx + 186, sy + 148), status, font=fonte("xb", 28), fill=TEAL)
        # campo de texto: o "eu" digitando antes de enviar
        iy = sy + self.cel_input
        f_in = fonte("xb", 36)
        if nova_eu and 0.2 <= lt < T_ENV:
            txt = tela["texto"][: int((lt - 0.2) * 30)]
            while txt and d.textlength(txt, font=f_in) > 430:
                txt = txt[1:]
            d.text((sx + 112, iy + 24), txt, font=f_in, fill=BRANCO)
            cx_cursor = sx + 116 + d.textlength(txt, font=f_in)
            enviar = True
        else:
            d.text((sx + 112, iy + 24), "Mensagem", font=f_in, fill=(120, 118, 136))
            cx_cursor = sx + 110
            enviar = False
        if int(t * 2.2) % 2 == 0:
            d.line((cx_cursor, iy + 22, cx_cursor, iy + 70), fill=TEAL, width=4)
        bx, by = sx + 684, iy + 46
        d.ellipse((bx - 46, by - 46, bx + 46, by + 46), fill=TEAL)
        if enviar:
            d.polygon([(bx - 20, by - 22), (bx + 26, by), (bx - 20, by + 22), (bx - 12, by)], fill=(10, 30, 30))
        else:
            d.rounded_rectangle((bx - 11, by - 26, bx + 11, by + 8), radius=11, fill=(10, 30, 30))
            d.arc((bx - 20, by - 12, bx + 20, by + 18), 0, 180, fill=(10, 30, 30), width=4)
            d.line((bx, by + 18, bx, by + 28), fill=(10, 30, 30), width=4)
        # reflexo que desliza devagar pelo vidro (recortado na tela)
        rx = int(((t * 70) % 1500) - 500)
        caixa = (sx, sy, sx + 800, min(H, sy + 1540))
        reg = img.crop(caixa)
        reg.paste(self.reflexo, (rx, -60), self.reflexo)
        img.paste(reg, caixa[:2])
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, False)
        return img

    @staticmethod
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
        return linhas

    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
