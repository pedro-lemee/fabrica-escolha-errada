"""Cenário da série Chamada de Vídeo: quarto de casa de vó às 4h10, a chamada de vídeo da Vó (internada) que
filma você por trás, a cômoda onde o celular dela carregava, o criado-mudo com as coisas dela e o seu ombro.

Planos: chamada (o celular nas mãos com a chamada aberta: a câmera da Vó mostrando as suas costas, a sua câmera
no cantinho, bateria do celular dela, notificação), selfie (a sua câmera em tela cheia: o seu rosto e, atrás,
a cômoda vazia), quarto (a parede da sua frente, com a vitrô, a porta e a luz de outra tela que aparece atrás de
você), criado (criado-mudo da Vó: bilhete de 1987, crachá do hospital, foto, terço) e ombro (olhando para o
próprio ombro: o ar gelado e os dedos).

Paleta própria: café-noite (#1A120D) nas paredes de papel florzinha, ciano frio da chamada (#7DE3EE), rosa-chá
da colcha e da cortina da Vó (#D9899A) e o vermelho do botão de encerrar (#FF3B4E). Diferente do roxo/laranja
do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV do O 1204 e dos bordôs de Grupo, Câmera e Wi-Fi.
Tudo que é estático é pintado uma vez no __init__; desenhar() só cola as camadas e anima o que mexe.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte, personagem

CONTORNO = (12, 9, 7)
CAFE = (26, 18, 13)
PAREDE = (46, 33, 25)
MADEIRA = (88, 62, 44)
CIANO = (125, 227, 238)
CIANO_CLARO = (214, 250, 255)
CHA = (217, 137, 154)
ENCERRA = (255, 59, 78)
AMBAR_LUZ = (255, 186, 104)
POSTE = (214, 236, 200)
MOSTARDA = (164, 120, 44)
PELE = (190, 136, 100)
PELE_FRIA = (170, 150, 150)
CABELO = (34, 24, 18)
MAO_CINZA = (138, 150, 156)
FW, FH = 800, 1540  # imagem da câmera da Vó (tela do celular)


# ------------------------------------------------------------------ auxiliares
def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _rgba(alfa, cor):
    h, w = alfa.shape
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = cor
    arr[..., 3] = np.clip(alfa, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


_LUTS = [[int(v * k / 20) for v in range(256)] for k in range(21)]


def _colar(img, spr, pos, k=1.0):
    k = max(0.0, min(1.0, k))
    if k > 0.97:
        img.paste(spr, pos, spr)
    elif k > 0.03:
        img.paste(spr, pos, spr.getchannel("A").point(_LUTS[int(round(k * 20))]))


def _quebrar(d, palavras, fnt, largura):
    linhas, atual = [], []
    for p in palavras:
        teste = " ".join(atual + [p])
        if atual and d.textlength(teste, font=fnt) > largura:
            linhas.append(" ".join(atual))
            atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(" ".join(atual))
    return linhas


def _papel_flor(d, caixa, base, passo=86, flor=(84, 54, 52), miolo=(132, 100, 62), folha=(50, 56, 36)):
    """Papel de parede de casa de vó: listras discretas e florzinhas de quatro pétalas."""
    x0, y0, x1, y1 = caixa
    d.rectangle(caixa, fill=base)
    for x in range(x0, x1, passo):
        d.rectangle((x, y0, x + passo // 6, y1), fill=_tom(base, 1.07))
    r = passo * 0.085
    for j, y in enumerate(range(y0 + passo // 2, y1, passo)):
        for x in range(x0 + (passo // 2 if j % 2 else 0), x1 + passo, passo):
            for k in range(4):
                a = k * math.pi / 2 + 0.4
                px, py = x + math.cos(a) * r * 1.15, y + math.sin(a) * r * 1.15
                d.ellipse((px - r, py - r, px + r, py + r), fill=flor)
            d.ellipse((x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), fill=miolo)
            d.ellipse((x + r * 1.5, y + r * 0.9, x + r * 3.4, y + r * 1.8), fill=folha)


def _piso(d, caixa, vp, base, rng, passo=130):
    """Tacos em perspectiva."""
    x0, y0, x1, y1 = caixa
    d.rectangle(caixa, fill=base)
    vx, vy = vp

    def x_em(xb, y):
        return vx + (xb - vx) * (y - vy) / (y1 - vy)

    xs = list(range(-2400, 3500, passo))
    esc = _tom(base, 0.62)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        d.polygon([(x_em(a, y0), y0), (x_em(b, y0), y0), (b, y1), (a, y1)], fill=_tom(base, 0.9 + 0.18 * rng.random()))
        for r, f in enumerate((0.12, 0.3, 0.55, 0.85)):
            yj = y0 + (y1 - y0) * f
            if (i + r) % 3 == 0:
                d.line((x_em(a, yj), yj, x_em(b, yj), yj), fill=esc, width=3 + r)
    for xb in xs:
        d.line((x_em(xb, y0), y0, xb, y1), fill=esc, width=3)


def _painel(d, caixa, base, b=16):
    x0, y0, x1, y1 = caixa
    d.polygon([(x0, y0), (x1, y0), (x1 - b, y0 + b), (x0 + b, y0 + b)], fill=_tom(base, 1.18))
    d.polygon([(x0, y0), (x0 + b, y0 + b), (x0 + b, y1 - b), (x0, y1)], fill=_tom(base, 1.06))
    d.polygon([(x0, y1), (x0 + b, y1 - b), (x1 - b, y1 - b), (x1, y1)], fill=_tom(base, 0.66))
    d.polygon([(x1, y0), (x1, y1), (x1 - b, y1 - b), (x1 - b, y0 + b)], fill=_tom(base, 0.76))
    d.rectangle((x0 + b, y0 + b, x1 - b, y1 - b), fill=_tom(base, 0.95))
    d.rectangle(caixa, outline=CONTORNO, width=5)


def _bilhete(w, h):
    """Bilhete da Vó (placa da série): papel de caderno, letra de forma, data de 1987, fita nos cantos."""
    spr = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    d.rectangle((20, 20, 20 + w, 20 + h), fill=(232, 222, 190), outline=CONTORNO, width=max(3, w // 90))
    passo = h / 7.2
    for k in range(1, 7):
        y = 20 + k * passo + passo * 0.2
        d.line((26, y, 14 + w, y), fill=(160, 186, 210), width=max(1, w // 200))
    d.line((20 + w * 0.12, 22, 20 + w * 0.12, 18 + h), fill=(220, 120, 120), width=max(1, w // 220))
    tam = int(h * 0.12)
    while tam > 10 and ImageDraw.Draw(Image.new("L", (1, 1))).textlength("NEM SE FOR EU.", font=fonte("black", tam)) > w * 0.78:
        tam -= 2
    f, f2 = fonte("black", tam), fonte("xb", int(tam * 0.8))
    linhas = [("DEPOIS DAS 4H", (40, 34, 70)), ("NÃO ATENDE", (40, 34, 70)), ("NINGUÉM.", (40, 34, 70)),
              ("NEM SE FOR EU.", (170, 30, 40))]
    y = 20 + passo * 0.45
    for txt, cor in linhas:
        d.text((20 + w * 0.17, y), txt, font=f, fill=cor)
        y += passo * 1.12
    larg = d.textlength("NEM SE FOR EU.", font=f)
    d.line((20 + w * 0.17, y - passo * 0.12, 20 + w * 0.17 + larg, y - passo * 0.18), fill=(170, 30, 40), width=max(2, w // 120))
    d.text((20 + w * 0.42, y + passo * 0.05), "— Vó, 1987", font=f2, fill=(60, 54, 90))
    for (tx, ty) in ((0, 4), (w - 22, 4)):
        d.polygon([(tx + 6, ty + 10), (tx + 58, ty), (tx + 64, ty + 26), (tx + 12, ty + 36)], fill=(236, 230, 200, 170))
    return spr


# ------------------------------------------------------------------ cenário
class Cenario:
    Y_LEGENDA = {"chamada": 300, "selfie": 1660, "quarto": 1360, "criado": 1600, "ombro": 400}
    BALANCO = 0.4
    PLANO_FINAL = "chamada"
    COR_POEIRA = (200, 240, 245)
    GRAO = 7.0
    POEIRA = 22
    ESTADO_INICIAL = {"relogio": "04:10", "bpm": 92, "bateria": 9}

    def __init__(self):
        self._plano_atual, self._plano_ant = None, None
        self.brilho_ciano = brilho(420, CIANO, 0.5)
        self.brilho_ambar = brilho(160, AMBAR_LUZ, 0.6)
        self.brilho_poste = brilho(120, POSTE, 0.8)
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        self.vinheta = _rgba((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255, (0, 0, 0))
        del y, x, dist
        self._montar_feed()
        self._montar_pip()
        self._montar_ui()
        self.base_quarto = self._base_quarto()
        self.mao_cel = self._mao_celular()
        self.base_criado = self._base_criado()
        self.base_selfie = self._base_selfie()
        self.base_ombro, self.ombro_spr = self._base_ombro()
        self._montar_celular()

    # ------------------------------------------------ som ambiente: quarto parado, chiado da chamada, respiração
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        marrom = np.cumsum(ruido)
        marrom = marrom - np.convolve(marrom, np.ones(6000) / 6000, "same")
        marrom /= (np.abs(marrom).max() + 1e-6)
        chiado = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(3) / 3, "same") * 0.012
        resp = np.zeros(n, dtype=np.float32)  # alguém respirando perto do microfone, devagar
        filtro = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(30) / 30, "same")
        fase = (tt % 4.6) / 4.6
        env = np.where(fase < 0.35, np.sin(fase / 0.35 * np.pi), 0) + 0.7 * np.where((fase > 0.45) & (fase < 0.8),
                                                                                      np.sin((fase - 0.45) / 0.35 * np.pi), 0)
        resp = filtro * env.astype(np.float32) * 0.22 * np.clip((tt - 6) / 20, 0, 1)
        return marrom * 0.10 + chiado + resp

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        self._plano_ant, self._plano_atual = self._plano_atual, beat.get("plano")
        if "bateria" in beat:
            estado["bateria"] = beat["bateria"]
        if beat.get("zoom"):
            estado["perto"] = True
        if beat.get("atras"):
            estado["visto_atras"] = True
        if beat.get("luz_atras"):
            estado["luz_atras"] = True
        if beat.get("mao"):
            estado["mao"] = True

    # ================================================================== CÂMERA DA VÓ (suas costas)
    def _montar_feed(self):
        rng = np.random.default_rng(12)
        img = gradiente_vertical(FW, FH, (32, 24, 19), (20, 15, 11)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, FW, 92), fill=(16, 12, 9))
        d.line((0, 92, FW, 92), fill=CONTORNO, width=4)
        _papel_flor(d, (0, 96, FW, 1000), PAREDE, passo=64)
        # vitrô com a luz do poste
        d.rectangle((40, 210, 300, 600), fill=(60, 46, 34), outline=CONTORNO, width=8)
        vid = gradiente_vertical(236, 366, (120, 140, 120), (60, 74, 66))
        img.paste(vid, (52, 222))
        d = ImageDraw.Draw(img)
        for k in range(1, 4):
            d.line((52 + k * 59, 222, 52 + k * 59, 588), fill=(40, 32, 24), width=6)
        for k in range(1, 6):
            d.line((52, 222 + k * 61, 288, 222 + k * 61), fill=(40, 32, 24), width=6)
        for (cx0, cx1) in ((20, 110), (230, 320)):  # cortina de voal
            d.rectangle((cx0, 196, cx1, 640), fill=_tom(CHA, 0.55))
            for x in range(cx0 + 12, cx1, 22):
                d.line((x, 200, x + 4, 636), fill=_tom(CHA, 0.42), width=5)
        # porta com o bilhete
        d.rectangle((486, 250, 736, 1004), fill=(46, 34, 24), outline=CONTORNO, width=8)
        d.rectangle((500, 264, 722, 1004), fill=MADEIRA)
        _painel(d, (526, 300, 696, 600), MADEIRA)
        _painel(d, (526, 650, 696, 960), MADEIRA)
        d.rectangle((560, 470, 660, 580), fill=(226, 216, 186), outline=CONTORNO, width=3)
        for k in range(4):
            d.line((570, 488 + k * 22, 640 - (k == 3) * 20, 488 + k * 22), fill=(80, 70, 100), width=5)
        d.ellipse((690, 650, 712, 672), fill=(170, 150, 110), outline=CONTORNO, width=3)
        # quadro de parede e prateleira
        d.rectangle((340, 300, 440, 420), fill=(90, 70, 50), outline=CONTORNO, width=5)
        d.rectangle((352, 312, 428, 408), fill=(70, 90, 100))
        d.rounded_rectangle((330, 520, 460, 540), radius=4, fill=(76, 56, 40), outline=CONTORNO, width=3)
        # rodapé, piso
        d.rectangle((0, 1000, FW, 1024), fill=(40, 30, 22))
        _piso(d, (0, 1024, FW, FH), (400, 700), (40, 30, 22), rng, passo=110)
        # cama: colcha rosa-chá com losangos
        colcha = [(-40, 1110), (FW + 40, 1110), (FW + 40, FH), (-40, FH)]
        d.polygon(colcha, fill=_tom(CHA, 0.62))
        for k in range(0, FW + 80, 80):
            d.line((k - 40, 1110, k - 240, FH), fill=_tom(CHA, 0.52), width=4)
            d.line((k - 40, 1110, k + 160, FH), fill=_tom(CHA, 0.52), width=4)
        d.line((-40, 1110, FW + 40, 1110), fill=_tom(CHA, 0.85), width=6)
        # luz da sua tela batendo na parede da frente (fixo)
        g = brilho(380, CIANO, 0.42)
        img.alpha_composite(g.resize((760, 640)), (20, 420))
        # tom de vídeo noturno: frio, lavado e levemente desfocado
        rgb = img.convert("RGB")
        rgb = Image.blend(rgb, Image.new("RGB", rgb.size, (34, 64, 70)), 0.2).filter(ImageFilter.GaussianBlur(1.1))
        self.feed_base = rgb
        # embaçado da lente (respiração de quem segura)
        yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
        dd = np.sqrt(((xx - FW * 0.35) / (FW * 0.75)) ** 2 + ((yy - FH * 0.78) / (FH * 0.42)) ** 2)
        self.embaca = _rgba(np.clip(1 - dd, 0, 1) ** 0.9 * 215, (214, 232, 236))
        del yy, xx, dd

    def _voce_costas(self, d, t, bpm):
        """Você de costas, sentado na cama, com o moletom mostarda e a borda de luz ciano da sua tela."""
        b = math.sin(t * 1.7) * 4 + math.sin(t * 13) * max(0.0, (bpm - 120) / 40) * 2
        cx = 400
        mo, mo_esc, mo_cla = _mix(MOSTARDA, (60, 110, 120), 0.25), _mix(_tom(MOSTARDA, 0.7), (40, 80, 90), 0.25), _mix(MOSTARDA, CIANO, 0.35)
        # braços (cotovelos abertos segurando o celular na frente)
        for lado in (-1, 1):
            d.rounded_rectangle((cx + lado * 200 - 70, 930 + b, cx + lado * 200 + 70, 1190), radius=60, fill=mo_esc,
                                outline=CONTORNO, width=7)
        d.rounded_rectangle((cx - 215, 860 + b, cx + 215, 1300), radius=110, fill=mo, outline=CONTORNO, width=8)
        for x in (cx - 120, cx - 40, cx + 50, cx + 130):  # dobras
            d.line((x, 940 + b, x + (x - cx) * 0.12, 1270), fill=mo_esc, width=5)
        # capuz amontoado na nuca
        d.ellipse((cx - 150, 790 + b, cx + 150, 950 + b), fill=mo_esc, outline=CONTORNO, width=7)
        d.arc((cx - 120, 810 + b, cx + 120, 930 + b), 200, 340, fill=_tom(mo_esc, 0.7), width=6)
        # pescoço e cabeça (nuca, cabelo curto, orelhas)
        pe = _mix(PELE, (60, 110, 120), 0.3)
        d.rounded_rectangle((cx - 52, 760 + b, cx + 52, 850 + b), radius=20, fill=pe, outline=CONTORNO, width=6)
        for lado in (-1, 1):
            d.ellipse((cx + lado * 108 - 22, 690 + b, cx + lado * 108 + 22, 760 + b), fill=pe, outline=CONTORNO, width=6)
        d.ellipse((cx - 112, 590 + b, cx + 112, 820 + b), fill=(30, 26, 26), outline=CONTORNO, width=7)
        for k in range(9):
            a = -0.9 + k * 0.22
            d.arc((cx - 96, 604 + b, cx + 96, 806 + b), math.degrees(a) + 180, math.degrees(a) + 196, fill=(52, 46, 44), width=5)
        d.chord((cx - 98, 740 + b, cx + 98, 830 + b), 20, 160, fill=(30, 26, 26))
        # borda de luz ciano (a sua tela, na frente)
        d.arc((cx - 112, 590 + b, cx + 112, 820 + b), 200, 340, fill=mo_cla if False else CIANO, width=5)
        d.arc((cx - 215, 860 + b, cx + 215, 1080 + b), 196, 344, fill=CIANO, width=5)
        return b

    def _mao_feed(self, d, k, t, b):
        """Mão cinza que entra por baixo e pousa no seu ombro esquerdo (na imagem da Vó)."""
        alvo = (262, 880 + b)
        ini = (-160, 1560)
        hx, hy = ini[0] + (alvo[0] - ini[0]) * k, ini[1] + (alvo[1] - ini[1]) * k
        trem = math.sin(t * 23) * 2
        d.line((ini[0] - 80, ini[1] + 200, hx - 40, hy + 60), fill=CONTORNO, width=96)
        d.line((ini[0] - 80, ini[1] + 200, hx - 40, hy + 60), fill=_tom(MAO_CINZA, 0.8), width=76)
        d.ellipse((hx - 80, hy - 40 + trem, hx + 40, hy + 90 + trem), fill=MAO_CINZA, outline=CONTORNO, width=7)
        for j in range(4):  # dedos compridos caindo por cima do ombro
            fx = hx - 50 + j * 30
            comp = (120, 150, 140, 104)[j] * k
            d.line((fx, hy + trem, fx + 18, hy - 10 - comp * 0.2 + trem), fill=CONTORNO, width=30)
            d.line((fx + 18, hy - 10 - comp * 0.2 + trem, fx + 34, hy + comp * 0.6 + trem), fill=CONTORNO, width=28)
            d.line((fx, hy + trem, fx + 18, hy - 10 - comp * 0.2 + trem), fill=MAO_CINZA, width=18)
            d.line((fx + 18, hy - 10 - comp * 0.2 + trem, fx + 34, hy + comp * 0.6 + trem), fill=MAO_CINZA, width=16)
            d.ellipse((fx + 26, hy + comp * 0.6 - 8 + trem, fx + 42, hy + comp * 0.6 + 8 + trem), fill=(96, 104, 110))

    def _feed(self, t, lt, beat, estado):
        """Imagem ao vivo da câmera da Vó: tremida de quem segura, aproximação, embaçado e falhas de vídeo."""
        img = self.feed_base.copy()
        d = ImageDraw.Draw(img)
        bpm = estado.get("bpm", 92)
        b = self._voce_costas(d, t, bpm)
        if beat.get("mao"):
            self._mao_feed(d, _ease((lt - 0.3) / 1.6), t, b)
        if beat.get("respira") or beat.get("mao"):
            k = 0.45 + 0.5 * max(0.0, math.sin(t * 2 * math.pi / 2.3))
            _colar(img, self.embaca, (0, 0), k)
        # aproximação: na batida "zoom" a imagem anda até a nuca; depois fica perto
        dur = max(1.0, estado.get("dur_beat", 4.0))
        if beat.get("zoom"):
            z = 1.04 + 0.36 * _ease(lt / (dur * 0.7))  # chega na nuca antes do fim da fala
        elif estado.get("perto"):
            z = 1.40 + 0.02 * math.sin(t * 0.8)
        else:
            z = 1.04
        cx, cy = 400, 760 + (z - 1.04) / 0.36 * 60
        dx = math.sin(t * 1.9) * 7 + math.sin(t * 7.3) * 2
        dy = math.sin(t * 1.4) * 9 + math.sin(t * 5.1) * 2
        w2, h2 = FW / z, FH / z
        x0 = max(0, min(FW - w2, cx - w2 / 2 + dx))
        y0 = max(0, min(FH - h2, cy - h2 / 2 + dy))
        img = img.resize((FW, FH), Image.BILINEAR, box=(x0, y0, x0 + w2, y0 + h2))
        # falha de vídeo: faixa deslocada e quadriculada por um instante
        ciclo = (t + 0.7) % 3.7
        if ciclo < 0.12 or (beat.get("sfx") == "estatica" and lt < 0.5):
            yb = int(300 + (t * 977) % 900)
            faixa = img.crop((0, yb, FW, yb + 90)).resize((FW // 16, 6)).resize((FW, 90), Image.NEAREST)
            img.paste(faixa, (int(math.sin(t * 50) * 24), yb))
        return img

    # ================================================================== SUA CÂMERA (cantinho da chamada)
    def _montar_pip(self):
        pw, ph = 220, 330
        img = gradiente_vertical(pw, ph, (40, 30, 24), (24, 18, 14)).convert("RGBA")
        d = ImageDraw.Draw(img)
        _papel_flor(d, (0, 0, pw, 210), _tom(PAREDE, 1.05), passo=40)
        d.rectangle((-10, 120, 92, 300), fill=(70, 50, 36), outline=CONTORNO, width=4)  # cômoda
        d.line((0, 180, 92, 180), fill=CONTORNO, width=3)
        d.line((40, 120, 34, 176), fill=(220, 220, 225), width=3)  # fio solto
        d.rectangle((160, 40, 230, 330), fill=(10, 8, 8))  # porta aberta para o corredor escuro
        img = Image.blend(img.convert("RGB"), Image.new("RGB", (pw, ph), (30, 60, 66)), 0.12)
        self.pip_base = img
        m = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=26, fill=255)
        self.pip_mask = m

    def _pip(self, t, estado):
        img = self.pip_base.copy()
        if estado.get("visto_atras"):  # o celular da Vó aparecendo atrás da sua cabeça
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((136, 96, 176, 160), radius=6, fill=CIANO_CLARO, outline=CONTORNO, width=3)
            d.line((140, 100, 132, 86), fill=MAO_CINZA, width=5)
        bpm = estado.get("bpm", 92)
        personagem(img, 104 + math.sin(t * 0.9) * 3, 196, 0.4, t, pele=_mix(PELE, CIANO, 0.25), cabelo=CABELO,
                   roupa=_mix(MOSTARDA, CIANO, 0.15), olhar=(0.0, 0.7), expressao="medo" if bpm > 100 else "neutro")
        return img

    # ================================================================== UI DA CHAMADA (tela da série)
    def _montar_ui(self):
        ui = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        a = np.zeros((FH, FW), np.float32)
        ys = np.arange(FH, dtype=np.float32)[:, None]
        a += np.clip((300 - ys) / 300, 0, 1) * 210
        a += np.clip((ys - 1150) / 390, 0, 1) * 230
        ui.alpha_composite(_rgba(a * np.ones((1, FW)), (6, 8, 10)))
        d = ImageDraw.Draw(ui)
        d.line((36, 126, 18, 146, 36, 166), fill=BRANCO, width=6, joint="curve")
        # avatar da Vó (flor de crochê, sem rosto)
        ax, ay = 98, 146
        d.ellipse((ax - 38, ay - 38, ax + 38, ay + 38), fill=CHA)
        for k in range(5):
            ang = k / 5 * 2 * math.pi
            px, py = ax + math.cos(ang) * 16, ay + math.sin(ang) * 16
            d.ellipse((px - 12, py - 12, px + 12, py + 12), fill=(250, 238, 236))
        d.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), fill=(250, 200, 90))
        d.text((150, 104), "Vó Cida", font=fonte("black", 50), fill=BRANCO)
        hx, hy = 150 + d.textlength("Vó Cida ", font=fonte("black", 50)) + 14, 132  # coração
        d.ellipse((hx - 14, hy - 12, hx, hy + 2), fill=ENCERRA)
        d.ellipse((hx, hy - 12, hx + 14, hy + 2), fill=ENCERRA)
        d.polygon([(hx - 14, hy - 3), (hx + 14, hy - 3), (hx, hy + 16)], fill=ENCERRA)
        # botões: microfone, virar câmera, alto-falante, encerrar
        by = 1340
        for i, x in enumerate((110, 290, 470)):
            d.ellipse((x - 60, by - 60, x + 60, by + 60), fill=(60, 66, 72, 210))
            if i == 0:
                d.rounded_rectangle((x - 14, by - 32, x + 14, by + 8), radius=14, fill=BRANCO)
                d.arc((x - 24, by - 16, x + 24, by + 20), 0, 180, fill=BRANCO, width=5)
                d.line((x, by + 20, x, by + 32), fill=BRANCO, width=5)
            elif i == 1:
                d.rounded_rectangle((x - 34, by - 20, x + 34, by + 26), radius=8, outline=BRANCO, width=5)
                d.rectangle((x - 12, by - 30, x + 12, by - 20), fill=BRANCO)
                d.arc((x - 14, by - 10, x + 14, by + 18), 30, 300, fill=BRANCO, width=4)
            else:
                d.polygon([(x - 28, by - 12), (x - 12, by - 12), (x + 8, by - 30), (x + 8, by + 30), (x - 12, by + 12),
                           (x - 28, by + 12)], fill=BRANCO)
                d.arc((x - 10, by - 26, x + 30, by + 26), 300, 60, fill=BRANCO, width=5)
        x = 670
        d.ellipse((x - 66, by - 66, x + 66, by + 66), fill=ENCERRA)
        d.chord((x - 42, by - 16, x + 42, by + 40), 180, 360, fill=BRANCO)
        d.rounded_rectangle((x - 44, by + 4, x - 22, by + 22), radius=6, fill=BRANCO)
        d.rounded_rectangle((x + 22, by + 4, x + 44, by + 22), radius=6, fill=BRANCO)
        self.ui = ui
        m = Image.new("L", (FW, FH), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, FW - 1, FH + 60), radius=62, fill=255)
        self.tela_mask = m

    def _tela_chamada(self, t, lt, beat, estado, pip=True):
        """Tela inteira da chamada (800x1540): câmera da Vó + interface + cantinho com a sua câmera."""
        img = self._feed(t, lt, beat, estado)
        img = img.convert("RGBA")
        img.alpha_composite(self.ui)
        d = ImageDraw.Draw(img)
        d.text((40, 22), estado.get("relogio", "04:10"), font=fonte("xb", 32), fill=BRANCO)
        for k in range(4):
            h = 8 + k * 6
            d.rectangle((640 + k * 12, 50 - h, 648 + k * 12, 50), fill=BRANCO if k < 3 else (90, 90, 100))
        d.rounded_rectangle((706, 28, 756, 50), radius=5, outline=BRANCO, width=3)
        d.rectangle((710, 32, 740, 46), fill=BRANCO)
        seg = int(t) + 4
        rot = f"chamada de vídeo · {seg // 60:02d}:{seg % 60:02d}"
        d.text((152, 164), rot, font=fonte("xb", 30), fill=CIANO)
        # bateria do celular da Vó (o relógio que corre)
        bat = int(estado.get("bateria", 9))
        f_b = fonte("black", 30)
        cor_b = ENCERRA if bat <= 10 else BRANCO
        piscando = bat <= 5 and int(t * 3) % 2 == 0
        d.rounded_rectangle((152, 212, 206, 238), radius=5, outline=cor_b, width=3)
        d.rectangle((207, 219, 212, 231), fill=cor_b)
        if not piscando:
            d.rectangle((156, 216, 156 + max(3, int(46 * bat / 100)), 234), fill=cor_b)
        d.text((222, 206), f"{bat}% · celular da Vó", font=f_b, fill=cor_b)
        # Vó falando: barrinhas de som ao lado do nome
        if beat.get("voz") == "vo":
            for k in range(5):
                h = 8 + abs(math.sin(t * 11 + k * 1.3)) * 30
                d.rounded_rectangle((520 + k * 16, 136 - h / 2, 528 + k * 16, 136 + h / 2), radius=4, fill=CIANO)
        if pip:
            p = self._pip(t, estado)
            px, py = 552, 280
            d.rounded_rectangle((px - 5, py - 5, px + 225, py + 335), radius=30, fill=(20, 24, 28))
            img.paste(p, (px, py), self.pip_mask)
            d.text((px + 16, py + 290), "Você", font=fonte("xb", 26), fill=BRANCO)
        # notificação por cima de tudo
        msg = (beat.get("tela") or {}).get("msg")
        if msg:
            k = _ease((lt - 0.35) / 0.35)
            y0 = -240 + k * 500
            if k > 0:
                f1, f2 = fonte("black", 34), fonte("xb", 34)
                linhas = _quebrar(d, msg["texto"].split(), f2, 600)
                alt = 110 + 46 * len(linhas)
                d.rounded_rectangle((24, y0, FW - 24, y0 + alt), radius=34, fill=(30, 30, 34, 240), outline=(70, 70, 80), width=3)
                d.rounded_rectangle((50, y0 + 28, 110, y0 + 88), radius=16, fill=(70, 190, 120))
                d.chord((62, y0 + 40, 98, y0 + 72), 0, 360, fill=BRANCO)
                d.polygon([(66, y0 + 66), (62, y0 + 80), (78, y0 + 70)], fill=BRANCO)
                d.text((130, y0 + 26), msg["de"], font=f1, fill=BRANCO)
                d.text((FW - 160, y0 + 30), msg.get("hora", "agora"), font=fonte("xb", 28), fill=CINZA)
                yy = y0 + 76
                for l in linhas:
                    d.text((130, yy), l, font=f2, fill=(230, 230, 236))
                    yy += 46
        return img

    # ================================================================== PLANO CHAMADA (o celular nas mãos)
    def _montar_celular(self):
        self.cel_x, self.cel_y = 122, 412
        cw, ch = 836, 1600
        spr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch + 80), radius=78, fill=(8, 8, 11), outline=(74, 76, 90), width=5)
        d.rounded_rectangle((-2, 260, 4, 380), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((cw - 5, 300, cw + 2, 400), radius=3, fill=(60, 62, 74))
        self.cel = spr
        m = Image.new("L", (360, 1700), 0)
        ImageDraw.Draw(m).polygon([(120, 0), (240, 0), (240, 1700), (120, 1700)], fill=18)
        m = m.filter(ImageFilter.GaussianBlur(30)).rotate(-24, expand=False)
        self.reflexo = Image.new("RGBA", m.size, (255, 255, 255, 0))
        self.reflexo.putalpha(m)
        fundo = self.plano_quarto(0.0, 5.0, {}, {"relogio": "04:10", "bpm": 92}).filter(ImageFilter.GaussianBlur(16))
        self.fundo_celular = Image.blend(fundo, Image.new("RGB", fundo.size, (6, 5, 4)), 0.45)
        self.halo_tela = brilho(560, CIANO, 0.24).resize((1300, 1700))

    def _maos_celular(self, d, ox, oy, t, fundo):
        pele = _mix(PELE, CIANO, 0.2)
        cla = _tom(pele, 1.12)
        manga = _mix(MOSTARDA, (40, 40, 40), 0.35)
        if fundo:
            d.polygon([(-20 + ox, H + 40), (-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=manga)
            d.line([(-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((60 + ox, 1560 + oy, 200 + ox, 1830 + oy), fill=_tom(pele, 0.85), outline=CONTORNO, width=8)
            d.polygon([(W + 20 + ox, H + 40), (W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=manga)
            d.line([(W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((870 + ox, 1480 + oy, 1060 + ox, 1800 + oy), fill=pele, outline=CONTORNO, width=8)
            return
        d.line((100 + ox, 1800 + oy, 150 + ox, 1660 + oy), fill=CONTORNO, width=70)
        d.ellipse((115 + ox, 1625 + oy, 185 + ox, 1695 + oy), fill=CONTORNO)
        d.line((100 + ox, 1800 + oy, 150 + ox, 1660 + oy), fill=pele, width=54)
        d.ellipse((123 + ox, 1633 + oy, 177 + ox, 1687 + oy), fill=pele)
        d.ellipse((134 + ox, 1640 + oy, 160 + ox, 1668 + oy), fill=cla)
        for k in range(3):
            fy = 1420 + k * 74 + oy + math.sin(t * 1.5 + k) * 2
            d.rounded_rectangle((922 + ox, fy, 1000 + ox, fy + 64), radius=30, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((930 + ox, fy + 14, 954 + ox, fy + 44), radius=10, fill=cla)

    def plano_chamada(self, t, lt, beat, estado):
        img = self.fundo_celular.copy()
        vem_de_fora = self._plano_ant != "chamada"
        subida = _ease(lt / 0.3) if vem_de_fora else 1.0
        ox = 0
        if beat.get("sfx") == "vibra" and lt < 1.0 and (lt % 0.35) < 0.22:
            ox = int(math.sin(lt * 110) * 7)
        tensao = max(0.0, (estado.get("bpm", 92) - 110) / 40)
        oy = int((1 - subida) * 520 + math.sin(t * 1.3) * 5 + math.sin(t * 19) * 3 * tensao)
        _colar(img, self.halo_tela, (W // 2 - 650 + ox, 330 + oy), 0.9)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, True)
        px, py = self.cel_x + ox, self.cel_y + oy
        img.paste(self.cel, (px, py), self.cel)
        tela = self._tela_chamada(t, lt, beat, estado)
        sx, sy = px + 18, py + 18
        img.paste(tela, (sx, sy), self.tela_mask)
        d = ImageDraw.Draw(img)
        d.ellipse((sx + 386, sy + 14, sx + 414, sy + 42), fill=(4, 4, 6))  # câmera frontal
        rx = int(((t * 70) % 1500) - 500)
        caixa = (sx, sy, sx + 800, min(H, sy + 1540))
        reg = img.crop(caixa)
        reg.paste(self.reflexo, (rx, -60), self.reflexo)
        img.paste(reg, caixa[:2])
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, False)
        return img

    # ================================================================== QUARTO (a parede da sua frente)
    def _base_quarto(self):
        rng = np.random.default_rng(5)
        img = gradiente_vertical(W, H, (24, 17, 13), (14, 10, 8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 226), fill=(14, 10, 8))
        d.rectangle((0, 226, W, 250), fill=(52, 38, 28))
        d.line((0, 226, W, 226), fill=CONTORNO, width=4)
        d.line((0, 250, W, 250), fill=CONTORNO, width=5)
        _papel_flor(d, (0, 252, W, 1240), PAREDE, passo=92)
        # vitrô basculante com a luz do poste da rua
        jx0, jy0, jx1, jy1 = 70, 380, 400, 900
        d.rectangle((jx0 - 16, jy0 - 16, jx1 + 16, jy1 + 16), fill=(70, 52, 38), outline=CONTORNO, width=10)
        vid = gradiente_vertical(jx1 - jx0, jy1 - jy0, (118, 140, 116), (50, 64, 56)).convert("RGBA")
        dv = ImageDraw.Draw(vid)
        dv.rectangle((0, 300, 150, 520), fill=(40, 46, 42))  # muro do vizinho
        dv.line((250, 520, 250, 90), fill=(30, 34, 32), width=12)  # poste
        dv.line((250, 96, 200, 80), fill=(30, 34, 32), width=8)
        vid.alpha_composite(self.brilho_poste, (196 - 120, 86 - 120))
        dv.ellipse((188, 74, 212, 92), fill=(250, 255, 236))
        img.alpha_composite(vid, (jx0, jy0))
        d = ImageDraw.Draw(img)
        for k in range(1, 4):
            x = jx0 + k * (jx1 - jx0) / 4
            d.line((x, jy0, x, jy1), fill=(52, 40, 30), width=8)
        for k in range(1, 6):
            y = jy0 + k * (jy1 - jy0) / 6
            d.line((jx0, y, jx1, y), fill=(52, 40, 30), width=8)
        for k in range(14):  # vidro canelado nas fileiras de baixo
            x = jx0 + 10 + k * 23
            d.line((x, jy0 + (jy1 - jy0) * 4 / 6 + 6, x, jy1 - 6), fill=(90, 110, 96), width=3)
        d.line((jx0 - 40, jy0 - 40, jx1 + 40, jy0 - 40), fill=(110, 90, 70), width=10)  # varão
        # relógio de parede (os ponteiros andam por cima)
        d.ellipse((470 - 64, 330 - 64, 470 + 64, 330 + 64), fill=(220, 210, 186), outline=CONTORNO, width=8)
        for k in range(12):
            a = k / 12 * 2 * math.pi
            d.line((470 + math.sin(a) * 46, 330 - math.cos(a) * 46, 470 + math.sin(a) * 54, 330 - math.cos(a) * 54),
                   fill=(60, 50, 40), width=4)
        # porta com o bilhete da Vó
        x0, y0, x1, y1 = 640, 380, 940, 1240
        d.rectangle((x0 - 22, y0 - 22, x1 + 22, y1), fill=(52, 38, 28), outline=CONTORNO, width=8)
        d.rectangle((x0, y0, x1, y1), fill=MADEIRA)
        _painel(d, (672, 420, 908, 700), MADEIRA)
        _painel(d, (672, 880, 908, 1200), MADEIRA)
        d.rectangle((x0, y0, x1, y1), outline=CONTORNO, width=7)
        d.rounded_rectangle((890, 780, 916, 860), radius=10, fill=(150, 128, 92), outline=CONTORNO, width=4)
        d.line((903, 800, 852, 806), fill=CONTORNO, width=20)
        d.line((903, 800, 852, 806), fill=(178, 156, 112), width=10)
        b = _bilhete(230, 210).rotate(3, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(b, (650, 600))
        # cômoda baixa com rádio e santinho de vela apagada (sem marca)
        d = ImageDraw.Draw(img)
        d.rectangle((420, 1010, 610, 1240), fill=(70, 50, 36), outline=CONTORNO, width=6)
        d.line((420, 1120, 610, 1120), fill=CONTORNO, width=4)
        for yy in (1060, 1180):
            d.rounded_rectangle((495, yy, 535, yy + 12), radius=6, fill=(150, 128, 92))
        d.rounded_rectangle((440, 940, 560, 1010), radius=10, fill=(60, 66, 70), outline=CONTORNO, width=5)
        for k in range(6):
            d.line((452 + k * 10, 956, 452 + k * 10, 994), fill=(36, 40, 44), width=4)
        d.ellipse((516, 956, 548, 988), fill=(90, 96, 100), outline=CONTORNO, width=3)
        d.line((550, 940, 580, 880), fill=(120, 120, 126), width=4)  # antena
        # rodapé e piso
        d.rectangle((0, 1240, W, 1270), fill=(44, 32, 24))
        d.line((0, 1240, W, 1240), fill=CONTORNO, width=4)
        _piso(d, (0, 1270, W, H), (540, 700), (38, 28, 20), rng, passo=130)
        d.line((0, 1270, W, 1270), fill=CONTORNO, width=5)
        # luz do poste projetada na parede (parede ao lado da vitrô) e no chão
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        for k in range(3):
            for j in range(2):
                ax = 60 + j * 150 + k * 40
                ay = 1290 + k * 140
                dl.polygon([(ax, ay), (ax + 120, ay), (ax + 160, ay + 110), (ax + 30, ay + 110)], fill=POSTE + (30,))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(6)))
        # colcha da cama em primeiro plano (você sentado na beirada)
        d = ImageDraw.Draw(img)
        col = [(0, 1590), (260, 1548), (560, 1540), (840, 1560), (1080, 1610), (1080, H), (0, H)]
        d.polygon(col, fill=_tom(CHA, 0.5))
        for k in range(-4, 16):
            d.line((k * 90, 1560, k * 90 - 160, H), fill=_tom(CHA, 0.42), width=5)
            d.line((k * 90, 1560, k * 90 + 160, H), fill=_tom(CHA, 0.42), width=5)
        d.line(col[:5], fill=_tom(CHA, 0.8), width=6)
        d.line(col[:5], fill=CONTORNO, width=3)
        img.alpha_composite(brilho(520, CIANO, 0.16), (W - 900, H - 620))
        # luz de outra tela atrás de você (fica pronta; acende por cima)
        self.luz_atras = brilho(430, CIANO_CLARO, 0.5).resize((760, 900))
        self.brilho_vitro = brilho(260, POSTE, 0.25).resize((520, 640))
        return img.convert("RGB")

    def _mao_celular(self):
        """Mão direita segurando o celular com a chamada aberta (miniatura da câmera da Vó)."""
        spr = Image.new("RGBA", (460, 700), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        pele, pe_esc, pe_cla = _mix(PELE, CIANO, 0.18), _tom(PELE, 0.72), _tom(PELE, 1.12)
        manga = _mix(MOSTARDA, (40, 40, 40), 0.35)
        d.rounded_rectangle((150, 520, 420, 760), radius=60, fill=manga, outline=CONTORNO, width=8)
        d.rounded_rectangle((150, 520, 420, 566), radius=20, fill=_tom(manga, 0.7), outline=CONTORNO, width=6)
        d.rounded_rectangle((140, 330, 400, 560), radius=90, fill=pele, outline=CONTORNO, width=8)
        d.rounded_rectangle((100, 20, 360, 520), radius=40, fill=(10, 10, 14), outline=(70, 72, 86), width=5)
        mini = self.feed_base.resize((232, 472)).convert("RGBA")
        dm = ImageDraw.Draw(mini)
        dm.rectangle((0, 0, 232, 70), fill=(6, 8, 10, 200))
        dm.text((14, 18), "Vó Cida", font=fonte("black", 28), fill=BRANCO)
        dm.ellipse((182, 404, 222, 444), fill=ENCERRA)
        m = Image.new("L", mini.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, 231, 471), radius=30, fill=255)
        spr.paste(mini, (114, 34), m)
        d.line((150, 40, 340, 470), fill=(120, 150, 160), width=6)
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

    def plano_quarto(self, t, lt, beat, estado):
        img = self.base_quarto.copy()
        d = ImageDraw.Draw(img)
        # cortina de voal balançando na frente da vitrô
        for (xf, xb, lado, fase) in ((40, 150, 1, 0.0), (430, 330, -1, 1.9)):
            pts = [(xb + (8 + 26 * (y - 360) / 580) * math.sin(t * 1.0 + y / 120 + fase) * lado, y) for y in range(360, 941, 20)]
            poli = [(xf, 360)] + pts + [(xf, 940)]
            camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dc = ImageDraw.Draw(camada)
            dc.polygon(poli, fill=CHA + (120,))
            for j in (1, 2, 3):
                dc.line([(xf + (px - xf) * j / 4, py) for (px, py) in pts], fill=_tom(CHA, 0.7) + (150,), width=5)
            img.paste(camada, (0, 0), camada)
        _colar(img, self.brilho_vitro, (-25, 320), 0.6 + 0.1 * math.sin(t * 7) * math.sin(t * 2.3))
        d = ImageDraw.Draw(img)
        # ponteiros do relógio de parede: 4h10 e o segundo andando
        for ang, comp, larg in ((2 * math.pi * (4 + 10 / 60) / 12, 30, 7), (2 * math.pi * 10 / 60, 46, 5),
                                (2 * math.pi * ((t + 20) % 60) / 60, 50, 2)):
            d.line((470, 330, 470 + math.sin(ang) * comp, 330 - math.cos(ang) * comp),
                   fill=(40, 30, 24) if larg > 2 else ENCERRA, width=larg)
        # luz de outra tela atrás de você, sua sombra e os dedos
        k = 0.0
        if beat.get("luz_atras"):
            k = _ease(lt / 1.2)
        elif estado.get("luz_atras"):
            k = 1.0
        if k > 0:
            _colar(img, self.luz_atras, (180, 380), k * (0.85 + 0.15 * math.sin(t * 3.1)))
            som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ds = ImageDraw.Draw(som)
            b = math.sin(t * 1.7) * 5
            cs = (8, 6, 6, int(190 * k))
            ds.ellipse((470, 780 + b, 650, 990 + b), fill=cs)
            ds.rounded_rectangle((380, 960 + b, 740, 1300), radius=120, fill=cs)
            if beat.get("sombra"):
                for j in range(4):
                    fx = 445 + j * 62 + math.sin(t * 1.2 + j) * 8
                    comp = 190 + (j in (1, 2)) * 50 + 30 * math.sin(t * 0.9 + j * 1.7)
                    y0f = 470 + abs(j - 1.5) * 30
                    ds.line([(fx, y0f), (fx + 8, y0f + comp * 0.6), (fx - 4 + math.sin(t * 1.5 + j) * 10, y0f + comp)],
                            fill=(8, 6, 6, int(215 * k)), width=40, joint="curve")
                ds.ellipse((430, 400, 690, 560), fill=(8, 6, 6, int(215 * k)))  # costas da mão
            img.paste(som.filter(ImageFilter.GaussianBlur(5)), (0, 0), som.filter(ImageFilter.GaussianBlur(5)))
        # celular na mão, respirando junto
        tensao = max(0.0, (estado.get("bpm", 92) - 110) / 40)
        dy = int(math.sin(t * 1.4) * 6 + math.sin(t * 17) * tensao * 3)
        mc = self.mao_cel if hasattr(self, "mao_cel") else None
        if mc is not None:
            img.paste(mc, (W - mc.width + 60, H - mc.height + 140 + dy), mc)
        return img

    # ================================================================== CRIADO-MUDO DA VÓ
    def _base_criado(self):
        rng = np.random.default_rng(9)
        img = gradiente_vertical(W, H, (30, 22, 16), (16, 12, 9)).convert("RGBA")
        d = ImageDraw.Draw(img)
        _papel_flor(d, (0, 0, W, 1180), _tom(PAREDE, 0.95), passo=150)
        # tomada com a luz noturna de lua
        d.rounded_rectangle((120, 860, 210, 960), radius=10, fill=(150, 140, 120), outline=CONTORNO, width=5)
        d.chord((134, 856, 196, 930), 90, 270, fill=(250, 220, 150), outline=CONTORNO, width=4)
        # bilhete da Vó (placa principal)
        b = _bilhete(440, 400).rotate(-3, resample=Image.BICUBIC, expand=True)
        img.alpha_composite(b, (530, 300))
        # criado-mudo
        d = ImageDraw.Draw(img)
        d.rectangle((40, 1180, 1040, 1236), fill=_tom(MADEIRA, 1.15), outline=CONTORNO, width=7)
        d.rectangle((70, 1236, 1010, 1780), fill=_tom(MADEIRA, 0.8), outline=CONTORNO, width=7)
        d.line((70, 1500, 1010, 1500), fill=CONTORNO, width=6)
        for yy in (1360, 1630):
            d.rounded_rectangle((480, yy, 600, yy + 22), radius=10, fill=(176, 150, 104), outline=CONTORNO, width=4)
        for (x0, y0, x1, y1) in ((92, 1256, 988, 1480), (92, 1520, 988, 1760)):
            for k in range(7):
                y = y0 + 20 + k * (y1 - y0 - 40) / 6
                d.line((x0 + 10, y + rng.uniform(-3, 3), x1 - 10, y + rng.uniform(-3, 3)), fill=_tom(MADEIRA, 0.7), width=3)
        d.rectangle((0, 1780, W, H), fill=(20, 15, 11))
        # porta-retrato da Vó
        d.rectangle((86, 880, 330, 1180), fill=(150, 120, 70), outline=CONTORNO, width=7)
        d.rectangle((108, 902, 308, 1124), fill=(70, 80, 96))
        foto = Image.new("RGBA", (200, 222), (90, 100, 116, 255))
        personagem(foto, 100, 112, 0.42, 1.0, pele=(214, 170, 140), cabelo=(206, 206, 210), roupa=CHA,
                   expressao="sorriso", piscar=False)
        img.alpha_composite(foto, (108, 902))
        d = ImageDraw.Draw(img)
        for lado in (-1, 1):  # óculos dela no retrato
            d.ellipse((208 + lado * 22 - 14, 1004, 208 + lado * 22 + 14, 1030), outline=(40, 30, 24), width=4)
        d.text((122, 1134), "VÓ CIDA · 80", font=fonte("xb", 30), fill=(250, 240, 220))
        # óculos dela, dobrados
        for x in (380, 440):
            d.ellipse((x - 26, 1126, x + 26, 1170), fill=(60, 80, 90), outline=(30, 24, 20), width=6)
            d.arc((x - 18, 1132, x + 10, 1150), 200, 300, fill=(200, 230, 240), width=3)
        d.line((406, 1146, 414, 1146), fill=(30, 24, 20), width=6)
        d.line((354, 1150, 330, 1176), fill=(30, 24, 20), width=5)
        # crachá de acompanhante do hospital (placa)
        d.line((520, 1180, 600, 1040, 700, 1010, 820, 1040, 900, 1180), fill=(70, 110, 170), width=10, joint="curve")
        card = Image.new("RGBA", (320, 200), (0, 0, 0, 0))
        dc = ImageDraw.Draw(card)
        dc.rounded_rectangle((0, 0, 319, 199), radius=16, fill=(236, 238, 240), outline=CONTORNO, width=5)
        dc.rectangle((0, 0, 319, 50), fill=(70, 110, 170))
        dc.text((16, 8), "HOSPITAL REGIONAL", font=fonte("black", 28), fill=BRANCO)
        dc.text((16, 64), "ACOMPANHANTE", font=fonte("black", 36), fill=(30, 40, 60))
        dc.text((16, 112), "LEITO 12 · UTI", font=fonte("xb", 32), fill=(170, 30, 40))
        dc.text((16, 156), "visita até 20h", font=fonte("xb", 24), fill=(90, 96, 110))
        img.alpha_composite(card.rotate(5, resample=Image.BICUBIC, expand=True), (560, 1020))
        # luz da sua tela vindo de baixo à esquerda
        img.alpha_composite(brilho(640, CIANO, 0.16), (-520, H - 1000))
        return img.convert("RGB")

    def plano_criado(self, t, lt, beat, estado):
        img = self.base_criado.copy()
        # luz noturna respirando
        k = 0.7 + 0.2 * math.sin(t * 1.3) + 0.1 * math.sin(t * 7.1)
        _colar(img, self.brilho_ambar, (165 - 160, 893 - 160), k)
        d = ImageDraw.Draw(img)
        # terço pendurado no porta-retrato, balançando
        ang = 0.12 * math.sin(t * 1.6)
        px, py = 320, 900
        for j in range(16):
            r = 18 + j * 11
            a = ang + (j - 8) * 0.05
            bx, by = px + math.sin(a) * r * 0.3 + j * 1.5, py + r
            d.ellipse((bx - 6, by - 6, bx + 6, by + 6), fill=(196, 190, 210), outline=CONTORNO, width=2)
        d.line((px + 8, py + 196, px + 8 + math.sin(ang) * 30, py + 230), fill=(196, 190, 210), width=5)
        d.line((px - 4 + math.sin(ang) * 30, py + 214, px + 20 + math.sin(ang) * 30, py + 214), fill=(196, 190, 210), width=5)
        # luz do poste passando pela parede (cortina mexendo)
        fx = int(500 + 260 * math.sin(t * 0.5))
        faixa = Image.new("RGBA", (180, 1180), POSTE + (0,))
        faixa.putalpha(Image.new("L", (180, 1180), 16))
        img.paste(faixa, (fx, 0), faixa)
        # empurra até o bilhete quando ele é lido
        if beat.get("le_bilhete"):
            dur = max(1.0, estado.get("dur_beat", 4.0))
            z = 1.0 + 0.42 * _ease(lt / dur)
            cx, cy = 750, 520
            w2, h2 = W / z, H / z
            x0 = max(0, min(W - w2, cx - w2 / 2 - (cx - W / 2) * (1 - (z - 1) / 0.42)))
            y0 = max(0, min(H - h2, cy - h2 / 2 - (cy - H / 2) * (1 - (z - 1) / 0.42)))
            img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w2, y0 + h2))
        return img

    # ================================================================== SELFIE (a sua câmera em tela cheia)
    def _base_selfie(self):
        img = gradiente_vertical(W, H, (28, 21, 16), (12, 9, 7)).convert("RGBA")
        d = ImageDraw.Draw(img)
        _papel_flor(d, (0, 0, W, 1300), _tom(PAREDE, 0.85), passo=110)
        # porta do corredor escuro, à direita
        d.rectangle((760, 240, 1080, 1300), fill=(52, 38, 28), outline=CONTORNO, width=8)
        d.rectangle((786, 266, 1080, 1300), fill=(6, 5, 5))
        # cômoda atrás de você, à esquerda: o carregador sem o celular
        d.rectangle((-20, 760, 380, 1500), fill=(74, 52, 38), outline=CONTORNO, width=8)
        d.rectangle((-20, 740, 400, 780), fill=(92, 66, 48), outline=CONTORNO, width=7)
        for y in (900, 1060, 1220):
            d.line((-20, y, 380, y), fill=CONTORNO, width=5)
            d.rounded_rectangle((150, y + 50, 230, y + 66), radius=8, fill=(160, 130, 90), outline=CONTORNO, width=3)
        # post-it na gaveta (placa)
        nota = Image.new("RGBA", (250, 200), (0, 0, 0, 0))
        dn = ImageDraw.Draw(nota)
        dn.rectangle((0, 0, 249, 199), fill=(246, 214, 92), outline=CONTORNO, width=4)
        dn.text((16, 16), "CELULAR", font=fonte("black", 44), fill=(50, 36, 30))
        dn.text((16, 70), "DA VÓ", font=fonte("black", 44), fill=(50, 36, 30))
        dn.text((16, 128), "carregar!", font=fonte("xb", 38), fill=(150, 40, 40))
        img.alpha_composite(nota.rotate(-6, resample=Image.BICUBIC, expand=True), (30, 800))
        d = ImageDraw.Draw(img)
        # vaso de flor de plástico e caixinha de remédio em cima da cômoda
        d.polygon([(300, 740), (360, 740), (350, 640), (310, 640)], fill=(90, 120, 140), outline=CONTORNO)
        for (fx, fy, c) in ((312, 600, CHA), (346, 584, (240, 200, 90)), (330, 560, CHA)):
            d.line((330, 640, fx, fy), fill=(60, 90, 50), width=4)
            d.ellipse((fx - 18, fy - 18, fx + 18, fy + 18), fill=c, outline=CONTORNO, width=3)
        d.rounded_rectangle((170, 700, 270, 740), radius=6, fill=(230, 230, 236), outline=CONTORNO, width=3)
        d.text((182, 706), "SEG TER", font=fonte("xb", 20), fill=(60, 60, 80))
        img.alpha_composite(brilho(620, CIANO, 0.3), (540 - 620, 1500 - 620 + 300))
        return img.convert("RGB")

    def plano_selfie(self, t, lt, beat, estado):
        img = self.base_selfie.copy()
        d = ImageDraw.Draw(img)
        # carregador solto, balançando devagar na beirada da cômoda
        a = 0.18 * math.sin(t * 1.2)
        pts = [(240 + math.sin(a) * k * 1.6, 742 + k * 26) for k in range(10)]
        d.line([(240, 742)] + pts, fill=(226, 226, 232), width=7, joint="curve")
        ex, ey = pts[-1]
        d.rounded_rectangle((ex - 9, ey, ex + 9, ey + 30), radius=4, fill=(200, 200, 206), outline=CONTORNO, width=3)
        # o celular da Vó escondido atrás da sua cabeça
        revela = _ease((lt - 0.3) / 0.9) if beat.get("atras") else (1.0 if estado.get("visto_atras") else 0.0)
        if revela > 0:
            gx, gy = 640, 700
            _colar(img, brilho(220, CIANO_CLARO, 0.7), (gx - 220 + 60, gy - 220 + 110), revela)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((gx, gy, gx + 130, gy + 230), radius=18, fill=CIANO_CLARO, outline=CONTORNO, width=6)
            d.ellipse((gx + 56, gy + 12, gx + 74, gy + 30), fill=(30, 40, 46))  # a lente olhando pra você
            for j in range(4):  # dedos cinza segurando as bordas
                fy = gy + 30 + j * 46 + math.sin(t * 2 + j) * 2
                d.rounded_rectangle((gx + 112, fy, gx + 150, fy + 34), radius=16, fill=MAO_CINZA, outline=CONTORNO, width=4)
            d.rounded_rectangle((gx - 12, gy + 150, gx + 22, gy + 230), radius=16, fill=MAO_CINZA, outline=CONTORNO, width=4)
        # você
        cx = 540 - 110 * revela if beat.get("atras") else 540
        bpm = estado.get("bpm", 92)
        olhar = (0.9 * revela, 0.2) if beat.get("atras") else (0.0, 0.7)
        personagem(img, cx + math.sin(t * 0.9) * 4, 1010, 1.55, t, pele=_mix(PELE, CIANO, 0.22), cabelo=CABELO,
                   roupa=_mix(MOSTARDA, CIANO, 0.12), olhar=olhar, expressao="medo" if bpm > 100 else "neutro")
        if revela > 0:  # luz da tela de trás contornando a sua cabeça
            d = ImageDraw.Draw(img)
            d.arc((cx - 200, 1010 - 236, cx + 200, 1010 + 220), 280, 350, fill=CIANO_CLARO, width=int(8 * revela) + 1)
        # luz da sua tela no rosto, de baixo
        _colar(img, self.brilho_ciano, (540 - 420, 1240 - 420), 0.45)
        # interface: rótulo "Você", câmera da Vó no cantinho e o tempo
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((44, 232, 300, 288), radius=28, fill=(10, 12, 14), outline=CIANO, width=3)
        d.ellipse((64, 250, 84, 270), fill=ENCERRA if int(t * 2) % 2 else (120, 30, 40))
        d.text((98, 240), "VOCÊ · ao vivo", font=fonte("xb", 30), fill=BRANCO)
        mini = self._feed(t, lt, {}, estado).resize((220, 424))
        d.rounded_rectangle((812, 226, 1044, 662), radius=28, fill=(20, 24, 28))
        m = Image.new("L", mini.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, 219, 423), radius=24, fill=255)
        img.paste(mini, (818, 232), m)
        d.text((834, 612), "Vó Cida", font=fonte("xb", 28), fill=BRANCO)
        return img

    # ================================================================== OMBRO (olhando para o próprio ombro)
    def _base_ombro(self):
        img = gradiente_vertical(W, H, (18, 13, 10), (30, 22, 18)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # colcha vista de cima, em perspectiva
        d.polygon([(0, 700), (W, 560), (W, H), (0, H)], fill=_tom(CHA, 0.5))
        for k in range(-8, 20):
            d.line((k * 110, 640, k * 110 - 500, H), fill=_tom(CHA, 0.4), width=6)
            d.line((k * 110, 640, k * 110 + 500, H), fill=_tom(CHA, 0.4), width=6)
        d.line((0, 700, W, 560), fill=_tom(CHA, 0.75), width=8)
        d.line((0, 700, W, 560), fill=CONTORNO, width=3)
        # o seu celular na mão esquerda, lá embaixo (a chamada acesa)
        d.rounded_rectangle((-60, 1500, 300, 2100), radius=40, fill=(10, 10, 14), outline=(70, 72, 86), width=6)
        d.rounded_rectangle((-40, 1520, 280, 2080), radius=30, fill=_mix(CIANO, (40, 60, 70), 0.55))
        img.alpha_composite(brilho(500, CIANO, 0.3), (120 - 500, 1700 - 500))
        # ombro direito com o moletom e o capuz (sprite: ele respira)
        spr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ds = ImageDraw.Draw(spr)
        ombro = [(380, H + 40), (430, 1300), (520, 1000), (640, 820), (800, 720), (1000, 690), (W + 40, 700), (W + 40, H + 40)]
        ds.polygon(ombro, fill=MOSTARDA)
        ds.line(ombro[:-1], fill=CONTORNO, width=10)
        for pts in (((560, 1100), (700, 980), (900, 940)), ((480, 1400), (640, 1250), (900, 1180)),
                    ((700, 1500), (860, 1380), (1080, 1340)), ((520, 1700), (760, 1560))):
            ds.line(pts, fill=_tom(MOSTARDA, 0.72), width=12, joint="curve")
            ds.line([(x, y - 9) for (x, y) in pts], fill=_tom(MOSTARDA, 1.15), width=4, joint="curve")
        cap = [(700, 760), (780, 560), (920, 470), (W + 40, 470), (W + 40, 760), (900, 790)]
        ds.polygon(cap, fill=_tom(MOSTARDA, 0.82))
        ds.line(cap + [cap[0]], fill=CONTORNO, width=9)
        ds.polygon([(820, 600), (930, 520), (W + 40, 520), (W + 40, 700), (900, 700)], fill=_tom(MOSTARDA, 0.5))
        ds.line([(640, 820), (800, 720), (1000, 690)], fill=_mix(MOSTARDA, CIANO, 0.5), width=6)  # luz da tela
        self.ilho = (860, 780)
        return img.convert("RGB"), spr

    def plano_ombro(self, t, lt, beat, estado):
        img = self.base_ombro.copy()
        b = int(math.sin(t * 1.7) * 7)
        img.paste(self.ombro_spr, (0, b), self.ombro_spr)
        d = ImageDraw.Draw(img)
        # cordão do capuz balançando
        ix, iy = self.ilho
        iy += b
        a = 0.25 * math.sin(t * 1.3) + 0.1 * math.sin(t * 3.7)
        pts = [(ix + math.sin(a) * k * 2.2 - k * 0.8, iy + k * 30) for k in range(12)]
        d.line([(ix, iy)] + pts, fill=(236, 232, 220), width=9, joint="curve")
        ex, ey = pts[-1]
        d.rounded_rectangle((ex - 10, ey, ex + 10, ey + 34), radius=5, fill=(200, 196, 186), outline=CONTORNO, width=3)
        # a chamada continua acesa no seu celular, lá embaixo: a câmera da Vó mostrando as suas costas
        tela = self._feed(t, lt, {"mao": bool(beat.get("mao"))}, estado).resize((300, 540))
        mt = Image.new("L", tela.size, 0)
        ImageDraw.Draw(mt).rounded_rectangle((0, 0, 299, 539), radius=28, fill=255)
        img.paste(tela, (-30, 1530 + b // 2), mt)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((-60, 1500 + b // 2, 300, 2100), radius=40, outline=(70, 72, 86), width=8)
        d.ellipse((200, 2000 + b // 2, 260, 2060 + b // 2), fill=ENCERRA, outline=CONTORNO, width=4)
        # sombra de dedos compridos subindo pela colcha, vinda de trás
        if beat.get("frio") and not beat.get("mao"):
            k = _ease((lt - 0.2) / 2.2)
            som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dsm = ImageDraw.Draw(som)
            for j in range(4):
                bx = 620 - j * 75
                ex2 = bx - 120 - j * 20 - 120 * k + math.sin(t * 1.6 + j) * 10
                ey2 = 860 + j * 50 + 280 * k
                dsm.line((bx, 700 + j * 12, (bx + ex2) / 2, (700 + ey2) / 2 - 30, ex2, ey2), fill=(8, 6, 6, 170), width=46, joint="curve")
                dsm.ellipse((ex2 - 24, ey2 - 22, ex2 + 24, ey2 + 22), fill=(8, 6, 6, 170))
            som = som.filter(ImageFilter.GaussianBlur(10))
            img.paste(som, (0, 0), som)
            img.paste(self.ombro_spr, (0, b), self.ombro_spr)  # a sombra passa por trás do ombro
            d = ImageDraw.Draw(img)
            d.line([(ix, iy)] + pts, fill=(236, 232, 220), width=9, joint="curve")
            d.rounded_rectangle((ex - 10, ey, ex + 10, ey + 34), radius=5, fill=(200, 196, 186), outline=CONTORNO, width=3)
        # ar gelado: a respiração de alguém atrás de você
        if beat.get("frio") or beat.get("mao") or estado.get("mao"):
            camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dc = ImageDraw.Draw(camada)
            for j in range(4):
                ciclo = ((t + j * 0.55) % 2.3) / 2.3
                x = 1080 - 520 * ciclo + math.sin(t + j) * 20
                y = 420 + 260 * ciclo + j * 26
                r = 60 + 160 * ciclo
                dc.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(220, 236, 240, int(150 * math.sin(ciclo * math.pi))))
            img.paste(camada.filter(ImageFilter.GaussianBlur(18)), (0, 0), camada.filter(ImageFilter.GaussianBlur(18)))
            d = ImageDraw.Draw(img)
        # a mão pousando no ombro, vinda de trás: costas da mão em cima, dedos caindo sobre o moletom
        if beat.get("mao"):
            k = _ease((lt - 0.4) / 1.4)
            trem = math.sin(t * 21) * 2
            ox, oy = (1 - k) * 320, (1 - k) * -220 + b + trem
            som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(som).ellipse((700 + ox, 640 + oy, 1080 + ox, 1040 + oy), fill=(40, 26, 10, 120))
            img.paste(som.filter(ImageFilter.GaussianBlur(24)), (0, 0), som.filter(ImageFilter.GaussianBlur(24)))
            d = ImageDraw.Draw(img)
            d.ellipse((800 + ox, 430 + oy, 1120 + ox, 700 + oy), fill=MAO_CINZA, outline=CONTORNO, width=8)
            for j in range(4):
                bx, by = 810 + j * 62 + ox, 600 + j * 10 + oy
                comp = (250, 300, 290, 230)[j]
                ex2, ey2 = bx - 40 - j * 6, by + comp
                mx, my = bx - 6, by + comp * 0.5
                d.line((bx, by, mx, my, ex2, ey2), fill=CONTORNO, width=64, joint="curve")
                d.line((bx, by, mx, my, ex2, ey2), fill=MAO_CINZA, width=48, joint="curve")
                d.ellipse((ex2 - 32, ey2 - 30, ex2 + 32, ey2 + 30), fill=MAO_CINZA, outline=CONTORNO, width=7)
                d.ellipse((ex2 - 18, ey2 - 6, ex2 + 14, ey2 + 24), fill=(104, 112, 120))  # unha
                d.line((mx - 18, my, mx + 14, my + 4), fill=_tom(MAO_CINZA, 0.75), width=5)  # dobra
                d.line((bx - 18, by + 30, bx + 6, by + 34), fill=_tom(MAO_CINZA, 0.75), width=5)
            d.line((850 + ox, 470 + oy, 1060 + ox, 450 + oy), fill=_tom(MAO_CINZA, 1.18), width=6)  # brilho frio
            for j in range(4):  # veias e tendões
                d.line((900 + j * 50 + ox, 500 + oy, 830 + j * 62 + ox, 600 + j * 10 + oy), fill=_tom(MAO_CINZA, 0.82), width=5)
        return img

    # ------------------------------------------------ entrada única
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img = img.convert("RGB")
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
