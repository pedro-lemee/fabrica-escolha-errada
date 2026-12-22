"""Cenário da série Wi-Fi do 302: sala do apartamento 301 de madrugada, a parede que divide com o 302 (vazio),
a lista de redes Wi-Fi do celular (a tela da série), o olho mágico para o corredor e o roteador da vó.

Planos: celular (lista de redes, com as mãos do POV), sala (porta, parede do 302, rack com roteador, sofá),
olho (corredor visto pelo olho mágico, lente olho-de-peixe, luz de sensor), roteador (close no rack, bilhete
da vó) e reflexo (tela apagada do celular refletindo o sofá atrás de você).
Partes 2 a 5 (a história sai do 301): corredor, porta302, quadro, escada, apto302, cozinha302, carta, portaria
e telhado (ver "PLANOS NOVOS" abaixo, com os campos de beat de cada um).

Paleta própria: bordô de parede (#1E0D12), azul-elétrico dos LEDs do roteador (#2FA8FF), branco-gelo da tela
e da luz de sensor (#DCEBFF) e verde-limão do "conectado" (#AAFF5A). Tudo que é estático é desenhado uma vez no
__init__; desenhar() só cola as camadas prontas e anima o que mexe.
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte
from fabrica.visual import personagem as visual_personagem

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
    Y_LEGENDA = {"celular": 300, "reflexo": 300, "sala": 1770, "olho": 290, "roteador": 1730,
                 "corredor": 300, "porta302": 1450, "quadro": 1690, "escada": 300, "apto302": 250, "cozinha302": 300,
                 "carta": 1600, "portaria": 1690, "telhado": 1700}
    PLANOS_DE_TEXTO = ("porta302", "carta")  # aviso da porta e a carta: close leve para o texto não cortar
    # apto302: legenda em 250 (não 300) para uma fala de 3 linhas não tapar o retrato da vó e o relógio
    LUGAR = {"celular": "301", "sala": "301", "roteador": "301", "reflexo": "301", "olho": "corredor",
             "corredor": "corredor", "porta302": "corredor", "quadro": "corredor", "escada": "escada",
             "apto302": "302", "cozinha302": "302", "carta": "302", "portaria": "portaria", "telhado": "telhado"}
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
        self._montar_novos()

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

    # ================================================================== PLANOS NOVOS (Partes 2 a 5: a história sai do 301)
    # corredor (o andar visto da porta do 301), porta302 (close da porta da vó), quadro (quadro de medidores do andar),
    # escada (escada de incêndio descendo, luz de emergência), apto302 (sala da vó no escuro, lanterna do celular),
    # cozinha302 (gaveta com a carta e o rádio de pilha), carta (a carta de 1998 nas mãos), portaria (térreo, portão
    # de grade, monitor das câmeras) e telhado (antenas, caixa d'água, luz vermelha, o dia nascendo).
    # Campos de beat novos: "porta_302": "aberta", "apaga_luz", "sensor_baixo", "lanterna": [x, y] (0 a 1),
    # "tv_chiado", "roteador_302": false, "radio_ligado", "carta": [linhas], "disco_302", "desliga_301", "corta_fio",
    # "mao": true (quadro), "mae_portao", "portao_abre", "amanhecer" (0 a 1).
    def _montar_novos(self):
        sp = Image.new("L", (260, 260), 0)
        ImageDraw.Draw(sp).ellipse((55, 55, 205, 205), fill=255)
        self.spot_p = sp.filter(ImageFilter.GaussianBlur(20))  # facho da lanterna, em 1/4 da resolução
        self._spots = {}
        self.particulas = np.random.default_rng(31).uniform(0, 1, (70, 4))
        self.glow_verde = brilho(120, (60, 220, 120), 0.55)
        self.glow_ambar = brilho(90, (255, 180, 80), 0.8)
        self.glow_luz = brilho(380, (230, 240, 255), 0.5)
        self.glow_lampada = brilho(160, (230, 240, 255), 0.85)
        self.glow_rua = brilho(260, (210, 225, 255), 0.5)
        self.glow_farol = brilho(320, (255, 245, 220), 0.55)
        self.glow_luz_vermelha = brilho(70, (255, 60, 60), 0.9)
        self.glow_faisca = brilho(110, (200, 230, 255), 0.9)
        self._montar_corredor_novo()
        self._montar_porta302()
        self._montar_quadro()
        self._montar_escada()
        self._montar_apto302()
        self._montar_cozinha302()
        self._montar_carta()
        self._montar_portaria()
        self._montar_telhado()

    # ------------------------------------------------ auxiliares dos planos novos
    def _luz_k(self, beat, lt, t):
        """Luz de sensor do andar (0 apagada, 1 acesa): acende_luz falha e firma; apaga_luz falha e morre."""
        if beat.get("acende_luz"):
            if lt < 0.6:
                return 0.0
            if lt < 1.0:
                return 1.0 if int(lt * 18) % 3 else 0.2
            return 0.92 + 0.08 * math.sin(t * 11) * math.sin(t * 3.7)
        if beat.get("apaga_luz"):
            if lt < 0.8:
                return 0.92 + 0.08 * math.sin(t * 11)
            if lt < 1.4:
                return 0.9 if int(lt * 16) % 2 else 0.1
            return 0.0
        return max(0.0, min(1.0, beat.get("corredor", 0.0))) * (0.92 + 0.08 * math.sin(t * 11))

    def _mascara(self, focos, origem=None, k=1.0, extras=()):
        """Máscara da luz (L, tela cheia) e a versão pequena (para amostrar): focos = [(x, y, esc, valor)],
        origem = de onde sai o facho (celular), extras = [((x0, y0, x1, y1), valor)] áreas acesas."""
        m = Image.new("L", (W // 4, H // 4), 0)
        d = ImageDraw.Draw(m)
        for caixa, v in extras:
            if v > 0:
                d.rectangle(tuple(c / 4 for c in caixa), fill=int(max(0, min(255, v))))
        for (x, y, esc, v) in focos:
            if origem:
                ox, oy = origem
                a = math.atan2(y - oy, x - ox)
                px, py = -math.sin(a), math.cos(a)
                r = 150 * esc
                d.polygon([(ox / 4, oy / 4), ((x + px * r) / 4, (y + py * r) / 4), ((x - px * r) / 4, (y - py * r) / 4)],
                          fill=int(70 * v))
            chave = round(esc, 2)
            if chave not in self._spots:
                n = max(8, int(260 * esc))
                self._spots[chave] = self.spot_p.resize((n, n), Image.BILINEAR)
            sp = self._spots[chave]
            camada = Image.new("L", m.size, 0)
            camada.paste(sp, (int(x / 4 - sp.width / 2), int(y / 4 - sp.height / 2)))
            if v < 0.99:
                camada = camada.point(lambda q, v=v: int(q * v))
            m = ImageChops.lighter(m, camada)
        m = m.filter(ImageFilter.GaussianBlur(4))
        if k < 0.99:
            m = m.point(lambda q: int(q * max(0.0, k)))
        return m.resize((W, H), Image.BILINEAR), m

    def _poeira_facho(self, img, pequena, t, cor=(255, 255, 255)):
        """Poeira que só aparece onde a luz bate."""
        d = ImageDraw.Draw(img)
        px = pequena.load()
        for (a, b, tam, fase) in self.particulas:
            x = (a * W + math.sin(t * 0.5 + fase * 9) * 30) % W
            y = (b * H - t * (10 + tam * 22)) % H
            v = px[int(x / 4) % (W // 4), int(y / 4) % (H // 4)] / 255.0
            if v > 0.3:
                r = 1.5 + tam * 2.5
                d.ellipse((x - r, y - r, x + r, y + r), fill=_mix((70, 60, 80), cor, v))

    def _mao_alcanca(self, d, x, y, t, base=(1150, 2010), pele=PELE, manga=MANGA, aberta=True):
        """Braço do POV entrando pela borda e a mão aberta chegando em (x, y)."""
        bx, by = base
        a = math.atan2(y - by, x - bx)
        cx, cy = math.cos(a), math.sin(a)
        tremor = math.sin(t * 27) * 3
        x, y = x + tremor, y + tremor * 0.5
        wx, wy = x - cx * 120, y - cy * 120  # punho
        d.line((bx, by, wx, wy), fill=CONTORNO, width=176)
        d.line((bx, by, wx, wy), fill=manga, width=156)
        d.line((bx + cy * 50, by - cx * 50, wx + cy * 50, wy - cx * 50), fill=_tom(manga, 1.3), width=8)
        d.ellipse((wx - 84, wy - 84, wx + 84, wy + 84), fill=_tom(manga, 0.8), outline=CONTORNO, width=8)  # punho da manga
        dedos = (-0.42, -0.14, 0.12, 0.36) if aberta else (-0.2, -0.07, 0.06, 0.18)
        comp = (96, 118, 112, 88)
        for fase in (0, 1):
            for k, da in enumerate(dedos):
                aa = a + da
                x0, y0 = x + math.cos(aa) * 30, y + math.sin(aa) * 30
                x1, y1 = x + math.cos(aa) * (40 + comp[k]), y + math.sin(aa) * (40 + comp[k]) + math.sin(t * 2 + k) * 2
                if fase == 0:
                    d.line((x0, y0, x1, y1), fill=CONTORNO, width=50)
                    d.ellipse((x1 - 25, y1 - 25, x1 + 25, y1 + 25), fill=CONTORNO)
                else:
                    d.line((x0, y0, x1, y1), fill=pele, width=36)
                    d.ellipse((x1 - 18, y1 - 18, x1 + 18, y1 + 18), fill=pele)
                    d.ellipse((x1 - 9, y1 - 9, x1 + 9, y1 + 9), fill=_tom(pele, 1.14))  # unha
            if fase == 0:
                d.ellipse((x - 78, y - 70, x + 78, y + 70), fill=CONTORNO)
            else:
                d.ellipse((x - 70, y - 62, x + 70, y + 62), fill=pele)
                d.ellipse((x - 40, y - 30, x + 30, y + 30), fill=_tom(pele, 1.1))
        # polegar
        ap = a - 1.25
        tx, ty = x + math.cos(ap) * 95, y + math.sin(ap) * 95
        d.line((x, y, tx, ty), fill=CONTORNO, width=56)
        d.ellipse((tx - 28, ty - 28, tx + 28, ty + 28), fill=CONTORNO)
        d.line((x, y, tx, ty), fill=pele, width=42)
        d.ellipse((tx - 21, ty - 21, tx + 21, ty + 21), fill=pele)

    # ================================================================== CORREDOR (o andar, da porta do 301)
    def _pinta_corredor_novo(self, k):
        fr = (410, 700, 670, 1010)
        fx0, fy0, fx1, fy1 = fr

        def P(lado, s, v):
            x = fx0 * s if lado < 0 else W + (fx1 - W) * s
            yt, yb = fy0 * s, H + (fy1 - H) * s
            return (x, yt + (yb - yt) * v)

        def quad(lado, s0, s1, v0, v1):
            return [P(lado, s0, v0), P(lado, s1, v0), P(lado, s1, v1), P(lado, s0, v1)]

        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(12)
        d.polygon([(0, 0), (W, 0), (fx1, fy0), (fx0, fy0)], fill=_tom((112, 104, 116), k))  # teto
        d.polygon([(0, H), (W, H), (fx1, fy1), (fx0, fy1)], fill=_tom((92, 78, 86), k))  # piso de granito
        d.polygon([(0, 0), (fx0, fy0), (fx0, fy1), (0, H)], fill=_tom((150, 128, 138), k))
        d.polygon([(W, 0), (fx1, fy0), (fx1, fy1), (W, H)], fill=_tom((134, 114, 124), k))
        d.rectangle(fr, fill=_tom((124, 108, 118), k))
        for lado in (-1, 1):  # barrado bordô e rodapé
            d.polygon(quad(lado, 0, 1, 0.62, 1.0), fill=_tom((96, 44, 58), k * (1.0 if lado < 0 else 0.9)))
            d.line([P(lado, 0, 0.62), P(lado, 1, 0.62)], fill=_tom((150, 80, 92), k), width=5)
            d.line([P(lado, 0, 0.975), P(lado, 1, 0.975)], fill=_tom((50, 24, 30), k), width=10)
        d.rectangle((fx0, fy0 + (fy1 - fy0) * 0.62, fx1, fy1), fill=_tom((90, 42, 54), k))
        # piso: juntas que fogem para o fundo, faixas e pintinhas do granito
        for xb in range(-60, W + 120, 190):
            d.line((xb, H, fx0 + (fx1 - fx0) * xb / W, fy1), fill=_tom((70, 58, 66), k), width=3)
        for s in (0.08, 0.2, 0.34, 0.5, 0.68, 0.86):
            y = H + (fy1 - H) * s
            d.line((fx0 * s, y, W + (fx1 - W) * s, y), fill=_tom((70, 58, 66), k), width=3)
        for _ in range(420):
            s = rng.uniform(0, 1) ** 1.6
            y = H + (fy1 - H) * s
            x = rng.uniform(fx0 * s, W + (fx1 - W) * s)
            r = 1 + 3 * (1 - s)
            d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=_tom((60, 50, 58) if rng.uniform() < 0.6 else (140, 124, 132), k))
        # porta do 302 (parede da direita, logo ao lado) com batente, almofadas, número e o aviso colado
        d.polygon(quad(1, 0.15, 0.49, 0.27, 1.0), fill=_tom((60, 30, 30), k))
        d.polygon(quad(1, 0.18, 0.46, 0.30, 0.985), fill=_tom((110, 60, 50), k), outline=CONTORNO)
        d.polygon(quad(1, 0.21, 0.43, 0.36, 0.60), outline=_tom((80, 44, 36), k), width=5)
        d.polygon(quad(1, 0.21, 0.43, 0.66, 0.93), outline=_tom((80, 44, 36), k), width=5)
        d.polygon(quad(1, 0.23, 0.40, 0.40, 0.56), fill=_tom((236, 232, 220), k), outline=CONTORNO)  # aviso
        a, b = P(1, 0.245, 0.43), P(1, 0.385, 0.43)
        d.line((a, b), fill=_tom((180, 30, 40), k), width=9)
        for v in (0.47, 0.50, 0.53):
            d.line((P(1, 0.25, v), P(1, 0.37, v)), fill=_tom((50, 50, 56), k), width=4)
        x, y = P(1, 0.41, 0.66)
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=_tom((210, 186, 120), k), outline=CONTORNO, width=3)
        x, y = P(1, 0.32, 0.24)
        d.rounded_rectangle((x - 46, y - 22, x + 46, y + 22), radius=6, fill=_tom((200, 180, 120), k), outline=CONTORNO, width=3)
        d.text((x - 32, y - 20), "302", font=fonte("black", 32), fill=_tom((40, 20, 10), k))
        # porta do 303 (esquerda) e do 304 (direita, no fundo)
        d.polygon(quad(-1, 0.42, 0.62, 0.30, 0.985), fill=_tom((96, 62, 52), k), outline=CONTORNO)
        d.polygon(quad(-1, 0.45, 0.59, 0.36, 0.6), outline=_tom((70, 44, 36), k), width=3)
        d.polygon(quad(-1, 0.45, 0.59, 0.66, 0.93), outline=_tom((70, 44, 36), k), width=3)
        x, y = P(-1, 0.52, 0.25)
        d.text((x - 20, y - 14), "303", font=fonte("black", 22), fill=_tom((210, 190, 150), k))
        d.polygon(quad(1, 0.66, 0.8, 0.30, 0.985), fill=_tom((96, 62, 52), k), outline=CONTORNO)
        x, y = P(1, 0.73, 0.25)
        d.text((x - 14, y - 10), "304", font=fonte("black", 16), fill=_tom((210, 190, 150), k))
        # capacho do 303 e um vaso no fundo
        d.polygon([P(-1, 0.42, 0.995), P(-1, 0.62, 0.995), (P(-1, 0.62, 1.0)[0] + 60, P(-1, 0.62, 1.0)[1] + 4),
                   (P(-1, 0.42, 1.0)[0] + 90, P(-1, 0.42, 1.0)[1] + 10)], fill=_tom((70, 60, 50), k))
        # hidrante e extintor na parede esquerda
        d.polygon(quad(-1, 0.20, 0.32, 0.40, 0.62), fill=_tom((190, 40, 44), k), outline=CONTORNO)
        d.polygon(quad(-1, 0.215, 0.305, 0.44, 0.58), fill=_tom((210, 220, 230), k * 0.8), outline=CONTORNO)
        x, y = P(-1, 0.26, 0.37)
        d.text((x - 50, y - 12), "HIDRANTE", font=fonte("black", 22), fill=_tom((240, 240, 236), k))
        x, y = P(-1, 0.74, 0.72)
        d.rounded_rectangle((x - 10, y - 40, x + 10, y + 30), radius=8, fill=_tom((200, 40, 40), max(k, 0.5)), outline=CONTORNO, width=2)
        # fundo: porta corta-fogo da escada com visor, placa SAÍDA
        d.rectangle((486, 800, 594, 1008), fill=_tom((120, 120, 128), k), outline=CONTORNO, width=4)
        d.rectangle((520, 820, 560, 870), fill=_tom((40, 44, 60), k), outline=CONTORNO, width=2)
        d.line((496, 920, 584, 920), fill=_tom((200, 200, 210), k), width=6)
        d.text((500, 960), "ESCADA", font=fonte("black", 18), fill=_tom((230, 230, 236), k))
        d.rectangle((500, 742, 580, 776), fill=(20, 120, 60) if k > 0.5 else (14, 80, 40), outline=CONTORNO, width=2)
        d.text((508, 744), "SAÍDA", font=fonte("black", 24), fill=(220, 255, 230) if k > 0.5 else (120, 190, 140))
        # teto: canaleta, detector de fumaça e as duas luminárias de sensor
        d.line((540, 0, 540, fy0), fill=_tom((96, 90, 100), k), width=10)
        for s, w in ((0.62, 82), (0.86, 48)):
            y = fy0 * s
            d.ellipse((540 - w, y - w * 0.22, 540 + w, y + w * 0.38), fill=(236, 244, 255) if k > 0.5 else (70, 70, 80),
                      outline=CONTORNO, width=3)
        d.ellipse((520, 230, 560, 250), fill=_tom((200, 200, 205), k), outline=CONTORNO, width=2)
        # quinas do corredor
        for lado in (-1, 1):
            d.line([P(lado, 0, 0), P(lado, 1, 0)], fill=CONTORNO, width=4)
            d.line([P(lado, 0, 1), P(lado, 1, 1)], fill=CONTORNO, width=4)
        if k > 0.5:  # luz da luminária e a poça de luz no granito
            img.alpha_composite(self.glow_luz, (540 - 380, int(fy0 * 0.62) - 380))
            img.alpha_composite(self.glow_luz.resize((900, 300)), (90, 1240))
        return img.convert("RGB")

    def _montar_corredor_novo(self):
        self.corr_aceso = self._pinta_corredor_novo(1.0)
        self.corr_escuro = self._pinta_corredor_novo(0.3)

    def plano_corredor(self, t, lt, beat, estado):
        k = self._luz_k(beat, lt, t)
        img = Image.blend(self.corr_escuro, self.corr_aceso, max(0.0, min(1.0, k)))
        _colar(img, self.glow_verde, (540 - 120, 759 - 120), 0.45 + 0.1 * math.sin(t * 3))
        d = ImageDraw.Draw(img)
        # LED azul piscando na fresta da porta do 302 (num apartamento sem luz)
        pisca = 0.5 + 0.5 * math.sin(t * 6.5) if math.sin(t * 1.3) > -0.4 else 0.1
        d.line((1006, 1733, 891, 1485), fill=_mix((10, 10, 14), AZUL, pisca), width=8)  # base da porta do 302
        _colar(img, self.glow_azul_grande.resize((360, 300)), (770, 1460), pisca * 0.9)
        if beat.get("porta_302") == "aberta":  # a porta destrancou por dentro: fresta preta com o azul lá dentro
            a = [(W + (670 - W) * s, (700 * s) + (H + (1010 - H) * s - 700 * s) * v) for s, v in
                 ((0.40, 0.30), (0.46, 0.30), (0.46, 0.985), (0.40, 0.985))]
            d.polygon(a, fill=(4, 4, 8))
            d.line((a[0], a[3]), fill=_mix((20, 20, 30), AZUL, pisca), width=4)
            _colar(img, self.glow_azul, (int(a[0][0]) - 90, 1240 - 90), pisca)
        if k > 0.5:  # mariposa rondando a luminária
            mx, my = 540 + math.sin(t * 3.1) * 90, 434 + math.sin(t * 4.7) * 30 + 40
            asa = 6 + 5 * abs(math.sin(t * 40))
            d.polygon([(mx, my), (mx - asa, my - 6), (mx - asa, my + 4)], fill=(60, 50, 50))
            d.polygon([(mx, my), (mx + asa, my - 6), (mx + asa, my + 4)], fill=(60, 50, 50))
        dy = int(math.sin(t * 1.4) * 6 + math.sin(t * 2.4) * 4)
        self._mao_celular_pequena(img, 30, 1360 + dy, t, estado)
        return img

    # ================================================================== PORTA DO 302 (close)
    def _montar_porta302(self):
        img = gradiente_vertical(W, H, (150, 132, 140), (112, 96, 106)).convert("RGBA")
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(14)
        for _ in range(140):  # massa da parede
            x, y = rng.uniform(0, W), rng.uniform(0, 1760)
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(128, 112, 122))
        d.rectangle((0, 1180, W, 1760), fill=(96, 44, 58))  # barrado
        d.line((0, 1180, W, 1180), fill=(150, 80, 92), width=6)
        d.rectangle((0, 1760, W, H), fill=(92, 78, 86))  # granito
        for _ in range(200):
            x, y = rng.uniform(0, W), rng.uniform(1770, H)
            d.ellipse((x - 3, y - 2, x + 3, y + 2), fill=(60, 50, 58) if rng.uniform() < 0.6 else (140, 124, 132))
        _sombra(img, [(150, 290, 960, 1770)], alfa=150, blur=30)
        d = ImageDraw.Draw(img)
        d.rectangle((150, 290, 940, 1762), fill=(60, 30, 30), outline=CONTORNO, width=6)  # batente
        d.rectangle((190, 330, 900, 1748), fill=(110, 60, 50), outline=CONTORNO, width=6)
        for (a, b) in ((470, 1000), (1080, 1680)):
            d.rectangle((250, a, 840, b), outline=(80, 44, 36), width=8)
            d.line((258, a + 8, 832, a + 8), fill=(140, 80, 66), width=4)
        for x in range(210, 890, 46):  # veios da madeira
            d.line([(x + 8 * math.sin(y / 70 + x), y) for y in range(340, 1740, 40)], fill=(100, 54, 46), width=3)
        d.line((196, 340, 196, 1740), fill=(150, 90, 70), width=6)  # luz na quina
        # número de latão
        d.rounded_rectangle((460, 360, 620, 440), radius=10, fill=(206, 180, 110), outline=CONTORNO, width=5)
        d.text((478, 360), "302", font=fonte("black", 66), fill=(50, 26, 12))
        d.line((470, 372, 610, 372), fill=(240, 220, 160), width=3)
        # olho mágico da porta da vó
        d.ellipse((520, 470, 560, 510), fill=(170, 150, 120), outline=CONTORNO, width=5)
        d.ellipse((530, 480, 550, 500), fill=(16, 16, 22))
        # maçaneta e fechadura
        d.rounded_rectangle((770, 1060, 860, 1110), radius=20, fill=(206, 180, 110), outline=CONTORNO, width=5)
        d.ellipse((740, 1040, 800, 1130), fill=(216, 190, 120), outline=CONTORNO, width=5)
        d.ellipse((752, 1056, 772, 1076), fill=(250, 236, 190))
        d.rounded_rectangle((752, 1170, 790, 1260), radius=12, fill=(200, 176, 108), outline=CONTORNO, width=4)
        d.ellipse((762, 1190, 780, 1208), fill=(20, 16, 14))
        d.polygon([(766, 1204), (776, 1204), (774, 1236), (768, 1236)], fill=(20, 16, 14))
        # fresta de baixo
        d.rectangle((194, 1742, 896, 1756), fill=(6, 6, 10))
        # interruptor de luz do corredor e a placa do sensor ao lado
        d.rounded_rectangle((980, 940, 1050, 1050), radius=8, fill=(226, 222, 214), outline=CONTORNO, width=4)
        d.rounded_rectangle((1002, 970, 1028, 1020), radius=6, fill=(250, 140, 60))
        self.base_porta302 = img.convert("RGB")
        self.base_porta302_esc = Image.blend(self.base_porta302, Image.new("RGB", (W, H), (6, 3, 8)), 0.58)
        # aviso colado (placa da série), em 4 inclinações para tremer com o vento do vão
        av = Image.new("RGBA", (500, 340), (0, 0, 0, 0))
        da = ImageDraw.Draw(av)
        da.polygon([(6, 10), (494, 0), (490, 330), (0, 338)], fill=(240, 236, 222), outline=CONTORNO)
        da.text((34, 30), "DESOCUPADO", font=fonte("black", 64), fill=(176, 30, 40))
        da.line((34, 112, 466, 108), fill=(176, 30, 40), width=5)
        da.text((34, 128), "ENERGIA CORTADA", font=fonte("black", 40), fill=(36, 34, 38))
        da.text((34, 180), "DESDE 14/03", font=fonte("black", 40), fill=(36, 34, 38))
        da.text((34, 250), "chave c/ 301", font=fonte("xb", 38), fill=(100, 96, 100))
        da.rectangle((200, -2, 300, 26), fill=(220, 220, 200, 200))  # fita
        self.aviso302 = [av.rotate(a, expand=True, resample=Image.BICUBIC) for a in (-3.2, -2.4, -1.6, -2.4)]

    def plano_porta302(self, t, lt, beat, estado):
        k = self._luz_k(beat, lt, t)
        img = Image.blend(self.base_porta302_esc, self.base_porta302, max(0.0, min(1.0, 0.25 + 0.75 * k)))
        av = self.aviso302[int(t * 5) % 4] if math.sin(t * 0.9) > 0.3 else self.aviso302[1]
        luz = 0.6 + 0.4 * k
        if luz < 0.99:
            av = av.copy()
            av.paste(Image.new("RGB", av.size, (6, 3, 8)), (0, 0), av.getchannel("A").point(lambda q: int(q * (1 - luz) * 0.8)))
        img.paste(av, (288, 540), av)
        d = ImageDraw.Draw(img)
        pisca = 0.5 + 0.5 * math.sin(t * 6.5) if math.sin(t * 1.3) > -0.4 else 0.1
        d.rectangle((194, 1744, 896, 1754), fill=_mix((6, 6, 10), AZUL, pisca))
        _colar(img, self.glow_azul_grande.resize((900, 220)), (95, 1700), pisca * 0.9)
        if beat.get("olho_302"):  # alguém acendeu uma luz atrás do olho mágico
            q = 0.5 + 0.5 * math.sin(t * 9)
            d.ellipse((530, 480, 550, 500), fill=_mix((16, 16, 22), GELO, q))
            _colar(img, self.glow_azul, (540 - 90, 490 - 90), q * 0.8)
        if beat.get("porta_302") == "aberta":  # destrancada por dentro: abre uma fresta escura
            g = int(_ease(lt / 1.2) * 70)
            d.rectangle((900 - g, 332, 900, 1746), fill=(4, 4, 8))
            d.line((900 - g, 332, 900 - g, 1746), fill=(150, 90, 70), width=6)
            _colar(img, self.glow_azul, (900 - g // 2 - 90, 1200 - 90 + int(math.sin(t * 2) * 200)), pisca)
        d = ImageDraw.Draw(img)
        alvo = _ease(lt / 1.6)
        self._mao_alcanca(d, 920 - 120 * alvo, 1330 - 220 * alvo, t)
        return img

    # ================================================================== QUADRO DE MEDIDORES DO ANDAR
    def _montar_quadro(self):
        img = gradiente_vertical(W, H, (130, 112, 122), (100, 86, 96)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1300, W, 1720), fill=(92, 42, 56))
        d.rectangle((0, 1720, W, H), fill=(88, 76, 84))
        # placa em cima do quadro
        d.rounded_rectangle((250, 250, 830, 380), radius=10, fill=(250, 210, 60), outline=CONTORNO, width=5)
        d.polygon([(290, 360), (330, 280), (370, 360)], fill=(30, 30, 30))
        d.polygon([(302, 350), (330, 296), (358, 350)], fill=(250, 210, 60))
        d.text((326, 314), "!", font=fonte("black", 34), fill=(30, 30, 30))
        d.text((396, 266), "QUADRO DE MEDIDORES", font=fonte("black", 34), fill=(30, 30, 30))
        d.text((396, 318), "3º ANDAR · PERIGO", font=fonte("xb", 32), fill=(150, 30, 30))
        _sombra(img, [(130, 410, 960, 1600)], alfa=160, blur=30)
        d = ImageDraw.Draw(img)
        d.rectangle((130, 410, 950, 1590), fill=(120, 128, 136), outline=CONTORNO, width=8)  # caixa
        d.rectangle((160, 440, 920, 1560), fill=(62, 68, 78))
        d.polygon([(130, 410), (40, 370), (40, 1640), (130, 1590)], fill=(140, 146, 154), outline=CONTORNO)  # porta aberta
        d.line((60, 600, 60, 1400), fill=(170, 176, 184), width=6)
        self.medidores = []
        for i, rot in enumerate(("301", "302", "303", "304")):
            x0, y0 = (180 if i % 2 == 0 else 560), (470 if i < 2 else 830)
            d.rounded_rectangle((x0, y0, x0 + 340, y0 + 320), radius=16, fill=(40, 44, 52), outline=CONTORNO, width=5)
            d.rounded_rectangle((x0 + 24, y0 + 24, x0 + 316, y0 + 240), radius=60, fill=(200, 210, 214), outline=CONTORNO, width=4)
            d.rounded_rectangle((x0 + 60, y0 + 60, x0 + 280, y0 + 104), radius=4, fill=(20, 20, 24))
            for j, c in enumerate("04821" if i != 1 else "03317"):
                d.text((x0 + 72 + j * 42, y0 + 62), c, font=fonte("black", 34), fill=BRANCO if j < 4 else (230, 60, 60))
            d.text((x0 + 60, y0 + 116), "kWh  220V", font=fonte("xb", 22), fill=(60, 64, 72))
            d.line((x0 + 40, y0 + 190, x0 + 300, y0 + 190), fill=(110, 116, 124), width=3)
            d.rounded_rectangle((x0 + 110, y0 + 254, x0 + 230, y0 + 302), radius=8, fill=(230, 226, 214), outline=CONTORNO, width=3)
            d.text((x0 + 132, y0 + 254), rot, font=fonte("black", 40), fill=(30, 30, 34))
            self.medidores.append((x0 + 170, y0 + 190))
        # lacre vermelho no medidor do 302
        d.line((880, 500, 900, 560), fill=(200, 30, 40), width=4)
        d.polygon([(880, 556), (960, 546), (968, 630), (888, 640)], fill=(210, 40, 50), outline=CONTORNO)
        d.text((892, 566), "CORTADO", font=fonte("black", 14), fill=BRANCO)
        d.text((896, 594), "14/03", font=fonte("black", 20), fill=BRANCO)
        # disjuntores
        d.rectangle((180, 1190, 900, 1210), fill=(170, 176, 184))
        self.disjuntores = []
        for i, rot in enumerate(("301", "302", "303", "304")):
            x0 = 200 + i * 175
            d.rounded_rectangle((x0, 1170, x0 + 130, 1330), radius=10, fill=(30, 30, 36), outline=CONTORNO, width=4)
            d.rounded_rectangle((x0 + 10, 1340, x0 + 120, 1380), radius=6, fill=(230, 226, 214), outline=CONTORNO, width=3)
            d.text((x0 + 30, 1340), rot, font=fonte("black", 32), fill=(30, 30, 34))
            self.disjuntores.append(x0 + 65)
        d.polygon([(420, 1300), (510, 1290), (514, 1336), (424, 1346)], fill=(210, 40, 50), outline=CONTORNO)  # etiqueta 302
        d.text((428, 1304), "DESLIGADO", font=fonte("black", 14), fill=BRANCO)
        # caixa da rede do prédio e o fio grosso que sobe para o telhado
        d.rounded_rectangle((200, 1410, 880, 1540), radius=12, fill=(176, 180, 186), outline=CONTORNO, width=5)
        d.text((230, 1424), "REDE DO PRÉDIO · NÃO MEXER", font=fonte("black", 30), fill=(40, 40, 46))
        for x in range(240, 560, 34):
            d.rectangle((x, 1480, x + 22, 1510), fill=(30, 34, 40))
        d.line((860, 1410, 880, 1100, 860, 700, 900, 440), fill=CONTORNO, width=34)
        d.line((860, 1410, 880, 1100, 860, 700, 900, 440), fill=(96, 100, 108), width=22)
        d.line((854, 1400, 874, 1100, 854, 700, 894, 450), fill=(140, 144, 152), width=4)
        for y in (620, 900, 1180):  # abraçadeiras
            d.rectangle((848, y, 892, y + 14), fill=(30, 30, 34))
        self.base_quadro = img.convert("RGB")
        self.base_quadro_esc = Image.blend(self.base_quadro, Image.new("RGB", (W, H), (5, 3, 8)), 0.8)

    def plano_quadro(self, t, lt, beat, estado):
        k = self._luz_k(beat, lt, t)
        fx = 560 + math.sin(t * 0.7) * 220
        fy = 880 + math.sin(t * 0.53 + 1) * 300
        m, peq = self._mascara([(fx, fy, 1.1, 1.0)], origem=(120, 1900), extras=[((0, 0, W, H), 255 * k)])
        img = Image.composite(self.base_quadro, self.base_quadro_esc, m)
        d = ImageDraw.Draw(img)
        corta = beat.get("corta_fio")
        cortado = corta and lt > 1.6
        desliga = beat.get("desliga_301") and lt > 0.9
        # discos dos medidores girando (o do 302 só gira quando não devia)
        for i, (cx, cy) in enumerate(self.medidores):
            vel = (1.6, 0.0, 0.9, 1.2)[i]
            if i == 1 and beat.get("disco_302"):
                vel = 9.0
            if i == 0 and (desliga or cortado):
                vel = 0.0
            d.ellipse((cx - 120, cy - 12, cx + 120, cy + 12), fill=(176, 180, 188), outline=CONTORNO, width=3)
            a = t * vel + i
            mx = cx + math.cos(a) * 110
            if math.sin(a) > 0:
                d.rectangle((mx - 6, cy - 4, mx + 6, cy + 10), fill=(10, 10, 12))
        if beat.get("disco_302"):
            _colar(img, self.glow_vermelho, (self.medidores[1][0] - 60, self.medidores[1][1] - 60), 0.4 + 0.4 * math.sin(t * 12))
        # alavancas dos disjuntores (302 desligado; 301 cai se o beat mandar)
        for i, x in enumerate(self.disjuntores):
            baixo = i == 1 or (i == 0 and desliga)
            if i == 0 and beat.get("desliga_301") and 0.6 < lt <= 0.9:
                baixo = int(lt * 20) % 2 == 0
            y0 = 1270 if baixo else 1200
            d.rounded_rectangle((x - 22, y0, x + 22, y0 + 50), radius=6, fill=(236, 236, 240), outline=CONTORNO, width=3)
        # LEDs da rede do prédio
        for j, x in enumerate(range(600, 860, 40)):
            on = not cortado and math.sin(t * (5 + j * 1.9) + j) > -0.2
            d.ellipse((x - 8, 1487, x + 8, 1503), fill=AZUL if on else (24, 30, 40))
            if on:
                _colar(img, self.glow_azul, (x - 90, 1495 - 90), 0.4)
        if corta:  # a mão puxa o fio: ele estica, solta faísca e arrebenta
            d = ImageDraw.Draw(img)
            pux = _ease(lt / 1.5) * 90
            if not cortado:
                d.line((860, 1100, 880 - pux, 960, 860, 700), fill=CONTORNO, width=34)
                d.line((860, 1100, 880 - pux, 960, 860, 700), fill=(96, 100, 108), width=22)
            else:
                d.rectangle((830, 900, 920, 1040), fill=(62, 68, 78))
                for x0, y0 in ((860, 900), (870, 1040)):
                    for j in range(6):
                        d.line((x0, y0, x0 + 10 * math.sin(j * 1.3), y0 + (16 if y0 > 950 else -16)), fill=(200, 120, 60), width=4)
            if 1.2 < lt < 2.6:
                for j in range(7):
                    a = j * 0.9 + t * 13
                    r = 30 + 40 * abs(math.sin(t * 17 + j))
                    d.line((870, 970, 870 + math.cos(a) * r, 970 + math.sin(a) * r), fill=(230, 240, 255), width=3)
                _colar(img, self.glow_faisca, (870 - 110, 970 - 110), 0.6 + 0.4 * math.sin(t * 31))
        d = ImageDraw.Draw(img)
        if beat.get("mao") or beat.get("desliga_301"):
            alvo = _ease(lt / 0.9)
            self._mao_alcanca(d, 330 + 60 * (1 - alvo), 1330 + 140 * (1 - alvo), t, base=(1100, 2010))
        elif corta:
            self._mao_alcanca(d, 900 - _ease(lt / 1.5) * 90, 1000, t, base=(1150, 1900), aberta=False)
        self._poeira_facho(img, peq, t)
        return img

    # ================================================================== ESCADA DE INCÊNDIO
    def _montar_escada(self):
        img = Image.new("RGBA", (W, H), (150, 138, 146, 255))
        d = ImageDraw.Draw(img)
        # parede do patamar de baixo, com o andar pintado e a luz de emergência
        d.rectangle((150, 400, 930, 840), fill=(170, 158, 164))
        d.rectangle((150, 690, 930, 840), fill=(96, 44, 58))
        d.line((150, 690, 930, 690), fill=(150, 80, 92), width=6)
        d.text((210, 420), "2", font=fonte("black", 240), fill=(110, 40, 52))
        d.text((370, 520), "º ANDAR", font=fonte("black", 54), fill=(110, 40, 52))
        d.text((370, 590), "↓ TÉRREO", font=fonte("black", 44), fill=(40, 120, 70))
        d.rounded_rectangle((640, 440, 860, 510), radius=8, fill=(232, 232, 228), outline=CONTORNO, width=4)
        for x in (680, 820):
            d.rounded_rectangle((x - 30, 450, x + 30, 500), radius=6, fill=(200, 210, 220), outline=CONTORNO, width=3)
        # patamar
        d.polygon([(150, 840), (930, 840), (1000, 910), (80, 910)], fill=(118, 110, 116), outline=CONTORNO)
        # paredes laterais descendo
        d.polygon([(0, 0), (150, 330), (150, 840), (80, 910), (0, 1000)], fill=(140, 126, 136))
        d.polygon([(0, 640), (150, 690), (150, 840), (80, 910), (0, 1000)], fill=(90, 40, 54))
        d.polygon([(W, 0), (930, 330), (930, 840), (1000, 910), (W, 1000)], fill=(124, 112, 122))
        d.polygon([(W, 640), (930, 690), (930, 840), (1000, 910), (W, 1000)], fill=(80, 36, 48))
        # teto: barriga do lance de cima
        d.polygon([(0, 0), (W, 0), (930, 330), (150, 330)], fill=(92, 86, 96))
        for k in range(6):
            y = 40 + k * 50
            d.line((150 * y / 330, y, W - 150 * y / 330, y), fill=(80, 74, 84), width=3)
        d.ellipse((490, 250, 590, 290), fill=(70, 70, 80), outline=CONTORNO, width=3)  # luminária do sensor (apagada)
        # degraus
        n, y_ini, y_fim = 12, 910, H + 60
        ys = [y_ini + (y_fim - y_ini) * (i / n) ** 1.45 for i in range(n + 1)]
        for i in range(n):
            a, b = ys[i], ys[i + 1]
            f0 = (a - y_ini) / (y_fim - y_ini)
            f1 = (b - y_ini) / (y_fim - y_ini)
            xa0, xa1 = 80 - 300 * f0, 1000 + 300 * f0
            xb0, xb1 = 80 - 300 * f1, 1000 + 300 * f1
            cor = (126, 118, 124) if i % 2 == 0 else (118, 110, 118)
            d.polygon([(xa0, a), (xa1, a), (xb1, b), (xb0, b)], fill=cor)
            esp = 6 + 26 * f1
            d.polygon([(xb0, b - esp), (xb1, b - esp), (xb1, b), (xb0, b)], fill=(70, 64, 72))  # bocel
            d.line((xb0, b - esp, xb1, b - esp), fill=(160, 152, 158), width=max(2, int(4 * f1 + 2)))
            d.rectangle((540 - 260 * (1 + f1), b - esp - 6 - 14 * f1, 540 + 260 * (1 + f1), b - esp - 2), fill=(40, 36, 42))  # antiderrapante
        # corrimão de ferro (direita) e o de parede (esquerda)
        d.line((1100, 1500, 900, 760), fill=CONTORNO, width=30)
        d.line((1100, 1500, 900, 760), fill=(60, 64, 74), width=20)
        d.line((1096, 1492, 898, 762), fill=(130, 136, 150), width=4)
        for f in (0.15, 0.45, 0.75):
            x, y = 1100 - 200 * f, 1500 - 740 * f
            d.line((x, y, x + 20, y + 300 + 400 * (1 - f)), fill=CONTORNO, width=16)
            d.line((x, y, x + 20, y + 300 + 400 * (1 - f)), fill=(60, 64, 74), width=8)
        d.line((-10, 1180, 150, 760), fill=CONTORNO, width=24)
        d.line((-10, 1180, 150, 760), fill=(120, 80, 60), width=14)
        # placa na parede
        d.rounded_rectangle((14, 420, 140, 560), radius=6, fill=(30, 130, 70), outline=CONTORNO, width=3)
        d.text((24, 430), "ESCADA", font=fonte("black", 20), fill=BRANCO)
        d.text((24, 458), "DE", font=fonte("black", 20), fill=BRANCO)
        d.text((24, 486), "EMER-", font=fonte("black", 20), fill=BRANCO)
        d.text((24, 514), "GÊNCIA", font=fonte("black", 20), fill=BRANCO)
        self.base_escada = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H), (190, 205, 235)), 0.06)
        self.base_escada_esc = Image.blend(self.base_escada, Image.new("RGB", (W, H), (5, 3, 8)), 0.86)

    def plano_escada(self, t, lt, beat, estado):
        fx = 560 + math.sin(t * 0.6) * 170
        fy = 1180 + math.sin(t * 0.43) * 140
        extras = []
        if beat.get("sensor_baixo"):  # alguém passou no patamar de baixo: a luz de lá acende
            if lt < 0.7:
                v = 0
            elif lt < 1.1:
                v = 230 if int(lt * 18) % 3 else 40
            else:
                v = 220 + 20 * math.sin(t * 11)
            extras.append(((80, 300, 1000, 940), v))
        k = self._luz_k(beat, lt, t)
        if k > 0:
            extras.append(((0, 0, W, H), 255 * k))
        m, peq = self._mascara([(fx, fy, 1.15, 1.0)], origem=(220, 1320), extras=extras)
        img = Image.composite(self.base_escada, self.base_escada_esc, m)
        d = ImageDraw.Draw(img)
        # luz de emergência: LED verde de bateria piscando e as lâmpadas fracas
        on = int(t * 1.5) % 2 == 0
        d.ellipse((744, 470, 756, 482), fill=(80, 255, 140) if on else (20, 60, 40))
        if on:
            _colar(img, self.glow_verde, (750 - 120, 476 - 120), 0.4)
        if beat.get("sensor_baixo") and lt > 1.0:
            d.ellipse((490, 250, 590, 290), fill=(236, 244, 255))
            _colar(img, self.glow_luz, (540 - 380, 270 - 380), 0.6)
        self._poeira_facho(img, peq, t)
        dy = int(math.sin(t * 1.4) * 6 + math.sin(t * 2.2) * 8)
        self._mao_celular_pequena(img, 30, 1380 + dy, t, estado)
        return img

    # ================================================================== APARTAMENTO 302 POR DENTRO (lanterna)
    def _montar_apto302(self):
        img = Image.new("RGBA", (W, H), (120, 84, 96, 255))
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(32)
        d.rectangle((0, 0, W, 170), fill=(70, 50, 58))
        d.line((0, 170, W, 170), fill=CONTORNO, width=4)
        for yy in range(200, 1240, 110):  # papel de parede florido
            for xx in range(30 + (yy // 110 % 2) * 55, W, 110):
                d.ellipse((xx - 10, yy - 10, xx + 10, yy + 10), fill=(150, 104, 118))
                d.ellipse((xx - 4, yy - 4, xx + 4, yy + 4), fill=(200, 160, 120))
        d.rectangle((0, 1236, W, 1262), fill=(70, 40, 36), outline=CONTORNO, width=3)
        d.rectangle((0, 1262, W, H), fill=(100, 62, 44))
        for i, y in enumerate(range(1262, H, 46)):  # tacos de madeira
            for x in range(-60 + (i % 2) * 40, W, 80):
                d.polygon([(x, y), (x + 40, y), (x + 80, y + 46), (x + 40, y + 46)], fill=(108, 68, 48) if (x // 80 + i) % 2 else (92, 56, 40))
        # lustre apagado
        d.line((540, 170, 540, 230), fill=(40, 30, 30), width=4)
        for dx in (-70, 0, 70):
            d.chord((540 + dx - 30, 220, 540 + dx + 30, 290), 0, 180, fill=(200, 190, 170), outline=CONTORNO, width=3)
        # janela com a cidade
        d.rectangle((60, 330, 320, 880), fill=(16, 22, 44), outline=CONTORNO, width=8)
        img.paste(gradiente_vertical(244, 534, (10, 14, 34), (34, 40, 70)), (68, 338))
        for k in range(7):
            bx = 68 + k * 36
            d.rectangle((bx, rng.uniform(540, 700), bx + 30, 872), fill=(12, 14, 26))
        d.line((190, 330, 190, 880), fill=CONTORNO, width=8)
        # retrato da vó e outros quadros
        d.rectangle((380, 360, 540, 560), fill=(150, 110, 60), outline=CONTORNO, width=6)
        foto = Image.new("RGB", (136, 176), (200, 170, 140))
        _rosto_vo(ImageDraw.Draw(foto), 68, 92, esc=0.5)
        img.paste(foto, (392, 372))
        d.rectangle((570, 390, 670, 480), fill=(90, 120, 110), outline=CONTORNO, width=6)
        d.polygon([(580, 470), (610, 420), (640, 470)], fill=(60, 90, 80))
        # relógio de parede parado em 1h04
        d.ellipse((740, 340, 900, 500), fill=(230, 222, 200), outline=CONTORNO, width=6)
        for h in range(12):
            a = h / 12 * 2 * math.pi
            d.line((820 + math.sin(a) * 64, 420 - math.cos(a) * 64, 820 + math.sin(a) * 72, 420 - math.cos(a) * 72), fill=CONTORNO, width=4)
        ah = (1 + 4 / 60) / 12 * 2 * math.pi
        am = 4 / 60 * 2 * math.pi
        d.line((820, 420, 820 + math.sin(ah) * 40, 420 - math.cos(ah) * 40), fill=CONTORNO, width=8)
        d.line((820, 420, 820 + math.sin(am) * 62, 420 - math.cos(am) * 62), fill=CONTORNO, width=5)
        d.ellipse((812, 412, 828, 428), fill=(170, 40, 40))
        # prateleira com o roteador velho da vó
        d.rectangle((420, 700, 760, 722), fill=(90, 56, 44), outline=CONTORNO, width=3)
        d.rounded_rectangle((460, 630, 720, 700), radius=10, fill=(170, 166, 160), outline=CONTORNO, width=4)
        for ax in (480, 700):
            d.rounded_rectangle((ax - 7, 520, ax + 7, 640), radius=7, fill=(150, 146, 140), outline=CONTORNO, width=3)
        d.rectangle((476, 640, 560, 664), fill=(236, 236, 230))
        d.text((480, 640), "302", font=fonte("black", 20), fill=(30, 30, 30))
        d.line((700, 700, 720, 760, 680, 1000), fill=(30, 30, 34), width=5)
        # rack com a TV de tubo e a antena de coelho
        d.rectangle((640, 1040, 1060, 1240), fill=(90, 56, 44), outline=CONTORNO, width=6)
        d.rectangle((660, 1070, 840, 1220), outline=(70, 42, 34), width=4)
        d.rounded_rectangle((690, 800, 1020, 1042), radius=24, fill=(70, 66, 64), outline=CONTORNO, width=6)
        d.rounded_rectangle((716, 822, 940, 1020), radius=30, fill=(34, 40, 38))
        for y in (850, 880):
            d.ellipse((960, y, 992, y + 22), fill=(40, 40, 40), outline=CONTORNO, width=2)
        d.line((860, 800, 800, 680), fill=(160, 160, 166), width=5)
        d.line((860, 800, 940, 690), fill=(160, 160, 166), width=5)
        d.ellipse((842, 786, 878, 810), fill=(40, 40, 44))
        # sofá coberto com lençol branco
        _sombra(img, [(20, 1100, 660, 1560)], alfa=140)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((30, 1040, 640, 1300), radius=70, fill=(214, 210, 200), outline=CONTORNO, width=7)
        d.rounded_rectangle((10, 1180, 660, 1480), radius=60, fill=(226, 222, 212), outline=CONTORNO, width=7)
        bainha = [(10 + i * 26, 1480 + 14 * math.sin(i * 1.3)) for i in range(26)]
        d.line(bainha, fill=CONTORNO, width=7)
        for x in (120, 260, 400, 540):
            d.line((x, 1060, x - 20, 1470), fill=(176, 172, 164), width=5)
            d.line((x + 6, 1060, x - 14, 1470), fill=(240, 238, 232), width=3)
        # caixas de mudança no chão
        for (x0, y0, x1, y1, rot) in ((700, 1420, 920, 1640, "DOAÇÃO"), (840, 1560, 1070, 1800, "ROUPAS VÓ")):
            d.rectangle((x0, y0, x1, y1), fill=(170, 130, 86), outline=CONTORNO, width=5)
            d.rectangle((x0 + (x1 - x0) // 2 - 20, y0, x0 + (x1 - x0) // 2 + 20, y1), fill=(200, 176, 120))
            d.text((x0 + 16, y0 + 70), rot, font=fonte("black", 30), fill=(60, 30, 20))
        self.base_apto = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H), (190, 205, 235)), 0.08)
        self.base_apto_esc = Image.blend(self.base_apto, Image.new("RGB", (W, H), (4, 3, 8)), 0.87)
        r = np.random.default_rng(33)
        self.estatica = []
        for i in range(6):
            a = r.integers(40, 235, (198, 224)).astype(np.uint8)
            a[r.integers(0, 198, 6)] = 240
            self.estatica.append(Image.fromarray(a, "L").convert("RGB"))

    def plano_apto302(self, t, lt, beat, estado):
        if beat.get("lanterna"):
            fx, fy = beat["lanterna"][0] * W, beat["lanterna"][1] * H
            fx += math.sin(t * 1.3) * 30
            fy += math.sin(t * 1.7) * 20
        else:
            fx = 560 + math.sin(t * 0.45) * 330
            fy = 900 + math.sin(t * 0.31 + 1) * 230
        extras = []
        chiado = beat.get("tv_chiado")
        if chiado:
            extras.append(((0, 0, W, H), 120 + 60 * abs(math.sin(t * 23)) * abs(math.sin(t * 7))))
        m, peq = self._mascara([(fx, fy, 1.0, 1.0)], origem=(220, 1330), extras=extras)
        img = Image.composite(self.base_apto, self.base_apto_esc, m)
        d = ImageDraw.Draw(img)
        if chiado:
            img.paste(self.estatica[int(t * 24) % 6], (716, 822))
            d.rectangle((716, 822 + int(t * 300) % 198, 940, 830 + int(t * 300) % 198), fill=(250, 250, 250))
            _colar(img, self.glow_tela, (828 - 520, 920 - 520), 0.8)
        if beat.get("roteador_302", True):  # o roteador da vó pisca azul num apartamento sem luz
            for j in range(5):
                on = j == 0 or math.sin(t * (4 + j * 2.7) + j) > -0.1
                x = 590 + j * 24
                d.ellipse((x - 5, 675, x + 5, 685), fill=AZUL if on else (24, 30, 40))
                if on:
                    _colar(img, self.glow_azul, (x - 90, 680 - 90), 0.35)
            _colar(img, self.glow_azul_grande, (590 - 340, 690 - 340), 0.3 + 0.1 * math.sin(t * 3))
        # cortina de renda mexendo (clareia quando a lanterna passa)
        px = peq.load()
        for lado, xf in ((-1, 60), (1, 320)):
            v = px[int(xf / 4), 150] / 255.0
            pts = [(xf, 330)]
            for i in range(14):
                y = 330 + i * 42
                onda = math.sin(t * 0.9 + i * 0.5 + lado) * (5 + i * 1.4)
                pts.append((xf - lado * (50 + onda), y))
            pts.append((xf, 900))
            d.polygon(pts, fill=_mix((30, 24, 30), (230, 226, 216), 0.15 + 0.75 * v), outline=CONTORNO)
        self._poeira_facho(img, peq, t)
        dy = int(math.sin(t * 1.4) * 6 + math.sin(t * 2.3) * 5)
        self._mao_celular_pequena(img, 30, 1380 + dy, t, estado)
        return img

    # ================================================================== COZINHA DO 302 (a gaveta)
    def _montar_cozinha302(self):
        img = Image.new("RGBA", (W, H), (200, 196, 190, 255))
        d = ImageDraw.Draw(img)
        for y in range(0, 1010, 90):  # azulejos com florzinha azul
            for x in range(0, W, 90):
                d.rectangle((x, y, x + 90, y + 90), outline=(160, 156, 152), width=3)
                cx, cy = x + 45, y + 45
                d.polygon([(cx, cy - 16), (cx + 16, cy), (cx, cy + 16), (cx - 16, cy)], fill=(80, 116, 170))
                d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(220, 210, 160))
        # armários de cima
        d.rectangle((0, 120, W, 420), fill=(116, 74, 54), outline=CONTORNO, width=6)
        for x in range(0, W, 270):
            d.rectangle((x + 10, 132, x + 260, 408), outline=(86, 52, 40), width=5)
            d.rounded_rectangle((x + 220, 340, x + 236, 390), radius=6, fill=(200, 190, 170), outline=CONTORNO, width=2)
        # janelinha da área
        d.rectangle((760, 480, 1010, 760), fill=(16, 22, 44), outline=CONTORNO, width=8)
        for (wx, wy) in ((790, 600), (830, 650), (930, 560), (960, 690)):  # prédio vizinho com luz acesa
            d.rectangle((wx, wy, wx + 18, wy + 22), fill=(200, 170, 110))
        d.line((885, 480, 885, 760), fill=CONTORNO, width=6)
        # filtro de barro na bancada
        d.rounded_rectangle((90, 620, 290, 820), radius=40, fill=(176, 92, 60), outline=CONTORNO, width=6)
        d.rounded_rectangle((80, 800, 300, 1000), radius=40, fill=(166, 86, 56), outline=CONTORNO, width=6)
        d.ellipse((150, 590, 230, 640), fill=(150, 76, 50), outline=CONTORNO, width=5)
        d.line((110, 700, 270, 700), fill=(196, 112, 76), width=4)
        d.rectangle((290, 900, 330, 920), fill=(200, 200, 210), outline=CONTORNO, width=3)  # torneirinha
        d.line((94, 640, 94, 980), fill=(200, 116, 80), width=5)
        d.line((120, 640, 120, 800), fill=(214, 140, 100), width=10)  # brilho do barro
        d.line((116, 820, 116, 980), fill=(204, 130, 92), width=10)
        d.rectangle((80, 796, 300, 812), fill=(130, 66, 44), outline=CONTORNO, width=3)  # emenda das duas talhas
        d.ellipse((176, 574, 204, 600), fill=(130, 66, 44), outline=CONTORNO, width=3)  # pegador da tampa
        d.line((330, 910, 344, 940), fill=(200, 200, 210), width=8)  # bica
        d.ellipse((300, 940, 380, 1000), fill=(170, 196, 220), outline=CONTORNO, width=4)  # copo
        # bancada de granito
        d.rectangle((0, 1000, W, 1060), fill=(90, 84, 90), outline=CONTORNO, width=5)
        rng = np.random.default_rng(34)
        for _ in range(140):
            x, y = rng.uniform(0, W), rng.uniform(1004, 1056)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(140, 132, 140) if rng.uniform() < 0.5 else (50, 46, 52))
        # armários de baixo
        d.rectangle((0, 1060, W, H), fill=(116, 74, 54))
        for x in range(0, W, 270):
            d.rectangle((x + 10, 1440, x + 260, H), outline=(86, 52, 40), width=5)
        # gaveta aberta (vista de cima, puxada para mim)
        d.polygon([(250, 1070), (830, 1070), (880, 1290), (200, 1290)], fill=(54, 32, 26), outline=CONTORNO)
        d.polygon([(250, 1070), (830, 1070), (836, 1096), (244, 1096)], fill=(30, 18, 16))
        # dentro: velas, fósforos, a carta e o rádio de pilha
        for k in range(2):
            d.rounded_rectangle((280, 1240 - k * 22, 460, 1258 - k * 22), radius=8, fill=(236, 232, 220), outline=CONTORNO, width=2)
        d.rectangle((480, 1220, 580, 1262), fill=(210, 60, 50), outline=CONTORNO, width=3)
        d.text((488, 1228), "FÓSFOROS", font=fonte("black", 16), fill=(250, 230, 200))
        env = Image.new("RGBA", (260, 160), (0, 0, 0, 0))
        de = ImageDraw.Draw(env)
        de.rectangle((0, 0, 259, 159), fill=(236, 226, 196), outline=CONTORNO, width=4)
        de.line((0, 0, 130, 80, 259, 0), fill=(190, 176, 140), width=4)
        de.text((40, 76), "Bibo", font=fonte("xb", 52), fill=(40, 50, 120))
        de.text((170, 128), "1998", font=fonte("xb", 22), fill=(120, 100, 80))
        env = env.rotate(8, expand=True, resample=Image.BICUBIC)
        img.paste(env, (290, 1080), env)
        d = ImageDraw.Draw(img)
        d.line((770, 1120, 900, 720), fill=(190, 194, 204), width=6)  # antena
        d.ellipse((894, 712, 908, 726), fill=(190, 194, 204))
        d.rounded_rectangle((600, 1100, 820, 1250), radius=20, fill=(176, 40, 44), outline=CONTORNO, width=5)
        d.rounded_rectangle((616, 1116, 720, 1234), radius=10, fill=(226, 216, 190), outline=CONTORNO, width=3)
        for yy in range(1128, 1226, 16):
            for xx in range(628, 712, 16):
                d.ellipse((xx, yy, xx + 8, yy + 8), fill=(120, 100, 80))
        d.rectangle((732, 1124, 806, 1160), fill=(30, 26, 20), outline=CONTORNO, width=2)  # visor do dial
        for xx in range(740, 800, 10):
            d.line((xx, 1130, xx, 1140), fill=(200, 180, 120), width=2)
        d.ellipse((744, 1180, 794, 1230), fill=(60, 50, 44), outline=CONTORNO, width=3)
        # frente da gaveta e o puxador
        d.rectangle((190, 1290, 890, 1440), fill=(126, 82, 60), outline=CONTORNO, width=6)
        d.rounded_rectangle((470, 1340, 610, 1370), radius=10, fill=(200, 190, 170), outline=CONTORNO, width=3)
        d.line((200, 1300, 880, 1300), fill=(160, 110, 80), width=4)
        self.base_coz = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H), (190, 205, 235)), 0.08)
        self.base_coz_esc = Image.blend(self.base_coz, Image.new("RGB", (W, H), (4, 3, 8)), 0.87)

    def plano_cozinha302(self, t, lt, beat, estado):
        fx = 540 + math.sin(t * 0.8) * 120
        fy = 1150 + math.sin(t * 0.6) * 60
        m, peq = self._mascara([(fx, fy, 1.05, 1.0)], origem=(220, 1500))
        img = Image.composite(self.base_coz, self.base_coz_esc, m)
        d = ImageDraw.Draw(img)
        if beat.get("radio_ligado"):  # o rádio pega: chiado, dial aceso e ondas saindo
            q = 0.7 + 0.3 * math.sin(t * 17)
            d.rectangle((734, 1126, 804, 1158), fill=_mix((30, 26, 20), (255, 190, 90), q))
            d.line((750 + 40 * abs(math.sin(t * 0.7)), 1126, 750 + 40 * abs(math.sin(t * 0.7)), 1158), fill=(200, 40, 40), width=3)
            _colar(img, self.glow_ambar, (770 - 90, 1142 - 90), q)
            for j in range(3):
                r = 60 + ((t * 120 + j * 50) % 150)
                d.arc((668 - r, 1175 - r, 668 + r, 1175 + r), 200, 340, fill=_mix((40, 30, 30), (255, 200, 120), 1 - (r - 60) / 150), width=4)
        self._poeira_facho(img, peq, t)
        d = ImageDraw.Draw(img)
        alvo = _ease(lt / 1.4)
        self._mao_alcanca(d, 900 - 120 * alvo, 1480 - 150 * alvo, t, base=(1150, 2010))
        dy = int(math.sin(t * 1.4) * 6)
        self._mao_celular_pequena(img, -10, 1520 + dy, t, estado)
        return img

    # ================================================================== A CARTA DA VÓ (1998)
    CARTA = ["Bibo, meu bem,", "se você achou isso,", "ela voltou.", "Ela só pega", "quem CONECTA.", "Liga o rádio.",
             "Não desliga nunca.", "— vó, 1998"]

    def _papel(self, linhas):
        pw, ph = 800, 1080
        p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(p)
        d.rectangle((0, 0, pw - 1, ph - 1), fill=(234, 222, 188), outline=CONTORNO, width=5)
        for y in range(180, ph - 40, 100):
            d.line((30, y, pw - 30, y), fill=(170, 184, 210), width=3)
        d.line((90, 0, 90, ph), fill=(220, 130, 130), width=3)
        for y in (ph // 3, 2 * ph // 3):  # dobras
            d.line((0, y, pw, y), fill=(206, 192, 156), width=5)
            d.line((0, y + 5, pw, y + 5), fill=(248, 240, 214), width=3)
        d.text((560, 40), "03/98", font=fonte("xb", 40), fill=(60, 70, 140))
        for i, l in enumerate(linhas[:9]):
            f = fonte("black" if l.isupper() or "CONECTA" in l else "xb", 64)
            sp = Image.new("RGBA", (pw, 110), (0, 0, 0, 0))
            ImageDraw.Draw(sp).text((10, 10), l, font=f, fill=(36, 46, 120))
            sp = sp.rotate((-1.5, 1.0, -0.6, 1.4, -1.0, 0.8, -1.2, 0.5, 0)[i], resample=Image.BICUBIC)
            p.alpha_composite(sp, (100 + (i % 2) * 8, 100 + i * 100))
        d = ImageDraw.Draw(p)
        d.ellipse((560, 880, 760, 1040), outline=(200, 170, 120), width=6)
        return p.rotate(-2, expand=True, resample=Image.BICUBIC)

    def _carta_bases(self, linhas):
        chave = tuple(linhas)
        if chave not in self._cartas:
            claro = self.fundo_carta.copy()
            p = self._papel(list(linhas))
            claro.paste(p, (130, 190), p)
            claro = Image.blend(claro, Image.new("RGB", claro.size, (190, 205, 235)), 0.06)
            esc = Image.blend(claro, Image.new("RGB", claro.size, (4, 3, 8)), 0.82)
            self._cartas[chave] = (claro, esc)
        return self._cartas[chave]

    def _montar_carta(self):
        fundo = self.base_coz_esc.resize((W + 40, H + 40)).filter(ImageFilter.GaussianBlur(10))
        self.fundo_carta = Image.blend(fundo, Image.new("RGB", fundo.size, (2, 2, 4)), 0.3)
        self._cartas = {}
        self._carta_bases(self.CARTA)

    def plano_carta(self, t, lt, beat, estado):
        claro, esc = self._carta_bases(beat.get("carta") or self.CARTA)
        tens = max(0.0, (estado.get("bpm", 100) - 100) / 50)
        dx = int(20 + math.sin(t * 29) * 2 * (1 + tens) + math.sin(t * 1.1) * 6)
        dy = int(20 + math.sin(t * 23) * 2 * (1 + tens) + math.sin(t * 0.9) * 6)
        claro = claro.crop((dx, dy, dx + W, dy + H))
        esc = esc.crop((dx, dy, dx + W, dy + H))
        prog = min(1.0, lt / max(1.0, estado.get("dur_beat", 4)))  # a luz desce lendo a carta
        fx = 540 + math.sin(t * 1.2) * 180
        fy = 420 + prog * 760 + math.sin(t * 0.7) * 40
        m, peq = self._mascara([(fx, fy, 1.9, 1.0)], extras=[((0, 0, W, H), 70)])
        img = Image.composite(claro, esc, m)
        d = ImageDraw.Draw(img)
        pele = _mix(PELE, (40, 40, 60), 0.35)
        for lado in (-1, 1):  # mãos segurando a carta pelas pontas de baixo
            x = 540 + lado * 370 + math.sin(t * 1.3 + lado) * 4
            y = 1360 + math.sin(t * 1.1 + lado) * 6
            d.line((x + lado * 60, y + 120, x + lado * 200, H + 40), fill=CONTORNO, width=190)
            d.line((x + lado * 60, y + 120, x + lado * 200, H + 40), fill=MANGA, width=170)
            d.ellipse((x - 110, y - 40, x + 110, y + 190), fill=pele, outline=CONTORNO, width=8)
            d.ellipse((x - 60, y + 10, x + 50, y + 120), fill=_tom(pele, 1.08))
            px, py = x - lado * 70, y - 90
            d.line((x - lado * 30, y + 10, px, py), fill=CONTORNO, width=64)
            d.ellipse((px - 32, py - 32, px + 32, py + 32), fill=CONTORNO)
            d.line((x - lado * 30, y + 10, px, py), fill=pele, width=48)
            d.ellipse((px - 24, py - 24, px + 24, py + 24), fill=pele)
            d.ellipse((px - 12, py - 18, px + 12, py + 4), fill=_tom(pele, 1.15))
        return img

    # ================================================================== PORTARIA (térreo)
    def _montar_portaria(self):
        img = gradiente_vertical(W, H, (130, 112, 122), (112, 96, 106)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 220), fill=(96, 88, 100))
        d.line((0, 220, W, 220), fill=CONTORNO, width=4)
        d.rectangle((0, 1050, W, 1350), fill=(96, 44, 58))
        d.line((0, 1050, W, 1050), fill=(150, 80, 92), width=6)
        # piso xadrez em perspectiva
        vx, vy, y0 = 540, 700, 1350
        ys = [y0 + (H + 40 - y0) * (i / 9) ** 1.5 for i in range(10)]
        for i in range(9):
            for j in range(-8, 9):
                xa, xb2 = 540 + j * 170 - 85, 540 + j * 170 + 85
                pts = [(vx + (xa - vx) * (ys[i] - vy) / (H - vy), ys[i]),
                       (vx + (xb2 - vx) * (ys[i] - vy) / (H - vy), ys[i]),
                       (vx + (xb2 - vx) * (ys[i + 1] - vy) / (H - vy), ys[i + 1]),
                       (vx + (xa - vx) * (ys[i + 1] - vy) / (H - vy), ys[i + 1])]
                d.polygon(pts, fill=(96, 44, 58) if (i + j) % 2 else (200, 194, 200))
        d.line((0, 1350, W, 1350), fill=CONTORNO, width=5)
        # porta de vidro (a rua lá fora é desenhada à parte)
        self.porta_cx = (330, 470, 750, 1350)
        rua = gradiente_vertical(420, 880, (8, 12, 30), (30, 34, 60)).convert("RGBA")
        dr = ImageDraw.Draw(rua)
        for k in range(6):
            bx = k * 76 - 10
            dr.rectangle((bx, 120 + (k * 53) % 140, bx + 70, 600), fill=(14, 16, 30))
            for yy in range(150 + (k * 53) % 140, 580, 40):
                if (yy + k) % 3 == 0:
                    dr.rectangle((bx + 14, yy, bx + 26, yy + 14), fill=(200, 170, 110))
        dr.rectangle((0, 600, 420, 880), fill=(40, 40, 50))  # calçada
        dr.line((0, 640, 420, 640), fill=(70, 70, 80), width=4)
        dr.line((300, 140, 300, 640), fill=(30, 30, 40), width=10)  # poste
        dr.line((300, 150, 250, 150), fill=(30, 30, 40), width=8)
        dr.ellipse((222, 146, 278, 166), fill=(230, 236, 255))
        dr.rounded_rectangle((30, 560, 230, 650), radius=30, fill=(26, 28, 40))  # carro estacionado
        dr.rounded_rectangle((70, 520, 190, 580), radius=24, fill=(30, 32, 46))
        self.rua = rua.convert("RGB")
        grade = Image.new("RGBA", (420, 880), (0, 0, 0, 0))
        dg = ImageDraw.Draw(grade)
        for x in range(10, 420, 34):
            dg.line((x, 150, x, 880), fill=(24, 22, 28), width=10)
            dg.polygon([(x - 8, 160), (x, 136), (x + 8, 160)], fill=(24, 22, 28))
        for y in (220, 820):
            dg.line((0, y, 420, y), fill=(24, 22, 28), width=12)
        self.grade = grade
        moldura = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dm = ImageDraw.Draw(moldura)
        dm.rectangle((326, 466, 754, 1354), outline=(50, 50, 58), width=16)
        dm.line((540, 470, 540, 1350), fill=(50, 50, 58), width=12)
        for x in (510, 570):
            dm.rounded_rectangle((x - 6, 860, x + 6, 1000), radius=6, fill=(170, 170, 180), outline=CONTORNO, width=2)
        dm.polygon([(360, 500), (420, 500), (340, 760), (340, 700)], fill=(255, 255, 255, 26))
        dm.polygon([(600, 520), (640, 520), (560, 760), (560, 720)], fill=(255, 255, 255, 20))
        dm.rectangle((326, 466, 754, 1354), outline=CONTORNO, width=4)
        self.moldura_porta = moldura
        # balcão do porteiro, vazio, com o monitor das câmeras e o interfone
        d.rectangle((0, 1080, 300, 1420), fill=(110, 70, 52), outline=CONTORNO, width=6)
        d.rectangle((0, 1060, 320, 1090), fill=(140, 92, 68), outline=CONTORNO, width=4)
        d.rounded_rectangle((40, 870, 270, 1060), radius=10, fill=(30, 30, 36), outline=CONTORNO, width=5)
        d.rectangle((120, 1040, 190, 1062), fill=(30, 30, 36))
        d.rounded_rectangle((20, 640, 100, 800), radius=10, fill=(220, 216, 206), outline=CONTORNO, width=4)
        d.rounded_rectangle((34, 660, 86, 760), radius=20, fill=(200, 196, 186), outline=CONTORNO, width=3)
        d.text((14, 600), "INTERFONE", font=fonte("black", 22), fill=(40, 36, 40))
        d.rectangle((60, 1096, 180, 1120), fill=(230, 226, 214))  # livro de visitas
        # caixas de correio
        d.rectangle((790, 600, 1050, 1000), fill=(150, 154, 160), outline=CONTORNO, width=6)
        for r in range(4):
            for c in range(3):
                x0, y0b = 806 + c * 82, 616 + r * 94
                d.rectangle((x0, y0b, x0 + 74, y0b + 84), fill=(170, 174, 180), outline=CONTORNO, width=3)
                d.text((x0 + 12, y0b + 8), f"{4 - r}0{c + 1}",
                       font=fonte("black", 22), fill=(40, 40, 46))
                d.line((x0 + 12, y0b + 50, x0 + 62, y0b + 50), fill=(60, 60, 66), width=4)
        # vaso e placa
        d.polygon([(900, 1260), (1040, 1260), (1020, 1420), (920, 1420)], fill=(150, 76, 50), outline=CONTORNO)
        for k in range(7):
            a = -1.2 + k * 0.4
            d.line((970, 1260, 970 + math.sin(a) * 160, 1260 - math.cos(a) * 200), fill=(40, 90, 60), width=14)
        d.rounded_rectangle((390, 300, 690, 400), radius=8, fill=(232, 228, 220), outline=CONTORNO, width=4)
        d.text((412, 310), "PORTARIA 24H?", font=fonte("black", 32), fill=(40, 36, 40))
        d.text((412, 352), "porteiro só até 22h", font=fonte("xb", 28), fill=(170, 40, 50))
        d.ellipse((480, 226, 600, 262), fill=(236, 244, 255), outline=CONTORNO, width=3)  # luminária
        img.alpha_composite(self.glow_luz, (540 - 380, 244 - 380))
        self.base_portaria = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H), (8, 4, 12)), 0.35)

    def plano_portaria(self, t, lt, beat, estado):
        img = self.base_portaria.copy()
        x0, y0, x1, y1 = self.porta_cx
        rua = self.rua.copy()
        _colar(rua, self.glow_rua, (250 - 260, 156 - 260), 0.6 + 0.2 * math.sin(t * 9) * math.sin(t * 2.3))
        fase = (t % 9.0) / 9.0  # um carro passa na rua, farol varrendo
        if fase < 0.35:
            _colar(rua, self.glow_farol, (int(-320 + fase / 0.35 * 1060) - 320, 640 - 320), 0.9)
        if beat.get("mae_portao"):  # a Mãe chegou: do outro lado da grade, o rosto aceso pelo celular
            visual_personagem(rua, 210, 470, 0.5, t, pele=(196, 146, 112), cabelo=(60, 40, 34), roupa=(120, 60, 90),
                              falando=False, olhar=(0.0, 0.3), expressao="medo", cabelo_longo=True, sombra_rosto=0.15)
            dr = ImageDraw.Draw(rua)
            dr.rounded_rectangle((180, 640, 230, 720), radius=8, fill=(200, 230, 255), outline=CONTORNO, width=3)
            _colar(rua, self.glow_tela.resize((360, 360)), (205 - 180, 660 - 180), 0.7)
        gr = self.grade
        abre = int(_ease(lt / 2.0) * 360) if beat.get("portao_abre") else 0
        if abre:
            nova = Image.new("RGBA", gr.size, (0, 0, 0, 0))
            nova.paste(gr, (abre, 0))
            gr = nova
        rua.paste(gr, (0, 0), gr)
        img.paste(rua, (x0, y0 + 4))
        img.paste(self.moldura_porta, (0, 0), self.moldura_porta)
        d = ImageDraw.Draw(img)
        # monitor das câmeras: 4 quadros, um mostra o corredor do 3º com o LED azul
        for i in range(4):
            qx, qy = 56 + (i % 2) * 104, 884 + (i // 2) * 84
            base = 26 + int(10 * abs(math.sin(t * 7 + i)))
            d.rectangle((qx, qy, qx + 96, qy + 76), fill=(base, base + 6, base + 4))
            d.text((qx + 4, qy + 2), ("PORTÃO", "GARAGEM", "3º AND", "ESCADA")[i], font=fonte("xb", 13), fill=(160, 220, 170))
            if i == 2:
                d.rectangle((qx + 40, qy + 26, qx + 60, qy + 70), fill=(50, 40, 40))
                if math.sin(t * 6.5) > 0:
                    d.rectangle((qx + 40, qy + 68, qx + 60, qy + 71), fill=AZUL)
            if i == 0 and beat.get("mae_portao"):
                d.ellipse((qx + 40, qy + 24, qx + 56, qy + 40), fill=(10, 10, 12))
                d.rectangle((qx + 38, qy + 40, qx + 58, qy + 76), fill=(10, 10, 12))
        if int(t * 1.3) % 2:
            d.ellipse((248, 1040, 258, 1050), fill=(230, 50, 50))  # REC
        # mariposa na luminária
        mx, my = 540 + math.sin(t * 3.3) * 80, 280 + math.sin(t * 5.1) * 26
        asa = 6 + 5 * abs(math.sin(t * 40))
        d.polygon([(mx, my), (mx - asa, my - 6), (mx - asa, my + 4)], fill=(60, 50, 50))
        d.polygon([(mx, my), (mx + asa, my - 6), (mx + asa, my + 4)], fill=(60, 50, 50))
        return img

    # ================================================================== TELHADO (antenas, caixa d'água)
    def _pinta_telhado(self, dia):
        ceu = gradiente_vertical(W, 1300, _mix((6, 8, 22), (60, 60, 120), dia), _mix((40, 22, 46), (255, 150, 120), dia))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(40)
        if dia < 0.5:
            for _ in range(70):
                x, y = rng.uniform(0, W), rng.uniform(0, 700)
                d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=(200, 210, 240))
        if dia < 0.5:  # lua atrás de um véu
            d.ellipse((150, 230, 290, 370), fill=(214, 220, 236))
            d.ellipse((190, 250, 300, 360), fill=_mix((6, 8, 22), (40, 22, 46), 0.2))
            img.alpha_composite(brilho(160, (180, 200, 255), 0.35), (220 - 160, 300 - 160))
            d = ImageDraw.Draw(img)
        # cidade
        silh = _mix((12, 14, 28), (70, 50, 80), dia)
        for k in range(16):
            bx = k * 72 - 20 + rng.uniform(-10, 10)
            top = rng.uniform(860, 1060)
            d.rectangle((bx, top, bx + 76, 1200), fill=silh)
        # mureta
        d.rectangle((0, 1180, W, 1300), fill=_mix((70, 62, 70), (150, 120, 120), dia), outline=CONTORNO, width=5)
        d.rectangle((0, 1180, W, 1200), fill=_mix((96, 86, 96), (200, 170, 160), dia))
        # laje
        laje = _mix((54, 48, 56), (130, 110, 110), dia)
        d.rectangle((0, 1300, W, H), fill=laje)
        for y in (1380, 1500, 1660, 1860):
            d.line((0, y, W, y), fill=_tom(laje, 0.7), width=6)
        for (x, y, w) in ((300, 1560, 220), (760, 1760, 300)):  # poças com o céu
            d.ellipse((x - w, y - 30, x + w, y + 30), fill=_mix((20, 24, 48), (240, 150, 130), dia))
        # caixa d'água com escada
        cx = _mix((110, 104, 110), (200, 180, 170), dia)
        d.rectangle((40, 560, 400, 1300), fill=cx, outline=CONTORNO, width=8)
        d.rectangle((40, 560, 400, 600), fill=_tom(cx, 1.15), outline=CONTORNO, width=6)
        d.rectangle((60, 620, 380, 1280), outline=_tom(cx, 0.85), width=4)
        d.text((88, 700), "CAIXA", font=fonte("black", 56), fill=_tom(cx, 0.6))
        d.text((88, 764), "D'ÁGUA", font=fonte("black", 56), fill=_tom(cx, 0.6))
        d.rounded_rectangle((110, 860, 340, 940), radius=6, fill=(220, 200, 60), outline=CONTORNO, width=4)
        d.text((126, 870), "NÃO SUBIR", font=fonte("black", 40), fill=(40, 30, 30))
        for x in (410, 470):
            d.line((x, 560, x, 1300), fill=CONTORNO, width=10)
        for y in range(600, 1300, 60):
            d.line((410, y, 470, y), fill=CONTORNO, width=8)
        # mastros com antenas espinha-de-peixe e a parabólica
        ferro = _mix((30, 30, 38), (90, 80, 90), dia)
        for (x, top) in ((600, 420), (760, 560), (980, 260)):
            d.line((x, 1300, x, top), fill=CONTORNO, width=16)
            d.line((x, 1300, x, top), fill=ferro, width=8)
            for k in range(6):
                yy = top + 20 + k * 22
                ww = 90 - k * 10
                d.line((x - ww, yy, x + ww, yy), fill=ferro, width=5)
            d.line((x - 100, top + 10, x + 120, top + 10), fill=ferro, width=6)
        d.ellipse((640, 860, 820, 1060), fill=_mix((90, 90, 100), (210, 200, 200), dia), outline=CONTORNO, width=6)
        d.line((730, 960, 780, 920), fill=CONTORNO, width=6)
        d.line((730, 1060, 730, 1300), fill=CONTORNO, width=10)
        # a caixinha de rede do prédio presa no mastro do meio, com o fio que desce
        d.rounded_rectangle((720, 640, 800, 740), radius=8, fill=_mix((140, 140, 150), (220, 210, 210), dia), outline=CONTORNO, width=4)
        d.line((760, 740, 800, 900, 900, 1190), fill=CONTORNO, width=8)
        d.line((600, 500, 500, 700, 430, 560), fill=CONTORNO, width=3)  # fios soltos
        d.line((980, 400, 1080, 600), fill=CONTORNO, width=3)
        # varal entre o mastro e a borda
        d.line((600, 1000, 1080, 950), fill=CONTORNO, width=4)
        return img.convert("RGB")

    def _montar_telhado(self):
        self.tel_noite = self._pinta_telhado(0.0)
        self.tel_dia = self._pinta_telhado(1.0)
        nuvem = Image.new("RGBA", (520, 140), (0, 0, 0, 0))
        dn = ImageDraw.Draw(nuvem)
        for (x, y, r) in ((90, 80, 60), (180, 60, 80), (290, 70, 70), (390, 86, 56), (240, 100, 70)):
            dn.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(255, 255, 255, 255))
        self.nuvem = nuvem.filter(ImageFilter.GaussianBlur(6))
        # janelas da cidade: só onde o quadro mostra prédio (nada por cima da caixa d'água ou das antenas)
        px = self.tel_noite.load()
        silh = _mix((12, 14, 28), (70, 50, 80), 0.0)
        rng = np.random.default_rng(41)
        self.janelas_tel = []
        for _ in range(400):
            x, y = int(rng.uniform(0, W - 12)), int(rng.uniform(870, 1170))
            if all(px[x + a, y + b] == silh for a in (0, 10) for b in (0, 12)):
                self.janelas_tel.append((x, y, rng.uniform(0, 6.3)))
            if len(self.janelas_tel) >= 22:
                break

    def plano_telhado(self, t, lt, beat, estado):
        dia = max(0.0, min(1.0, beat.get("amanhecer", 0.0)))
        img = Image.blend(self.tel_noite, self.tel_dia, dia) if dia > 0.01 else self.tel_noite.copy()
        # nuvens passando (atrás de tudo só no céu de cima)
        cor_n = _mix((40, 40, 70), (255, 200, 190), dia)
        for i, (y, v, a) in enumerate(((160, 14, 0.5), (360, 9, 0.35), (560, 20, 0.3))):
            x = int((t * v + i * 400) % (W + 600)) - 560
            sp = Image.new("RGBA", self.nuvem.size, cor_n + (0,))
            sp.putalpha(self.nuvem.getchannel("A").point(lambda q, a=a: int(q * a)))
            img.paste(sp, (x, y), sp)
        d = ImageDraw.Draw(img)
        for (x, y, f) in self.janelas_tel:  # janelas da cidade acendendo e apagando
            if math.sin(t * 0.4 + f * 5) > -0.2:
                d.rectangle((x, y, x + 10, y + 12), fill=_mix((255, 214, 140), (120, 90, 90), dia))
        # lençol e camisa batendo no vento
        cor_l = _mix((150, 150, 170), (250, 236, 226), dia)
        pts_top = [(620 + i * 40, 998 - i * 4.2) for i in range(7)]
        pts_bot = [(x + math.sin(t * 3 + i * 0.7) * 24 + 10, y + 260 + math.sin(t * 4 + i) * 16) for i, (x, y) in enumerate(pts_top)]
        d.polygon(pts_top + pts_bot[::-1], fill=cor_l, outline=CONTORNO)
        for i in (2, 4):
            d.line((pts_top[i], pts_bot[i]), fill=_tom(cor_l, 0.8), width=4)
        sx = 960 + math.sin(t * 3.4) * 10
        d.polygon([(920, 960), (1010, 952), (1030, 990), (sx + 40, 1110), (sx - 30, 1116), (930, 1000)],
                  fill=_mix((120, 40, 60), (200, 80, 100), dia), outline=CONTORNO)
        # luz vermelha de balizamento no mastro mais alto
        if int(t * 1.2) % 2 == 0:
            d.ellipse((970, 244, 990, 264), fill=(255, 70, 70))
            _colar(img, self.glow_luz_vermelha, (980 - 70, 254 - 70), 1.0)
        else:
            d.ellipse((970, 244, 990, 264), fill=(90, 20, 20))
        # LED da caixinha de rede
        if math.sin(t * 6.5) > -0.3:
            d.ellipse((752, 700, 768, 716), fill=AZUL)
            _colar(img, self.glow_azul, (760 - 90, 708 - 90), 0.6)
        # de dia, passarinhos
        if dia > 0.3:
            for i in range(4):
                bx = (t * 60 + i * 140) % (W + 200) - 100
                by = 420 + i * 40 + math.sin(t * 2 + i) * 20
                asa = 10 * abs(math.sin(t * 9 + i))
                d.line((bx - 14, by - asa, bx, by, bx + 14, by - asa), fill=(30, 20, 30), width=4)
        return img

    # ================================================================== despacho
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img


TELA_SUB = (120, 200, 160)
