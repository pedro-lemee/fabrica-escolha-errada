"""Cenário da série O 1204: guarita de condomínio de madrugada, monitores de câmera, caderno de regras, interfone.

Paleta própria: verde de câmera de segurança + laranja de lâmpada de sódio + concreto.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, AMBAR, brilho, gradiente_vertical, fonte

VERDE = (61, 220, 132)
VERDE_ESC = (7, 20, 13)
SODIO = (255, 138, 31)
CONCRETO = (58, 60, 64)
CONTORNO = (8, 8, 10)
CASACO = (110, 112, 118)

REGRAS = {
    1: "Faça a ronda das 22h e das 2h.",
    2: "Anote toda entrada no livro.",
    3: "Não durma na guarita.",
    4: "Depois das 3h, ninguém entra. Nem morador.",
    5: "Se o 1204 chamar, atenda. Faça o que ele disser.",
}


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Cenario:
    Y_LEGENDA = {"guarita": 1700, "camera": 1640, "caderno": 1720, "interfone": 1640}
    BALANCO = 0.35
    PLANO_FINAL = "guarita"
    ESTADO_INICIAL = {"relogio": "02:47", "bpm": 90}

    def __init__(self):
        self.brilho_sodio = brilho(520, SODIO, 0.5)
        self.brilho_verde = brilho(600, VERDE, 0.22)
        self.brilho_led = brilho(140, (255, 70, 60), 0.9)
        rng = np.random.default_rng(5)
        self.granulado = [Image.fromarray((rng.random((H // 4, W // 4)) * 255).astype(np.uint8), "L").resize((W, H))
                          for _ in range(4)]
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        self.base_guarita = self._base_guarita()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        zumbido = np.sin(2 * np.pi * 60 * tt) * 0.05 + np.sin(2 * np.pi * 180 * tt) * 0.015  # lâmpada e monitores
        ruido = np.convolve(rng.standard_normal(n), np.ones(80) / 80, "same") * 0.6
        grilos = np.sin(2 * np.pi * 4200 * tt) * 0.006 * ((tt * 18 % 1) < 0.25) * ((tt % 3) < 1.2)
        return zumbido + ruido + grilos

    # ------------------------------------------------ peças
    def _homem(self, d, cx, base_y, esc, olhando=True, t=0):
        """Homem parado de casaco cinza, rosto virado para a câmera."""
        s = esc
        d.rounded_rectangle((cx - 120 * s, base_y - 520 * s, cx + 120 * s, base_y), radius=int(60 * s), fill=CASACO, outline=CONTORNO, width=max(2, int(6 * s)))
        d.ellipse((cx - 70 * s, base_y - 700 * s, cx + 70 * s, base_y - 520 * s), fill=(196, 170, 150), outline=CONTORNO, width=max(2, int(6 * s)))
        d.pieslice((cx - 72 * s, base_y - 706 * s, cx + 72 * s, base_y - 600 * s), 180, 360, fill=(60, 56, 52))
        if olhando:
            for lado in (-1, 1):
                ox = cx + lado * 26 * s
                d.ellipse((ox - 9 * s, base_y - 622 * s, ox + 9 * s, base_y - 604 * s), fill=CONTORNO)
            d.line((cx - 22 * s, base_y - 566 * s, cx + 22 * s, base_y - 566 * s), fill=CONTORNO, width=max(2, int(5 * s)))

    def _cctv(self, img, rotulo, t, relogio):
        """Transforma a imagem em câmera de segurança: verde, linhas, granulado, rótulo e hora."""
        g = img.convert("L")
        arr = np.asarray(g, dtype=np.float32) / 255
        rgb = np.stack([arr * 0.55, arr * 1.0, arr * 0.6], axis=-1) * 255
        cam = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
        gran = self.granulado[int(t * 12) % 4]
        cam = Image.composite(Image.new("RGB", cam.size, (180, 255, 200)), cam, gran.point(lambda v: 40 if v > 236 else 0))
        d = ImageDraw.Draw(cam)
        for y in range(0, H, 6):
            d.line((0, y, W, y), fill=(0, 0, 0), width=2)
        faixa = int((t * 260) % H)
        d.rectangle((0, faixa, W, faixa + 30), fill=(90, 140, 100))
        f = fonte("black", 46)
        d.text((60, 260), rotulo, font=f, fill=BRANCO)
        d.text((60, 320), f"20/12  {relogio}:{int(t) % 60:02d}", font=fonte("xb", 38), fill=BRANCO)
        if int(t * 2) % 2 == 0:
            d.ellipse((W - 120, 270, W - 84, 306), fill=(255, 60, 60))
            d.text((W - 210, 262), "REC", font=f, fill=(255, 60, 60))
        return cam

    def _base_guarita(self):
        img = gradiente_vertical(W, H, (18, 20, 22), (10, 10, 12))
        d = ImageDraw.Draw(img)
        # parede com a parede de monitores
        d.rectangle((60, 300, 1020, 1060), fill=(20, 22, 24), outline=CONTORNO, width=12)
        # mesa
        d.rectangle((0, 1240, W, H), fill=(70, 52, 38))
        d.rectangle((0, 1240, W, 1270), fill=(92, 70, 50))
        # livro de entradas e caneta
        d.polygon([(110, 1390), (480, 1360), (500, 1560), (120, 1600)], fill=(220, 214, 196), outline=CONTORNO)
        d.line((300, 1375, 310, 1580), fill=(150, 140, 120), width=4)
        d.line((520, 1450, 640, 1380), fill=(30, 60, 160), width=12)
        # interfone na parede à direita
        d.rounded_rectangle((800, 1080, 1010, 1230), radius=20, fill=(200, 200, 196), outline=CONTORNO, width=8)
        return img

    def _monitores(self, img, t, estado):
        d = ImageDraw.Draw(img)
        cams = [(90, 330), (560, 330), (90, 700), (560, 700)]
        for i, (x, y) in enumerate(cams):
            d.rectangle((x, y, x + 430, y + 330), fill=VERDE_ESC, outline=(40, 40, 44), width=8)
            # silhuetas genéricas: portão, corredor, garagem, hall
            if i == 0:
                for k in range(9):
                    d.line((x + 40 + k * 42, y + 80, x + 40 + k * 42, y + 300), fill=(40, 120, 70), width=6)
                if estado.get("figura_portao", True):
                    d.rounded_rectangle((x + 190, y + 150, x + 240, y + 300), radius=14, fill=(110, 200, 140))
                    d.ellipse((x + 196, y + 110, x + 234, y + 150), fill=(140, 230, 170))
            elif i == 1:
                d.polygon([(x + 60, y + 320), (x + 190, y + 90), (x + 240, y + 90), (x + 370, y + 320)], fill=(20, 60, 36))
            else:
                d.rectangle((x + 60, y + 200, x + 370, y + 300), fill=(18, 50, 30))
            d.text((x + 16, y + 12), f"CAM {[3, 7, 2, 1][i]}", font=fonte("xb", 26), fill=VERDE)
            for yy in range(y, y + 330, 6):
                d.line((x, yy, x + 430, yy), fill=(0, 0, 0), width=1)

    # ------------------------------------------------ planos
    def plano_guarita(self, t, lt, beat, estado):
        img = self.base_guarita.copy()
        self._monitores(img, t, estado)
        img.paste(self.brilho_verde, (W // 2 - 600, 700 - 600), self.brilho_verde)
        img.paste(self.brilho_sodio, (W - 520, -200), self.brilho_sodio)
        d = ImageDraw.Draw(img)
        # LED do interfone
        aceso = int(t * 3) % 2 == 0
        d.ellipse((880, 1110, 930, 1160), fill=(255, 70, 60) if aceso else (90, 30, 28))
        # mãos na mesa
        for lado in (-1, 1):
            x = 540 + lado * 260
            d.rounded_rectangle((x - 90, 1620, x + 90, 1990), radius=70, fill=(150, 104, 76), outline=CONTORNO, width=8)
        return img

    def plano_camera(self, t, lt, beat, estado):
        cena = gradiente_vertical(W, H, (40, 40, 40), (20, 20, 20))
        d = ImageDraw.Draw(cena)
        cam = beat.get("cam", "portao")
        if cam == "portao":
            # rua lá fora, poste, grades do portão (que podem estar abrindo)
            d.rectangle((0, 1300, W, H), fill=(70, 70, 70))
            d.rectangle((140, 260, 170, 1300), fill=(90, 90, 90))
            d.ellipse((110, 220, 200, 300), fill=(230, 230, 230))
            if beat.get("figura", True):
                self._homem(d, 540, 1360, 1.15, t=t)
            abre = _ease((lt - 0.6) / 4.0) if beat.get("abrindo") else 0.0
            desloc = abre * 620
            d.rectangle((0, 520, W, 548), fill=(30, 30, 30))
            for k in range(14):
                x = 40 + k * 76 + desloc
                if x < W:
                    d.rectangle((x, 520, x + 22, 1420), fill=(24, 24, 24))
            rotulo = "CAM 3 · PORTÃO"
        else:
            # corredor do 12º andar, porta do 1204 aberta com o homem lá dentro
            d.polygon([(0, 0), (W, 0), (700, 700), (380, 700)], fill=(50, 50, 50))
            d.polygon([(0, H), (W, H), (700, 1200), (380, 1200)], fill=(30, 30, 30))
            d.polygon([(0, 0), (380, 700), (380, 1200), (0, H)], fill=(64, 64, 64))
            d.polygon([(W, 0), (700, 700), (700, 1200), (W, H)], fill=(60, 60, 60))
            d.rectangle((380, 700, 700, 1200), fill=(44, 44, 44))
            # porta aberta à esquerda, com interior escuro
            d.polygon([(110, 420), (300, 600), (300, 1260), (110, 1560)], fill=(6, 6, 6))
            d.polygon([(110, 420), (60, 380), (60, 1620), (110, 1560)], fill=(80, 80, 80))
            d.text((140, 450), "1204", font=fonte("black", 60), fill=(200, 200, 200))
            if beat.get("figura", True):
                self._homem(d, 210, 1400, 0.95, t=t)
                # fone do interfone na mão
                d.rounded_rectangle((250, 760, 300, 900), radius=16, fill=(220, 220, 220))
            rotulo = "CAM 7 · 12º ANDAR"
        img = self._cctv(cena, rotulo, t, estado.get("relogio", "02:47"))
        if beat.get("sfx") == "estatica" and lt < 0.5:
            ruido = self.granulado[int(t * 30) % 4].convert("RGB")
            img = Image.blend(img, ruido, 0.5 * (1 - lt / 0.5))
        return img

    def plano_caderno(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, (40, 30, 22), (24, 18, 14))
        img.paste(self.brilho_sodio, (W // 2 - 520, 300), self.brilho_sodio)
        d = ImageDraw.Draw(img)
        # caderno aberto, levemente torto
        pagina = Image.new("RGBA", (900, 1240), (236, 230, 210, 255))
        pd = ImageDraw.Draw(pagina)
        for y in range(160, 1240, 70):
            pd.line((40, y, 860, y), fill=(160, 190, 220), width=3)
        pd.line((110, 0, 110, 1240), fill=(220, 120, 120), width=4)
        pd.text((140, 50), "REGRAS DA PORTARIA — Seu Dito", font=fonte("black", 40), fill=(40, 40, 60))
        alvo = beat.get("regra", 4)
        f = fonte("xb", 40)
        y = 190
        for n, txt in REGRAS.items():
            palavras = f"{n}. {txt}".split()
            linhas, atual = [], []
            for p in palavras:
                if atual and pd.textlength(" ".join(atual + [p]), font=f) > 690:
                    linhas.append(atual)
                    atual = [p]
                else:
                    atual.append(p)
            linhas.append(atual)
            destaque = n == alvo
            if destaque:
                pd.rectangle((126, y - 6, 870, y + len(linhas) * 70 - 14), fill=(255, 226, 120))
            for ln in linhas:
                pd.text((140, y), " ".join(ln), font=f, fill=(150, 20, 20) if destaque else (40, 40, 60))
                y += 70
        pagina = pagina.rotate(-3 + 1.5 * _ease(lt / 3), expand=True, resample=Image.BICUBIC)
        img.paste(pagina, (W // 2 - pagina.width // 2, 300), pagina)
        # dedo apontando a regra
        d = ImageDraw.Draw(img)
        dy = 200 + 100 * (alvo - 1)
        d.rounded_rectangle((30, 300 + dy + 60, 190, 300 + dy + 120), radius=28, fill=(150, 104, 76), outline=CONTORNO, width=6)
        return img

    def plano_interfone(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, (30, 30, 30), (16, 16, 16))
        img.paste(self.brilho_sodio, (W - 600, -100), self.brilho_sodio)
        d = ImageDraw.Draw(img)
        treme = math.sin(t * 50) * 5 if beat.get("sfx") == "interfone" and lt < 1.4 else 0
        x0, y0 = 170 + treme, 380
        d.rounded_rectangle((x0, y0, x0 + 740, y0 + 1180), radius=50, fill=(214, 212, 206), outline=CONTORNO, width=12)
        # visor
        d.rounded_rectangle((x0 + 80, y0 + 90, x0 + 660, y0 + 330), radius=20, fill=(20, 40, 24), outline=CONTORNO, width=8)
        texto = beat.get("display", "APTO 1204")
        if int(t * 3) % 2 == 0 or beat.get("tipo") == "fala":
            f = fonte("anton", 110)
            w = d.textlength(texto, font=f)
            d.text((x0 + 370 - w / 2, y0 + 140), texto, font=f, fill=VERDE)
        # LED chamando
        acende = int(t * 4) % 2 == 0
        led = (x0 + 370, y0 + 420)
        if acende:
            img.paste(self.brilho_led, (int(led[0] - 140), int(led[1] - 140)), self.brilho_led)
            d = ImageDraw.Draw(img)
        d.ellipse((led[0] - 30, led[1] - 30, led[0] + 30, led[1] + 30), fill=(255, 70, 60) if acende else (90, 30, 28))
        # grade do alto-falante, vibrando quando alguém fala
        falando = beat.get("tipo") == "fala"
        for k in range(7):
            amp = abs(math.sin(t * 20 + k)) * 6 if falando else 0
            y = y0 + 560 + k * 44
            d.rounded_rectangle((x0 + 150 - amp, y, x0 + 590 + amp, y + 18), radius=9, fill=(60, 60, 64))
        # botões
        for i, rot in enumerate(("PORTÃO", "FALAR")):
            bx = x0 + 110 + i * 290
            d.rounded_rectangle((bx, y0 + 920, bx + 230, y0 + 1060), radius=24, fill=(170, 168, 160), outline=CONTORNO, width=8)
            fw = d.textlength(rot, font=fonte("black", 40))
            d.text((bx + 115 - fw / 2, y0 + 965), rot, font=fonte("black", 40), fill=(40, 40, 44))
        return img

    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
