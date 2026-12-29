"""Cenário da série Último Ônibus: interior de ônibus à noite, em 2D chapado com perspectiva falsa.

Cada série nova ganha o seu próprio módulo de cenário (variedade exigida pelo YouTube).
"""
import math
from PIL import Image, ImageDraw
from fabrica.visual import (W, H, PRETO, BRANCO, AMBAR, TEAL, CINZA, brilho, gradiente_vertical,
                            fonte, tela_celular, maos_segurando)

NOITE = (11, 16, 32)
PAREDE = (24, 31, 54)
PISO = (32, 30, 40)
BANCO = (120, 36, 48)
BANCO_ESC = (84, 24, 34)
CONTORNO = (17, 17, 17)
POSTE = (255, 196, 90)
VP = (540, 860)  # ponto de fuga


def _lerp(a, b, t):
    return a + (b - a) * t


class Cenario:
    BOB_HZ = 0.9  # o ônibus trepida de leve o tempo todo

    def __init__(self):
        self.base_geral = self._base_geral()
        self.luz = brilho(90, POSTE, 0.9)
        self.luz_peq = brilho(40, POSTE, 0.8)
        self.led_glow = brilho(260, TEAL, 0.35)

    # ---------- fundo estático do plano geral ----------
    def _base_geral(self):
        img = gradiente_vertical(W, H, (8, 10, 22), (20, 22, 34))
        d = ImageDraw.Draw(img)
        vx, vy = VP
        # teto e piso convergindo para o ponto de fuga
        d.polygon([(0, 0), (W, 0), (vx + 150, vy - 260), (vx - 150, vy - 260)], fill=(16, 20, 36))
        d.polygon([(0, H), (W, H), (vx + 150, vy + 120), (vx - 150, vy + 120)], fill=PISO)
        # paredes
        d.polygon([(0, 0), (vx - 150, vy - 260), (vx - 150, vy + 120), (0, H)], fill=PAREDE)
        d.polygon([(W, 0), (vx + 150, vy - 260), (vx + 150, vy + 120), (W, H)], fill=PAREDE)
        # faixa das janelas (escura, a rua passa por ela)
        for lado in (-1, 1):
            xe = 0 if lado < 0 else W
            xi = vx + lado * 150
            d.polygon([(xe, 260), (xi, vy - 200), (xi, vy - 40), (xe, 980)], fill=NOITE)
            d.line([(xe, 260), (xi, vy - 200)], fill=CONTORNO, width=10)
            d.line([(xe, 980), (xi, vy - 40)], fill=CONTORNO, width=10)
        # parede do fundo (frente do ônibus) com para-brisa
        d.rectangle((vx - 150, vy - 260, vx + 150, vy + 120), fill=(18, 22, 38), outline=CONTORNO, width=8)
        d.rectangle((vx - 130, vy - 230, vx + 130, vy - 40), fill=(6, 8, 16), outline=CONTORNO, width=6)
        # bancos em perspectiva dos dois lados
        for k in range(6, -1, -1):
            z = 1 + k * 0.9
            esc = 1 / z
            for lado in (-1, 1):
                cx = vx + lado * (150 + 420 * esc)
                cy = vy + 120 + 700 * esc
                w = 300 * esc
                h = 330 * esc
                x0 = cx - w / 2
                d.rounded_rectangle((x0, cy - h, x0 + w, cy), radius=int(30 * esc) + 2, fill=BANCO, outline=CONTORNO, width=max(2, int(9 * esc)))
                d.rectangle((x0 + w * 0.12, cy - h * 0.3, x0 + w * 0.88, cy - h * 0.18), fill=BANCO_ESC)
        # barras de apoio amarelas
        for lado in (-1, 1):
            for k in range(4):
                esc = 1 / (1 + k * 1.3)
                x = vx + lado * (150 + 300 * esc)
                d.line([(x, vy - 260 + 20 * (1 - esc)), (x, vy + 120 + 650 * esc)], fill=(214, 170, 40), width=max(3, int(18 * esc)))
        # letreiro de LED (moldura)
        d.rounded_rectangle((vx - 230, 330, vx + 230, 420), radius=14, fill=(5, 6, 8), outline=CONTORNO, width=8)
        self._placas(d)
        return img

    def _placas(self, d):
        """Placas da série: entregam a premissa no primeiro quadro, sem fala."""
        vx, vy = VP
        # 1. adesivo da linha, logo abaixo do letreiro
        f = fonte("black", 34)
        txt = "CIRCULAR NOTURNO 13"
        w = d.textlength(txt, font=f)
        d.rounded_rectangle((vx - w / 2 - 22, 432, vx + w / 2 + 22, 486), radius=10, fill=AMBAR, outline=CONTORNO, width=5)
        d.text((vx - w / 2, 438), txt, font=f, fill=PRETO)
        # 2. aviso colado no vidro do motorista
        f2 = fonte("black", 19)
        linhas = ["NÃO DESÇA", "ANTES DO", "PONTO FINAL"]
        larg = max(d.textlength(l, font=f2) for l in linhas) + 20
        x0, y0 = vx - 128, vy - 224
        d.rectangle((x0, y0, x0 + larg, y0 + 82), fill=(240, 232, 210), outline=CONTORNO, width=3)
        for i, l in enumerate(linhas):
            wl = d.textlength(l, font=f2)
            d.text((x0 + larg / 2 - wl / 2, y0 + 6 + i * 24), l, font=f2, fill=(170, 30, 40))
        # 3. plaqueta de metal no alto da parede: a data fixa no passado
        f3 = fonte("xb", 28)
        t3 = "EM SERVIÇO DESDE 1998"
        w3 = d.textlength(t3, font=f3)
        d.rounded_rectangle((W - w3 - 74, 212, W - 30, 258), radius=8, fill=(150, 156, 166), outline=CONTORNO, width=4)
        for px in (W - w3 - 62, W - 42):
            d.ellipse((px - 5, 230, px + 5, 240), fill=(90, 94, 100))
        d.text((W - w3 - 52, 218), t3, font=f3, fill=(30, 32, 40))

    # ---------- elementos que se movem ----------
    def _rua(self, img, t, velocidade=1.0):
        """Postes passando nas janelas e faixas da rua no para-brisa: movimento constante."""
        vx, vy = VP
        for lado in (-1, 1):
            for k in range(5):
                fase = (t * 0.55 * velocidade + k / 5 + (0.1 if lado > 0 else 0)) % 1.0
                p = fase ** 2.2
                x = _lerp(vx + lado * 150, (0 if lado < 0 else W) - lado * 40, p)
                y_top = _lerp(vy - 200, 260, p)
                y_bot = _lerp(vy - 40, 980, p)
                y = y_top + (y_bot - y_top) * 0.35
                spr = self.luz if p > 0.25 else self.luz_peq
                esc = 0.4 + p * 1.6
                s = spr.resize((max(4, int(spr.width * esc)), max(4, int(spr.height * esc))))
                img.paste(s, (int(x - s.width / 2), int(y - s.height / 2)), s)
        d = ImageDraw.Draw(img)
        for k in range(4):
            fase = (t * 1.2 * velocidade + k / 4) % 1.0
            y = _lerp(vy - 60, vy - 40, fase)
            comp = 4 + 12 * fase
            d.line([(vx, y - comp), (vx, y)], fill=(230, 200, 90), width=max(2, int(2 + 5 * fase)))

    def _motorista(self, d, vazio=False):
        vx, vy = VP
        cx, cy = vx, vy + 60
        if not vazio:
            d.ellipse((cx - 38, cy - 120, cx + 38, cy - 44), fill=(60, 44, 36), outline=CONTORNO, width=5)
            d.pieslice((cx - 44, cy - 132, cx + 44, cy - 60), 180, 360, fill=(40, 60, 110), outline=CONTORNO, width=5)
            d.rectangle((cx - 52, cy - 96, cx - 30, cy - 88), fill=(40, 60, 110))
            d.rounded_rectangle((cx - 80, cy - 50, cx + 80, cy + 40), radius=26, fill=(40, 60, 110), outline=CONTORNO, width=5)
        d.rounded_rectangle((cx - 95, cy - 20, cx + 95, cy + 60), radius=18, fill=(60, 60, 70), outline=CONTORNO, width=5)

    def _letreiro_texto(self, d, texto, t, grande=False):
        vx = VP[0]
        piscar = "———" in texto and int(t * 3) % 2 == 0
        txt = texto.replace("———", "   " if piscar else "———")
        if not grande:
            f = fonte("black", 40)
            while d.textlength(txt, font=f) > 430 and f.size > 20:
                f = fonte("black", f.size - 2)
            w = d.textlength(txt, font=f)
            d.text((vx - w / 2, 375 - f.size / 2), txt, font=f, fill=TEAL)
            return
        topo, _, destino = txt.partition(":")
        f1 = fonte("black", 64)
        w1 = d.textlength(topo, font=f1)
        d.text(((W - w1) / 2, 800), topo, font=f1, fill=(30, 140, 130))
        f2 = fonte("black", 150)
        destino = destino.strip() or " "
        while d.textlength(destino, font=f2) > 940 and f2.size > 40:
            f2 = fonte("black", f2.size - 6)
        w2 = d.textlength(destino, font=f2)
        d.text(((W - w2) / 2, 990 - f2.size / 2), destino, font=f2, fill=TEAL)

    # ---------- planos ----------
    def plano_onibus(self, t, lt, beat, estado):
        img = self.base_geral.copy()
        self._rua(img, t)
        d = ImageDraw.Draw(img)
        self._motorista(d)
        self._letreiro_texto(d, estado.get("letreiro", "PRÓXIMA PARADA: VILA NOVA"), t)
        maos_segurando(d, 540, 1720, 1.0)
        d.rounded_rectangle((380, 1640, 700, 1980), radius=40, fill=(12, 12, 14), outline=(60, 62, 70), width=6)
        return img

    def plano_letreiro(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, (4, 6, 10), (14, 16, 26))
        img.paste(self.led_glow, (W // 2 - 260, 900 - 260), self.led_glow)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((40, 760, W - 40, 1040), radius=26, fill=(4, 5, 7), outline=CONTORNO, width=14)
        # grade de pontos de LED
        for yy in range(790, 1020, 16):
            for xx in range(70, W - 60, 16):
                d.point((xx, yy), fill=(14, 30, 30))
        self._letreiro_texto(d, beat.get("letreiro", estado.get("letreiro", "")), t, grande=True)
        return img

    def plano_espelho(self, t, lt, beat, estado):
        img = self.base_geral.copy()
        self._rua(img, t)
        # aproxima a frente do ônibus
        vx, vy = VP
        img = img.crop((vx - 300, vy - 560, vx + 300, vy + 507)).resize((W, H))
        d = ImageDraw.Draw(img)
        # motorista real, de costas, embaixo
        cx, cy = 540, 1500
        d.ellipse((cx - 110, cy - 330, cx + 110, cy - 110), fill=(60, 44, 36), outline=CONTORNO, width=10)
        d.pieslice((cx - 125, cy - 365, cx + 125, cy - 160), 180, 360, fill=(40, 60, 110), outline=CONTORNO, width=10)
        d.rounded_rectangle((cx - 230, cy - 120, cx + 230, cy + 400), radius=70, fill=(40, 60, 110), outline=CONTORNO, width=10)
        # retrovisor interno, em cima, mostrando o banco VAZIO
        d.rounded_rectangle((170, 330, 910, 640), radius=60, fill=(30, 34, 46), outline=CONTORNO, width=14)
        d.rounded_rectangle((200, 360, 880, 610), radius=46, fill=(70, 78, 98))
        d.rounded_rectangle((440, 470, 640, 610), radius=20, fill=(60, 60, 70), outline=CONTORNO, width=6)
        # volante girando sozinho no reflexo
        ang = math.sin(t * 1.3) * 0.6
        cxv, cyv, r = 540, 560, 70
        d.ellipse((cxv - r, cyv - r, cxv + r, cyv + r), outline=CONTORNO, width=12)
        d.line([(cxv, cyv), (cxv + r * math.sin(ang), cyv - r * math.cos(ang))], fill=CONTORNO, width=10)
        d.line([(540, 640), (540, 700)], fill=CONTORNO, width=14)
        # tremor do susto
        return img

    def plano_senhora(self, t, lt, beat, estado):
        img = gradiente_vertical(W, H, (14, 18, 34), (26, 24, 36))
        d = ImageDraw.Draw(img)
        # janela atrás com poste passando
        d.rectangle((0, 300, W, 900), fill=NOITE)
        fase = (t * 0.6) % 1.0
        x = -200 + fase * (W + 400)
        img.paste(self.luz, (int(x - 90), 520), self.luz)
        d = ImageDraw.Draw(img)
        d.line([(0, 300), (W, 300)], fill=CONTORNO, width=12)
        d.line([(0, 900), (W, 900)], fill=CONTORNO, width=12)
        # banco
        d.rounded_rectangle((180, 820, 900, 1700), radius=80, fill=BANCO, outline=CONTORNO, width=12)
        # corpo
        d.rounded_rectangle((300, 1120, 780, 1800), radius=140, fill=(110, 80, 120), outline=CONTORNO, width=12)
        # cabeça
        cx, cy = 540, 930
        d.ellipse((cx - 190, cy - 210, cx + 190, cy + 190), fill=(222, 178, 140), outline=CONTORNO, width=12)
        # cabelo grisalho com coque
        d.pieslice((cx - 200, cy - 225, cx + 200, cy + 60), 180, 360, fill=(200, 200, 210), outline=CONTORNO, width=12)
        d.ellipse((cx - 70, cy - 330, cx + 70, cy - 190), fill=(200, 200, 210), outline=CONTORNO, width=12)
        # óculos
        for lado in (-1, 1):
            ox = cx + lado * 80
            d.ellipse((ox - 62, cy - 40, ox + 62, cy + 60), outline=CONTORNO, width=10)
            olho = 10 if int(t * 1.5) % 7 else 2  # pisca
            dx = 14  # olha de lado, desconfiada
            d.ellipse((ox - 13 + dx, cy + 10 - olho, ox + 13 + dx, cy + 10 + olho), fill=CONTORNO)
        d.line([(cx - 18, cy + 10), (cx + 18, cy + 10)], fill=CONTORNO, width=8)
        # boca: mexe enquanto fala
        falando = beat.get("tipo") == "fala" and lt < estado.get("dur_beat", 3) - 0.4
        abre = (abs(math.sin(lt * 14)) * 26 + 6) if falando else 6
        d.rounded_rectangle((cx - 46, cy + 110, cx + 46, cy + 110 + abre), radius=10, fill=(90, 30, 40), outline=CONTORNO, width=6)
        # dedo no "psiu"
        if "Psiu" in beat.get("texto", ""):
            d.rounded_rectangle((cx + 70, cy + 40, cx + 120, cy + 230), radius=24, fill=(222, 178, 140), outline=CONTORNO, width=10)
        return img

    def plano_celular(self, t, lt, beat, estado):
        img = self.base_geral.copy()
        self._rua(img, t)
        d = ImageDraw.Draw(img)
        self._motorista(d)
        # escurece o fundo para destacar a tela
        sombra = Image.new("RGBA", img.size, (0, 0, 0, 150))
        img.paste(sombra, (0, 0), sombra)
        tela = beat["tela"]
        subida = min(1.0, lt / 0.3)
        y0 = 420 + (1 - subida) * 500
        tela_celular(img, (170, y0, 910, y0 + 1180), tela["app"], tela["titulo"], tela["corpo"], lt)
        d = ImageDraw.Draw(img)
        maos_segurando(d, 540, y0 + 1060, 1.25)
        return img

    def plano_porta(self, t, lt, beat, estado):
        """Porta da frente aberta para um ponto escuro: o outro Circular 13 chega com os faróis crescendo."""
        img = gradiente_vertical(W, H, (4, 5, 12), (12, 12, 20))
        d = ImageDraw.Draw(img)
        # chão de asfalto e calçada do ponto
        d.polygon([(0, 1250), (W, 1250), (W, H), (0, H)], fill=(18, 18, 26))
        d.rectangle((0, 1250, W, 1290), fill=(70, 70, 80))
        # abrigo do ponto, no fundo
        d.rectangle((640, 640, 1000, 1250), outline=CONTORNO, width=10, fill=(10, 12, 22))
        d.rectangle((660, 660, 980, 760), fill=(220, 190, 60), outline=CONTORNO, width=6)
        f = fonte("black", 30)
        d.text((680, 686), "PONTO FINAL", font=f, fill=PRETO)
        # faróis do outro ônibus crescendo no escuro
        p = (t * 0.22) % 1.0
        r = 30 + 150 * p * p
        yy = 1010
        for cx in (300, 480):
            g = brilho(int(r * 2.4), (255, 244, 200), 0.9)
            img.paste(g, (int(cx + 80 * p - g.width / 2), int(yy - g.height / 2)), g)
        d = ImageDraw.Draw(img)
        for cx in (300, 480):
            d.ellipse((cx + 80 * p - r / 2, yy - r / 2, cx + 80 * p + r / 2, yy + r / 2), fill=(255, 250, 225), outline=CONTORNO, width=4)
        # letreiro do ônibus que chega: o mesmo número
        wb = 120 + 240 * p
        d.rounded_rectangle((390 + 80 * p - wb / 2, yy - 150 - 120 * p, 390 + 80 * p + wb / 2, yy - 105 - 70 * p), radius=8, fill=(5, 6, 8), outline=TEAL, width=4)
        # moldura da porta (degraus e corrimão) em primeiro plano
        d.rectangle((0, 0, 120, H), fill=(24, 31, 54))
        d.rectangle((W - 120, 0, W, H), fill=(24, 31, 54))
        d.line([(120, 0), (120, H)], fill=CONTORNO, width=12)
        d.line([(W - 120, 0), (W - 120, H)], fill=CONTORNO, width=12)
        d.line([(190, 1100), (190, 1800)], fill=(214, 170, 40), width=22)
        for k in range(3):
            d.rectangle((120, 1480 + k * 150, W - 120, 1500 + k * 150), fill=(60, 60, 70))
        return img

    def plano_outro(self, t, lt, beat, estado):
        """Janela lateral: o outro Circular 13, idêntico, para ao lado com os mesmos passageiros."""
        img = gradiente_vertical(W, H, (6, 8, 18), (16, 18, 30))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((60, 420, W - 60, 1500), radius=60, fill=(18, 22, 38), outline=CONTORNO, width=14)
        # janelas do outro ônibus, acesas
        for i in range(3):
            x0 = 110 + i * 300
            d.rounded_rectangle((x0, 560, x0 + 250, 900), radius=24, fill=(220, 196, 120), outline=CONTORNO, width=10)
            cab = 740 + math.sin(t * 1.5 + i) * 6
            d.ellipse((x0 + 85, cab - 80, x0 + 165, cab), fill=(60, 44, 36), outline=CONTORNO, width=6)
            d.rounded_rectangle((x0 + 55, cab - 10, x0 + 195, 900), radius=30, fill=(80, 70, 110), outline=CONTORNO, width=6)
        # a última janela: uma silhueta igual a você, virando o rosto devagar
        x0 = 110 + 2 * 300
        d.rounded_rectangle((x0, 560, x0 + 250, 900), radius=24, fill=(220, 196, 120), outline=CONTORNO, width=10)
        virar = min(1.0, lt / 2.5)
        d.ellipse((x0 + 85, 660, x0 + 165, 760), fill=(60, 44, 36), outline=CONTORNO, width=6)
        if virar > 0.6:
            d.ellipse((x0 + 105, 700, x0 + 115, 712), fill=CONTORNO)
            d.ellipse((x0 + 135, 700, x0 + 145, 712), fill=CONTORNO)
        # adesivo e letreiro iguais ao do seu ônibus
        d.rounded_rectangle((120, 1000, W - 120, 1090), radius=14, fill=AMBAR, outline=CONTORNO, width=6)
        f = fonte("black", 46)
        txt = "CIRCULAR NOTURNO 13"
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, 1016), txt, font=f, fill=PRETO)
        d.rounded_rectangle((200, 470, W - 200, 540), radius=10, fill=(5, 6, 8), outline=CONTORNO, width=6)
        f2 = fonte("black", 38)
        t2 = "PRÓXIMA PARADA: PONTE"
        w2 = d.textlength(t2, font=f2)
        d.text(((W - w2) / 2, 484), t2, font=f2, fill=TEAL)
        # rodas
        for cx in (240, 840):
            d.ellipse((cx - 110, 1400, cx + 110, 1620), fill=(10, 10, 14), outline=CONTORNO, width=10)
        # faróis piscando de leve
        g = brilho(160, POSTE, 0.6 + 0.2 * math.sin(t * 5))
        img.paste(g, (40, 1240), g)
        return img

    def desenhar(self, plano, t, lt, beat, estado):
        return getattr(self, f"plano_{plano}")(t, lt, beat, estado)
