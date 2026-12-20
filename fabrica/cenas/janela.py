"""Cenário da série Alerta Extremo: apartamento escuro, prédio da frente pela janela, alerta vermelho no celular.

Paleta própria: azul-gelo + vermelho de alerta + amarelo de janela acesa.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte

NOITE = (10, 18, 32)
GELO = (24, 38, 60)
PREDIO = (30, 40, 58)
JANELA_APAGADA = (16, 24, 38)
JANELA_ACESA = (255, 211, 107)
VERMELHO = (232, 50, 60)
CONTORNO = (6, 8, 12)
LINHAS, COLUNAS = 9, 5
ALVO = (4, 2)  # janela da Moça (linha, coluna)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Cenario:
    Y_LEGENDA = {"quarto": 1650, "predio": 1700, "alerta": 330, "lanterna": 1650}
    BALANCO = 0.4
    PLANO_FINAL = "quarto"
    ESTADO_INICIAL = {"relogio": "03:00", "bpm": 90, "luz_frente": False}

    def __init__(self):
        self.brilho_vermelho = brilho(700, VERMELHO, 0.45)
        self.brilho_janela = brilho(160, JANELA_ACESA, 0.7)
        self.brilho_lanterna = brilho(620, (235, 240, 255), 0.9)
        self.base = self._base_quarto()
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        vento = np.convolve(ruido, np.ones(300) / 300, "same") * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
        transito = np.sin(2 * np.pi * 70 * tt) * 0.02 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * tt))
        return vento * 1.4 + transito

    def inicio_beat(self, beat, estado):
        if "luz_frente" in beat:
            estado["luz_frente"] = beat["luz_frente"]

    # ------------------------------------------------ prédio da frente
    def _predio(self, d, caixa, luz, t, moca=False, placa=None, zoom=False):
        x0, y0, x1, y1 = caixa
        d.rectangle(caixa, fill=PREDIO)
        cw = (x1 - x0) / COLUNAS
        ch = (y1 - y0) / LINHAS
        for li in range(LINHAS):
            for co in range(COLUNAS):
                wx0 = x0 + co * cw + cw * 0.18
                wy0 = y0 + li * ch + ch * 0.2
                wx1, wy1 = wx0 + cw * 0.64, wy0 + ch * 0.6
                acesa = luz and (li, co) == ALVO
                d.rectangle((wx0, wy0, wx1, wy1), fill=JANELA_ACESA if acesa else JANELA_APAGADA,
                            outline=CONTORNO, width=max(2, int(cw * 0.03)))
                if acesa and moca:
                    self._moca(d, (wx0, wy0, wx1, wy1), t, placa)
        return cw, ch

    def _moca(self, d, caixa, t, placa):
        x0, y0, x1, y1 = caixa
        w, h = x1 - x0, y1 - y0
        cx = (x0 + x1) / 2
        oscila = math.sin(t * 0.8) * w * 0.01
        # cabelo, rosto, ombros (silhueta contra a luz, só o rosto pálido)
        d.rounded_rectangle((cx - w * 0.2 + oscila, y0 + h * 0.12, cx + w * 0.2 + oscila, y0 + h * 0.75), radius=int(w * 0.15), fill=(20, 16, 18))
        d.ellipse((cx - w * 0.12 + oscila, y0 + h * 0.18, cx + w * 0.12 + oscila, y0 + h * 0.5), fill=(232, 222, 210))
        for lado in (-1, 1):
            ox = cx + lado * w * 0.05 + oscila
            d.ellipse((ox - w * 0.018, y0 + h * 0.32, ox + w * 0.018, y0 + h * 0.36), fill=CONTORNO)
        d.rounded_rectangle((cx - w * 0.32, y0 + h * 0.6, cx + w * 0.32, y1 + 2), radius=int(w * 0.12), fill=(30, 26, 30))
        if placa:
            pw, ph = w * 0.86, h * 0.36
            px0, py0 = cx - pw / 2, y0 + h * 0.58
            d.rectangle((px0, py0, px0 + pw, py0 + ph), fill=(246, 244, 236), outline=CONTORNO, width=max(2, int(w * 0.012)))
            f = fonte("anton", max(10, int(ph * 0.52)))
            while d.textlength(placa, font=f) > pw * 0.9 and f.size > 8:
                f = fonte("anton", f.size - 2)
            tw = d.textlength(placa, font=f)
            d.text((cx - tw / 2, py0 + ph / 2 - f.size * 0.62), placa, font=f, fill=(20, 20, 24))

    # ------------------------------------------------ fundo do quarto
    def _base_quarto(self):
        img = gradiente_vertical(W, H, (8, 12, 22), (6, 8, 14))
        d = ImageDraw.Draw(img)
        # janela grande
        d.rectangle((120, 300, 960, 1300), fill=NOITE)
        # cortinas
        d.polygon([(40, 240), (240, 240), (200, 1400), (40, 1420)], fill=(30, 36, 56), outline=CONTORNO)
        d.polygon([(840, 240), (1040, 240), (1040, 1420), (880, 1400)], fill=(30, 36, 56), outline=CONTORNO)
        d.rectangle((20, 220, 1060, 250), fill=(40, 44, 60))
        # piso, sofá de costas
        d.rectangle((0, 1420, W, H), fill=(12, 16, 26))
        d.rounded_rectangle((60, 1540, 1020, 1980), radius=80, fill=(28, 34, 52), outline=CONTORNO, width=12)
        return img

    # ------------------------------------------------ planos
    def plano_quarto(self, t, lt, beat, estado):
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        luz = estado.get("luz_frente", False)
        self._predio(d, (300, 520, 900, 1300), luz, t, moca=luz)
        if luz:
            cw = 600 / COLUNAS
            ch = 780 / LINHAS
            gx = 300 + ALVO[1] * cw + cw / 2
            gy = 520 + ALVO[0] * ch + ch / 2
            img.paste(self.brilho_janela, (int(gx - 160), int(gy - 160)), self.brilho_janela)
            d = ImageDraw.Draw(img)
        d.rectangle((120, 300, 960, 1300), outline=CONTORNO, width=18)
        d.line((540, 300, 540, 1300), fill=CONTORNO, width=14)
        # alarmes nas outras janelas do prédio da frente piscando vermelho no começo
        if estado.get("relogio") == "03:00":
            if int(t * 4) % 2 == 0:
                for (li, co) in ((1, 1), (2, 4), (6, 0), (7, 3)):
                    cw, ch = 600 / COLUNAS, 780 / LINHAS
                    x = 300 + co * cw + cw * 0.4
                    y = 520 + li * ch + ch * 0.4
                    d.ellipse((x, y, x + 14, y + 14), fill=VERMELHO)
        return img

    def plano_predio(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, (6, 10, 20), (12, 18, 30))
        d = ImageDraw.Draw(img)
        # aproxima a janela da Moça
        z = 1 + 0.08 * _ease(lt / 4)
        cw, ch = 760 * z, 640 * z
        cx, cy = W / 2, 900
        x0 = cx - cw * (ALVO[1] + 0.5)
        y0 = cy - ch * (ALVO[0] + 0.5)
        self._predio(d, (x0, y0, x0 + cw * COLUNAS, y0 + ch * LINHAS), True, t,
                     moca=beat.get("moca", True), placa=beat.get("placa"))
        img.paste(self.brilho_janela.resize((900, 900)), (int(cx - 450), int(cy - 450)), self.brilho_janela.resize((900, 900)))
        return img

    def plano_alerta(self, t, lt, beat, estado):
        img = self.base.copy().filter(ImageFilter.GaussianBlur(12))
        pulso = 0.6 + 0.4 * abs(math.sin(t * 6))
        g = self.brilho_vermelho
        sombra = Image.new("RGBA", img.size, (0, 0, 0, 120))
        img.paste(sombra, (0, 0), sombra)
        tmp = Image.new("RGBA", img.size, (0, 0, 0, 0))
        tmp.paste(g, (W // 2 - 700, 1000 - 700), g)
        img = Image.blend(img, Image.alpha_composite(img.convert("RGBA"), tmp).convert("RGB"), pulso)
        d = ImageDraw.Draw(img)
        treme = math.sin(t * 60) * 6 if lt < 1.2 else 0
        subida = _ease(lt / 0.25)
        x0, x1 = 150 + treme, 930 + treme
        y0 = 460 + (1 - subida) * 500
        d.rounded_rectangle((x0 - 16, y0 - 16, x1 + 16, y0 + 1440), radius=80, fill=(8, 8, 10), outline=(64, 64, 74), width=5)
        d.rounded_rectangle((x0, y0, x1, y0 + 1440), radius=66, fill=(28, 10, 14))
        tela = beat.get("tela", {})
        # faixa vermelha do alerta
        d.rounded_rectangle((x0 + 30, y0 + 120, x1 - 30, y0 + 760), radius=40, fill=VERMELHO)
        d.polygon([(x0 + 110, y0 + 250), (x0 + 160, y0 + 160), (x0 + 210, y0 + 250)], fill=BRANCO)
        d.text((x0 + 152, y0 + 182), "!", font=fonte("black", 56), fill=VERMELHO)
        d.text((x0 + 240, y0 + 170), tela.get("titulo", "ALERTA"), font=fonte("anton", 70), fill=BRANCO)
        f = fonte("black", 52)
        corpo = tela.get("corpo", "")
        n = int(min(len(corpo), max(0.0, lt - 0.25) * 45))
        palavras = corpo[:n].split()
        linhas, atual = [], []
        for p in palavras:
            if atual and d.textlength(" ".join(atual + [p]), font=f) > (x1 - x0) - 140:
                linhas.append(atual)
                atual = [p]
            else:
                atual.append(p)
        if atual:
            linhas.append(atual)
        yy = y0 + 300
        for ln in linhas[:6]:
            d.text((x0 + 70, yy), " ".join(ln), font=f, fill=BRANCO)
            yy += 68
        d.text((x0 + 70, y0 + 800), "Toque para fechar", font=fonte("xb", 34), fill=CINZA)
        return img

    def plano_lanterna(self, t, lt, beat, estado):
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        self._predio(d, (300, 520, 900, 1300), False, t)
        d.rectangle((120, 300, 960, 1300), outline=CONTORNO, width=18)
        d.line((540, 300, 540, 1300), fill=CONTORNO, width=14)
        # a lanterna acende com piscadas e o facho ilumina o quarto
        aceso = lt > 0.35 and not (0.5 < lt < 0.62)
        cel_y = 1500
        if aceso:
            facho = Image.new("RGBA", img.size, (0, 0, 0, 0))
            fd = ImageDraw.Draw(facho)
            fd.polygon([(500, cel_y), (580, cel_y), (1080, 0), (0, 0)], fill=(230, 236, 255, 70))
            facho = facho.filter(ImageFilter.GaussianBlur(30))
            img.paste(facho, (0, 0), facho)
            img.paste(self.brilho_lanterna, (540 - 620, cel_y - 620), self.brilho_lanterna)
            # o reflexo na janela: você agora está visível pra fora
            d = ImageDraw.Draw(img)
            d.ellipse((470, 820, 610, 960), outline=(200, 210, 240), width=6)
        d = ImageDraw.Draw(img)
        # celular de costas na mão
        d.rounded_rectangle((400, cel_y - 60, 680, cel_y + 480), radius=50, fill=(30, 32, 40), outline=CONTORNO, width=10)
        d.ellipse((520, cel_y - 20, 560, cel_y + 20), fill=(255, 255, 255) if aceso else (40, 40, 48))
        return img

    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
