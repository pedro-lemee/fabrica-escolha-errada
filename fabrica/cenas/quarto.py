"""Cenário da série Não Abre: quarto escuro de apartamento, porta com a luz quente do corredor vazando por baixo,
conversa no celular.

Paleta própria (roxo-noite + laranja de corredor + branco frio da tela) para não repetir o ônibus.
A Voz atrás da porta nunca aparece: só a luz embaixo da porta e a maçaneta. Sem sombra de pé (regra da série).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, TEAL, brilho, gradiente_vertical, fonte

def _ease_q(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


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
    Y_LEGENDA = {"porta": 1190, "fresta": 560, "macaneta": 1650, "quarto": 1740, "celular": 300,
                 # planos novos (Partes 3 a 5)
                 "corredor": 1560, "espiar": 1730, "banheiro": 700, "duto": 1560, "cozinha": 1720,
                 "sala": 1680, "olho_magico": 1580, "tela_apagada": 300,
                 # planos novos (Parte 4)
                 "entrada": 1700, "retrato": 1700}
    BALANCO = 0.45  # câmera na mão, sem o balanço do ônibus
    PLANO_FINAL = "porta"
    MAOS = {"fresta": "baixas", "corredor": "baixas"}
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
        self._montar_novos()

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

    # ================================================================== PLANOS NOVOS (Partes 3 a 5: a história sai do quarto)
    # Corredor, banheiro por fora, grade do duto, cozinha, sala, olho mágico e celular apagado.
    # A Coisa nunca aparece: só sinais (luz que falha, poeira caindo, respiração na grade, parafuso no chão).
    _VP, _FOC = (540, 900), 540  # perspectiva do corredor: paredes em X=±1, teto Y=-1,667, chão Y=1,889

    @classmethod
    def _pj(cls, X, Y, z):
        return (cls._VP[0] + X * cls._FOC / z, cls._VP[1] + Y * cls._FOC / z)

    def _montar_novos(self):
        self._esc = {}
        self.base_corredor = self._base_corredor()
        self.base_espiar = self._base_espiar()
        self.base_banheiro = self._base_banheiro()
        self.base_duto = self._base_duto()
        self.base_cozinha = self._base_cozinha()
        self._montar_sala()
        self._montar_olho()
        self._montar_tela_apagada()
        self.base_entrada = self._base_entrada()
        self.base_retrato = self._base_retrato()

    def _frio(self, t, lt, beat):
        """Luz fria do banheiro (fluorescente): zumbido, falhas curtas e um apagão no susto."""
        c = 0.9 + 0.08 * math.sin(t * 47) * math.sin(t * 2.1)
        ciclo = (t * 0.83) % 4.7
        if ciclo < 0.07 or 0.14 < ciclo < 0.19:
            c *= 0.35
        if beat.get("sfx") == "susto" and lt < 0.8:
            c *= 0.15 + 0.85 * (lt / 0.8) * ((lt * 18) % 2 > 1)
        return max(0.0, min(1.0, c))

    def _escurecer(self, img, caixa, k):
        """Escurece uma região (k=0 nada, 1 preto), sem custo de camada inteira."""
        if k <= 0.02:
            return
        x0, y0, x1, y1 = [int(v) for v in caixa]
        chave = (x1 - x0, y1 - y0, int(k * 20))
        if chave not in self._esc:
            if len(self._esc) > 40:
                self._esc.clear()
            self._esc[chave] = Image.new("L", (x1 - x0, y1 - y0), int(k * 255))
        img.paste((0, 0, 0), (x0, y0, x1, y1), self._esc[chave])

    # ================================================================== CORREDOR (do quarto até a porta do banheiro)
    def _base_corredor(self):
        rng = np.random.default_rng(41)
        pj = self._pj
        T, C, ZF = -1.667, 1.889, 3.4
        img = Image.new("RGBA", (W, H), (14, 10, 22, 255))
        d = ImageDraw.Draw(img)
        d.polygon([pj(-1, T, 1), pj(1, T, 1), pj(1, T, ZF), pj(-1, T, ZF)], fill=(18, 13, 28))
        for X in (-1, 1):  # sanca
            d.polygon([pj(X, T, 1), pj(X, T, ZF), pj(X, T + 0.12, ZF), pj(X, T + 0.12, 1)], fill=(40, 30, 60))
        zs = np.arange(1.0, ZF + 0.001, 0.14)
        for X in (-1, 1):  # paredes com o mesmo papel listrado do quarto, em perspectiva
            base = _tom(PAREDE, 0.8 if X < 0 else 0.7)
            for i, (za, zb) in enumerate(zip(zs, zs[1:])):
                d.polygon([pj(X, T + 0.12, za), pj(X, T + 0.12, zb), pj(X, C - 0.14, zb), pj(X, C - 0.14, za)],
                          fill=base if i % 2 else _tom(base, 1.08))
            for i, z in enumerate(zs[:-1]):
                for Y in np.arange(-1.3, 1.5, 0.34):
                    x, y = pj(X, Y + (0.17 if i % 2 else 0), z + 0.07)
                    r = 10 / z
                    d.polygon([(x, y - r), (x + r * 0.5, y), (x, y + r), (x - r * 0.5, y)], fill=_tom(base, 1.25))
            d.polygon([pj(X, C - 0.14, 1), pj(X, C - 0.14, ZF), pj(X, C, ZF), pj(X, C, 1)], fill=(44, 32, 58))
            d.line([pj(X, C - 0.14, 1), pj(X, C - 0.14, ZF)], fill=CONTORNO, width=4)
            d.line([pj(X, T + 0.12, 1), pj(X, T + 0.12, ZF)], fill=CONTORNO, width=4)
        # chão de cerâmica (o mesmo que aparece pela fresta), em xadrez discreto
        xs_ = np.arange(-1, 1.001, 0.4)
        zt = np.arange(1.0, ZF + 0.001, 0.4)
        for i, (za, zb) in enumerate(zip(zt, zt[1:])):
            for j, (xa, xb) in enumerate(zip(xs_, xs_[1:])):
                d.polygon([pj(xa, C, za), pj(xb, C, za), pj(xb, C, zb), pj(xa, C, zb)],
                          fill=(54, 40, 56) if (i + j) % 2 else (46, 34, 50), outline=(30, 22, 36))
        # passadeira com losangos
        tap = [pj(-0.42, C, 1.05), pj(0.42, C, 1.05), pj(0.42, C, 3.0), pj(-0.42, C, 3.0)]
        d.polygon(tap, fill=(70, 34, 52))
        inner = [pj(-0.33, C, 1.12), pj(0.33, C, 1.12), pj(0.33, C, 2.9), pj(-0.33, C, 2.9)]
        d.line(inner + [inner[0]], fill=(120, 70, 70), width=4)
        for z in np.arange(1.3, 2.8, 0.32):
            d.polygon([pj(0, C, z - 0.11), pj(0.15, C, z), pj(0, C, z + 0.11), pj(-0.15, C, z)], outline=(116, 64, 68), width=3)
        d.line(tap + [tap[0]], fill=CONTORNO, width=5)
        # parede do fundo e a porta do banheiro (bandeira de vidro em cima; luz fria pintada a cada quadro)
        fx0, fy0 = pj(-1, T, ZF)
        fx1, fy1 = pj(1, C, ZF)
        d.rectangle((fx0, fy0, fx1, fy1), fill=_tom(PAREDE, 0.62))
        bx0, by0 = pj(-0.5, -1.0, ZF)
        bx1, by1 = pj(0.5, C, ZF)
        d.rectangle((bx0, by0, bx1, by1), fill=(40, 30, 54), outline=CONTORNO, width=4)
        self.cor_bandeira = tuple(int(v) for v in (*pj(-0.43, -0.93, ZF), *pj(0.43, -0.7, ZF)))
        px0, py0 = pj(-0.43, -0.62, ZF)
        px1, py1 = pj(0.43, C, ZF)
        d.rectangle((px0, py0, px1, py1), fill=(86, 80, 108), outline=CONTORNO, width=3)
        d.rectangle((px0 + 12, py0 + 14, px1 - 12, py0 + (py1 - py0) * 0.45), outline=(70, 64, 90), width=3)
        d.rectangle((px0 + 12, py0 + (py1 - py0) * 0.52, px1 - 12, py1 - 14), outline=(70, 64, 90), width=3)
        d.line((px1 - 20, py0 + (py1 - py0) * 0.5, px1 - 44, py0 + (py1 - py0) * 0.5 + 2), fill=(170, 150, 110), width=6)
        self.cor_fresta_ban = (int(px0), int(py1) - 5, int(px1), int(py1))
        # porta da sala (esquerda) e da cozinha (direita): vãos escuros com luz de lua / de geladeira
        for (X, za, zb, fundo, chao) in ((-1, 1.45, 2.05, (10, 10, 24), (24, 28, 54)), (1, 2.25, 2.75, (12, 12, 20), (40, 46, 62))):
            d.polygon([pj(X, -0.95, za - 0.06), pj(X, -0.95, zb + 0.06), pj(X, C, zb + 0.06), pj(X, C, za - 0.06)], fill=(54, 40, 68))
            d.polygon([pj(X, -0.85, za), pj(X, -0.85, zb), pj(X, C, zb), pj(X, C, za)], fill=fundo)
            d.polygon([pj(X, 0.6, za), pj(X, 0.4, zb), pj(X, C, zb), pj(X, C, za)], fill=chao)
            d.line([pj(X, -0.85, za), pj(X, C, za)], fill=CONTORNO, width=4)
        # quadros (paisagens), espelho em cima do aparador, interruptor
        for (X, za, zb, ya, yb) in ((-1, 1.08, 1.32, -1.0, -0.3), (1, 1.2, 1.4, -0.95, -0.45), (1, 1.48, 1.62, -0.8, -0.4)):
            q = [pj(X, ya, za), pj(X, ya, zb), pj(X, yb, zb), pj(X, yb, za)]
            d.polygon(q, fill=(70, 56, 52), outline=CONTORNO)
            m = 0.02
            qi = [pj(X, ya + 0.06, za + m), pj(X, ya + 0.06, zb - m), pj(X, yb - 0.06, zb - m), pj(X, yb - 0.06, za + m)]
            d.polygon(qi, fill=(40, 46, 78))
            mid = (ya + yb) / 2
            d.polygon([pj(X, yb - 0.06, za + m), pj(X, mid, za + (zb - za) * 0.4), pj(X, mid + 0.1, za + (zb - za) * 0.6),
                       pj(X, mid - 0.05, zb - m), pj(X, yb - 0.06, zb - m)], fill=(58, 70, 98))
        esp = [pj(1, -0.9, 1.75), pj(1, -0.9, 2.1), pj(1, 0.5, 2.1), pj(1, 0.5, 1.75)]
        d.polygon(esp, fill=(28, 32, 52), outline=(110, 96, 80))
        d.line([pj(1, -0.7, 1.8), pj(1, 0.2, 2.05)], fill=(70, 80, 120), width=4)
        d.polygon([pj(1, 0.72, 1.7), pj(0.78, 0.72, 1.7), pj(0.78, 0.72, 2.15), pj(1, 0.72, 2.15)], fill=(66, 50, 80))
        d.polygon([pj(0.78, 0.72, 1.7), pj(0.78, 0.72, 2.15), pj(0.78, 0.95, 2.15), pj(0.78, 0.95, 1.7)], fill=(50, 36, 62), outline=CONTORNO)
        for z in (1.72, 2.13):
            d.line([pj(0.8, 0.95, z), pj(0.8, C, z)], fill=(40, 28, 48), width=6)
        kx, ky = pj(0.9, 0.68, 1.85)
        d.ellipse((kx - 26, ky - 10, kx + 26, ky + 8), fill=(110, 90, 120), outline=CONTORNO, width=3)  # pote das chaves
        d.line((kx - 8, ky - 6, kx + 14, ky - 18), fill=(190, 170, 120), width=4)
        ix, iy = pj(1, 0.05, 1.08)
        d.rounded_rectangle((ix - 30, iy - 40, ix - 4, iy + 34), radius=5, fill=(98, 88, 118), outline=CONTORNO, width=3)
        # sombras de canto (camada) e luz de lua saindo da sala para o chão do corredor
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        dl.polygon([pj(-1, C, 1.45), pj(-1, C, 2.05), pj(-0.55, C, 2.15), pj(-0.45, C, 1.5)], fill=LUA + (40,))
        dl.polygon([pj(1, C, 2.25), pj(1, C, 2.75), pj(0.6, C, 2.8), pj(0.55, C, 2.3)], fill=(200, 220, 255, 26))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(8)))
        # luzes do corredor (coladas com a intensidade da lâmpada)
        m = Image.new("L", (760, 460), 0)
        ImageDraw.Draw(m).ellipse((40, 40, 720, 420), fill=110)
        self.cor_poca = Image.new("RGBA", m.size, LUZ + (0,))
        self.cor_poca.putalpha(m.filter(ImageFilter.GaussianBlur(50)))
        m = Image.new("L", (620, 900), 0)
        ImageDraw.Draw(m).polygon([(290, 0), (330, 0), (560, 820), (60, 820)], fill=34)
        self.cor_cone = Image.new("RGBA", m.size, LUZ + (0,))
        self.cor_cone.putalpha(m.filter(ImageFilter.GaussianBlur(26)))
        self.cor_halo = brilho(420, LUZ, 0.32)
        self.halo_frio = brilho(120, (180, 205, 255), 0.55)
        return img.convert("RGB")

    def _lampada(self, t, lt, beat):
        """Ângulo da lâmpada pendurada: balança devagar e dá um tranco no susto ou na batida."""
        a = 0.09 * math.sin(t * 0.9) + 0.03 * math.sin(t * 2.3)
        if beat.get("sfx") in ("susto", "porta"):
            a += 0.22 * math.exp(-lt * 1.5) * math.sin(lt * 7)
        return a

    def _desenha_corredor(self, img, t, lt, beat, estado, p, c):
        """Corredor com luzes por cima da base (usado no plano aberto e, estático, na fresta da porta)."""
        a = self._lampada(t, lt, beat)
        ax, ay, cabo = 540, 450, 150
        bx, by = ax + math.sin(a) * cabo, ay + math.cos(a) * cabo
        _colar(img, self.cor_halo, (int(bx - 420), int(by - 420)), 0.35 + 0.65 * p)
        _colar(img, self.cor_cone, (int(bx - 310 - math.sin(a) * 260), int(by + 20)), p)
        _colar(img, self.cor_poca, (int(540 - 380 - math.sin(a) * 420), 1185), 0.3 + 0.7 * p)
        d = ImageDraw.Draw(img)
        # bandeira de vidro canelado e fresta da porta do banheiro, em luz fria
        x0, y0, x1, y1 = self.cor_bandeira
        d.rectangle((x0, y0, x1, y1), fill=_mix((24, 26, 40), (190, 214, 255), c), outline=CONTORNO, width=3)
        for x in range(x0 + 6, x1, 9):
            d.line((x, y0 + 2, x, y1 - 2), fill=_mix((20, 22, 34), (150, 176, 230), c), width=2)
        fx0, fy0, fx1, fy1 = self.cor_fresta_ban
        d.rectangle((fx0, fy0, fx1, fy1), fill=_mix((20, 22, 34), (200, 222, 255), c))
        _colar(img, self.halo_frio, ((x0 + x1) // 2 - 120, (y0 + y1) // 2 - 120), c * 0.8)
        _colar(img, self.halo_frio, ((fx0 + fx1) // 2 - 120, fy1 - 120), c * 0.7)
        if beat.get("sombra"):  # alguém de pé lá dentro (a Mãe): dois pés cortando a luz (depois do halo, para ler no celular)
            d = ImageDraw.Draw(img)
            for k in (-1, 1):
                cx = (fx0 + fx1) / 2 + k * 22
                d.rectangle((cx - 12, fy0, cx + 12, fy1), fill=(18, 16, 26))
                # sombra dos pés esticada no chão do corredor, abrindo em direção a quem olha
                d.polygon([(cx - 12, fy1), (cx + 12, fy1), (cx + 12 + k * 26, fy1 + 90), (cx - 12 + k * 14, fy1 + 90)],
                          fill=(22, 18, 30))
        # fio, bocal e lâmpada
        d.line((ax, ay - 10, bx, by), fill=CONTORNO, width=5)
        d.rectangle((bx - 9, by - 22, bx + 9, by), fill=(60, 50, 60), outline=CONTORNO, width=2)
        d.ellipse((bx - 17, by - 4, bx + 17, by + 34), fill=_mix((70, 44, 30), LUZ_CLARA, p), outline=CONTORNO, width=3)
        d.ellipse((bx - 7, by + 4, bx + 3, by + 16), fill=_mix((90, 60, 40), (255, 250, 230), p))
        d.ellipse((ax - 22, ay - 14, ax + 22, ay + 4), fill=(40, 32, 50), outline=CONTORNO, width=3)  # canopla
        return d

    def plano_corredor(self, t, lt, beat, estado):
        img = self.base_corredor.copy()
        p = self._pisca(t, lt, beat, estado)
        c = self._frio(t, lt, beat)
        d = self._desenha_corredor(img, t, lt, beat, estado, p, c)
        a = self._lampada(t, lt, beat)
        self._poeira_feixe(d, (int(380 + math.sin(a) * 60), 640, int(700 + math.sin(a) * 60), 1380), t, 24, 41)
        self._escurecer(img, (0, 0, W, H), 0.25 * (1 - p))
        return img

    # ================================================================== ESPIAR (o corredor pela fresta da porta do quarto)
    def _base_espiar(self):
        rng = np.random.default_rng(43)
        # o corredor visto da porta, mais perto (ampliado), já com a lâmpada acesa
        cor = self.base_corredor.copy().convert("RGBA")
        self._desenha_corredor(cor, 0.0, 9.0, {}, {}, 1.0, 1.0)
        cor = cor.convert("RGB").resize((int(W * 1.3), int(H * 1.3)), Image.BICUBIC)
        self.esp_cor = cor.crop((200, 260, 200 + W, 260 + H))
        # lado do quarto: parede escura e batente com a quina iluminada
        img = gradiente_vertical(W, H, (14, 10, 24), (8, 6, 14)).convert("RGBA")
        d = ImageDraw.Draw(img)
        _papel_parede(d, (0, 0, 400, 1600), _tom(PAREDE, 0.45), rng)
        d.rounded_rectangle((250, 930, 300, 1010), radius=6, fill=(46, 40, 62), outline=CONTORNO, width=4)  # interruptor
        d.rectangle((262, 946, 288, 994), fill=(36, 32, 50))
        d.rectangle((392, 0, 432, 1600), fill=(40, 28, 52), outline=CONTORNO, width=4)
        d.line((428, 0, 428, 1600), fill=(200, 110, 50), width=4)
        # chão do quarto em primeiro plano
        _piso(d, (0, 1600, W, H), (540, 1200), (26, 19, 32), rng, passo=130)
        d.line((0, 1600, W, 1600), fill=CONTORNO, width=6)
        # a folha da porta (sprite que anda com a fresta): quina quente + face do lado do quarto, no escuro
        porta = Image.new("RGBA", (W, 1600), (0, 0, 0, 0))
        dp = ImageDraw.Draw(porta)
        face = _tom(MADEIRA, 0.5)
        dp.rectangle((38, 0, W, 1600), fill=face)
        _veios(dp, (40, 0, W, 1600), face, rng, n=26, amp=8)
        _painel(dp, (150, -60, 900, 700), _tom(face, 0.95), rng, b=30)
        _painel(dp, (150, 790, 900, 1560), _tom(face, 0.95), rng, b=30)
        dp.rectangle((0, 0, 38, 1600), fill=(150, 84, 40))
        dp.line((12, 0, 12, 1600), fill=(220, 140, 70), width=6)
        dp.line((38, 0, 38, 1600), fill=CONTORNO, width=6)
        a = np.clip(1 - np.arange(400) / 400, 0, 1)[None, :] ** 2 * 60 * np.ones((1600, 1))
        porta.alpha_composite(_rgba(a, LUZ), (38, 0))
        porta.putalpha(Image.new("L", porta.size, 255))
        self.esp_porta = porta
        # luz da fresta no chão do quarto
        m = Image.new("L", (900, 330), 0)
        ImageDraw.Draw(m).polygon([(380, 0), (560, 0), (900, 330), (120, 330)], fill=120)
        self.esp_leque = Image.new("RGBA", m.size, LUZ + (0,))
        self.esp_leque.putalpha(m.filter(ImageFilter.GaussianBlur(18)))
        return img.convert("RGB")

    def _mao_porta(self, d, xe, t, tensao):
        """Mão esquerda do POV segurando a quina da porta: palma na face do quarto, dedos dobrando na quina."""
        pele = _tom(_mix(PELE, LUZ, 0.2), 0.72)  # mão na penumbra, só a quina pega a luz
        esc, cla = _tom(pele, 0.7), _tom(pele, 1.12)
        tr = math.sin(t * 29) * 2.5 * tensao + math.sin(t * 1.4) * 3
        y0 = 1010 + tr
        d.polygon([(xe + 120, y0 + 200), (xe + 260, y0 + 160), (W + 40, y0 + 560), (W + 40, y0 + 900), (xe + 160, y0 + 520)],
                  fill=_tom(MANGA, 0.75), outline=CONTORNO)
        d.line([(xe + 120, y0 + 200), (xe + 260, y0 + 160), (W + 40, y0 + 560)], fill=CONTORNO, width=8)
        d.rounded_rectangle((xe + 40, y0 - 10, xe + 250, y0 + 250), radius=70, fill=pele, outline=CONTORNO, width=7)
        d.rounded_rectangle((xe + 90, y0 + 40, xe + 210, y0 + 180), radius=50, fill=esc)
        for k in range(4):  # dedos
            fy = y0 - 4 + k * 62
            d.rounded_rectangle((xe - 18, fy, xe + 120, fy + 54), radius=26, fill=pele, outline=CONTORNO, width=6)
            d.rounded_rectangle((xe - 10, fy + 12, xe + 16, fy + 40), radius=10, fill=_mix(cla, LUZ, 0.3))
            d.line((xe + 52, fy + 10, xe + 52, fy + 44), fill=esc, width=4)
        d.line((xe + 210, y0 + 230, xe + 150, y0 + 300), fill=CONTORNO, width=62)  # polegar
        d.line((xe + 210, y0 + 230, xe + 150, y0 + 300), fill=pele, width=48)
        d.ellipse((xe + 126, y0 + 276, xe + 176, y0 + 326), fill=pele, outline=CONTORNO, width=5)

    def plano_espiar(self, t, lt, beat, estado):
        img = self.base_espiar.copy()
        p = self._pisca(t, lt, beat, estado)
        g = int(150 + 150 * _ease(lt / 4.0) + 6 * math.sin(t * 0.8))
        x0 = 432
        img.paste(self.esp_cor.crop((x0, 0, x0 + g, 1600)), (x0, 0))
        self._escurecer(img, (x0, 0, x0 + g, 1600), 0.6 * (1 - p))
        xe = x0 + g
        img.paste(self.esp_porta, (xe, 0))
        _colar(img, self.esp_leque, (x0 + g // 2 - 470, 1600), 0.3 + 0.7 * p)
        d = ImageDraw.Draw(img)
        self._poeira_feixe(d, (x0 - 40, 300, xe + 120, 1600), t, 22, 43)
        self._mao_porta(d, xe, t, max(0.0, (estado.get("bpm", 90) - 100) / 50))
        return img

    # ================================================================== BANHEIRO (porta do banheiro, por fora)
    def _base_banheiro(self):
        rng = np.random.default_rng(47)
        img = gradiente_vertical(W, H, (24, 18, 38), (18, 13, 28)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 150), fill=(16, 12, 26))
        d.line((0, 150, W, 150), fill=CONTORNO, width=5)
        _papel_parede(d, (0, 154, W, 1560), _tom(PAREDE, 0.8), rng)
        _desgaste(img, [(0, 160, W, 1500, 14)], rng)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1520, W, 1566), fill=(44, 32, 58))
        d.line((0, 1520, W, 1520), fill=CONTORNO, width=4)
        # chão de cerâmica do corredor
        d.rectangle((0, 1566, W, H), fill=(46, 34, 50))
        vx, vy = 540, 900
        for k, xb in enumerate(range(-1600, 2800, 200)):
            d.line((vx + (xb - vx) * (1566 - vy) / (H - vy), 1566, xb, H), fill=(30, 22, 36), width=3)
        for y in (1600, 1650, 1720, 1810):
            d.line((0, y, W, y), fill=(30, 22, 36), width=3)
        # batente, bandeira (o vidro é pintado a cada quadro) e porta pintada
        d.rectangle((200, 220, 880, 1566), fill=(44, 32, 58), outline=CONTORNO, width=8)
        d.rectangle((222, 240, 858, 1566), fill=(14, 10, 18))
        self.ban_bandeira = (240, 256, 840, 410)
        d.rectangle((232, 420, 848, 440), fill=(44, 32, 58), outline=CONTORNO, width=4)
        porta = (96, 90, 120)
        d.rectangle((240, 446, 840, 1550), fill=porta)
        _painel(d, (296, 510, 784, 960), porta, rng, b=18)
        _painel(d, (296, 1020, 784, 1490), _tom(porta, 0.95), rng, b=18)
        d.rectangle((240, 446, 840, 1550), outline=CONTORNO, width=8)
        for hy in (520, 1380):
            d.rectangle((230, hy, 250, hy + 70), fill=(118, 98, 72), outline=CONTORNO, width=3)
        # fechadura de banheiro com o indicador vermelho (ocupado) e a maçaneta
        d.rounded_rectangle((744, 900, 800, 1150), radius=20, fill=LATAO, outline=CONTORNO, width=5)
        d.chord((756, 920, 788, 952), 180, 360, fill=(200, 50, 60), outline=CONTORNO, width=3)
        d.line((772, 1010, 650, 1020), fill=CONTORNO, width=34)
        d.line((772, 1010, 650, 1020), fill=(178, 156, 112), width=20)
        d.line((766, 1002, 660, 1010), fill=(226, 206, 160), width=4)
        d.ellipse((746, 984, 798, 1036), fill=(170, 150, 108), outline=CONTORNO, width=5)
        d.ellipse((764, 1090, 780, 1106), fill=(16, 12, 14))
        # gancho com toalha na parede direita e interruptor na esquerda
        d.ellipse((958, 600, 978, 620), fill=(150, 130, 94), outline=CONTORNO, width=3)
        toa = [(920, 620), (1010, 616), (1030, 1060), (990, 1040), (960, 1070), (928, 1050), (900, 1064)]
        d.polygon(toa, fill=(70, 96, 110))
        for x in (940, 972, 1000):
            d.line((x, 630, x + 8, 1040), fill=(54, 76, 90), width=5)
        d.line((902, 1010, 1026, 1006), fill=(96, 126, 140), width=6)
        d.line(toa + [toa[0]], fill=CONTORNO, width=5)
        d.rounded_rectangle((70, 860, 126, 946), radius=8, fill=(98, 88, 118), outline=CONTORNO, width=4)
        d.rectangle((84, 876, 112, 930), fill=(80, 72, 98))
        # tapetinho e os chinelos da Mãe deixados na porta (um virado)
        d.ellipse((300, 1620, 780, 1780), fill=(64, 70, 96), outline=CONTORNO, width=5)
        d.ellipse((330, 1640, 750, 1760), outline=(84, 92, 122), width=5)
        d.rounded_rectangle((380, 1650, 470, 1700), radius=24, fill=(200, 110, 140), outline=CONTORNO, width=4)
        d.line((400, 1660, 430, 1690), fill=(150, 70, 100), width=6)
        d.line((450, 1660, 430, 1690), fill=(150, 70, 100), width=6)
        d.rounded_rectangle((540, 1700, 640, 1752), radius=24, fill=(150, 70, 100), outline=CONTORNO, width=4)
        # luz fria no chão (sprite) e quente vindo da lâmpada do corredor (sprite que balança)
        hh = H - 1566
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        borda = np.clip((300 + 260 * v - np.abs(xx - 540)) / (20 + 80 * v), 0, 1)
        self.ban_leque = _rgba(170 * np.exp(-v * 3.0) * borda, (190, 214, 255))
        del yy, xx, v, borda
        self.ban_quente = brilho(620, LUZ, 0.26)
        return img.convert("RGB")

    def plano_banheiro(self, t, lt, beat, estado):
        img = self.base_banheiro.copy()
        p = self._pisca(t, lt, beat, estado)
        c = self._frio(t, lt, beat)
        a = self._lampada(t, lt, beat)
        _colar(img, self.ban_quente, (int(540 - 620 + math.sin(a) * 500), -260), 0.3 + 0.7 * p)
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.ban_bandeira
        d.rectangle((x0, y0, x1, y1), fill=_mix((24, 26, 40), (190, 214, 255), c), outline=CONTORNO, width=5)
        for x in range(x0 + 12, x1, 22):
            d.line((x, y0 + 4, x, y1 - 4), fill=_mix((20, 22, 34), (140, 168, 226), c), width=5)
        _colar(img, self.halo_frio, ((x0 + x1) // 2 - 120, y0 - 40), c)
        _colar(img, self.ban_leque, (0, 1566), c)
        d = ImageDraw.Draw(img)
        d.rectangle((240, 1550, 840, 1566), fill=_mix((20, 22, 34), (210, 228, 255), c))
        if beat.get("sombra"):  # a Mãe de pé lá dentro: dois pés cortando a luz
            for k in (-1, 1):
                cx = 540 + k * 70 + math.sin(t * 1.1) * 4
                d.rounded_rectangle((cx - 50, 1550, cx + 50, 1566), radius=6, fill=(18, 16, 26))
        # batida: a porta treme e cai pó do batente
        if beat.get("sfx") == "porta" and lt < 1.0:
            tremor = math.sin(lt * 70) * 6 * math.exp(-((lt * 3.6) % 1) * 3)
            if abs(tremor) > 0.5:
                reg = img.crop((236, 442, 844, 1550))
                img.paste(reg, (236 + int(tremor), 442))
        self._poeira_feixe(d, (240, 1300, 840, 1700), t, 16, 47, cor=(200, 220, 255))
        # gota pingando da toalha
        f = (t % 2.3) / 2.3
        if f < 0.6:
            gy = 1060 + (f / 0.6) ** 2 * 460
            d.ellipse((1006, gy, 1016, gy + 14), fill=(120, 160, 200))
        return img

    # ================================================================== DUTO (close da grade em cima da cama)
    def _base_duto(self):
        rng = np.random.default_rng(53)
        img = Image.new("RGBA", (W, H), _tom(PAREDE, 0.8) + (255,))
        d = ImageDraw.Draw(img)
        base = _tom(PAREDE, 0.8)
        for x in range(0, W, 150):  # papel do quarto, de perto (listras e losangos maiores)
            d.rectangle((x, 0, x + 72, H), fill=_tom(base, 1.08))
        for j, y in enumerate(range(40, 1600, 190)):
            for x in range((75 if j % 2 else 0) + 36, W, 150):
                d.polygon([(x, y - 18), (x + 12, y), (x, y + 18), (x - 12, y)], fill=_tom(base, 1.22))
        _desgaste(img, [(80, 1100, 1000, 1500, 18)], rng, cor=(30, 24, 40))  # sujeira escorrida abaixo da grade
        d = ImageDraw.Draw(img)
        for k in range(9):  # manchas de poeira escorrida
            x = 230 + k * 72 + rng.uniform(-10, 10)
            d.line((x, 1180, x + rng.uniform(-6, 6), 1180 + rng.uniform(40, 150)), fill=(40, 32, 52), width=int(rng.integers(4, 9)))
        # moldura da grade com chanfro; canto de cima à direita levantado (sem parafuso)
        d.rectangle((140, 520, 940, 1190), fill=CONTORNO)
        d.polygon([(150, 530), (930, 530), (900, 560), (180, 560)], fill=(120, 116, 142))
        d.polygon([(150, 530), (180, 560), (180, 1150), (150, 1180)], fill=(104, 100, 124))
        d.polygon([(150, 1180), (180, 1150), (900, 1150), (930, 1180)], fill=(54, 52, 70))
        d.polygon([(930, 530), (930, 1180), (900, 1150), (900, 560)], fill=(64, 62, 82))
        d.rectangle((180, 560, 900, 1150), fill=(4, 3, 8))
        d.polygon([(940, 500), (900, 520), (944, 560)], fill=(6, 4, 10))  # canto empenado: frestinha escura
        for (sx, sy) in ((165, 545), (915, 545), (165, 1165), (915, 1165)):
            if (sx, sy) == (915, 545):
                d.ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=(8, 6, 12))  # só o furo
                continue
            d.ellipse((sx - 11, sy - 11, sx + 11, sy + 11), fill=(150, 146, 170), outline=CONTORNO, width=3)
            d.line((sx - 7, sy - 3, sx + 7, sy + 3), fill=(60, 56, 76), width=3)
        # cabeceira da cama, com o parafuso que caiu e um montinho de poeira
        d.rounded_rectangle((30, 1500, 1050, 2100), radius=60, fill=MADEIRA, outline=CONTORNO, width=10)
        _veios(d, (50, 1520, 1030, 2000), MADEIRA, rng, n=22, vertical=False, amp=6, nos=False)
        d.line((70, 1518, 1010, 1518), fill=_tom(MADEIRA, 1.4), width=6)
        d.ellipse((610, 1492, 650, 1508), fill=(150, 146, 170), outline=CONTORNO, width=3)  # parafuso
        d.line((646, 1500, 690, 1496), fill=(150, 146, 170), width=6)
        for _ in range(26):
            x, y = rng.uniform(380, 560), rng.uniform(1494, 1512)
            r = rng.uniform(2, 5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(110, 100, 120))
        d.rounded_rectangle((120, 1780, 980, 2100), radius=120, fill=(104, 96, 136), outline=CONTORNO, width=8)  # travesseiro
        d.arc((200, 1800, 600, 1960), 190, 330, fill=(130, 122, 164), width=6)
        # luz azul do celular vindo de baixo
        img.alpha_composite(brilho(700, TELA, 0.22), (W // 2 - 700, H - 760))
        ys = np.arange(H, dtype=np.float32)[:, None]
        img.alpha_composite(_rgba(np.clip((700 - ys) / 700, 0, 1) * 120 * np.ones((1, W)), (6, 4, 12)))
        rng2 = np.random.default_rng(54)
        self.duto_part = rng2.uniform(size=(40, 5))
        return img.convert("RGB")

    def plano_duto(self, t, lt, beat, estado):
        img = self.base_duto.copy()
        d = ImageDraw.Draw(img)
        tensao = max(0.0, (estado.get("bpm", 90) - 100) / 50)
        sopro = max(0.0, math.sin(2 * math.pi * t / 3.4)) ** 2 * (0.6 + 0.4 * tensao)  # algo respira lá dentro
        if beat.get("sfx") == "susto" and lt < 1.0:
            sopro = max(sopro, 1.0 - lt)
        # aletas (vibram um pouco no sopro)
        for i in range(8):
            y = 576 + i * 70 + (math.sin(t * 40 + i) * 2.0 * sopro)
            d.rectangle((180, y, 900, y + 32), fill=(76, 72, 96))
            d.line((180, y, 900, y), fill=(128, 122, 150), width=6)
            d.rectangle((180, y + 32, 900, y + 42), fill=(36, 34, 50))
            d.line((180, y + 42, 900, y + 42), fill=(80, 92, 150), width=3)  # luz do celular por baixo
            d.line((180, y + 32, 900, y + 32), fill=CONTORNO, width=3)
        # poeira saindo das frestas e caindo
        for i, (u, v, w, s, r) in enumerate(self.duto_part):
            per = 2.2 + v * 2.0
            idade = (t + w * per) % per
            fenda = 576 + (i % 8) * 70 + 46
            x = 200 + u * 680 + (s - 0.5) * 60 * sopro * idade + math.sin(t * 2 + i) * 4
            y = fenda + 40 * idade + 70 * idade * idade
            if y > 1490:
                continue
            k = min(1.0, 0.35 + sopro + 0.3 * (idade < 0.4))
            rr = 2 + r * 3
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=_mix((40, 34, 50), (170, 160, 190), k))
        # fio de teia no canto de baixo, empurrado pelo ar
        ang = 0.25 * math.sin(t * 1.1) + 0.6 * sopro
        x0, y0 = 196, 1140
        pts = [(x0 + math.sin(ang) * s * 1.0, y0 + s) for s in range(0, 170, 17)]
        pts = [(x + math.sin(ang * 1.8) * (k * 3), y) for k, (x, y) in enumerate(pts)]
        d.line(pts, fill=(150, 146, 170), width=2)
        hx, hy = pts[-1]
        d.ellipse((hx - 9, hy - 6, hx + 9, hy + 8), fill=(120, 114, 136))
        # lascas de tinta caindo de vez em quando
        f = (t % 5.3) / 5.3
        if f < 0.5:
            yy = 1160 + (f / 0.5) ** 2 * 340
            xx = 760 + math.sin(t * 4) * 18
            d.polygon([(xx, yy), (xx + 12, yy + 4 * math.sin(t * 9)), (xx + 5, yy + 9)], fill=(118, 108, 140))
        return img

    # ================================================================== COZINHA (só a luz da geladeira aberta)
    def _base_cozinha(self):
        rng = np.random.default_rng(59)
        img = gradiente_vertical(W, H, (18, 14, 30), (12, 9, 20)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 1310), fill=(30, 24, 46))
        # azulejos entre o balcão e os armários e atrás da geladeira
        d.rectangle((0, 660, 600, 1010), fill=(54, 58, 80))
        for x in range(0, 600, 58):
            d.line((x, 660, x, 1010), fill=(34, 36, 54), width=3)
        for y in range(660, 1010, 58):
            d.line((0, y, 600, y), fill=(34, 36, 54), width=3)
        # janela basculante em cima da pia
        d.rectangle((110, 690, 420, 930), fill=(52, 40, 70), outline=CONTORNO, width=8)
        d.rectangle((126, 706, 404, 914), fill=(22, 24, 52))
        for (x, y) in ((150, 860), (196, 830), (300, 870), (350, 820), (230, 880)):
            d.rectangle((x, y, x + 14, y + 18), fill=(255, 206, 120) if x % 3 else (130, 150, 210))
        for y in (775, 845):
            d.rectangle((126, y - 6, 404, y + 6), fill=(52, 40, 70), outline=CONTORNO, width=3)
        # armários de cima
        d.rectangle((0, 330, 600, 660), fill=(58, 44, 70), outline=CONTORNO, width=8)
        for x0 in (0, 200, 400):
            d.rectangle((x0 + 14, 346, x0 + 186, 644), fill=(66, 50, 80), outline=CONTORNO, width=5)
            d.rounded_rectangle((x0 + (160 if x0 < 400 else 24), 600, x0 + (172 if x0 < 400 else 36), 636), radius=4, fill=(150, 130, 96))
        # balcão com pia, torneira, escorredor com louça, fruteira
        d.rectangle((0, 1000, 600, 1040), fill=(84, 82, 104), outline=CONTORNO, width=6)
        d.rectangle((120, 1004, 420, 1030), fill=(34, 36, 50), outline=CONTORNO, width=3)  # cuba
        d.line((300, 1004, 300, 930), fill=(150, 150, 170), width=14)
        d.line((300, 934, 250, 934), fill=(150, 150, 170), width=14)
        d.ellipse((240, 928, 262, 950), fill=(150, 150, 170))
        self.coz_bica = (250, 948)
        d.rectangle((440, 930, 590, 1000), outline=(130, 130, 150), width=4)
        for k in range(4):
            d.ellipse((450 + k * 30, 880, 486 + k * 30, 1000), fill=(160, 156, 180), outline=CONTORNO, width=3)
        d.chord((20, 930, 110, 1010), 180, 360, fill=(120, 80, 60), outline=CONTORNO, width=3)
        for (x, cor) in ((40, (200, 80, 60)), (64, (220, 180, 70)), (84, (120, 160, 70))):
            d.ellipse((x - 14, 940, x + 14, 968), fill=cor, outline=CONTORNO, width=2)
        d.rectangle((0, 1040, 600, 1310), fill=(50, 38, 62), outline=CONTORNO, width=8)
        for x0 in (0, 200, 400):
            d.rectangle((x0 + 14, 1056, x0 + 186, 1296), fill=(58, 44, 70), outline=CONTORNO, width=5)
            d.rounded_rectangle((x0 + 80, 1070, x0 + 120, 1082), radius=4, fill=(150, 130, 96))
        # relógio de parede (o ponteiro anda a cada quadro)
        self.coz_rel = (760, 240)
        d.ellipse((690, 170, 830, 310), fill=(150, 144, 170), outline=CONTORNO, width=7)
        for k in range(12):
            a = k / 12 * 2 * math.pi
            d.line((760 + math.cos(a) * 54, 240 + math.sin(a) * 54, 760 + math.cos(a) * 62, 240 + math.sin(a) * 62), fill=(40, 34, 50), width=4)
        # geladeira: corpo, vão iluminado, congelador, prateleiras e potes
        d.rectangle((610, 380, 970, 1310), fill=(110, 112, 134), outline=CONTORNO, width=8)
        interior = gradiente_vertical(320, 880, (232, 240, 255), (150, 168, 200)).convert("RGBA")
        img.alpha_composite(interior, (630, 400))
        d = ImageDraw.Draw(img)
        d.rectangle((630, 400, 950, 1280), outline=(70, 74, 96), width=4)
        d.rectangle((646, 414, 934, 560), fill=(206, 214, 232), outline=(120, 126, 150), width=4)
        d.rectangle((660, 430, 920, 530), outline=(170, 180, 204), width=3)
        for x in (690, 760, 840, 900):  # gelo
            d.line((x, 532, x + 4, 548), fill=(240, 246, 255), width=4)
        for y in (720, 900, 1070):
            d.line((636, y, 944, y), fill=(120, 140, 180), width=6)
            d.line((636, y - 5, 944, y - 5), fill=(240, 248, 255), width=2)
        d.rounded_rectangle((660, 590, 730, 716), radius=10, fill=(170, 200, 230), outline=(80, 90, 120), width=3)  # jarra
        d.rectangle((664, 640, 726, 712), fill=(130, 170, 220))
        d.rounded_rectangle((760, 650, 880, 716), radius=10, fill=(200, 120, 90), outline=(80, 70, 80), width=3)  # pote
        d.rectangle((756, 642, 884, 660), fill=(220, 220, 236), outline=(80, 70, 80), width=2)
        d.ellipse((680, 820, 800, 896), fill=(220, 220, 236), outline=(80, 90, 120), width=3)  # prato tampado
        d.rounded_rectangle((820, 800, 910, 896), radius=12, fill=(160, 200, 150), outline=(70, 90, 80), width=3)
        d.rounded_rectangle((660, 990, 760, 1066), radius=8, fill=(230, 200, 120), outline=(90, 80, 60), width=3)
        d.rounded_rectangle((650, 1090, 930, 1270), radius=10, fill=(176, 200, 214), outline=(90, 100, 120), width=4)  # gaveta
        for (x, y) in ((700, 1150), (770, 1180), (860, 1140)):
            d.ellipse((x - 34, y - 26, x + 34, y + 26), fill=(110, 170, 110), outline=(60, 90, 70), width=3)
        # chão de cerâmica
        vx, vy = 540, 700
        for xb in range(-1800, 3000, 220):
            d.line((vx + (xb - vx) * (1310 - vy) / (H - vy), 1310, xb, H), fill=(24, 18, 32), width=3)
        for y in (1350, 1420, 1520, 1660, 1850):
            d.line((0, y, W, y), fill=(24, 18, 32), width=3)
        d.line((0, 1310, W, 1310), fill=CONTORNO, width=6)
        # luz da geladeira no chão, nos armários e no balcão
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        dl.polygon([(630, 1310), (950, 1310), (1000, H), (60, H)], fill=(200, 220, 255, 70))
        dl.polygon([(600, 330), (600, 1310), (520, 1310), (520, 330)], fill=(200, 220, 255, 30))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(30)))
        self.coz_halo = brilho(520, (210, 226, 255), 0.3)
        self.coz_nevoa = brilho(110, (220, 232, 255), 0.22)
        return img.convert("RGB")

    def plano_cozinha(self, t, lt, beat, estado):
        img = self.base_cozinha.copy()
        k = 0.92 + 0.05 * math.sin(t * 31) * math.sin(t * 1.7)
        if beat.get("sfx") == "susto" and lt < 0.6:
            k *= 0.4 + 0.6 * (lt / 0.6)
        _colar(img, self.coz_halo, (790 - 520, 840 - 520), k)
        d = ImageDraw.Draw(img)
        # porta da geladeira aberta, rangendo devagar
        s = 0.5 + 0.5 * math.sin(t * 0.7)
        xo = 1110 + 30 * s
        d.polygon([(970, 380), (xo, 320), (xo, 1400), (970, 1310)], fill=(118, 122, 146), outline=CONTORNO)
        d.line([(970, 380), (xo, 320), (xo, 1400), (970, 1310)], fill=CONTORNO, width=8)
        for j, (ya, yb) in enumerate(((560, 520), (860, 840), (1160, 1160))):
            d.line((984, ya, xo - 10, yb - 20), fill=(196, 206, 228), width=8)
            for q in range(3):  # garrafas e ovos na porta (sem rótulo)
                bx = 994 + q * (xo - 1010) / 3
                by = ya + (yb - ya) * (bx - 984) / max(1, xo - 994)
                if j == 0:
                    d.ellipse((bx, by - 30, bx + 26, by - 4), fill=(236, 226, 206), outline=CONTORNO, width=2)
                else:
                    d.rounded_rectangle((bx, by - 110, bx + 30, by - 4), radius=10,
                                        fill=((90, 140, 110), (150, 80, 90), (180, 170, 120))[q], outline=CONTORNO, width=3)
        # névoa fria escorrendo da geladeira pelo chão
        for i in range(6):
            f = ((t * 0.18 + i / 6) % 1.0)
            nx = 820 - f * 520 + math.sin(t + i) * 30
            ny = 1290 + f * 360
            _colar(img, self.coz_nevoa, (int(nx - 110), int(ny - 110)), math.sin(f * math.pi) * k)
        d = ImageDraw.Draw(img)
        # torneira pingando
        bx, by = self.coz_bica
        f = (t % 1.7) / 1.7
        if f < 0.35:
            d.ellipse((bx - 5, by + 2, bx + 5, by + 2 + 6 + f * 30), fill=(150, 180, 230))
        elif f < 0.55:
            yy = by + (f - 0.35) / 0.2 * 70
            d.ellipse((bx - 5, yy, bx + 5, yy + 14), fill=(150, 180, 230))
        elif f < 0.7:
            r = (f - 0.55) / 0.15 * 22
            d.arc((bx - r, by + 66, bx + r, by + 78), 180, 360, fill=(150, 180, 230), width=3)
        # ponteiros do relógio
        cx, cy = self.coz_rel
        hora = estado.get("relogio", "03:12")
        try:
            hh, mm = (int(v) for v in hora.split(":"))
        except ValueError:
            hh, mm = 3, 12
        for (ang, comp, larg) in (((hh % 12 + mm / 60) / 12, 32, 7), (mm / 60, 48, 5), (int(t) / 60, 52, 2)):
            a = ang * 2 * math.pi - math.pi / 2
            d.line((cx, cy, cx + math.cos(a) * comp, cy + math.sin(a) * comp), fill=(30, 24, 36) if larg > 2 else (200, 60, 60), width=larg)
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(30, 24, 36))
        self._poeira_feixe(d, (620, 400, 960, 1300), t, 14, 59, cor=(230, 240, 255))
        return img

    # ================================================================== SALA (janela e o prédio da frente)
    def _montar_sala(self):
        rng = np.random.default_rng(61)
        self.sala_jan = (120, 380, 800, 1180)
        jw, jh = 680, 800
        # prédio da frente: fachada com sacadas e janelas (acesas, apagadas, TV)
        pr = Image.new("RGBA", (jw, jh), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pr)
        dp.rectangle((40, 170, 640, jh), fill=(30, 26, 50), outline=(14, 12, 24), width=4)
        dp.rectangle((40, 150, 640, 176), fill=(36, 32, 58))
        dp.rectangle((470, 90, 560, 150), fill=(30, 26, 50))  # caixa d'água
        dp.ellipse((466, 80, 564, 104), fill=(36, 32, 58))
        self.sala_antena = (520, 52)
        dp.line((520, 90, 520, 52), fill=(30, 26, 50), width=4)
        self.sala_janelas = []
        for r_, y in enumerate(range(210, jh, 110)):
            for c_, x in enumerate(range(70, 620, 140)):
                dp.rectangle((x, y, x + 90, y + 66), fill=(18, 16, 32), outline=(12, 10, 20), width=3)
                dp.rectangle((x - 14, y + 66, x + 104, y + 80), fill=(40, 36, 62))  # sacada
                for gx in range(x - 10, x + 104, 12):
                    dp.line((gx, y + 80, gx, y + 100), fill=(44, 40, 66), width=2)
                dp.line((x - 14, y + 100, x + 104, y + 100), fill=(44, 40, 66), width=3)
                r = rng.random()
                tipo = "acesa" if r < 0.2 else ("tv" if r < 0.3 else ("apaga" if r < 0.36 else "escura"))
                self.sala_janelas.append((x + 6, y + 6, x + 84, y + 60, tipo, rng.uniform(0, 9)))
                if tipo == "acesa":
                    dp.rectangle((x + 6, y + 6, x + 84, y + 60), fill=(255, 196, 110))
                    dp.line((x + 45, y + 6, x + 45, y + 60), fill=(150, 100, 60), width=3)
        self.sala_predio = pr
        noite = gradiente_vertical(jw, jh, (14, 16, 44), (44, 32, 76)).convert("RGBA")
        dn = ImageDraw.Draw(noite)
        for _ in range(30):
            x, y = rng.uniform(0, jw), rng.uniform(0, 160)
            dn.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=(200, 200, 240))
        noite.alpha_composite(brilho(70, (220, 220, 255), 0.4), (90 - 70, 70 - 70))
        dn.ellipse((70, 50, 110, 90), fill=(232, 228, 206), outline=CONTORNO, width=3)
        self.sala_noite = noite.convert("RGB")
        self.sala_aurora = gradiente_vertical(jw, jh, (60, 70, 140), (240, 150, 130))
        self.sala_ceus = {}
        # sala: parede, rodapé, piso, rack com TV, planta, sofá de costas
        img = gradiente_vertical(W, H, (26, 20, 42), (18, 14, 30)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 200), fill=(16, 12, 26))
        d.line((0, 200, W, 200), fill=CONTORNO, width=5)
        _desgaste(img, [(0, 210, W, 1200, 16)], rng)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1220, W, 1256), fill=(40, 30, 54))
        d.line((0, 1220, W, 1220), fill=CONTORNO, width=4)
        _piso(d, (0, 1256, W, H), (540, 700), (32, 24, 40), rng, passo=140)
        d.line((0, 1256, W, 1256), fill=CONTORNO, width=5)
        x0, y0, x1, y1 = self.sala_jan
        d.rectangle((x0 - 22, y0 - 22, x1 + 22, y1 + 22), fill=(52, 40, 70), outline=CONTORNO, width=8)
        d.rectangle((x0 - 34, y1 + 14, x1 + 34, y1 + 44), fill=(64, 50, 84), outline=CONTORNO, width=6)
        d.line((x0 - 60, y0 - 46, x1 + 60, y0 - 46), fill=(110, 96, 80), width=10)
        # TV desligada no rack, refletindo a janela
        d.rectangle((830, 1080, 1080, 1230), fill=(50, 36, 62), outline=CONTORNO, width=6)
        d.line((830, 1150, 1080, 1150), fill=CONTORNO, width=4)
        d.rectangle((850, 780, 1080, 1060), fill=(10, 10, 14), outline=(60, 60, 76), width=6)
        d.polygon([(870, 800), (960, 800), (900, 1040), (870, 1040)], fill=(22, 24, 40))
        d.rectangle((940, 1060, 990, 1080), fill=(40, 40, 50))
        self.sala_led = (1060, 1050)
        # planta alta
        d.polygon([(20, 1180), (110, 1180), (100, 1250), (30, 1250)], fill=(120, 70, 56), outline=CONTORNO)
        for k in range(9):
            a = -math.pi / 2 + (k - 4) * 0.26
            comp = 260 + 60 * math.sin(k * 1.7)
            ex, ey = 64 + math.cos(a) * comp * 0.5, 1180 + math.sin(a) * comp
            d.line((64, 1180, ex, ey), fill=(40, 70, 60), width=6)
            d.ellipse((ex - 22, ey - 40, ex + 22, ey + 40), fill=(46, 84, 70), outline=CONTORNO, width=3)
        # luz da lua da janela no chão
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        dl.polygon([(160, 1270), (780, 1270), (900, 1520), (200, 1520)], fill=LUA + (34,))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(img)
        # sofá de costas, com a manta jogada por cima
        d.rounded_rectangle((-40, 1440, W + 40, 2000), radius=80, fill=(58, 44, 80), outline=CONTORNO, width=8)
        for x in (60, 400, 740):
            d.rounded_rectangle((x, 1400, x + 300, 1520), radius=60, fill=(66, 50, 90), outline=CONTORNO, width=6)
        manta = [(560, 1420), (760, 1400), (820, 1600), (790, 1720), (700, 1700), (640, 1760), (590, 1640)]
        d.polygon(manta, fill=(120, 60, 70))
        for x in (620, 680, 740):
            d.line((x, 1420, x + 20, 1700), fill=(96, 46, 56), width=5)
        d.line(manta + [manta[0]], fill=CONTORNO, width=5)
        d.line((-40, 1446, W + 40, 1446), fill=(90, 80, 130), width=5)  # luar na borda
        self.base_sala = img.convert("RGB")
        # luz quente do corredor entrando pela esquerda (pisca com a lâmpada)
        m = Image.new("L", (520, 420), 0)
        ImageDraw.Draw(m).polygon([(0, 0), (120, 0), (520, 420), (0, 420)], fill=80)
        self.sala_leque = Image.new("RGBA", m.size, LUZ + (0,))
        self.sala_leque.putalpha(m.filter(ImageFilter.GaussianBlur(24)))

    def _ceu_sala(self, relogio):
        """Céu da janela: noite até 4h50, clareando até o sol nascer às 5h40 (regra da série)."""
        try:
            hh, mm = (int(v) for v in relogio.split(":"))
        except ValueError:
            hh, mm = 3, 12
        f = round(max(0.0, min(1.0, (hh * 60 + mm - 290) / 50)) * 20) / 20
        if f not in self.sala_ceus:
            self.sala_ceus[f] = Image.blend(self.sala_noite, self.sala_aurora, f * 0.85).convert("RGBA")
        return self.sala_ceus[f], f

    def plano_sala(self, t, lt, beat, estado):
        img = self.base_sala.copy()
        ceu, aurora = self._ceu_sala(estado.get("relogio", "03:12"))
        jan = ceu.copy()
        nuv = self.jan_nuvens.crop((int(t * 9) % self.jan_per, 0, int(t * 9) % self.jan_per + 350, 300))
        jan.alpha_composite(nuv.resize((680, 300)), (0, 10))
        jan.alpha_composite(self.sala_predio)
        d = ImageDraw.Draw(jan)
        for (a, b, c, e, tipo, fase) in self.sala_janelas:
            if tipo == "tv":
                k = 0.5 + 0.5 * math.sin(t * 6 + fase) * math.sin(t * 2.1 + fase)
                d.rectangle((a, b, c, e), fill=_mix((30, 40, 90), (160, 190, 255), k))
            elif tipo == "apaga":  # uma luz que acende e apaga sozinha do outro lado
                if ((t + fase) % 9) < 4.5:
                    d.rectangle((a, b, c, e), fill=(255, 196, 110))
        if (t % 1.6) < 0.8:
            ax, ay = self.sala_antena
            d.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(255, 60, 60))
        x0, y0, x1, y1 = self.sala_jan
        img.paste(jan.convert("RGB"), (x0, y0))
        if aurora < 0.99:
            self._escurecer(img, (x0, y0, x1, y1), 0.15 * (1 - aurora))
        d = ImageDraw.Draw(img)
        d.line((460, y0, 460, y1), fill=CONTORNO, width=14)  # caixilhos da janela de correr
        d.line((464, y0, 464, y1), fill=(80, 66, 100), width=3)
        d.rectangle((x0, y0, x1, y1), outline=CONTORNO, width=6)
        self._cortina(d, 60, 170, y0 - 40, y1 + 60, t, 1, 0.4)
        self._cortina(d, 860, 750, y0 - 40, y1 + 60, t, -1, 2.1)
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.sala_leque, (0, 1256), 0.3 + 0.7 * p)
        d = ImageDraw.Draw(img)
        lx, ly = self.sala_led
        if int(t * 0.8) % 2:
            d.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=(255, 60, 60))
        self._farol_passando(img, t, 9.1, 3.0, y=-700)
        return img

    # ================================================================== OLHO MÁGICO (a porta da entrada)
    def _montar_olho(self):
        rng = np.random.default_rng(67)
        S = 900
        hall = Image.new("RGB", (S, S), (150, 118, 92))
        d = ImageDraw.Draw(hall)
        d.rectangle((0, 0, S, 90), fill=(120, 96, 80))
        d.ellipse((380, 30, 520, 76), fill=(255, 236, 190), outline=(90, 70, 60), width=4)  # plafon
        d.rectangle((0, 620, S, S), fill=(110, 92, 80))
        vx, vy = 450, 300  # piso em xadrez, em perspectiva
        faixas = [620, 652, 694, 750, 822, 910]
        def xem(xb, y):
            return vx + (xb - vx) * (y - vy) / (910 - vy)
        for j, (ya, yb) in enumerate(zip(faixas, faixas[1:])):
            for i, xb in enumerate(range(-1500, 2400, 150)):
                if (i + j) % 2:
                    d.polygon([(xem(xb, ya), ya), (xem(xb + 150, ya), ya), (xem(xb + 150, yb), yb), (xem(xb, yb), yb)],
                              fill=(84, 70, 64))
        d.rectangle((0, 612, S, 626), fill=(90, 70, 60))
        # porta do vizinho, fechada, com capacho
        d.rectangle((310, 170, 590, 620), fill=(60, 40, 36), outline=(30, 20, 18), width=8)
        d.rectangle((300, 160, 600, 176), fill=(80, 60, 50))
        _veios(d, (320, 180, 580, 610), (80, 54, 46), rng, n=12)
        d.rectangle((356, 220, 544, 380), outline=(40, 26, 24), width=5)
        d.rectangle((356, 420, 544, 580), outline=(40, 26, 24), width=5)
        d.ellipse((540, 400, 566, 426), fill=(190, 160, 110))
        d.ellipse((444, 250, 456, 262), fill=(20, 14, 12))
        d.rectangle((420, 196, 480, 214), fill=(170, 140, 90))  # plaquinha sem número
        d.rectangle((330, 640, 570, 690), fill=(70, 50, 50))
        # escada à esquerda, descendo para o escuro
        d.polygon([(0, 140), (200, 140), (200, 620), (0, 620)], fill=(40, 30, 30))
        for k in range(7):
            y = 260 + k * 52
            d.line((0, y + 60, 200, y), fill=(90, 74, 64), width=10)
        d.line((10, 240, 210, 130), fill=(70, 56, 48), width=14)  # corrimão
        for k in range(6):
            d.line((20 + k * 34, 236 - k * 18, 20 + k * 34, 330 - k * 18), fill=(70, 56, 48), width=5)
        # botão da minuteria na parede da direita
        d.rounded_rectangle((720, 360, 772, 420), radius=6, fill=(200, 190, 170), outline=(90, 70, 60), width=3)
        self.olho_led_src = (746, 390)
        d.rectangle((736, 380, 756, 400), fill=(255, 140, 50))
        # nosso capacho (bem embaixo)
        d.rectangle((250, 790, 650, 900), fill=(90, 60, 50))
        for x in range(260, 650, 16):
            d.line((x, 796, x, 900), fill=(76, 50, 42), width=4)
        claro = np.asarray(hall, dtype=np.float32)
        escuro = claro * np.array([0.12, 0.12, 0.2], dtype=np.float32)
        # lente olho de peixe: o centro amplia, a borda espreme
        D, R = 880, 440
        yy, xx = np.mgrid[0:D, 0:D].astype(np.float32)
        dx, dy = (xx - R) / R, (yy - R) / R
        r = np.sqrt(dx * dx + dy * dy)
        rs = r * (0.5 + 0.5 * r)
        k = np.where(r > 1e-6, rs / np.maximum(r, 1e-6), 0.5)
        sx = np.clip(S / 2 + dx * k * (S / 2), 0, S - 1).astype(np.int32)
        sy = np.clip(S / 2 + dy * k * (S / 2), 0, S - 1).astype(np.int32)
        fora = r > 1
        lit = claro[sy, sx]
        dark = escuro[sy, sx]
        lit[fora] = 0
        dark[fora] = 0
        self.olho_claro = Image.fromarray(lit.astype(np.uint8), "RGB")
        self.olho_escuro = Image.fromarray(dark.astype(np.uint8), "RGB")
        del yy, xx, dx, dy, r, rs, k, sx, sy, lit, dark, claro, escuro
        # posição do LED depois da lente (inverte rs = r(0,5 + 0,5r))
        ex, ey = (self.olho_led_src[0] - S / 2) / (S / 2), (self.olho_led_src[1] - S / 2) / (S / 2)
        rs0 = math.hypot(ex, ey)
        r0 = (-0.5 + math.sqrt(0.25 + 2 * rs0)) if rs0 > 0 else 0
        self.olho_led = (540 + ex / rs0 * r0 * R, 900 + ey / rs0 * r0 * R)
        self.olho_c = (540 - R, 900 - R)
        # moldura: escuro em volta, anel de latão, reflexos no vidro e vinheta interna
        anel = Image.new("RGBA", (W, H), (4, 3, 6, 255))
        m = Image.new("L", (W, H), 255)
        ImageDraw.Draw(m).ellipse((540 - R, 900 - R, 540 + R, 900 + R), fill=0)
        ys_, xs_ = np.mgrid[0:H, 0:W].astype(np.float32)
        rr = np.sqrt((xs_ - 540) ** 2 + (ys_ - 900) ** 2) / R
        vin = np.clip((rr - 0.6) / 0.4, 0, 1) ** 2 * 230
        vin[rr > 1] = 0
        anel.putalpha(Image.fromarray(np.maximum(np.asarray(m, dtype=np.float32), vin).astype(np.uint8), "L"))
        del ys_, xs_, rr, vin
        da = ImageDraw.Draw(anel)
        da.ellipse((540 - R - 26, 900 - R - 26, 540 + R + 26, 900 + R + 26), outline=(90, 74, 50, 255), width=18)
        da.arc((540 - R - 20, 900 - R - 20, 540 + R + 20, 900 + R + 20), 200, 290, fill=(190, 160, 110, 255), width=6)
        da.arc((540 - R + 40, 900 - R + 40, 540 + R - 40, 900 + R - 40), 210, 250, fill=(255, 255, 255, 60), width=14)
        da.ellipse((540 + 190, 900 - 300, 540 + 230, 900 - 260), fill=(255, 255, 255, 50))
        self.olho_anel = anel
        self.olho_led_brilho = brilho(60, (255, 150, 60), 0.9)
        self.olho_plafon = brilho(260, (255, 236, 190), 0.35)

    def plano_olho_magico(self, t, lt, beat, estado):
        img = Image.new("RGB", (W, H), (4, 3, 6))
        # minuteria do hall: acesa com zumbido; no susto apaga e volta piscando
        k = 0.95 + 0.04 * math.sin(t * 37)
        if (t * 0.6) % 5.9 < 0.08:
            k = 0.4
        if beat.get("sfx") == "susto":
            k = 0.0 if lt < 0.9 else min(1.0, (lt - 0.9) / 0.6) * ((lt * 14) % 2 > 0.6)
        q = round(k * 10) / 10
        chave = ("olho", q)
        if chave not in self._esc:
            self._esc[chave] = Image.blend(self.olho_escuro, self.olho_claro, q)
        tr = int(math.sin(t * 1.3) * 4 + math.sin(t * 23) * max(0.0, (estado.get("bpm", 90) - 110) / 40) * 2)
        ox, oy = self.olho_c
        img.paste(self._esc[chave], (ox + tr, oy + int(math.cos(t * 1.1) * 3)))
        _colar(img, self.olho_plafon, (540 - 260 + tr, 900 - 440 - 120), k)
        lx, ly = self.olho_led
        _colar(img, self.olho_led_brilho, (int(lx - 60 + tr), int(ly - 60)), 0.5 + 0.5 * math.sin(t * 2.5))
        img.paste(self.olho_anel, (0, 0), self.olho_anel)
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(67)
        for i in range(10):  # cisco no vidro
            a, r, v = rng.uniform(0, 6.3), rng.uniform(0, 380), rng.uniform(0.05, 0.2)
            a += t * v
            x, y = 540 + math.cos(a) * r, 900 + math.sin(a) * r
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(60, 56, 50))
        return img

    # ================================================================== TELA APAGADA (o celular no escuro, refletindo)
    def _montar_tela_apagada(self):
        cw, ch = 836, 1560
        spr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch + 80), radius=78, fill=(8, 8, 11), outline=(74, 76, 90), width=5)
        d.rounded_rectangle((-2, 260, 4, 380), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((cw - 5, 300, cw + 2, 400), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((18, 18, cw - 18, ch + 60), radius=62, fill=(6, 6, 10))
        d.ellipse((404, 36, 432, 64), fill=(2, 2, 4))
        self.apag_cel = spr
        self.apag_mask = Image.new("L", (800, ch), 0)
        ImageDraw.Draw(self.apag_mask).rounded_rectangle((0, 0, 799, ch + 60), radius=62, fill=255)
        # reflexo: o teto, a grade do duto atrás e o próprio rosto (olhos arregalados)
        ref = Image.new("RGBA", (900, 1700), (0, 0, 0, 0))
        r = ImageDraw.Draw(ref)
        r.rectangle((0, 0, 900, 1700), fill=(30, 30, 48, 255))
        r.rectangle((560, 150, 820, 330), fill=(52, 52, 74, 255))  # grade do duto (invertida no espelho)
        r.rectangle((576, 166, 804, 314), fill=(10, 10, 16, 255))
        for k in range(5):
            r.line((580, 180 + k * 28, 800, 180 + k * 28), fill=(64, 64, 88, 255), width=8)
        r.ellipse((440, 1100, 900, 1700), fill=(40, 40, 62, 255))  # travesseiro
        r.polygon([(120, 1250), (780, 1250), (900, 1700), (0, 1700)], fill=(26, 26, 40, 255))  # ombros
        r.ellipse((250, 520, 650, 1080), fill=(62, 64, 88, 255))  # rosto
        r.ellipse((214, 740, 270, 860), fill=(56, 58, 82, 255))
        r.ellipse((630, 740, 686, 860), fill=(56, 58, 82, 255))
        r.polygon([(230, 760), (240, 520), (330, 440), (460, 420), (600, 470), (680, 600), (670, 760),
                   (620, 600), (520, 560), (400, 580), (300, 640)], fill=(18, 18, 28, 255))  # cabelo
        r.rectangle((380, 1040, 520, 1260), fill=(52, 54, 76, 255))  # pescoço
        for (cx, sobe) in ((365, 1), (535, -1)):  # olhos arregalados, sobrancelhas de medo
            r.ellipse((cx - 50, 730, cx + 50, 800), fill=(140, 146, 172, 255))
            r.ellipse((cx - 20, 744, cx + 20, 788), fill=(16, 16, 26, 255))
            r.ellipse((cx - 8, 750, cx + 2, 760), fill=(220, 226, 245, 255))
            r.line((cx - 56, 690 + sobe * 14, cx + 56, 690 - sobe * 14), fill=(22, 22, 32, 255), width=12)
        r.line((450, 800, 438, 900, 462, 906), fill=(44, 46, 66, 255), width=6)  # nariz
        r.ellipse((420, 950, 480, 1000), fill=(18, 16, 26, 255))  # boca entreaberta
        a = ref.getchannel("A").point(lambda v: int(v * 0.42))
        ref.putalpha(a)
        self.apag_ref = ref
        self.apag_grade = (560, 330)  # de onde a poeira cai, no reflexo
        fundo = Image.blend(self.fundo_celular, Image.new("RGB", (W, H), (2, 2, 6)), 0.6)
        self.apag_fundo = fundo
        self.apag_led = brilho(26, (90, 150, 255), 0.9)

    def plano_tela_apagada(self, t, lt, beat, estado):
        img = self.apag_fundo.copy()
        ox = 0
        if beat.get("sfx") == "vibra" and lt < 1.0 and (lt % 0.35) < 0.22:
            ox = int(math.sin(lt * 110) * 7)
        tensao = max(0.0, (estado.get("bpm", 90) - 100) / 50)
        oy = int(math.sin(t * 1.3) * 5 + math.sin(t * 27) * 2 * tensao)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, True)
        px, py = self.cel_x + ox, self.cel_y + oy
        img.paste(self.apag_cel, (px, py), self.apag_cel)
        # reflexo dentro da tela (anda ao contrário da mão) e poeira caindo da grade refletida
        sx, sy = px + 18, py + 18
        tela = Image.new("RGBA", (800, 1560), (6, 6, 10, 255))
        rx, ry = int(-50 - ox * 2 + math.sin(t * 0.7) * 10), int(-40 - oy * 2)
        tela.paste(self.apag_ref, (rx, ry), self.apag_ref)
        dt = ImageDraw.Draw(tela)
        gx, gy = self.apag_grade
        for i in range(12):
            per = 2.0 + (i % 4) * 0.5
            idade = (t + i * 0.37) % per
            x = gx + rx + 20 + (i * 53) % 220 + math.sin(t * 2 + i) * 4
            y = gy + ry + 30 * idade + 90 * idade * idade
            if y < 1500:
                dt.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(90, 92, 120, 255))
        g = int(((t * 60) % 1500) - 500)
        tela.paste(self.reflexo, (g, -60), self.reflexo)
        img.paste(tela.convert("RGB"), (sx, sy), self.apag_mask)
        # LED de notificação piscando na borda de cima
        d = ImageDraw.Draw(img)
        if (t % 2.0) < 0.25:
            d.ellipse((px + 600, py + 40, px + 612, py + 52), fill=(120, 170, 255))
            _colar(img, self.apag_led, (px + 606 - 26, py + 46 - 26), 1.0)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, False)
        return img

    # ================================================================== ENTRADA (porta da rua, de dentro; Parte 4)
    def _base_entrada(self):
        rng = np.random.default_rng(91)
        img = Image.new("RGBA", (W, H), _tom(PAREDE, 0.85) + (255,))
        d = ImageDraw.Draw(img)
        base = _tom(PAREDE, 0.85)
        for x in range(0, W, 140):
            d.rectangle((x, 0, x + 66, H), fill=_tom(base, 1.07))
        d.rectangle((0, 1560, W, H), fill=PISO)
        for x in range(-400, 1500, 180):
            d.line((540 + (x - 540) * 0.35, 1560, x, H), fill=_tom(PISO, 1.3), width=3)
        # porta da rua: metal fosco, batente, fechadura e correntinha
        d.rectangle((230, 250, 850, 1580), fill=CONTORNO)
        d.rectangle((250, 270, 830, 1580), fill=(70, 58, 86))
        _veios(d, (260, 280, 820, 1570), (70, 58, 86), rng, n=10, vertical=True, amp=3, nos=False)
        d.rectangle((250, 270, 830, 300), fill=_tom((70, 58, 86), 1.3))
        d.ellipse((520, 560, 560, 600), fill=(20, 16, 28), outline=LATAO, width=6)  # olho mágico
        d.rounded_rectangle((690, 860, 800, 1010), radius=18, fill=(96, 90, 108), outline=CONTORNO, width=5)  # fechadura
        d.ellipse((730, 900, 760, 930), fill=(10, 8, 14))
        d.rectangle((300, 800, 330, 830), fill=LATAO)  # pino da corrente
        # placa do prédio ao lado
        d.rectangle((880, 600, 1040, 700), fill=(190, 150, 50), outline=CONTORNO, width=4)
        d.text((960, 650), "NÃO ABRA", font=fonte("black", 26), fill=(30, 22, 14), anchor="mm")
        # frestas de luz (escada) embaixo da porta
        d.rectangle((250, 1568, 830, 1582), fill=(255, 190, 110))
        # chaveiro na parede com um gancho vazio
        d.rounded_rectangle((60, 700, 210, 790), radius=14, fill=MADEIRA, outline=CONTORNO, width=5)
        for k, x in enumerate((90, 135, 180)):
            d.line((x, 720, x, 750), fill=LATAO, width=6)
        # sapateira e tapete
        d.rectangle((60, 1330, 220, 1560), fill=MADEIRA, outline=CONTORNO, width=6)
        for y in (1400, 1480):
            d.line((60, y, 220, y), fill=CONTORNO, width=5)
        d.ellipse((90, 1350, 190, 1390), fill=(150, 60, 70))
        d.rounded_rectangle((300, 1640, 780, 1840), radius=30, fill=(120, 50, 70), outline=CONTORNO, width=6)
        d.text((540, 1740), "BEM-VINDO", font=fonte("black", 54), fill=(220, 190, 170), anchor="mm")
        ys = np.arange(H, dtype=np.float32)[:, None]
        img.alpha_composite(_rgba(np.clip((ys - 1000) / 900, 0, 1) * 140 * np.ones((1, W)), (6, 4, 12)))
        return img.convert("RGB")

    def plano_entrada(self, t, lt, beat, estado):
        img = self.base_entrada.copy()
        d = ImageDraw.Draw(img)
        p = self._pisca(t, lt, beat, estado)
        bat = beat.get("batendo", False)
        tremor = 0
        if bat:  # batidas: a porta toda treme a cada ~1,1 s
            f = (t * 0.9) % 1.0
            tremor = max(0.0, 1.0 - f * 6) * 7
        sx = math.sin(t * 60) * tremor
        # luz da escada pela fresta, pulsando
        d.rectangle((250, 1568, 830, 1582), fill=_mix((60, 40, 30), (255, 190, 110), p))
        for i in range(14):
            x = 270 + i * 40 + sx
            d.line((x, 1582, x - 20 + (i % 3) * 20, 1620 + 20 * math.sin(t * 2 + i)), fill=(120, 80, 50), width=2)
        # correntinha balançando
        cx, cy = 315 + sx, 815
        for k in range(10):
            ang = 0.18 * math.sin(t * 3.1 + k * 0.4) + (0.3 * math.sin(t * 50) if bat and tremor > 1 else 0)
            x = cx + 30 + k * 36 + math.sin(ang) * 6
            y = cy + 30 * math.sin(k / 9 * 3.1) + k * 2 + math.cos(t * 3 + k) * 2
            d.ellipse((x - 12, y - 8, x + 12, y + 8), outline=LATAO, width=5)
        # olho mágico: brilho de luz passando do outro lado
        br = 0.4 + 0.6 * max(0.0, math.sin(t * 2.3)) ** 3
        d.ellipse((528, 568, 552, 592), fill=_mix((8, 6, 12), (255, 200, 130), br * p))
        # mão na maçaneta/trinco quando a Mãe pede: trinco girando de leve
        ang = 0.5 * math.sin(t * 4) * (1 if bat else 0.15)
        d.line((745, 930, 745 + 40 * math.cos(ang), 930 + 40 * math.sin(ang)), fill=(200, 190, 210), width=12)
        # poeira no ar quente da fresta
        self._poeira_feixe(d, (260, 1400, 820, 1566), t, 18, 7)
        return img

    # ================================================================== RETRATO (foto da avó, 1994; Parte 4)
    def _base_retrato(self):
        rng = np.random.default_rng(92)
        img = Image.new("RGBA", (W, H), _tom(PAREDE, 0.8) + (255,))
        d = ImageDraw.Draw(img)
        base = _tom(PAREDE, 0.8)
        for x in range(0, W, 150):
            d.rectangle((x, 0, x + 72, H), fill=_tom(base, 1.08))
        _desgaste(img, [(60, 1500, 1020, 1900, 16)], rng, cor=(30, 24, 40))
        d = ImageDraw.Draw(img)
        # moldura de madeira
        d.rectangle((150, 380, 930, 1380), fill=CONTORNO)
        d.rectangle((170, 400, 910, 1360), fill=MADEIRA)
        _veios(d, (170, 400, 910, 1360), MADEIRA, rng, n=14, vertical=True, amp=4, nos=False)
        d.rectangle((250, 480, 830, 1260), fill=(206, 190, 160))  # passe-partout
        # a foto, desbotada (tons de sépia)
        d.rectangle((290, 520, 790, 1160), fill=(150, 126, 96))
        d.rectangle((290, 520, 790, 760), fill=(170, 150, 120))
        # parede e a grade do duto ao fundo da foto
        d.rectangle((560, 560, 760, 700), fill=CONTORNO)
        for i in range(5):
            d.rectangle((570, 575 + i * 25, 750, 590 + i * 25), fill=(120, 110, 100))
        # a avó: de pé, vestido estampado, cabelo preso, sorriso
        d.polygon([(450, 1160), (470, 860), (610, 860), (630, 1160)], fill=(112, 78, 70))
        for k in range(18):
            x, y = rng.uniform(470, 610), rng.uniform(870, 1150)
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(170, 130, 100))
        d.rectangle((488, 760, 592, 870), fill=(130, 90, 78))
        d.line((470, 880, 430, 1040), fill=PELE, width=24)
        d.line((610, 880, 650, 1040), fill=PELE, width=24)
        d.ellipse((470, 640, 610, 790), fill=(176, 134, 104), outline=CONTORNO, width=4)
        d.ellipse((460, 620, 620, 710), fill=(90, 78, 74))
        d.ellipse((505, 700, 520, 712), fill=CONTORNO)
        d.ellipse((560, 700, 575, 712), fill=CONTORNO)
        d.arc((510, 725, 570, 765), 20, 160, fill=CONTORNO, width=4)
        # o bilhete escrito à mão e a plaquinha
        d.text((540, 1210), "Vovó, 1994", font=fonte("black", 44), fill=(80, 60, 44), anchor="mm")
        d.rectangle((420, 1300, 660, 1340), fill=LATAO, outline=CONTORNO, width=3)
        d.text((540, 1320), "NÃO ABRA PRA ELA", font=fonte("black", 20), fill=(40, 28, 18), anchor="mm")
        ys = np.arange(H, dtype=np.float32)[:, None]
        img.alpha_composite(_rgba(np.clip((ys - 1100) / 800, 0, 1) * 150 * np.ones((1, W)), (6, 4, 12)))
        return img.convert("RGB")

    def plano_retrato(self, t, lt, beat, estado):
        img = self.base_retrato.copy()
        d = ImageDraw.Draw(img)
        tensao = max(0.0, (estado.get("bpm", 90) - 100) / 50)
        # reflexo da luz do celular varrendo o vidro
        gx = 170 + ((t * 120) % 1100) - 100
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        do = ImageDraw.Draw(ov)
        do.polygon([(gx, 400), (gx + 90, 400), (gx + 10, 1360), (gx - 80, 1360)], fill=(180, 200, 255, 38))
        ov = ov.crop((170, 400, 910, 1360))
        img.paste(ov, (170, 400), ov)
        d = ImageDraw.Draw(img)
        # a grade da foto escurece e "respira": um ponto escuro que pulsa
        r = 16 + 10 * max(0.0, math.sin(2 * math.pi * t / 3.2)) ** 2 * (0.6 + tensao)
        d.ellipse((660 - r, 630 - r * 0.5, 660 + r, 630 + r * 0.5), fill=(4, 3, 8))
        # os olhos da vovó parecem seguir a câmera (pupilas andam)
        off = 3 * math.sin(t * 0.8)
        d.ellipse((508 + off, 703, 516 + off, 711), fill=(230, 220, 200))
        d.ellipse((563 + off, 703, 571 + off, 711), fill=(230, 220, 200))
        # poeira e lampejo
        self._poeira_feixe(d, (200, 440, 880, 1300), t, 20, 11, cor=(200, 190, 220))
        if beat.get("sfx") == "susto" and lt < 0.5:
            d.rectangle((170, 400, 910, 1360), fill=None, outline=(255, 230, 190), width=8)
        return img

    # ================================================================== PLANOS NOVOS (Parte 5): vao e sombra
    def plano_vao(self, t, lt, beat, estado):
        """Chão da entrada: a luz da escada pelo vão da porta. Sem sombra de pé... até a porta abrir."""
        img = gradiente_vertical(W, H, (12, 9, 20), (26, 18, 32))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1000, W, H), fill=PISO)
        for x in range(0, W, 180):  # tábuas do piso
            d.line((x, 1000, x - 120, H), fill=_tom(PISO, 0.7), width=6)
        d.rectangle((120, 150, 960, 1000), fill=_tom(MADEIRA, 0.9), outline=CONTORNO, width=10)  # porta
        d.rectangle((250, 260, 830, 520), outline=_tom(MADEIRA, 1.2), width=6)
        abre = _ease_q((lt - 0.5) / 1.2) if beat.get("abre") else 0.0
        largura = 460 + 340 * abre
        p = 0.75 + 0.25 * math.sin(t * 2.2)
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        dl.polygon([(540 - largura / 2, 1000), (540 + largura / 2, 1000), (540 + largura * 0.9, H), (540 - largura * 0.9, H)],
                   fill=(255, 190, 110, int(120 * p)))
        dl.rectangle((130, 990, 950, 1010 + int(24 * abre)), fill=(255, 210, 140, int(230 * p)))
        img.paste(luz, (0, 0), luz)
        d = ImageDraw.Draw(img)
        if beat.get("pes"):  # sombra de dois pés que aparece só no vão... a luz tem um buraco sem pés
            for x in (440, 640):
                d.ellipse((x - 46, 996, x + 46, 1012), fill=(10, 6, 16))
        # tapete e sapatos
        d.rounded_rectangle((300, 1180, 780, 1330), radius=20, fill=(90, 50, 60), outline=CONTORNO, width=6)
        d.ellipse((380, 1230, 500, 1290), fill=(30, 30, 40), outline=CONTORNO, width=5)
        d.ellipse((580, 1230, 700, 1290), fill=(30, 30, 40), outline=CONTORNO, width=5)
        self._poeira_feixe(d, (200, 1000, 880, 1500), t, 16, 5)
        return img

    def plano_sombra(self, t, lt, beat, estado):
        """Corredor visto do quarto: uma sombra de gente cresce na parede, vinda da entrada, sem ninguém à vista."""
        img = gradiente_vertical(W, H, (14, 10, 24), (30, 22, 40))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 0), (380, 520), (380, 1300), (0, H)], fill=_tom(PAREDE, 0.9))
        d.polygon([(W, 0), (700, 520), (700, 1300), (W, H)], fill=_tom(PAREDE, 0.9))
        d.polygon([(380, 1300), (700, 1300), (W, H), (0, H)], fill=PISO)
        d.rectangle((380, 520, 700, 1300), fill=(20, 14, 30), outline=CONTORNO, width=6)
        cresce = _ease_q((lt - 0.2) / 2.0) if beat.get("entra") else 0.3
        # luz quente da entrada ao fundo, e a sombra projetada no chão e na parede
        g = brilho(220, LUZ, 0.55 + 0.1 * math.sin(t * 3))
        img.paste(g, (540 - g.width // 2, 880 - g.height // 2), g)
        d = ImageDraw.Draw(img)
        alt = 300 + 900 * cresce
        sx = 540 + 40 * math.sin(t * 0.8)
        d.ellipse((sx - 70 * (0.5 + cresce), 1300 - alt - 70, sx + 70 * (0.5 + cresce), 1300 - alt + 70), fill=(6, 4, 10))
        d.polygon([(sx - 110 * (0.5 + cresce), 1300), (sx + 110 * (0.5 + cresce), 1300), (sx + 60, 1300 - alt + 60), (sx - 60, 1300 - alt + 60)], fill=(6, 4, 10))
        # rodapé de luz e poeira
        d.rectangle((380, 1290, 700, 1304), fill=(255, 190, 110))
        self._poeira_feixe(d, (380, 700, 700, 1280), t, 14, 9)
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
