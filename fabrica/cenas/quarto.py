"""Cenário da série Não Abre: quarto escuro, porta com luz quente vazando por baixo, conversa no celular.

Paleta própria (roxo-noite + laranja de corredor) para não repetir o ônibus.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, AMBAR, TEAL, brilho, gradiente_vertical, fonte

ROXO = (22, 15, 36)
ROXO_2 = (34, 24, 54)
PAREDE = (40, 30, 62)
PORTA = (70, 50, 92)
PORTA_ESC = (52, 36, 70)
LUZ = (255, 154, 60)
CONTORNO = (10, 8, 14)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Cenario:
    Y_LEGENDA = {"porta": 1760, "fresta": 560, "macaneta": 1620, "quarto": 1720, "celular": 300}
    BALANCO = 0.45  # câmera na mão, sem o balanço do ônibus
    PLANO_FINAL = "porta"
    MAOS = {"porta": "abertas", "fresta": "baixas"}
    ESTADO_INICIAL = {"chat": [], "relogio": "03:12", "bpm": 90}

    def __init__(self):
        self.brilho_luz = brilho(420, LUZ, 0.55)
        self.brilho_tela = brilho(500, (150, 170, 255), 0.25)
        self.base_porta = self._base_porta()
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        alfa = (np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = alfa.astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        self.base_quarto = self._base_quarto()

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
        tela = beat.get("tela")
        if tela and "de" in tela:
            estado["chat"] = (estado["chat"] + [tela])[-5:]

    # ------------------------------------------------ fundos fixos
    def _base_porta(self):
        img = gradiente_vertical(W, H, ROXO, (14, 10, 24))
        d = ImageDraw.Draw(img)
        # parede com rodapé
        d.rectangle((0, 1460, W, H), fill=(26, 20, 38))
        d.rectangle((0, 1440, W, 1470), fill=(48, 38, 66))
        # batente e porta
        d.rectangle((170, 230, 910, 1460), fill=(30, 22, 44))
        d.rectangle((210, 270, 870, 1430), fill=PORTA, outline=CONTORNO, width=10)
        for (x0, y0, x1, y1) in ((270, 330, 810, 820), (270, 900, 810, 1370)):
            d.rectangle((x0, y0, x1, y1), outline=PORTA_ESC, width=12)
        return img

    def _base_quarto(self):
        img = gradiente_vertical(W, H, (16, 12, 28), (10, 8, 18))
        d = ImageDraw.Draw(img)
        # janela à esquerda com a cidade
        d.rectangle((60, 380, 430, 980), fill=(18, 22, 44), outline=CONTORNO, width=12)
        rng = np.random.default_rng(3)
        for _ in range(70):
            x, y = rng.uniform(80, 410), rng.uniform(640, 960)
            d.rectangle((x, y, x + 6, y + 9), fill=(255, 214, 120) if rng.random() < 0.6 else (120, 140, 200))
        d.line((245, 380, 245, 980), fill=CONTORNO, width=10)
        d.line((60, 680, 430, 680), fill=CONTORNO, width=10)
        # porta no fundo à direita
        d.rectangle((600, 420, 930, 1210), fill=PORTA, outline=CONTORNO, width=10)
        d.ellipse((870, 800, 900, 830), fill=(150, 130, 90))
        # piso e cama em primeiro plano
        d.polygon([(0, 1210), (W, 1210), (W, H), (0, H)], fill=(24, 18, 34))
        d.rounded_rectangle((-80, 1450, 820, 2100), radius=90, fill=(58, 44, 90), outline=CONTORNO, width=12)
        d.rounded_rectangle((-60, 1420, 460, 1560), radius=60, fill=(210, 205, 225), outline=CONTORNO, width=10)
        # criado-mudo com abajur apagado
        d.rectangle((830, 1300, 1060, 1600), fill=(46, 34, 60), outline=CONTORNO, width=10)
        d.polygon([(880, 1300), (1010, 1300), (980, 1180), (910, 1180)], fill=(70, 60, 80), outline=CONTORNO)
        return img

    # ------------------------------------------------ peças
    def _faixa_luz(self, img, y, x0, x1, alt, sombra, t, forte=1.0):
        d = ImageDraw.Draw(img)
        pisca = 0.9 + 0.1 * math.sin(t * 9) * math.sin(t * 3.3)
        cor = tuple(int(c * pisca) for c in LUZ)
        d.rectangle((x0, y, x1, y + alt), fill=cor)
        g = self.brilho_luz.resize((int((x1 - x0) * 1.3), int(alt * 6 + 200)))
        img.paste(g, (int((x0 + x1) / 2 - g.width / 2), int(y + alt / 2 - g.height / 2)), g)
        if sombra:
            d = ImageDraw.Draw(img)
            meio = (x0 + x1) / 2
            larg = (x1 - x0) * 0.13
            for lado in (-1, 1):
                cx = meio + lado * (x1 - x0) * 0.12 + math.sin(t * 1.3 + lado) * 3
                d.rounded_rectangle((cx - larg / 2, y - 2, cx + larg / 2, y + alt + 2), radius=int(alt / 3), fill=(30, 16, 10))

    def _macaneta(self, d, cx, cy, ang, esc=1.0):
        r = 44 * esc
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(170, 150, 110), outline=CONTORNO, width=int(8 * esc))
        comp = 190 * esc
        x2 = cx - comp * math.cos(ang)
        y2 = cy + comp * math.sin(ang)
        d.line((cx, cy, x2, y2), fill=CONTORNO, width=int(46 * esc))
        d.line((cx, cy, x2, y2), fill=(190, 170, 128), width=int(30 * esc))
        d.ellipse((cx - 18 * esc, cy - 18 * esc, cx + 18 * esc, cy + 18 * esc), fill=(120, 104, 76))

    # ------------------------------------------------ planos
    def plano_porta(self, t, lt, beat, estado):
        img = self.base_porta.copy()
        self._faixa_luz(img, 1430, 210, 870, 26, beat.get("sombra", True), t)
        # reflexo da luz no piso
        ImageDraw.Draw(img).polygon([(210, 1456), (870, 1456), (1000, 1600), (80, 1600)], fill=(70, 44, 40))
        d = ImageDraw.Draw(img)
        # batidas sacodem a porta
        tremor = 0
        if beat.get("sfx") == "porta" and lt < 0.9:
            tremor = math.sin(lt * 70) * 7 * math.exp(-((lt * 3.6) % 1) * 3)
        if tremor:
            img = img.transform(img.size, Image.AFFINE, (1, 0, -tremor, 0, 1, 0))
            d = ImageDraw.Draw(img)
        self._macaneta(d, 790, 930, 0.0, 0.9)
        # luz do celular iluminando de baixo
        img.paste(self.brilho_tela, (W // 2 - 500, H - 420), self.brilho_tela)
        return img

    def plano_fresta(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, (14, 10, 22), (8, 6, 12))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 1060), fill=PORTA_ESC)  # base da porta, enorme
        d.rectangle((0, 1150, W, H), fill=(20, 14, 26))  # piso
        empurra = _ease(lt / 3)
        alt = 90 + 20 * empurra
        self._faixa_luz(img, 1060, -40, W + 40, alt, beat.get("sombra", False), t)
        # poeira flutuando na luz
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(11)
        for _ in range(26):
            x = (rng.uniform(0, W) + t * rng.uniform(5, 25)) % W
            y = 1060 + (rng.uniform(0, alt) + math.sin(t + x) * 6) % alt
            d.ellipse((x, y, x + 4, y + 4), fill=(255, 220, 170))
        return img

    def plano_macaneta(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, PORTA, PORTA_ESC)
        d = ImageDraw.Draw(img)
        d.rectangle((900, 0, W, H), fill=(26, 20, 38))  # batente
        d.rectangle((890, 0, 910, H), fill=(255, 160, 70))  # luz vazando pela lateral
        # gira devagar, com pequenos trancos
        ang = 0.62 * _ease((lt - 0.4) / 3.2) + 0.03 * math.sin(lt * 30) * (lt > 0.4)
        d.rounded_rectangle((520, 560, 760, 1320), radius=40, fill=(150, 130, 96), outline=CONTORNO, width=12)
        d.ellipse((600, 1130, 680, 1210), fill=(20, 16, 18))  # buraco da chave
        self._macaneta(d, 640, 840, ang, 2.0)
        return img

    def plano_quarto(self, t, lt, beat, estado):
        img = self.base_quarto.copy()
        self._faixa_luz(img, 1200, 600, 930, 10, True, t)
        img.paste(self.brilho_tela, (W // 2 - 500, H - 600), self.brilho_tela)
        return img

    def plano_celular(self, t, lt, beat, estado):
        img = self.base_quarto.copy().filter(ImageFilter.GaussianBlur(14))
        sombra = Image.new("RGBA", img.size, (0, 0, 0, 140))
        img.paste(sombra, (0, 0), sombra)
        subida = _ease(lt / 0.3)
        x0, x1 = 150, 930
        y0 = 400 + (1 - subida) * 500
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x0 - 16, y0 - 16, x1 + 16, y0 + 1500), radius=80, fill=(8, 8, 10), outline=(64, 64, 74), width=5)
        d.rounded_rectangle((x0, y0, x1, y0 + 1500), radius=66, fill=(16, 16, 22))
        # cabeçalho do app "Conversa"
        d.rectangle((x0, y0 + 60, x1, y0 + 200), fill=(26, 26, 34))
        d.ellipse((x0 + 40, y0 + 90, x0 + 120, y0 + 170), fill=(200, 120, 150))
        d.text((x0 + 62, y0 + 104), "M", font=fonte("black", 44), fill=BRANCO)
        d.text((x0 + 145, y0 + 92), "Mãe", font=fonte("black", 46), fill=BRANCO)
        on = "digitando..." if beat.get("tela", {}).get("de") == "mae" and lt < 0.5 else "online"
        d.text((x0 + 145, y0 + 146), on, font=fonte("xb", 28), fill=TEAL)
        # balões: o último aparece digitando
        f = fonte("xb", 42)
        msgs = estado.get("chat", [])
        blocos = []
        for i, m in enumerate(msgs):
            ultimo = i == len(msgs) - 1 and beat.get("tela") is m
            txt = m["texto"]
            if ultimo:
                txt = txt[: int(min(len(txt), max(0.0, lt - 0.35) * 40))]
            linhas = self._quebrar(d, txt.split(), f, 520)
            blocos.append((m["de"], linhas, ultimo))
        y = y0 + 1440
        for de, linhas, ultimo in reversed(blocos):
            alt = max(1, len(linhas)) * 56 + 50
            y -= alt + 26
            if y < y0 + 230:
                break
            larg = max([d.textlength(" ".join(l), font=f) for l in linhas] + [60]) + 60
            if de == "eu":
                bx1, bx0, cor = x1 - 40, x1 - 40 - larg, (24, 120, 112)
            else:
                bx0, bx1, cor = x0 + 40, x0 + 40 + larg, (52, 52, 66)
            if ultimo and de == "mae":
                cor = (120, 40, 48)  # mensagem nova da mãe em vermelho escuro
            d.rounded_rectangle((bx0, y, bx1, y + alt), radius=34, fill=cor)
            yy = y + 24
            for l in linhas:
                d.text((bx0 + 30, yy), " ".join(l), font=f, fill=BRANCO)
                yy += 56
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
