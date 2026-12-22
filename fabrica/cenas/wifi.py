"""Cenário da série Wi-Fi do 302: sala do apartamento 301 de madrugada, a parede que divide com o 302 (vazio),
a lista de redes Wi-Fi do celular (a tela da série), o olho mágico para o corredor e o roteador da vó.

Planos: celular (lista de redes, com as mãos do POV), sala (porta, parede do 302, rack com roteador, sofá),
olho (corredor visto pelo olho mágico, lente olho-de-peixe, luz de sensor), roteador (close no rack, bilhete
da vó) e reflexo (tela apagada do celular refletindo o sofá atrás de você).

Paleta própria: bordô de parede (#1E0D12), azul-elétrico dos LEDs do roteador (#2FA8FF), branco-gelo da tela
e da luz de sensor (#DCEBFF) e verde-limão do "conectado" (#AAFF5A). Tudo que é estático é desenhado uma vez no
__init__; desenhar() só cola as camadas prontas e anima o que mexe.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte

BORDO = (30, 13, 18)
PAREDE = (58, 26, 36)
CONTORNO = (10, 6, 8)
AZUL = (47, 168, 255)
GELO = (220, 235, 255)
LIMAO = (170, 255, 90)
VERMELHO_REDE = (255, 84, 96)
MADEIRA = (70, 40, 34)
PISO = (44, 24, 26)
PELE = (182, 126, 92)
MANGA = (40, 44, 64)
SOFA = (54, 62, 80)
CIDADE = (120, 150, 200)

# redes dos vizinhos (nomes genéricos, nenhuma marca)
VIZINHOS = [("AP_201", 3, True), ("CASA 2G", 2, True), ("Familia Rocha", 2, True), ("BLOCO_B_401", 1, True),
            ("IMPRESSORA-7F3", 1, False)]


# ------------------------------------------------------------------ auxiliares
def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, k):
    k = max(0.0, min(1.0, k))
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
        img.paste(spr, (int(pos[0]), int(pos[1])), spr)
    elif k > 0.03:
        img.paste(spr, (int(pos[0]), int(pos[1])), spr.getchannel("A").point(_LUTS[int(round(k * 20))]))


def _sombra(img, caixas, cor=(0, 0, 0), alfa=110, blur=26):
    """Sombras macias (camada translúcida desfocada) para dar volume aos objetos."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for c in caixas:
        d.rounded_rectangle(c, radius=30, fill=cor + (alfa,))
    img.alpha_composite(camada.filter(ImageFilter.GaussianBlur(blur)))


def _barras(d, x, y, n, cor, apagada=(70, 70, 84), esc=1.0):
    """Ícone de Wi-Fi (leque de 3 arcos + ponto) com n de 4 níveis acesos."""
    r0 = 34 * esc
    for k in range(3, 0, -1):
        r = r0 * k / 3
        c = cor if n > k else apagada
        d.arc((x - r, y - r, x + r, y + r), 225, 315, fill=c, width=int(7 * esc))
    d.ellipse((x - 5 * esc, y - 5 * esc - 2, x + 5 * esc, y + 5 * esc - 2), fill=cor if n > 0 else apagada)


def _cadeado(d, x, y, cor, esc=1.0):
    d.rounded_rectangle((x - 11 * esc, y - 2 * esc, x + 11 * esc, y + 16 * esc), radius=int(3 * esc), fill=cor)
    d.arc((x - 8 * esc, y - 16 * esc, x + 8 * esc, y + 4 * esc), 180, 360, fill=cor, width=int(4 * esc))


def _quebrar(d, texto, fnt, largura):
    linhas, atual = [], []
    for p in texto.split():
        teste = " ".join(atual + [p])
        if atual and d.textlength(teste, font=fnt) > largura:
            linhas.append(" ".join(atual))
            atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(" ".join(atual))
    return linhas


def _glitch(antigo, novo, k, seed=0):
    """Troca de nome da rede letra a letra, com caracteres embaralhados no meio (k de 0 a 1)."""
    if k >= 1:
        return novo
    rng = np.random.default_rng(seed + int(k * 30))
    n = max(len(antigo), len(novo))
    lixo = "#%&@$?!/\\<>*"
    out = []
    for i in range(n):
        f = i / max(1, n)
        if k > f + 0.25:
            out.append(novo[i] if i < len(novo) else "")
        elif k > f:
            out.append(lixo[int(rng.integers(0, len(lixo)))])
        else:
            out.append(antigo[i] if i < len(antigo) else "")
    return "".join(out)


def _rosto_vo(d, cx, cy, esc=1.0, sorriso=True, fundo=(200, 170, 140)):
    """Retrato da vó: cabelo branco em coque, óculos, sorriso (foto de porta-retrato)."""
    s = esc
    d.rectangle((cx - 120 * s, cy - 130 * s, cx + 120 * s, cy + 150 * s), fill=fundo)
    d.ellipse((cx - 150 * s, cy + 60 * s, cx + 150 * s, cy + 260 * s), fill=(120, 60, 90))  # blusa
    d.ellipse((cx - 32 * s, cy - 128 * s, cx + 32 * s, cy - 70 * s), fill=(232, 232, 236), outline=CONTORNO, width=3)  # coque
    d.ellipse((cx - 70 * s, cy - 92 * s, cx + 70 * s, cy + 70 * s), fill=(214, 166, 130), outline=CONTORNO, width=4)
    d.chord((cx - 74 * s, cy - 98 * s, cx + 74 * s, cy + 10 * s), 180, 360, fill=(232, 232, 236), outline=CONTORNO, width=3)
    for lado in (-1, 1):
        ox = cx + lado * 28 * s
        d.ellipse((ox - 20 * s, cy - 10 * s, ox + 20 * s, cy + 22 * s), outline=(80, 60, 50), width=max(2, int(4 * s)))
        d.arc((ox - 9 * s, cy - 2 * s, ox + 9 * s, cy + 12 * s), 200, 340, fill=CONTORNO, width=max(2, int(4 * s)))  # olho sorrindo
        d.ellipse((ox - 14 * s, cy + 30 * s, ox + 4 * s, cy + 40 * s), fill=(230, 140, 130))  # bochecha
    d.line((cx - 8 * s, cy + 6 * s, cx + 8 * s, cy + 6 * s), fill=(80, 60, 50), width=max(2, int(3 * s)))
    if sorriso:
        d.arc((cx - 30 * s, cy + 20 * s, cx + 30 * s, cy + 54 * s), 20, 160, fill=(120, 40, 50), width=max(2, int(5 * s)))


# ------------------------------------------------------------------ cenário
class Cenario:
    Y_LEGENDA = {"celular": 300, "reflexo": 300, "sala": 1770, "olho": 290, "roteador": 1730}
    BALANCO = 0.45
    PLANO_FINAL = "reflexo"
    MAOS = {"olho": "baixas"}
    MAOS_CORES = {"pele": (150, 100, 78), "manga": (36, 38, 56)}
    COR_POEIRA = (200, 225, 255)
    GRAO = 6.5
    POEIRA = 24
    ESTADO_INICIAL = {"relogio": "01:04", "bpm": 90, "rede": "", "rede_ant": "",
                      "conectado": False, "roteador": True, "notif": False}

    def __init__(self):
        self._plano_atual, self._plano_ant = None, None
        self.glow_azul = brilho(90, AZUL, 0.85)
        self.glow_azul_grande = brilho(340, AZUL, 0.35)
        self.glow_gelo = brilho(420, GELO, 0.45)
        self.glow_tela = brilho(520, (170, 200, 255), 0.28)
        self.glow_vermelho = brilho(60, VERMELHO_REDE, 0.8)
        self.glow_limao = brilho(40, LIMAO, 0.9)
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        self.vinheta = _rgba((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255, (0, 0, 0))
        del y, x, dist
        self._montar_sala()
        self._montar_olho()
        self._montar_roteador()
        self._montar_celular()
        self._montar_reflexo()

    # ------------------------------------------------ som ambiente: geladeira, zumbido elétrico e o chiado do roteador
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        marrom = np.cumsum(ruido)
        marrom = marrom - np.convolve(marrom, np.ones(6000) / 6000, "same")
        marrom /= (np.abs(marrom).max() + 1e-6)
        zumbido = np.sin(2 * np.pi * 60 * tt) * 0.035 + np.sin(2 * np.pi * 180 * tt) * 0.012
        # chiado de dados: rajadas curtas e agudas, como modem, de tempos em tempos
        chiado = np.zeros(n, dtype=np.float32)
        for k in range(int(tt[-1] // 7)):
            i = int((3 + k * 7 + rng.uniform(0, 2.5)) * 44100)
            m = min(n - i, 9000)
            if m > 0:
                env = np.exp(-np.arange(m) / 2500)
                chiado[i:i + m] = (np.sign(np.sin(2 * np.pi * 2200 * np.arange(m) / 44100)) * 0.012
                                   + rng.standard_normal(m) * 0.02) * env
        return (marrom * 0.11 + zumbido + chiado).astype(np.float32)

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        self._plano_ant, self._plano_atual = self._plano_atual, beat.get("plano")
        tela = beat.get("tela") or {}
        if tela.get("rede") and tela["rede"] != estado.get("rede"):
            estado["rede_ant"], estado["rede"] = estado.get("rede", ""), tela["rede"]
            estado["troca"] = True
        else:
            estado["troca"] = False
        if tela.get("conectado"):
            estado["conectado"] = True
        if "roteador" in beat:
            estado["roteador"] = bool(beat["roteador"])
        estado["notif"] = beat.get("tipo") == "fala" and beat.get("plano") == "celular"

    # ================================================================== SALA
    def _montar_sala(self):
        img = gradiente_vertical(W, H, (22, 10, 14), (40, 18, 24)).convert("RGBA")
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(3)
        # teto e sanca
        d.rectangle((0, 0, W, 250), fill=(20, 9, 13))
        d.rectangle((0, 238, W, 262), fill=(46, 22, 30))
        d.line((0, 262, W, 262), fill=CONTORNO, width=4)
        d.ellipse((470, 90, 610, 140), fill=(40, 22, 28), outline=CONTORNO, width=4)  # plafon apagado
        # parede do fundo (a parede do 302) com textura de massa e listras sutis
        d.rectangle((0, 262, W, 1250), fill=PAREDE)
        for x in range(0, W, 90):
            d.rectangle((x, 262, x + 42, 1250), fill=_tom(PAREDE, 1.05))
        for _ in range(90):
            x, y = rng.uniform(0, W), rng.uniform(270, 1240)
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=_tom(PAREDE, 0.9))
        # rachadura fina que desce do teto até a tomada (a parede que divide com o 302)
        pts, x = [], 640
        for y in range(262, 1090, 30):
            x += rng.uniform(-14, 14)
            pts.append((x, y))
        d.line(pts, fill=_tom(PAREDE, 0.62), width=3)
        # rodapé e piso laminado em perspectiva
        d.rectangle((0, 1236, W, 1262), fill=(70, 34, 40), outline=CONTORNO, width=3)
        d.rectangle((0, 1262, W, H), fill=PISO)
        vx, vy = 540, 640
        for xb in range(-2400, 3600, 170):
            d.line((vx + (xb - vx) * (1262 - vy) / (H - vy), 1262, xb, H), fill=_tom(PISO, 0.7), width=3)
        for f in (0.05, 0.14, 0.28, 0.48, 0.74):
            y = 1262 + (H - 1262) * f
            d.line((0, y, W, y), fill=_tom(PISO, 0.78), width=2)
        # porta de entrada (esquerda)
        d.rectangle((48, 400, 412, 1250), fill=(30, 14, 18))  # batente
        d.rectangle((70, 420, 392, 1244), fill=(92, 52, 46), outline=CONTORNO, width=6)
        for (a, b) in ((470, 760), (820, 1200)):
            d.rectangle((104, a, 358, b), outline=_tom((92, 52, 46), 0.7), width=6)
            d.line((110, a + 6, 352, a + 6), fill=_tom((92, 52, 46), 1.25), width=3)
        d.ellipse((216, 640, 244, 668), fill=(160, 150, 130), outline=CONTORNO, width=4)  # olho mágico
        d.ellipse((224, 648, 236, 660), fill=(20, 20, 26))
        d.rounded_rectangle((340, 880, 372, 960), radius=10, fill=(170, 150, 110), outline=CONTORNO, width=4)  # maçaneta
        d.ellipse((330, 900, 382, 940), fill=(190, 170, 120), outline=CONTORNO, width=4)
        d.rectangle((346, 780, 366, 820), fill=(170, 150, 110), outline=CONTORNO, width=3)  # trinco
        for k in range(7):  # corrente
            d.ellipse((300 - k * 14, 806 + k * 9, 318 - k * 14, 820 + k * 9), outline=(170, 160, 140), width=3)
        d.rounded_rectangle((80, 1236, 380, 1290), radius=8, fill=(60, 50, 44), outline=CONTORNO, width=3)  # capacho
        d.text((140, 1244), "LAR  DOCE  LAR", font=fonte("xb", 26), fill=(110, 92, 80))
        # porta-chaves com plaquinhas 301 e 302 (prenúncio: a única chave do 302 fica aqui)
        d.rounded_rectangle((440, 680, 540, 790), radius=8, fill=(110, 70, 50), outline=CONTORNO, width=4)
        d.text((456, 688), "CHAVES", font=fonte("xb", 20), fill=(230, 210, 180))
        for k, rot in enumerate(("301", "302")):
            kx = 466 + k * 48
            d.ellipse((kx - 5, 722, kx + 5, 732), fill=(200, 190, 160))
            d.line((kx, 732, kx, 760), fill=(200, 190, 160), width=4)
            d.rounded_rectangle((kx - 18, 758, kx + 18, 784), radius=5, fill=(240, 220, 120) if k == 0 else (240, 140, 140),
                                outline=CONTORNO, width=2)
            d.text((kx - 16, 760), rot, font=fonte("xb", 19), fill=(20, 10, 10))
        # calendário de parede: MARÇO, com o dia riscado
        d.rectangle((434, 440, 544, 640), fill=(232, 224, 210), outline=CONTORNO, width=4)
        d.rectangle((434, 440, 544, 486), fill=(170, 50, 60))
        d.text((446, 446), "MARÇO", font=fonte("black", 28), fill=BRANCO)
        for r in range(5):
            for c in range(5):
                x, y = 444 + c * 20, 498 + r * 26
                d.rectangle((x, y, x + 12, y + 14), fill=(190, 180, 168))
        d.line((482, 546, 502, 568), fill=(200, 30, 40), width=5)
        d.line((502, 546, 482, 568), fill=(200, 30, 40), width=5)
        # porta-retrato da vó, sorrindo, na parede do 302
        d.rectangle((570, 430, 770, 690), fill=(150, 110, 60), outline=CONTORNO, width=6)
        foto = Image.new("RGB", (176, 236), (200, 170, 140))
        _rosto_vo(ImageDraw.Draw(foto), 88, 120, esc=0.62)
        img.paste(foto, (582, 442))
        d.rectangle((582, 442, 758, 678), outline=(110, 80, 40), width=4)
        d.line((640, 430, 670, 380, 700, 430), fill=(40, 30, 30), width=3)
        d.ellipse((664, 372, 676, 384), fill=(120, 110, 100))
        # janela à direita com cortina e a cidade
        d.rectangle((806, 300, 1050, 780), fill=(16, 22, 44), outline=CONTORNO, width=8)
        cid = gradiente_vertical(226, 462, (10, 14, 34), (34, 40, 70))
        img.paste(cid, (815, 309))
        for k in range(9):  # prédios
            bx = 815 + k * 26 + rng.uniform(-6, 6)
            top = rng.uniform(470, 640)
            d.rectangle((bx, top, bx + 30, 771), fill=(12, 14, 26))
        d.line((928, 300, 928, 780), fill=CONTORNO, width=8)
        d.line((806, 540, 1050, 540), fill=CONTORNO, width=8)
        d.rectangle((790, 284, 1066, 300), fill=(60, 50, 50), outline=CONTORNO, width=3)  # varão
        self.janelas_cidade = [(815 + rng.uniform(0, 210), rng.uniform(480, 760), rng.uniform(0, 6.3)) for _ in range(26)]
        # rack com o roteador e a TV
        d.rectangle((460, 1020, 1060, 1180), fill=MADEIRA, outline=CONTORNO, width=6)
        d.rectangle((460, 1020, 1060, 1040), fill=_tom(MADEIRA, 1.3))
        for x0 in (480, 680, 880):
            d.rectangle((x0, 1060, x0 + 160, 1160), outline=_tom(MADEIRA, 0.6), width=4)
            d.ellipse((x0 + 74, 1100, x0 + 86, 1112), fill=(170, 150, 110))
        d.rectangle((480, 1180, 500, 1236), fill=_tom(MADEIRA, 0.6))
        d.rectangle((1020, 1180, 1040, 1236), fill=_tom(MADEIRA, 0.6))
        d.rounded_rectangle((808, 800, 1052, 1004), radius=8, fill=(12, 12, 16), outline=CONTORNO, width=6)  # TV apagada
        d.polygon([(830, 820), (900, 820), (840, 990), (830, 990)], fill=(26, 28, 36))
        d.rectangle((910, 1004, 950, 1022), fill=(20, 20, 24))
        # roteador (corpo; LEDs e antenas animados por cima)
        d.rounded_rectangle((540, 950, 760, 1020), radius=12, fill=(18, 18, 24), outline=CONTORNO, width=5)
        d.line((552, 958, 748, 958), fill=(60, 60, 74), width=3)
        for k, ax in enumerate((566, 650, 734)):
            d.rounded_rectangle((ax - 7, 830 + k % 2 * 20, ax + 7, 956), radius=7, fill=(26, 26, 32), outline=CONTORNO, width=3)
        d.line((700, 1020, 700, 1060, 620, 1100), fill=(20, 20, 24), width=6)  # cabo pra tomada
        d.rounded_rectangle((596, 1086, 644, 1126), radius=6, fill=(210, 204, 196), outline=CONTORNO, width=3)  # tomada
        d.rectangle((608, 1098, 616, 1110), fill=(30, 30, 30))
        d.rectangle((626, 1098, 634, 1110), fill=(30, 30, 30))
        d.rectangle((548, 966, 640, 992), fill=(230, 230, 236))  # adesivo do roteador
        d.text((552, 968), "301_CASA", font=fonte("xb", 20), fill=(20, 20, 24))
        # bilhete da vó colado na parede ao lado do roteador
        d.polygon([(680, 860), (790, 852), (796, 940), (684, 946)], fill=(250, 220, 90), outline=CONTORNO)
        d.text((690, 866), "NÃO DESLIGA", font=fonte("black", 17), fill=(60, 30, 20))
        d.text((690, 890), "NUNCA!", font=fonte("black", 22), fill=(160, 30, 30))
        d.text((734, 918), "— vó", font=fonte("xb", 18), fill=(60, 30, 20))
        # sofá em primeiro plano (direita): braço e almofadas
        _sombra(img, [(560, 1420, 1120, 1960)], alfa=140)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((600, 1440, 1140, 1980), radius=60, fill=SOFA, outline=CONTORNO, width=8)
        d.rounded_rectangle((580, 1400, 760, 1980), radius=70, fill=_tom(SOFA, 1.15), outline=CONTORNO, width=8)  # braço
        d.rounded_rectangle((780, 1470, 1100, 1640), radius=50, fill=_tom(SOFA, 0.92), outline=CONTORNO, width=6)
        d.rounded_rectangle((810, 1500, 960, 1610), radius=34, fill=(150, 70, 80), outline=CONTORNO, width=5)  # almofada
        d.line((600, 1460, 740, 1450), fill=_tom(SOFA, 1.35), width=6)
        # manta dobrada e chinelos no chão
        d.polygon([(860, 1660), (1080, 1640), (1080, 1760), (880, 1790)], fill=(110, 80, 120), outline=CONTORNO)
        for k in range(4):
            d.line((870 + k * 50, 1660, 890 + k * 50, 1780), fill=(140, 100, 150), width=4)
        for x in (140, 250):
            d.ellipse((x, 1560, x + 90, 1720), fill=(60, 90, 120), outline=CONTORNO, width=5)
            d.rectangle((x + 10, 1590, x + 80, 1610), fill=(40, 60, 90))
        # escurecimento geral (madrugada) mantendo a janela um pouco mais viva
        escuro = Image.new("RGBA", (W, H), (6, 2, 8, 120))
        img.alpha_composite(escuro)
        self.base_sala = img.convert("RGB")
        self.glow_janela = brilho(260, (120, 150, 210), 0.35)
        self.glow_fresta = brilho(160, GELO, 0.6).resize((420, 90))

    def _leds_roteador(self, img, t, estado, lt, beat, x0=560, y0=1006, esc=1.0, glow=True):
        """Seis LEDs piscando no ritmo de dados; no beat que apaga, piscam todos e morrem."""
        d = ImageDraw.Draw(img)
        ligado = estado.get("roteador", True)
        apagando = beat.get("apaga_roteador")
        for k in range(6):
            x = x0 + k * 30 * esc
            if apagando:
                if lt < 1.8:
                    on = (int(lt * 16 + k) % 2 == 0)
                elif lt < 2.1:
                    on = True
                else:
                    on = False
            elif not ligado:
                on = False
            else:
                on = k == 0 or (math.sin(t * (5 + k * 3.1) + k) > -0.2 if k in (1, 2) else math.sin(t * (2 + k)) > 0.3)
            cor = AZUL if on else (24, 30, 40)
            d.ellipse((x - 5 * esc, y0 - 5 * esc, x + 5 * esc, y0 + 5 * esc), fill=cor)
            if on and glow:
                g = self.glow_azul
                _colar(img, g, (x - g.width // 2, y0 - g.height // 2), 0.45)
        return ligado and not (apagando and lt > 2.1)

    def plano_sala(self, t, lt, beat, estado):
        img = self.base_sala.copy()
        d = ImageDraw.Draw(img)
        # janelas da cidade acendendo e apagando
        for (x, y, f) in self.janelas_cidade:
            if math.sin(t * 0.3 + f * 7) > -0.3:
                d.rectangle((x, y, x + 8, y + 10), fill=_mix((70, 70, 90), (255, 214, 140), 0.5 + 0.5 * math.sin(f)))
        _colar(img, self.glow_janela, (928 - 260, 540 - 260), 0.55)
        # cortina balançando (vento pela fresta da janela)
        for lado, xf in ((-1, 806), (1, 1050)):
            pts = []
            for i in range(14):
                y = 300 + i * 40
                onda = math.sin(t * 1.1 + i * 0.45 + lado) * (6 + i * 1.6)
                pts.append((xf + lado * -1 * (54 + onda), y))
            poly = [(xf, 300)] + pts + [(xf, 860)]
            d.polygon(poly, fill=(70, 36, 52), outline=CONTORNO)
        # luz de sensor do corredor entrando por baixo da porta
        luz = beat.get("corredor", 0.0)
        if luz:
            k = luz * (0.85 + 0.15 * math.sin(t * 13) * math.sin(t * 5))
            d.rectangle((72, 1238, 390, 1246), fill=_mix((30, 20, 24), GELO, k))
            _colar(img, self.glow_fresta, (21, 1196), k)
        # roteador: LEDs e luz azul na parede
        aceso = self._leds_roteador(img, t, estado, lt, beat)
        if aceso:
            pul = 0.4 + 0.15 * math.sin(t * 3)
            _colar(img, self.glow_azul_grande, (650 - 340, 960 - 340), pul)
        # a tomada da parede do 302 acende em azul quando a voz vem de lá
        if beat.get("parede_viva"):
            k = 0.5 + 0.5 * math.sin(lt * 5)
            d = ImageDraw.Draw(img)
            d.rectangle((608, 1098, 616, 1110), fill=_mix((30, 30, 30), AZUL, k))
            d.rectangle((626, 1098, 634, 1110), fill=_mix((30, 30, 30), AZUL, k))
            _colar(img, self.glow_azul, (620 - 90, 1104 - 90), k)
            # a rachadura brilha fraca, como se a luz viesse de dentro da parede
            d.line([(640 + math.sin(y * 0.03) * 10, y) for y in range(300, 1090, 40)], fill=_mix(PAREDE, AZUL, 0.25 * k), width=3)
        # celular na mão (embaixo à esquerda), com a tela acesa na lista de redes
        dy = int(math.sin(t * 1.4) * 6)
        self._mao_celular_pequena(img, 60, 1300 + dy, t, estado)
        return img

    def _mao_celular_pequena(self, img, x, y, t, estado):
        _colar(img, self.glow_tela, (x + 150 - 520, y + 150 - 520), 0.55)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x + 40, y + 300, x + 330, y + 600), radius=60, fill=MANGA, outline=CONTORNO, width=8)
        d.rounded_rectangle((x + 30, y + 120, x + 300, y + 360), radius=80, fill=PELE, outline=CONTORNO, width=8)
        d.rounded_rectangle((x + 60, y - 40, x + 290, y + 400), radius=28, fill=(10, 10, 14), outline=(70, 72, 86), width=4)
        d.rounded_rectangle((x + 72, y - 28, x + 278, y + 388), radius=20, fill=(16, 20, 32))
        d.text((x + 90, y - 10), "Wi-Fi", font=fonte("black", 30), fill=BRANCO)
        nome = estado.get("rede", "")
        d.rounded_rectangle((x + 82, y + 40, x + 268, y + 100), radius=10, fill=(70, 20, 30))
        f = fonte("xb", 16)
        for i, l in enumerate(_quebrar(d, nome, f, 170)[:2]):
            d.text((x + 90, y + 46 + i * 22), l, font=f, fill=VERMELHO_REDE if int(t * 2) % 2 else BRANCO)
        for k in range(4):
            d.rounded_rectangle((x + 82, y + 118 + k * 56, x + 268, y + 162 + k * 56), radius=8, fill=(28, 32, 46))
            d.rectangle((x + 92, y + 134 + k * 56, x + 92 + 60 + (k * 37) % 70, y + 146 + k * 56), fill=(90, 96, 120))
        for k in range(4):  # dedos por cima da borda
            fy = y + 150 + k * 52
            d.rounded_rectangle((x + 260, fy, x + 320, fy + 46), radius=22, fill=PELE, outline=CONTORNO, width=6)
        d.line((x + 40, y + 330, x + 90, y + 210), fill=CONTORNO, width=60)
        d.line((x + 40, y + 330, x + 90, y + 210), fill=PELE, width=46)

    # ================================================================== OLHO MÁGICO
    def _corredor(self, aceso):
        """Corredor do 3º andar visto de frente (antes da lente): porta do 302, placas, lâmpada de sensor."""
        S = 1080
        img = Image.new("RGB", (S, S), (0, 0, 0))
        d = ImageDraw.Draw(img)
        k = 1.0 if aceso else 0.28
        par = _tom((150, 140, 150), k)
        d.rectangle((0, 0, S, S), fill=par)
        # teto, chão de granito e rodapé
        d.polygon([(0, 0), (S, 0), (820, 170), (260, 170)], fill=_tom((120, 118, 130), k))
        d.polygon([(0, S), (S, S), (820, 860), (260, 860)], fill=_tom((96, 90, 96), k))
        rng = np.random.default_rng(8)
        for _ in range(160):
            x, y = rng.uniform(0, S), rng.uniform(870, S)
            d.ellipse((x - 3, y - 2, x + 3, y + 2), fill=_tom((70, 66, 72), k))
        d.polygon([(0, 0), (260, 170), (260, 860), (0, S)], fill=_tom((128, 120, 130), k))  # parede esquerda
        d.polygon([(S, 0), (820, 170), (820, 860), (S, S)], fill=_tom((118, 110, 120), k))  # parede direita
        # porta do 302 (de frente, do outro lado do corredor)
        d.rectangle((400, 300, 680, 860), fill=_tom((110, 60, 50), k), outline=CONTORNO, width=6)
        d.rectangle((420, 320, 660, 560), outline=_tom((80, 44, 36), k), width=5)
        d.rectangle((420, 590, 660, 840), outline=_tom((80, 44, 36), k), width=5)
        d.ellipse((630, 590, 652, 612), fill=_tom((200, 180, 120), k), outline=CONTORNO, width=3)
        d.rounded_rectangle((500, 250, 580, 290), radius=6, fill=_tom((200, 180, 120), k), outline=CONTORNO, width=3)
        d.text((512, 250), "302", font=fonte("black", 34), fill=_tom((40, 20, 10), k))
        # papel colado na porta: DESOCUPADO / SEM ENERGIA
        d.polygon([(450, 360), (630, 352), (636, 500), (454, 506)], fill=_tom((240, 236, 220), k), outline=CONTORNO)
        d.text((468, 370), "DESOCUPADO", font=fonte("black", 26), fill=_tom((170, 30, 40), k))
        d.text((468, 408), "ENERGIA CORTADA", font=fonte("xb", 18), fill=_tom((30, 30, 30), k))
        d.text((468, 432), "DESDE 14/03", font=fonte("xb", 18), fill=_tom((30, 30, 30), k))
        d.text((468, 466), "chave c/ 301", font=fonte("xb", 16), fill=_tom((90, 90, 90), k))
        # fresta embaixo da porta do 302 (o LED azul pisca ali, numa camada separada)
        d.rectangle((404, 852, 676, 860), fill=(6, 6, 10))
        # lâmpada de sensor no teto e a placa
        d.ellipse((470, 150, 610, 196), fill=(230, 240, 255) if aceso else (60, 60, 70), outline=CONTORNO, width=4)
        d.rounded_rectangle((150, 300, 330, 420), radius=8, fill=_tom((240, 240, 236), k), outline=CONTORNO, width=4)
        d.text((164, 310), "LUZ COM", font=fonte("black", 26), fill=_tom((40, 40, 50), k))
        d.text((164, 342), "SENSOR DE", font=fonte("black", 26), fill=_tom((40, 40, 50), k))
        d.text((164, 374), "PRESENÇA", font=fonte("black", 26), fill=_tom((200, 40, 40), k))
        # placa de saída de emergência (sempre acesa, verde fraco) e extintor
        d.rectangle((830, 230, 990, 290), fill=(20, 120, 60) if aceso else (14, 70, 36), outline=CONTORNO, width=3)
        d.text((846, 240), "SAÍDA", font=fonte("black", 34), fill=(220, 255, 230) if aceso else (90, 150, 110))
        d.rounded_rectangle((880, 600, 940, 760), radius=20, fill=_tom((200, 40, 40), max(k, 0.5)), outline=CONTORNO, width=4)
        d.rectangle((896, 580, 924, 604), fill=(40, 40, 40))
        if aceso:
            luz = brilho(380, (230, 240, 255), 0.55)
            img.paste(luz, (540 - 380, 172 - 380), luz)
        return img

    def _montar_olho(self):
        S, R = 1080, 500
        y, x = np.mgrid[0:S, 0:S].astype(np.float32)
        cx = cy = S / 2
        dx, dy = x - cx, y - cy
        r = np.sqrt(dx * dx + dy * dy) / R
        rs = np.clip(r, 0, 1.2) ** 1.55 * 1.0  # centro ampliado, borda comprimida (lente de olho mágico)
        fator = np.where(r > 1e-6, rs / np.maximum(r, 1e-6), 1)
        sx = np.clip(cx + dx * fator * 1.02, 0, S - 1).astype(np.int32)
        sy = np.clip(cy + dy * fator * 1.02, 0, S - 1).astype(np.int32)
        idx = (sy * S + sx).ravel()
        mascara = (np.clip((1 - r) * 30, 0, 1) * 255).astype(np.uint8)
        borda = np.clip(1 - (r - 0.55) * 1.6, 0.15, 1)[..., None]  # escurece a borda da lente

        def lente(im):
            arr = np.asarray(im.convert("RGB")).reshape(-1, 3)[idx].reshape(S, S, 3)
            return Image.fromarray((arr * borda).astype(np.uint8), "RGB")

        self.olho_escuro = lente(self._corredor(False))
        self.olho_aceso = lente(self._corredor(True))
        led = Image.new("RGB", (S, S), (0, 0, 0))
        ImageDraw.Draw(led).rectangle((404, 851, 676, 861), fill=AZUL)
        led = led.filter(ImageFilter.GaussianBlur(3))
        g = brilho(150, AZUL, 0.9).resize((360, 90))
        led.paste(g.convert("RGB"), (360, 812), g)
        led_l = lente(led)
        self.olho_led = Image.merge("RGBA", (*led_l.split(), led_l.convert("L").point(lambda v: min(255, v * 2))))
        self.olho_mascara = Image.fromarray(mascara, "L")
        del y, x, dx, dy, r, rs, fator, sx, sy
        # porta por dentro, bem de perto (em volta da lente)
        fundo = gradiente_vertical(W, H, (40, 20, 20), (20, 10, 12)).convert("RGBA")
        d = ImageDraw.Draw(fundo)
        rng = np.random.default_rng(5)
        for _ in range(40):
            xx = rng.uniform(0, W)
            pts = [(xx + 6 * math.sin(yy / 90 + xx), yy) for yy in range(0, H, 20)]
            d.line(pts, fill=(52, 28, 26), width=int(rng.integers(2, 6)))
        cx0, cy0 = W // 2, 900
        for rr, cor in ((600, (16, 8, 8)), (560, (120, 110, 96)), (530, (60, 54, 48))):
            d.ellipse((cx0 - rr, cy0 - rr, cx0 + rr, cy0 + rr), fill=cor)
        _sombra(fundo, [(cx0 - 560, cy0 - 560, cx0 + 560, cy0 + 560)], alfa=60, blur=40)
        self.olho_fundo = fundo.convert("RGB")

    def plano_olho(self, t, lt, beat, estado):
        img = self.olho_fundo.copy()
        acende = beat.get("acende_luz")
        if acende:  # o sensor dispara: falha duas vezes e firma
            if lt < 0.6:
                k = 0.0
            elif lt < 1.0:
                k = 1.0 if int(lt * 18) % 3 else 0.2
            else:
                k = 0.92 + 0.08 * math.sin(t * 11) * math.sin(t * 3.7)
        else:
            k = beat.get("corredor", 0.0) * (0.92 + 0.08 * math.sin(t * 11))
        lente = Image.blend(self.olho_escuro, self.olho_aceso, max(0.0, min(1.0, k)))
        # LED azul piscando embaixo da porta do 302 (o roteador de lá está ligado?)
        pisca = 0.5 + 0.5 * math.sin(t * 6.5) if math.sin(t * 1.3) > -0.4 else 0.1
        _colar(lente, self.olho_led, (0, 0), pisca)
        # a lente "respira" (o olho do POV chega mais perto e se afasta)
        esc = 1.0 + 0.012 * math.sin(t * 1.6)
        S = int(1080 * esc)
        lente = lente.resize((S, S), Image.BILINEAR)
        m = self.olho_mascara.resize((S, S), Image.BILINEAR)
        img.paste(lente, (W // 2 - S // 2, 900 - S // 2), m)
        # reflexo curvo no vidro da lente
        d = ImageDraw.Draw(img, "RGBA")
        d.arc((W // 2 - 430, 900 - 430, W // 2 + 430, 900 + 430), 200, 250, fill=(255, 255, 255, 40), width=16)
        return img

    # ================================================================== ROTEADOR (close)
    def _montar_roteador(self):
        img = gradiente_vertical(W, H, (36, 16, 22), (54, 24, 32)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(0, W, 120):
            d.rectangle((x, 0, x + 56, 1160), fill=(60, 28, 36))
        rng = np.random.default_rng(9)
        # rachadura da parede do 302, de perto
        pts, x = [], 300
        for y in range(0, 1150, 24):
            x += rng.uniform(-16, 16)
            pts.append((x, y))
        d.line(pts, fill=(34, 14, 20), width=5)
        d.line([(p[0] + 3, p[1]) for p in pts], fill=(80, 40, 50), width=2)
        # tomada da parede com o cabo
        d.rounded_rectangle((120, 880, 250, 990), radius=12, fill=(214, 206, 196), outline=CONTORNO, width=5)
        for xx in (150, 200):
            d.rounded_rectangle((xx, 910, xx + 20, 950), radius=6, fill=(30, 30, 30))
        d.line((210, 940, 210, 1060, 300, 1110), fill=(18, 18, 22), width=14)
        # tampo do rack em perspectiva
        d.polygon([(0, 1150), (W, 1150), (W, H), (0, H)], fill=MADEIRA)
        d.polygon([(0, 1150), (W, 1150), (W, 1190), (0, 1190)], fill=_tom(MADEIRA, 1.35))
        for k in range(12):
            y = 1200 + k * 60 + rng.uniform(-8, 8)
            d.line((0, y, W, y + rng.uniform(-10, 10)), fill=_tom(MADEIRA, 0.85), width=3)
        _sombra(img, [(150, 1100, 960, 1260)], alfa=170, blur=30)
        d = ImageDraw.Draw(img)
        # roteador grande
        d.rounded_rectangle((170, 820, 930, 1170), radius=40, fill=(20, 20, 26), outline=CONTORNO, width=8)
        d.rounded_rectangle((190, 836, 910, 900), radius=26, fill=(34, 34, 44))
        for x in range(240, 880, 28):  # grade de ventilação
            d.line((x, 850, x + 14, 888), fill=(14, 14, 18), width=6)
        d.line((190, 1060, 910, 1060), fill=(40, 40, 52), width=4)
        rot = ["POWER", "WI-FI", "2.4G", "5G", "WAN", "LAN"]
        f = fonte("xb", 22)
        for k, r in enumerate(rot):
            x = 250 + k * 110
            wt = d.textlength(r, font=f)
            d.text((x - wt / 2, 1086), r, font=f, fill=(130, 136, 150))
            d.ellipse((x - 14, 1018, x + 14, 1046), fill=(10, 12, 18), outline=(50, 54, 66), width=3)
        for k, ax in enumerate((260, 550, 840)):  # antenas
            d.rounded_rectangle((ax - 22, 330 + (k % 2) * 60, ax + 22, 840), radius=22, fill=(26, 26, 34), outline=CONTORNO, width=6)
            d.line((ax - 8, 360 + (k % 2) * 60, ax - 8, 820), fill=(52, 52, 66), width=5)
            d.rounded_rectangle((ax - 30, 800, ax + 30, 850), radius=8, fill=(30, 30, 38), outline=CONTORNO, width=4)
        # adesivo com o nome da rede de casa
        d.rounded_rectangle((330, 930, 640, 1010), radius=8, fill=(236, 236, 240), outline=CONTORNO, width=3)
        d.text((346, 936), "REDE: 301_CASA", font=fonte("black", 28), fill=(20, 20, 26))
        d.text((346, 972), "SENHA: ••••••••", font=fonte("xb", 24), fill=(60, 60, 70))
        # bilhete da vó colado no roteador (placa da série)
        bil = Image.new("RGBA", (330, 250), (0, 0, 0, 0))
        db = ImageDraw.Draw(bil)
        db.rectangle((0, 0, 330, 250), fill=(250, 222, 96), outline=CONTORNO, width=5)
        db.rectangle((0, 0, 330, 30), fill=(236, 200, 70))
        db.text((22, 44), "NÃO DESLIGA", font=fonte("black", 44), fill=(70, 34, 20))
        db.text((22, 100), "NUNCA!", font=fonte("black", 62), fill=(170, 30, 30))
        db.text((150, 186), "— vó", font=fonte("xb", 38), fill=(70, 34, 20))
        db.line((22, 172, 300, 172), fill=(200, 160, 60), width=3)
        bil = bil.rotate(6, expand=True, resample=Image.BICUBIC)
        img.paste(bil, (640, 480), bil)
        d = ImageDraw.Draw(img)
        d.rectangle((700, 476, 770, 500), fill=(220, 220, 200, 200))  # fita adesiva
        # porta-retrato da vó em cima do rack, à esquerda
        _sombra(img, [(20, 1160, 230, 1420)], alfa=120, blur=20)
        d = ImageDraw.Draw(img)
        d.polygon([(30, 1170), (230, 1150), (240, 1420), (40, 1440)], fill=(150, 110, 60), outline=CONTORNO)
        foto = Image.new("RGB", (160, 220), (200, 170, 140))
        _rosto_vo(ImageDraw.Draw(foto), 80, 110, esc=0.58)
        foto = foto.rotate(-3, expand=True, fillcolor=(150, 110, 60))
        img.paste(foto, (50, 1186))
        # uma caneca e o carregador
        d.rounded_rectangle((900, 1220, 1010, 1360), radius=14, fill=(200, 200, 210), outline=CONTORNO, width=6)
        d.arc((990, 1250, 1050, 1320), 270, 90, fill=(200, 200, 210), width=12)
        d.ellipse((906, 1214, 1004, 1240), fill=(60, 36, 24), outline=CONTORNO, width=4)
        escuro = Image.new("RGBA", (W, H), (6, 2, 8, 100))
        img.alpha_composite(escuro)
        self.base_roteador = img.convert("RGB")

    def plano_roteador(self, t, lt, beat, estado):
        img = self.base_roteador.copy()
        aceso = estado.get("roteador", True)
        apagando = beat.get("apaga_roteador")
        if apagando:
            aceso = lt < 2.1
        if aceso:
            _colar(img, self.glow_azul_grande, (550 - 340, 1030 - 340), 0.55 + 0.15 * math.sin(t * 4))
        # LEDs grandes
        d = ImageDraw.Draw(img)
        for k in range(6):
            x = 250 + k * 110
            if apagando:
                on = (int(lt * 16 + k) % 2 == 0) if lt < 1.8 else lt < 2.1
            elif not estado.get("roteador", True):
                on = False
            else:
                on = k == 0 or math.sin(t * (4 + k * 2.3) + k) > -0.1
            if on:
                d.ellipse((x - 12, 1020, x + 12, 1044), fill=AZUL if k != 1 or not apagando else VERMELHO_REDE)
                g = self.glow_azul
                _colar(img, g, (x - g.width // 2, 1032 - g.height // 2), 0.6)
        # o bilhete treme no vento do ventilador do roteador (e para quando apaga)
        if aceso:
            d = ImageDraw.Draw(img)
            ond = math.sin(t * 9) * 3
            d.line((660, 720 + ond, 700, 728 + ond), fill=(236, 200, 70), width=4)
        # poeira no feixe azul
        rng = np.random.default_rng(21)
        d = ImageDraw.Draw(img)
        for _ in range(26):
            px, py, v, fa = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(5, 18), rng.uniform(0, 6.3)
            x = 150 + (px * 800 + t * v + math.sin(t * 0.6 + fa) * 14) % 800
            y = 640 + (py * 480 - t * v * 0.5) % 480
            c = _mix((60, 40, 60), (150, 200, 255) if aceso else (90, 80, 90), 0.5 + 0.5 * math.sin(t * 2 + fa))
            d.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=c)
        if not aceso:  # só a tela do celular ilumina de baixo
            _colar(img, self.glow_tela, (540 - 520, H - 300 - 520), 0.5 + 0.1 * math.sin(t * 2))
        return img

    # ================================================================== CELULAR (lista de redes)
    def _montar_celular(self):
        self.cel_x, self.cel_y = 110, 430
        cw, ch = 860, 1540
        self.cel_w, self.cel_h = cw, ch
        spr = Image.new("RGBA", (cw, ch + 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch + 80), radius=80, fill=(8, 8, 11), outline=(78, 80, 96), width=5)
        d.rounded_rectangle((-2, 260, 4, 380), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((cw - 5, 300, cw + 2, 400), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((18, 18, cw - 18, ch + 60), radius=64, fill=(12, 14, 22))
        self.cel = spr
        # fundo: a sala desfocada e escurecida
        fundo = self.base_sala.filter(ImageFilter.GaussianBlur(18))
        self.fundo_celular = Image.blend(fundo, Image.new("RGB", fundo.size, (8, 4, 10)), 0.45)
        self.halo_tela = brilho(600, (170, 200, 255), 0.22).resize((1300, 1750))
        m = Image.new("L", (360, 1800), 0)
        ImageDraw.Draw(m).polygon([(120, 0), (240, 0), (240, 1800), (120, 1800)], fill=18)
        m = m.filter(ImageFilter.GaussianBlur(30)).rotate(-24, expand=False)
        self.reflexo_vidro = Image.new("RGBA", m.size, (255, 255, 255, 0))
        self.reflexo_vidro.putalpha(m)

    def _maos_celular(self, d, ox, oy, t, fundo, pele=None):
        pele = pele or _mix(PELE, (150, 170, 240), 0.2)
        cla = _tom(pele, 1.12)
        if fundo:
            d.polygon([(-20 + ox, H + 40), (-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=MANGA)
            d.line([(-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((50 + ox, 1560 + oy, 200 + ox, 1830 + oy), fill=_tom(pele, 0.85), outline=CONTORNO, width=8)
            d.polygon([(W + 20 + ox, H + 40), (W + 20 + ox, 1640 + oy), (910 + ox, 1700 + oy), (840 + ox, H + 40)], fill=MANGA)
            d.line([(W + 20 + ox, 1640 + oy), (910 + ox, 1700 + oy), (840 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((880 + ox, 1480 + oy, 1070 + ox, 1800 + oy), fill=pele, outline=CONTORNO, width=8)
            return
        tremor = math.sin(t * 29) * 2
        d.line((90 + ox, 1810 + oy, 140 + ox + tremor, 1670 + oy), fill=CONTORNO, width=72)
        d.ellipse((104 + ox + tremor, 1634 + oy, 176 + ox + tremor, 1706 + oy), fill=CONTORNO)
        d.line((90 + ox, 1810 + oy, 140 + ox + tremor, 1670 + oy), fill=pele, width=56)
        d.ellipse((112 + ox + tremor, 1642 + oy, 168 + ox + tremor, 1698 + oy), fill=pele)
        d.ellipse((124 + ox + tremor, 1650 + oy, 152 + ox + tremor, 1678 + oy), fill=cla)
        for k in range(3):
            fy = 1400 + k * 76 + oy + math.sin(t * 1.5 + k) * 2
            d.rounded_rectangle((936 + ox, fy, 1014 + ox, fy + 66), radius=30, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((944 + ox, fy + 14, 968 + ox, fy + 44), radius=10, fill=cla)

    def _status(self, d, sx, sy, estado, cor_fundo):
        d.text((sx + 50, sy + 20), estado.get("relogio", "01:04"), font=fonte("xb", 34), fill=BRANCO)
        d.ellipse((sx + 400, sy + 22, sx + 428, sy + 50), fill=(4, 4, 6))
        for k in range(4):
            h = 8 + k * 6
            d.rectangle((sx + 610 + k * 12, sy + 50 - h, sx + 618 + k * 12, sy + 50), fill=BRANCO if k < 3 else (90, 90, 100))
        _barras(d, sx + 700, sy + 56, 4, BRANCO, esc=0.7)
        d.rounded_rectangle((sx + 736, sy + 28, sx + 786, sy + 50), radius=5, outline=BRANCO, width=3)
        d.rectangle((sx + 787, sy + 34, sx + 791, sy + 44), fill=BRANCO)
        d.rectangle((sx + 740, sy + 32, sx + 756, sy + 46), fill=(255, 200, 60))

    def _linha_rede(self, d, x0, x1, y, nome, n, cadeado, cor_nome=BRANCO, fundo=None, sub=None, f=None):
        if fundo:
            d.rounded_rectangle((x0 + 20, y, x1 - 20, y + 104), radius=22, fill=fundo)
        f = f or fonte("xb", 38)
        _barras(d, x0 + 78, y + 70, n, BRANCO if cor_nome == BRANCO else cor_nome)
        txt = nome
        while d.textlength(txt, font=f) > (x1 - x0) - 280 and len(txt) > 3:
            txt = txt[:-2] + "…"
        d.text((x0 + 140, y + (16 if sub else 30)), txt, font=f, fill=cor_nome)
        if sub:
            texto_sub, cor_sub = sub if isinstance(sub, tuple) else (sub, CINZA)
            d.text((x0 + 140, y + 62), texto_sub, font=fonte("xb", 26), fill=cor_sub)
        if cadeado:
            _cadeado(d, x1 - 130, y + 44, CINZA, esc=1.2)
        d.ellipse((x1 - 84, y + 34, x1 - 44, y + 74), outline=(110, 150, 230), width=4)
        d.text((x1 - 70, y + 36), "i", font=fonte("black", 30), fill=(110, 150, 230))

    def plano_celular(self, t, lt, beat, estado):
        img = self.fundo_celular.copy()
        vem_de_fora = self._plano_ant != "celular"
        subida = _ease(lt / 0.3) if vem_de_fora else 1.0
        ox = 0
        if beat.get("sfx") == "vibra" and lt < 1.0 and (lt % 0.35) < 0.22:
            ox = int(math.sin(lt * 110) * 7)
        oy = int((1 - subida) * 520 + math.sin(t * 1.3) * 5)
        _colar(img, self.halo_tela, (W // 2 - 650 + ox, 300 + oy), 0.9)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, True)
        px, py = self.cel_x + ox, self.cel_y + oy
        img.paste(self.cel, (px, py), self.cel)
        d = ImageDraw.Draw(img)
        sx, sy = px + 18, py + 18
        x0, x1 = sx, sx + self.cel_w - 36
        self._status(d, sx, sy, estado, (12, 14, 22))
        # cabeçalho: < Configurações   Wi-Fi
        d.line((sx + 52, sy + 120, sx + 36, sy + 138, sx + 52, sy + 156), fill=(110, 150, 230), width=6, joint="curve")
        d.text((sx + 66, sy + 116), "Configurações", font=fonte("xb", 32), fill=(110, 150, 230))
        d.text((sx + 40, sy + 176), "Wi-Fi", font=fonte("black", 76), fill=BRANCO)
        # chave Wi-Fi ligada
        d.rounded_rectangle((x0 + 20, sy + 290, x1 - 20, sy + 390), radius=24, fill=(26, 30, 44))
        d.text((x0 + 50, sy + 318), "Wi-Fi", font=fonte("xb", 40), fill=BRANCO)
        d.rounded_rectangle((x1 - 160, sy + 312, x1 - 50, sy + 368), radius=28, fill=(60, 200, 110))
        d.ellipse((x1 - 104, sy + 316, x1 - 54, sy + 364), fill=BRANCO)
        # rede conectada
        rede = estado.get("rede", "")
        tela = beat.get("tela") or {}
        conectado = estado.get("conectado", False)
        conectando = tela.get("conectado") and lt < 1.4
        troca = estado.get("troca") and lt < 1.4
        nome = _glitch(estado.get("rede_ant", ""), rede, max(0.0, (lt - 0.35) / 0.9), seed=len(rede)) if troca else rede
        y = sy + 410
        if conectado and not conectando:
            self._linha_rede(d, x0, x1, y, nome, 4, False, cor_nome=LIMAO, fundo=(40, 22, 30),
                             sub=("Conectado · sem internet", VERMELHO_REDE))
            d.line((x0 + 66, y + 50, x0 + 92, y + 76), fill=LIMAO, width=5)
            _colar(img, self.glow_limao, (x0 + 78 - 40, y + 70 - 40), 0.5 + 0.5 * math.sin(t * 6))
            d = ImageDraw.Draw(img)
        else:
            self._linha_rede(d, x0, x1, y, "301_CASA", 3 if estado.get("roteador", True) else 0, True, fundo=(26, 30, 44),
                             sub=("Conectado" if estado.get("roteador", True) else "Sem sinal", TELA_SUB))
            if estado.get("roteador", True):
                d.text((x0 + 44, y + 30), "✓", font=fonte("black", 40), fill=(110, 150, 230))
        # lista de redes disponíveis
        y += 140
        d.text((x0 + 44, y), "REDES DISPONÍVEIS", font=fonte("xb", 28), fill=CINZA)
        cx, cy = x0 + 400, y + 16  # rodinha de busca
        for k in range(8):
            a = k / 8 * 2 * math.pi + t * 6
            c = _mix((50, 54, 70), (200, 205, 220), ((k - t * 7.6) % 8) / 8)
            d.line((cx + math.cos(a) * 8, cy + math.sin(a) * 8, cx + math.cos(a) * 16, cy + math.sin(a) * 16), fill=c, width=4)
        y += 50
        d.rounded_rectangle((x0 + 20, y, x1 - 20, y + 104 * 6 + 10), radius=24, fill=(22, 26, 38))
        # a rede do 302, sempre no topo, sinal cheio, pulsando em vermelho
        if not (conectado and not conectando):
            pul = 0.5 + 0.5 * math.sin(t * 5)
            fundo = _mix((60, 18, 28), (110, 26, 40), pul)
            if troca and lt < 1.3 and int(lt * 14) % 2 == 0:
                fundo = (150, 40, 60)
            f_r = fonte("black", 40)
            self._linha_rede(d, x0, x1, y + 6, nome, 4, False, cor_nome=_mix(VERMELHO_REDE, BRANCO, 0.3 * pul),
                             fundo=fundo, sub=("NOVA · sinal excelente", (255, 170, 170)), f=f_r)
            _colar(img, self.glow_vermelho, (x0 + 78 - 60, y + 76 - 60), 0.4 + 0.4 * pul)
            d = ImageDraw.Draw(img)
            if conectando:  # rodinha "conectando..." girando no lugar do i
                d.rectangle((x1 - 100, y + 26, x1 - 30, y + 96), fill=fundo)
                for k in range(8):
                    a = k / 8 * 2 * math.pi + lt * 8
                    d.line((x1 - 64 + math.cos(a) * 10, y + 60 + math.sin(a) * 10, x1 - 64 + math.cos(a) * 22,
                            y + 60 + math.sin(a) * 22), fill=_mix((80, 40, 50), BRANCO, ((k - lt * 10) % 8) / 8), width=5)
                d.text((x0 + 140, y + 68), "conectando…", font=fonte("xb", 26), fill=LIMAO)
        else:
            if estado.get("roteador", True):  # o 301 ainda vive: só foi trocado à força pela rede do 302
                self._linha_rede(d, x0, x1, y + 6, "301_CASA", 3, True, cor_nome=(150, 150, 165), sub=("Salva · desconectada", CINZA))
            else:
                self._linha_rede(d, x0, x1, y + 6, "301_CASA", 0, True, cor_nome=(150, 150, 165), sub=("Sem sinal", CINZA))
        # vizinhos: sinais que oscilam
        for i, (nome, n, cad) in enumerate(VIZINHOS):
            yy = y + 6 + 104 * (i + 1)
            d.line((x0 + 140, yy, x1 - 40, yy), fill=(40, 44, 58), width=2)
            nn = max(0, min(4, n + (1 if math.sin(t * 0.9 + i * 2) > 0.7 else 0)))
            self._linha_rede(d, x0, x1, yy, nome, nn, cad, cor_nome=(205, 208, 220))
        # rodapé: "Pedir para conectar" e o aviso
        yb = y + 104 * 6 + 40
        d.text((x0 + 44, yb), "Pedir para conectar a redes", font=fonte("xb", 30), fill=CINZA)
        d.rounded_rectangle((x1 - 150, yb - 4, x1 - 50, yb + 44), radius=24, fill=(60, 200, 110))
        d.ellipse((x1 - 98, yb - 2, x1 - 52, yb + 42), fill=BRANCO)
        # notificação de áudio da mãe descendo do topo
        if estado.get("notif"):
            k = _ease(lt / 0.35)
            ny = sy + 20 - (1 - k) * 260
            d.rounded_rectangle((x0 + 14, ny, x1 - 14, ny + 210), radius=34, fill=(44, 48, 64), outline=(90, 96, 120), width=3)
            d.ellipse((x0 + 40, ny + 30, x0 + 130, ny + 120), fill=(214, 128, 160))
            d.text((x0 + 66, ny + 44), "M", font=fonte("black", 52), fill=BRANCO)
            d.text((x0 + 156, ny + 28), "Mãe", font=fonte("black", 42), fill=BRANCO)
            d.text((x1 - 140, ny + 36), "agora", font=fonte("xb", 28), fill=CINZA)
            d.text((x0 + 156, ny + 82), "Mensagem de voz · 0:05", font=fonte("xb", 30), fill=(200, 205, 220))
            # onda sonora tocando
            for j in range(30):
                h = 8 + abs(math.sin(j * 1.7 + lt * 9) * math.sin(j * 0.6)) * 34
                xx = x0 + 160 + j * 18
                cor = (110, 200, 255) if j / 30 < lt / max(1.0, estado.get("dur_beat", 4)) else (110, 116, 140)
                d.line((xx, ny + 166 - h / 2, xx, ny + 166 + h / 2), fill=cor, width=8)
            d.ellipse((x0 + 60, ny + 140, x0 + 112, ny + 192), fill=(110, 200, 255))
            d.rectangle((x0 + 76, ny + 154, x0 + 84, ny + 178), fill=(20, 30, 40))
            d.rectangle((x0 + 90, ny + 154, x0 + 98, ny + 178), fill=(20, 30, 40))
        # reflexo deslizando no vidro
        rx = int(((t * 70) % 1600) - 500)
        caixa = (sx, sy, sx + self.cel_w - 36, min(H, sy + self.cel_h))
        reg = img.crop(caixa)
        reg.paste(self.reflexo_vidro, (rx, -60), self.reflexo_vidro)
        img.paste(reg, caixa[:2])
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, False)
        return img

    # ================================================================== REFLEXO (tela apagada)
    def _montar_reflexo(self):
        """O que a tela preta reflete: a janela, o sofá e você (de baixo); a vó sentada no sofá é outra camada."""
        S = (800, 1500)
        sala = Image.new("RGB", S, (6, 6, 10))
        d = ImageDraw.Draw(sala)
        d.rectangle((520, 120, 760, 520), fill=(40, 52, 86))  # janela
        d.line((640, 120, 640, 520), fill=(10, 10, 16), width=10)
        d.line((520, 320, 760, 320), fill=(10, 10, 16), width=10)
        d.rectangle((0, 900, 800, 1500), fill=(16, 16, 22))
        d.rounded_rectangle((330, 760, 820, 1150), radius=50, fill=(30, 34, 48))  # sofá atrás
        d.rounded_rectangle((300, 720, 440, 1150), radius=50, fill=(36, 40, 56))
        d.ellipse((40, 40, 180, 110), fill=(30, 30, 36))  # plafon
        # você: cabeça e ombros em primeiro plano, com a borda acesa pela janela
        d.ellipse((140, 900, 420, 1230), fill=(22, 18, 24))
        d.arc((140, 900, 420, 1230), 250, 340, fill=(70, 84, 120), width=8)
        d.rounded_rectangle((-40, 1180, 600, 1700), radius=180, fill=(18, 16, 22))
        d.arc((-40, 1180, 600, 1700), 270, 330, fill=(54, 64, 96), width=8)
        self.ref_sala = sala.filter(ImageFilter.GaussianBlur(5))
        vo = Image.new("RGBA", S, (0, 0, 0, 0))
        d = ImageDraw.Draw(vo)
        cor, cab, xale = (52, 54, 66, 255), (150, 156, 172, 255), (70, 50, 70, 255)
        # sentada no sofá, atrás do seu ombro direito, cabeça um pouco inclinada
        d.ellipse((470, 820, 760, 1120), fill=cor)  # colo e corpo
        d.polygon([(500, 720), (690, 720), (770, 960), (430, 960)], fill=xale)  # xale nos ombros
        for k in range(5):
            d.line((470 + k * 60, 960, 480 + k * 60, 990), fill=xale, width=6)  # franjas do xale
        d.ellipse((530, 560, 650, 720), fill=cor)  # cabeça
        d.chord((524, 552, 656, 650), 180, 360, fill=cab)  # cabelo branco
        d.ellipse((566, 512, 618, 566), fill=cab)  # coque
        d.arc((530, 560, 650, 720), 200, 280, fill=(110, 120, 150, 255), width=5)  # luz da janela no rosto
        self.ref_vo = vo.rotate(-6, center=(590, 720), resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))

    def plano_reflexo(self, t, lt, beat, estado):
        img = self.fundo_celular.copy()
        img = Image.blend(img, Image.new("RGB", img.size, (2, 2, 4)), 0.4)
        ox, oy = int(math.sin(t * 23) * 2), int(math.sin(t * 1.3) * 6)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, True, pele=_mix(PELE, (40, 40, 60), 0.5))
        px, py = self.cel_x + ox, self.cel_y + oy
        img.paste(self.cel, (px, py), self.cel)
        sx, sy = px + 18, py + 18
        tela = Image.new("RGB", (self.cel_w - 36, self.cel_h - 20), (4, 4, 6))
        # reflexo do quarto escuro (balança um pouco com a mão)
        ref = self.ref_sala.copy()
        ref.paste(self.ref_vo, (0, 0), self.ref_vo)
        if beat.get("plano") == "reflexo" and lt < 2.4:
            k = _ease((lt - 0.3) / 1.6)
            ref = Image.blend(self.ref_sala, ref, k)
        dx = int(math.sin(t * 0.8) * 10)
        tela.paste(ref.resize((tela.width, int(tela.width * 1500 / 800))), (dx, -40))
        tela = Image.blend(Image.new("RGB", tela.size, (4, 4, 6)), tela, 0.55)
        dt = ImageDraw.Draw(tela)
        # dois pontinhos claros nos olhos da figura do sofá (piscam devagar)
        if lt > 1.2 or beat.get("plano") != "reflexo":
            pisc = 0 if (t % 4.3) < 0.15 else 1
            if pisc:
                esc_r = tela.width / 800
                ex, ey = 596 * esc_r + dx, 650 * esc_r - 40
                for lado in (-1, 1):
                    dt.ellipse((ex + lado * 20 - 4, ey - 3, ex + lado * 20 + 4, ey + 3), fill=(200, 210, 225))
        # última notificação, fraca, no topo da tela apagada
        k = 0.5 + 0.3 * math.sin(t * 2)
        dt.rounded_rectangle((30, 80, tela.width - 30, 190), radius=30, fill=_mix((4, 4, 6), (60, 22, 30), k))
        _barras(dt, 96, 160, 4, _mix((4, 4, 6), VERMELHO_REDE, k))
        dt.text((150, 108), estado.get("rede", ""), font=fonte("black", 40), fill=_mix((4, 4, 6), VERMELHO_REDE, k + 0.2))
        dt.text((150, 32), estado.get("relogio", "01:08"), font=fonte("xb", 30), fill=(60, 60, 70))
        mask = Image.new("L", tela.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, tela.width, tela.height), radius=60, fill=255)
        img.paste(tela, (sx, sy), mask)
        # reflexo do vidro
        reg = img.crop((sx, sy, sx + tela.width, sy + tela.height))
        reg.paste(self.reflexo_vidro, (int(((t * 50) % 1600) - 500), -60), self.reflexo_vidro)
        img.paste(reg, (sx, sy))
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, False, pele=_mix(PELE, (40, 40, 60), 0.5))
        return img

    # ================================================================== despacho
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img


TELA_SUB = (120, 200, 160)
