"""Cenário da série Balsa da Madrugada: primeira travessia de balsa num rio largo, 4h50, neblina fechando.

Planos: conves (o convés de passageiros visto do corredor do meio: doze pessoas de costas nos bancos,
a rampa da proa, o mastro com o holofote, a cabine com o contador vermelho e o marinheiro contando com a
lanterna), cabine (a tela da série: o painel "PASSAGEIROS A BORDO", a placa de lotação, a caixa do aviso
automático da catraca, que lê a contagem em voz alta, e a prancheta do marinheiro), banco (o seu banco, com o 13º sentado nele, encharcado; "close": true
aproxima no colete velho; "vazio" deixa só a poça), rio (olhando pela borda: a água barrenta correndo, a
luz da outra margem sumindo na neblina) e bilhete (mãos do POV segurando o bilhete da catraca: PASSAGEIRO Nº 13).
Parte 2: assentos (a fileira de bancos numerados de costas; "viram": true = as cabeças se viram uma a uma) e
grade (guarda-corpo da popa visto de fora; "mao": true = a mão pálida e molhada sobe e agarra o tubo).
Parte 3: risquinhos (prancheta do marinheiro; "risca": true = o 13º risquinho se risca sozinho) e treze_popa
(o 13º de costas na beira da popa; "vira": true = ele começa a se virar).

Paleta própria: barro-noite do rio e do céu (#1E1912), creme-acinzentado da neblina (#BDB6A2), ferrugem do
casco pintado (#8E3A22), laranja de colete salva-vidas (#FF7A1A) e o vermelho dos dígitos do contador
(#FF3A20). Diferente do roxo/laranja do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV do O 1204,
do azul-marinho do Último Ônibus e dos bordôs/musgo/café dos cenários de casa.

Tudo que é estático (convés com as fileiras em camadas, parede da cabine, banco, rio, bilhete) é desenhado e
iluminado uma vez no __init__; desenhar() só cola as camadas e anima neblina, água, gotas, lanterna, LEDs.
Chaves de beat: "contador" (12/13), "marinheiro" ("longe" | "meio" | "perto"), "lanterna" (true = luz na
câmera), "vazio" (o 13º sumiu do banco), "pegadas" (pegadas molhadas vindo pelo corredor), "close" (banco).
O medidor da série é VISÃO (metros de visibilidade): quanto menor, mais grossa a neblina em todos os planos
e mais fracas as luzes da outra margem.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, brilho, gradiente_vertical, fonte, personagem

BARRO = (30, 25, 18)
NEBLINA = (189, 182, 162)
CASCO = (142, 58, 34)
CASCO_ESC = (96, 40, 26)
CREME = (201, 191, 163)
ACO = (92, 90, 84)
COLETE = (255, 122, 26)
COLETE_VELHO = (184, 112, 60)
LED = (255, 58, 32)
LED_OFF = (52, 16, 12)
HALOGENIO = (255, 241, 196)
AGUA = (40, 34, 22)
MADEIRA = (128, 92, 56)
FAIXA = (226, 184, 40)  # faixa de segurança amarela do convés
LCD = (222, 218, 170)
PELE = (168, 116, 82)
MANGA = (66, 62, 48)  # jaqueta de lona do POV
PELE_FRIA = (150, 150, 140)  # o 13º: pele cinza de quem saiu da água
CONTORNO = (10, 8, 6)

VPY = 560   # horizonte do convés
F = 900     # px por metro a 1 m de distância
OLHO = 1.6  # altura do olho (m)


def P(X, h, d):
    """Projeção do convés: X lateral (m), h altura (m), d distância (m)."""
    return (540 + F * X / d, VPY + F * (OLHO - h) / d)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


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
    """Multiplica pela luz; RGBA mantém o alfa."""
    if img.mode == "RGBA":
        rgb = _iluminar(img.convert("RGB"), luz)
        rgb.putalpha(img.split()[3])
        return rgb
    arr = np.asarray(img, np.float32) * luz
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _tex(img, caixa, forca, seed, sx=1, sy=1):
    """Textura multiplicativa (chapa pintada, madeira, lona) numa região; sx/sy esticam o ruído."""
    x0, y0, x1, y1 = (int(v) for v in caixa)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(img.width, x1), min(img.height, y1)
    w, h = x1 - x0, y1 - y0
    if w < 2 or h < 2:
        return
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((max(1, h // sy), max(1, w // sx))).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((w, h), Image.BILINEAR))
    n = n + rng.standard_normal((h, w)).astype(np.float32) * 0.35
    reg = np.asarray(img.crop((x0, y0, x1, y1)), np.float32)
    if img.mode == "RGBA":
        reg[..., :3] *= (1 + forca * n)[..., None]
    else:
        reg *= (1 + forca * n)[..., None]
    img.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), img.mode), (x0, y0))


def _radial(raio, ex=2.0, ry=None):
    ry = ry or raio
    y, x = np.mgrid[0:ry * 2, 0:raio * 2].astype(np.float32)
    d = np.sqrt(((x - raio) / raio) ** 2 + ((y - ry) / ry) ** 2)
    return Image.fromarray((np.clip(1 - d, 0, 1) ** ex * 255).astype(np.uint8), "L")


def _ganho(mascara, g):
    g = max(0.0, g)
    return mascara.point([min(255, int(v * g)) for v in range(256)])


def _ruido_neblina(w, h, seed):
    """Máscara L de neblina (largura w = 2 telas): ruído de baixa frequência em 3 oitavas, espelhado para
    emendar sem costura ao rolar, e com as bordas de cima e de baixo esfumadas."""
    rng = np.random.default_rng(seed)
    meia = w // 2
    acc = np.zeros((h, meia), np.float32)
    for cel, peso in ((5, 0.55), (12, 0.3), (28, 0.15)):
        gh = max(2, int(cel * h / meia * 1.6))
        g = rng.random((gh, cel)).astype(np.float32)
        acc += np.asarray(Image.fromarray(g).resize((meia, h), Image.BICUBIC)) * peso
    acc = np.clip((acc - 0.35) * 1.9, 0, 1)
    perfil = np.sin(np.linspace(0, math.pi, h)) ** 1.3
    acc *= perfil[:, None]
    acc = np.concatenate([acc, acc[:, ::-1]], axis=1)
    return Image.fromarray((acc * 255).astype(np.uint8), "L")


def _texto_centro(d, cx, y, txt, fnt, cor):
    w = d.textlength(txt, font=fnt)
    d.text((cx - w / 2, y), txt, font=fnt, fill=cor)


# 7 segmentos: a b c d e f g
_SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
        "7": "abc", "8": "abcdefg", "9": "abcfgd"}


def _seg7(d, x, y, w, h, dig, on, off, esp):
    """Dígito de 7 segmentos com inclinação leve; segmentos apagados ficam visíveis em off."""
    inc = w * 0.12
    m = h / 2

    def sk(px, py):
        return (px + inc * (1 - py / h), py)

    segs = {
        "a": [(esp, 0), (w - esp, 0), (w - esp * 1.6, esp), (esp * 1.6, esp)],
        "d": [(esp * 1.6, h - esp), (w - esp * 1.6, h - esp), (w - esp, h), (esp, h)],
        "g": [(esp, m), (esp * 1.6, m - esp / 2), (w - esp * 1.6, m - esp / 2), (w - esp, m), (w - esp * 1.6, m + esp / 2),
              (esp * 1.6, m + esp / 2)],
        "f": [(0, esp), (esp, esp * 1.6), (esp, m - esp * 0.6), (0, m - esp * 0.2)],
        "e": [(0, m + esp * 0.2), (esp, m + esp * 0.6), (esp, h - esp * 1.6), (0, h - esp)],
        "b": [(w, esp), (w, m - esp * 0.2), (w - esp, m - esp * 0.6), (w - esp, esp * 1.6)],
        "c": [(w, m + esp * 0.2), (w, h - esp), (w - esp, h - esp * 1.6), (w - esp, m + esp * 0.6)],
    }
    acesos = _SEG.get(dig, "")
    for nome, pts in segs.items():
        d.polygon([(x + sk(px, py)[0], y + py) for px, py in pts], fill=on if nome in acesos else off)


# ---------------------------------------------------------------- gente de costas
def _costas(d, cx, cy, r, roupa, cabelo, tipo, seed):
    """Passageiro sentado visto de costas: ombros, nuca, cabelo ou boné/capuz. (cx, cy) = centro da cabeça."""
    rr = random.Random(seed)
    lw = max(2, int(r * 0.12))
    om = r * 2.3
    d.rounded_rectangle((cx - om, cy + r * 0.9, cx + om, cy + r * 6), radius=int(r * 1.1), fill=roupa,
                        outline=CONTORNO, width=lw)
    d.line((cx, cy + r * 1.6, cx + rr.uniform(-3, 3), cy + r * 5.5), fill=_tom(roupa, 0.78), width=max(2, lw))
    d.rectangle((cx - r * 0.45, cy + r * 0.5, cx + r * 0.45, cy + r * 1.2), fill=_tom(PELE, 0.7))
    if tipo == "capuz":
        d.ellipse((cx - r * 1.25, cy - r * 1.15, cx + r * 1.25, cy + r * 1.35), fill=_tom(roupa, 0.85), outline=CONTORNO, width=lw)
        d.arc((cx - r * 0.9, cy - r * 0.8, cx + r * 0.9, cy + r * 1.1), 200, 340, fill=_tom(roupa, 0.6), width=lw)
        return
    d.ellipse((cx - r * 1.12, cy - r * 0.4, cx - r * 0.82, cy + r * 0.3), fill=_tom(PELE, 0.85), outline=CONTORNO, width=lw)  # orelha
    d.ellipse((cx + r * 0.82, cy - r * 0.4, cx + r * 1.12, cy + r * 0.3), fill=_tom(PELE, 0.85), outline=CONTORNO, width=lw)
    d.ellipse((cx - r, cy - r * 1.05, cx + r, cy + r), fill=cabelo, outline=CONTORNO, width=lw)
    if tipo == "bone":
        d.chord((cx - r * 1.05, cy - r * 1.15, cx + r * 1.05, cy + r * 0.5), 180, 360, fill=_tom(roupa, 1.25), outline=CONTORNO, width=lw)
        d.rectangle((cx - r * 0.3, cy - r * 0.1, cx + r * 0.3, cy + r * 0.12), fill=_tom(roupa, 0.9))
    elif tipo == "coque":
        d.ellipse((cx - r * 0.45, cy - r * 1.5, cx + r * 0.45, cy - r * 0.6), fill=cabelo, outline=CONTORNO, width=lw)
    elif tipo == "lenco":
        d.chord((cx - r * 1.08, cy - r * 1.1, cx + r * 1.08, cy + r * 0.7), 180, 360, fill=(120, 54, 60), outline=CONTORNO, width=lw)
    # brilho da proa no topo da cabeça (contraluz)
    d.arc((cx - r * 0.95, cy - r * 1.0, cx + r * 0.95, cy + r * 0.9), 215, 325, fill=_tom(cabelo, 2.6), width=max(2, lw))


def _treze_costas(d, cx, cy, r):
    """O 13º de costas no seu banco: colete laranja velho por cima da roupa escura, cabelo molhado colado."""
    lw = max(2, int(r * 0.12))
    om = r * 2.35
    d.rounded_rectangle((cx - om, cy + r * 0.9, cx + om, cy + r * 6), radius=int(r * 1.1), fill=(40, 42, 44),
                        outline=CONTORNO, width=lw)
    d.rounded_rectangle((cx - om * 0.86, cy + r * 1.1, cx + om * 0.86, cy + r * 6), radius=int(r * 0.9), fill=COLETE_VELHO,
                        outline=CONTORNO, width=lw)
    for k in (2.4, 3.6):  # faixas refletivas gastas
        d.rectangle((cx - om * 0.8, cy + r * k, cx + om * 0.8, cy + r * (k + 0.35)), fill=(150, 146, 132))
    d.text((cx - r * 1.3, cy + r * 4.3), "BALSA 3", font=fonte("black", max(10, int(r * 0.62))), fill=(70, 40, 24))
    d.rectangle((cx - r * 0.45, cy + r * 0.5, cx + r * 0.45, cy + r * 1.2), fill=PELE_FRIA)
    d.ellipse((cx - r, cy - r * 1.05, cx + r, cy + r), fill=(18, 18, 18), outline=CONTORNO, width=lw)
    for k in range(-3, 4):  # mechas molhadas grudadas na nuca
        d.line((cx + k * r * 0.25, cy + r * 0.2, cx + k * r * 0.28, cy + r * 1.15), fill=(26, 28, 30), width=max(2, lw))
    d.arc((cx - r * 0.95, cy - r * 1.0, cx + r * 0.95, cy + r * 0.9), 215, 325, fill=(150, 160, 160), width=max(2, lw))


def _treze_em_pe(d, cx, pe_y, alt):
    """O 13º de pé, de costas: roupa escura encharcada, colete velho, cabelo colado, braços caídos."""
    s = alt / 1000
    lw = max(2, int(8 * s))
    roupa = (40, 42, 44)
    for lado in (-1, 1):  # braços caídos
        ax = cx + lado * 200 * s
        d.rounded_rectangle((ax - 48 * s, pe_y - 820 * s, ax + 48 * s, pe_y - 420 * s), radius=int(40 * s), fill=_tom(roupa, 0.9),
                            outline=CONTORNO, width=lw)
        d.rounded_rectangle((ax - 30 * s, pe_y - 440 * s, ax + 30 * s, pe_y - 330 * s), radius=int(26 * s), fill=PELE_FRIA,
                            outline=CONTORNO, width=lw)
        for k in (-1, 0, 1):  # dedos pingando
            d.line((ax + k * 14 * s, pe_y - 350 * s, ax + k * 15 * s, pe_y - 300 * s), fill=PELE_FRIA, width=max(2, int(12 * s)))
    for lado in (-1, 1):  # pernas
        lx = cx + lado * 62 * s
        d.rounded_rectangle((lx - 56 * s, pe_y - 480 * s, lx + 56 * s, pe_y - 10 * s), radius=int(36 * s), fill=(30, 32, 36),
                            outline=CONTORNO, width=lw)
        d.ellipse((lx - 70 * s, pe_y - 34 * s, lx + 70 * s, pe_y + 14 * s), fill=(18, 16, 14), outline=CONTORNO, width=lw)
    d.rounded_rectangle((cx - 185 * s, pe_y - 860 * s, cx + 185 * s, pe_y - 430 * s), radius=int(80 * s), fill=roupa, outline=CONTORNO, width=lw)
    d.rounded_rectangle((cx - 165 * s, pe_y - 840 * s, cx + 165 * s, pe_y - 470 * s), radius=int(60 * s), fill=COLETE_VELHO,
                        outline=CONTORNO, width=lw)
    for k in (610, 700):  # faixas refletivas gastas
        d.rectangle((cx - 160 * s, pe_y - k * s, cx + 160 * s, pe_y - (k - 26) * s), fill=(150, 146, 132))
    _texto_centro(d, cx, pe_y - 800 * s, "BALSA 3", fonte("black", max(10, int(54 * s))), (70, 40, 24))
    d.rectangle((cx - 38 * s, pe_y - 900 * s, cx + 38 * s, pe_y - 840 * s), fill=PELE_FRIA, outline=CONTORNO, width=lw)
    d.ellipse((cx - 112 * s, pe_y - 1100 * s, cx + 112 * s, pe_y - 860 * s), fill=(18, 18, 18), outline=CONTORNO, width=lw)
    d.ellipse((cx - 122 * s, pe_y - 1000 * s, cx - 96 * s, pe_y - 940 * s), fill=PELE_FRIA, outline=CONTORNO, width=lw)  # orelhas
    d.ellipse((cx + 96 * s, pe_y - 1000 * s, cx + 122 * s, pe_y - 940 * s), fill=PELE_FRIA, outline=CONTORNO, width=lw)
    for k in range(-3, 4):  # mechas molhadas na nuca
        d.line((cx + k * 22 * s, pe_y - 900 * s, cx + k * 25 * s, pe_y - 835 * s), fill=(26, 28, 30), width=max(2, int(10 * s)))
    d.arc((cx - 104 * s, pe_y - 1092 * s, cx + 104 * s, pe_y - 880 * s), 215, 325, fill=(150, 160, 160), width=max(2, lw))


def _de_cima(d, cx, cy, r, roupa, cabelo, tipo, olha):
    """Passageiro sentado visto de cima: pernas para a proa, ombros, cabeça. olha = (dx, dy) do rosto."""
    lw = max(2, int(r * 0.14))
    dx, dy = olha
    if tipo == "treze":
        roupa, cabelo = (40, 42, 44), (16, 16, 16)
        d.ellipse((cx - r * 2.6, cy - r * 1.2, cx + r * 2.6, cy + r * 1.8), fill=(48, 38, 28))  # poça
    d.rounded_rectangle((cx - r * 1.1, cy - r * 2.5, cx + r * 1.1, cy - r * 0.5), radius=int(r * 0.6), fill=_tom(roupa, 0.7),
                        outline=CONTORNO, width=lw)
    d.ellipse((cx - r * 2.0, cy - r * 0.9, cx + r * 2.0, cy + r * 1.0), fill=roupa, outline=CONTORNO, width=lw)
    if tipo == "treze":  # colete velho
        d.ellipse((cx - r * 1.7, cy - r * 0.75, cx + r * 1.7, cy + r * 0.9), fill=COLETE_VELHO, outline=CONTORNO, width=lw)
        d.line((cx - r * 1.5, cy + r * 0.4, cx + r * 1.5, cy + r * 0.4), fill=(150, 146, 132), width=max(2, int(r * 0.25)))
    if tipo == "longo":  # cabelo comprido caindo nas costas
        d.ellipse((cx - r * 1.1, cy - r * 0.6, cx + r * 1.1, cy + r * 1.5), fill=cabelo, outline=CONTORNO, width=lw)
    d.ellipse((cx - r + dx * r * 0.35, cy - r + dy * r * 0.35, cx + r + dx * r * 0.35, cy + r + dy * r * 0.35),
              fill=PELE_FRIA if tipo == "treze" else PELE, outline=CONTORNO, width=lw)
    d.ellipse((cx + dx * r * 1.2 - r * 0.22, cy + dy * r * 1.2 - r * 0.22, cx + dx * r * 1.2 + r * 0.22, cy + dy * r * 1.2 + r * 0.22),
              fill=_tom(PELE, 0.9), outline=CONTORNO, width=max(1, lw - 1))  # nariz
    cab = {"bone": _tom(roupa, 1.25), "capuz": _tom(roupa, 0.85), "lenco": (120, 54, 60)}.get(tipo, cabelo)
    hx, hy = cx - dx * r * 0.18, cy - dy * r * 0.18
    d.ellipse((hx - r * 0.95, hy - r * 0.95, hx + r * 0.95, hy + r * 0.95), fill=cab, outline=CONTORNO, width=lw)
    if tipo == "bone":
        d.ellipse((cx + dx * r * 0.7 - r * 0.6, cy + dy * r * 0.7 - r * 0.45, cx + dx * r * 0.7 + r * 0.6, cy + dy * r * 0.7 + r * 0.45),
                  fill=_tom(roupa, 1.05), outline=CONTORNO, width=lw)
    elif tipo == "coque":
        d.ellipse((hx - dx * r * 0.4 - r * 0.4, hy - dy * r * 0.4 - r * 0.4, hx - dx * r * 0.4 + r * 0.4, hy - dy * r * 0.4 + r * 0.4),
                  fill=_tom(cabelo, 0.8), outline=CONTORNO, width=lw)
    elif tipo == "treze":
        for k in range(-2, 3):
            d.line((hx + k * r * 0.3, hy - r * 0.6, hx + k * r * 0.34, hy + r * 1.3), fill=(26, 28, 30), width=max(2, lw))
    d.arc((hx - r * 0.8, hy - r * 0.8, hx + r * 0.8, hy + r * 0.8), 200, 280, fill=_tom(cab, 2.2), width=max(2, lw))


class Cenario:
    PLANOS_DE_TEXTO = ("cabine", "catraca")  # painel e contador da catraca: close leve para o texto não cortar
    Y_LEGENDA = {"conves": 1640, "cabine": 1660, "banco": 1680, "rio": 1600, "bilhete": 1690,
                 "popa": 1600, "maquinas": 1640, "marinheiro": 1680, "catraca": 1720, "cima": 1720, "rampa": 1640,
                 "submerso": 1660, "assentos": 1700, "grade": 1640, "risquinhos": 1700, "treze_popa": 1640}
    LUGAR = {"conves": "convés", "banco": "convés", "cima": "convés", "bilhete": "convés", "marinheiro": "convés",
             "cabine": "cabine", "catraca": "cabine", "rio": "água", "submerso": "água", "popa": "popa",
             "maquinas": "máquinas", "rampa": "porto", "assentos": "convés", "grade": "popa",
             "risquinhos": "cabine", "treze_popa": "popa"}
    BALANCO = 0.55  # a balsa balança
    BOB_HZ = 0.35
    PLANO_FINAL = "conves"
    ESTADO_INICIAL = {"relogio": "04:50", "bpm": 92, "contador": 12, "vazio": False}
    MAOS = {"rio": "baixas", "popa": "baixas"}
    MAOS_CORES = {"pele": PELE, "manga": MANGA, "y_base": 1880}
    COR_FALA = {"aviso": (255, 182, 39), "marinheiro": (255, 150, 90)}
    POEIRA = 46  # gotículas de neblina
    COR_POEIRA = (214, 208, 188)
    GRAO = 8.0

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.neb_a = _ruido_neblina(W * 2, 700, 3)
        self.neb_b = _ruido_neblina(W * 2, 520, 8)
        self.neb_baixa = _ruido_neblina(W * 2, 420, 13)
        self.glow_hal = brilho(260, HALOGENIO, 0.9)
        self.glow_led = brilho(120, LED, 0.8)
        self.glow_lant = brilho(200, (255, 226, 160), 1.0)
        self.glow_margem = brilho(14, (255, 214, 140), 1.0)
        self.glow_lamp = brilho(180, (255, 200, 120), 0.7)
        self.gota = _radial(6, 1.2)
        self._prep_conves()
        self._prep_cabine()
        self._prep_banco()
        self._prep_rio()
        self._prep_bilhete()
        self._prep_popa()
        self._prep_maquinas()
        self._prep_marinheiro()
        self._prep_catraca()
        self._prep_cima()
        self._prep_rampa()
        self._prep_submerso()
        self._prep_assentos()
        self._prep_grade()
        self._prep_risquinhos()
        self._prep_treze_popa()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        """Motor diesel da balsa batendo devagar, água no casco e a buzina grave da travessia no começo."""
        motor = (np.sin(2 * np.pi * 38 * tt) * 0.5 + np.sin(2 * np.pi * 76 * tt) * 0.25) * (0.75 + 0.25 * np.sin(2 * np.pi * 2.6 * tt))
        ruido = rng.standard_normal(n).astype(np.float32)
        agua = np.convolve(ruido, np.ones(60) / 60, "same") * 3.0 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * tt) ** 2)
        buzina = np.zeros(n, np.float32)
        for t0, dur in ((0.15, 1.6), (38.0, 1.2)):
            m = (tt >= t0) & (tt < t0 + dur)
            u = tt[m] - t0
            env = np.minimum(1, u / 0.08) * np.minimum(1, (dur - u) / 0.3)
            buzina[m] = (np.sign(np.sin(2 * np.pi * 110 * u)) * 0.5 + np.sin(2 * np.pi * 165 * u) * 0.5) * env * 0.16
        return (motor * 0.07 + agua * 0.5 + buzina).astype(np.float32)

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        estado["contador_antes"] = estado.get("contador", 12)
        if "contador" in beat:
            estado["contador"] = beat["contador"]
        if "desligado" in beat:  # motor da balsa desligado (casa de máquinas, popa, vista de cima)
            estado["desligado"] = bool(beat["desligado"])
        if beat.get("vazio"):
            estado["vazio"] = True

    VISAO_INICIO = 120.0  # medidor VISÃO (m) do episódio

    def _grossa(self, beat):
        """0 = neblina rala (visão cheia), 1 = neblina fechada (pelo medidor VISÃO do beat)."""
        med = beat.get("medidor")
        if med is None:
            return 0.2
        return max(0.0, min(1.0, 1 - med / self.VISAO_INICIO))

    def _prog_margem(self, beat):
        """Força das luzes da outra margem: somem quando a neblina fecha."""
        return max(0.0, 1.0 - self._grossa(beat) * 1.15)

    # ------------------------------------------------ neblina e água (comuns)
    def _neblina(self, img, t, y0, forca, vel, camada=None):
        m = camada or self.neb_a
        off = int(t * vel) % W
        forca *= 1.0 + 0.9 * getattr(self, "grossa", 0.2)  # neblina fechando com o medidor VISÃO
        mask = _ganho(m.crop((off, 0, off + W, m.height)), forca)
        img.paste(NEBLINA, (0, y0, W, y0 + m.height), mask)

    # ================================================ CONVÉS
    def _prep_conves(self):
        alb = Image.new("RGB", (W, H), AGUA)
        alb.paste(gradiente_vertical(W, VPY + 10, (12, 11, 9), (70, 62, 46)), (0, 0))
        d = ImageDraw.Draw(alb)
        # rio: do horizonte para baixo
        rio = gradiente_vertical(W, H - VPY, (58, 50, 36), (24, 20, 14))
        alb.paste(rio, (0, VPY))
        rr = random.Random(5)
        for k in range(160):
            y = VPY + 4 + (rr.random() ** 1.8) * 500
            x = rr.uniform(-40, W)
            comp = 8 + (y - VPY) * 0.35
            d.line((x, y, x + comp, y), fill=(76, 66, 46), width=max(1, int((y - VPY) / 90)))
        # outra margem: mata baixa e casinhas
        pts = [(0, VPY - 6)]
        for x in range(0, W + 30, 30):
            pts.append((x, VPY - 8 - 10 * abs(math.sin(x * 0.013)) - rr.uniform(0, 6)))
        pts += [(W, VPY + 2), (0, VPY + 2)]
        d.polygon(pts, fill=(22, 20, 15))
        # convés: chapa de aço pintada de ferrugem, com faixas amarelas no corredor
        piso = [P(-3.5, 0, 12.5), P(3.5, 0, 12.5), P(3.5, 0, 0.9), P(-3.5, 0, 0.9)]
        d.polygon(piso, fill=(104, 72, 54))
        _tex(alb, (0, 690, W, H), 0.10, 21, 6, 2)
        d = ImageDraw.Draw(alb)
        for X in (-2.8, -2.1, -1.4, 1.4, 2.1, 2.8):
            d.line((P(X, 0, 12.5), P(X, 0, 0.9)), fill=(78, 54, 40), width=3)
        for dd in (1.4, 2.0, 2.7, 3.6, 4.8, 6.3, 8.2, 10.5):
            d.line((P(-3.5, 0, dd), P(3.5, 0, dd)), fill=(80, 56, 42), width=max(2, int(10 / dd)))
            for X in (-3.1, -1.8, 1.8, 3.1):  # rebites
                px, py = P(X, 0, dd)
                rv = max(2, 9 / dd)
                d.ellipse((px - rv, py - rv * 0.5, px + rv, py + rv * 0.5), fill=(130, 96, 70))
        for X in (-0.45, 0.45):  # faixas do corredor
            d.polygon([P(X - 0.06, 0, 12.5), P(X + 0.06, 0, 12.5), P(X + 0.06, 0, 0.9), P(X - 0.06, 0, 0.9)], fill=FAIXA)
        # seta pintada no chão: SAÍDA pela rampa
        sx, sy = P(0, 0, 1.25)
        d.polygon([(sx - 70, sy + 30), (sx + 70, sy + 30), (sx + 70, sy - 40), (sx + 120, sy - 40), (sx, sy - 120),
                   (sx - 120, sy - 40), (sx - 70, sy - 40)], fill=(196, 170, 120))
        # bordas (casco) dos dois lados
        for s in (-1, 1):
            borda = [P(3.5 * s, 0, 12.5), P(3.5 * s, 0.45, 12.5), P(3.5 * s, 0.45, 1.0), P(3.5 * s, 0, 1.0)]
            d.polygon(borda, fill=CASCO, outline=CONTORNO)
            d.line((P(3.5 * s, 0.45, 12.5), P(3.5 * s, 0.45, 1.0)), fill=_tom(CASCO, 1.35), width=6)
        _tex(alb, (0, 680, 330, H), 0.14, 22, 2, 30)
        _tex(alb, (750, 680, W, H), 0.14, 23, 2, 30)
        d = ImageDraw.Draw(alb)
        # rampa levantada na proa, com correntes
        r0, r1 = 12.5, 13.6
        rampa = [P(-2.3, 0, r0), P(2.3, 0, r0), P(2.3, 2.5, r1), P(-2.3, 2.5, r1)]
        d.polygon(rampa, fill=(80, 70, 60), outline=CONTORNO, width=4)
        for k in range(1, 9):
            u = k / 9
            a, b = P(-2.3 + 4.6 * u, 0, r0), P(-2.3 + 4.6 * u, 2.5, r1)
            d.line((a, b), fill=(64, 56, 48), width=3)
        for s in (-1, 1):
            d.line((P(2.6 * s, 3.2, r0 - 0.2), P(2.2 * s, 2.45, r1)), fill=(40, 36, 32), width=5)
        d.rectangle((P(-1.6, 1.7, r1)[0], P(0, 1.95, r1)[1], P(1.6, 1.7, r1)[0], P(0, 1.45, r1)[1]), fill=(220, 196, 60))
        fr = fonte("black", 20)
        _texto_centro(d, 540, P(0, 1.92, r1)[1] + 2, "PROIBIDO FICAR NA RAMPA", fr, (30, 26, 20))
        # pórtico da rampa
        for s in (-1, 1):
            d.rectangle((P(2.6 * s, 3.6, r0 - 0.2)[0] - 6, P(0, 3.6, r0 - 0.2)[1], P(2.6 * s, 0, r0 - 0.2)[0] + 6,
                         P(0, 0, r0 - 0.2)[1]), fill=(70, 66, 60), outline=CONTORNO, width=3)
        d.line((P(-2.6, 3.6, r0 - 0.2), P(2.6, 3.6, r0 - 0.2)), fill=(70, 66, 60), width=12)
        # mastro com o holofote (o holofote é aceso em desenhar)
        mx0, my0 = P(-2.7, 0.45, 10.0)
        mx1, my1 = P(-2.7, 5.2, 10.0)
        d.line((mx0, my0, mx1, my1), fill=(50, 48, 44), width=12)
        d.line((mx0 - 4, my0, mx1 - 4, my1), fill=(96, 92, 84), width=3)
        self.halogenio = (mx1 + 18, my1 + 12)
        d.rounded_rectangle((mx1 - 4, my1 - 6, mx1 + 44, my1 + 30), radius=6, fill=(60, 58, 52), outline=CONTORNO, width=3)
        d.line((mx1, my1 + 2, mx1 + 140, my1 + 60), fill=(36, 34, 30), width=2)  # estai
        # cabine do marinheiro (lado direito, depois da 4ª fileira)
        c0, c1 = 7.6, 10.2
        lado = [P(1.9, 0, c0), P(1.9, 2.6, c0), P(1.9, 2.6, c1), P(1.9, 0, c1)]
        frente = [P(1.9, 0, c0), P(3.5, 0, c0), P(3.5, 2.6, c0), P(1.9, 2.6, c0)]
        d.polygon(lado, fill=(150, 142, 120), outline=CONTORNO, width=4)
        d.polygon(frente, fill=CREME, outline=CONTORNO, width=4)
        d.polygon([P(1.75, 2.6, c0 - 0.2), P(3.6, 2.6, c0 - 0.2), P(3.6, 2.85, c0 - 0.2), P(1.75, 2.85, c0 - 0.2)], fill=(70, 64, 54),
                  outline=CONTORNO)
        jan = [P(2.3, 1.2, c0), P(3.3, 1.2, c0), P(3.3, 2.1, c0), P(2.3, 2.1, c0)]
        d.polygon(jan, fill=(255, 196, 110), outline=CONTORNO, width=3)
        self.jan_cabine = jan
        # visor do contador na parede da frente (os dígitos são acesos em desenhar)
        self.mini_led = (P(2.0, 1.05, c0), P(2.25, 0.7, c0))
        d.rectangle((self.mini_led[0][0] - 4, self.mini_led[0][1] - 4, self.mini_led[1][0] + 40, self.mini_led[1][1] + 4), fill=(16, 12, 10))
        # boia na borda esquerda
        bx, by = P(-3.45, 0.9, 5.2)
        rb = F * 0.36 / 5.2
        d.ellipse((bx - rb * 0.55, by - rb, bx + rb * 0.55, by + rb), fill=(236, 108, 40), outline=CONTORNO, width=4)
        d.ellipse((bx - rb * 0.25, by - rb * 0.5, bx + rb * 0.25, by + rb * 0.5), fill=(50, 40, 30), outline=CONTORNO, width=3)
        for a in (0.3, 1.9, 3.5, 5.1):
            d.line((bx + math.cos(a) * rb * 0.28, by + math.sin(a) * rb * 0.55, bx + math.cos(a) * rb * 0.55, by + math.sin(a) * rb),
                   fill=(235, 232, 220), width=8)
        # guarda-corpos (tubos) dos dois lados
        for s in (-1, 1):
            for h in (1.1, 0.78):
                pts = [P(3.5 * s, h, dd) for dd in np.linspace(1.0, 12.4, 30)]
                d.line(pts, fill=CONTORNO, width=10)
                d.line(pts, fill=(196, 150, 60), width=5)
            dd = 1.2
            while dd < 12.4:
                a, b = P(3.5 * s, 0.45, dd), P(3.5 * s, 1.1, dd)
                d.line((a, b), fill=CONTORNO, width=max(3, int(26 / dd)))
                d.line((a, b), fill=(176, 134, 54), width=max(2, int(14 / dd)))
                dd *= 1.28
        self.conves_alb = alb
        # fileiras: (d, [(X, roupa, cabelo, tipo)]) — doze pessoas sentadas, o 13º na frente à esquerda
        self.fileiras = [
            (4.2, [(-2.0, (70, 74, 86), (30, 24, 20), "bone"), (-0.9, (96, 60, 52), (24, 20, 18), "coque"),
                   (1.0, (60, 70, 60), (40, 30, 24), "nada"), (2.0, (84, 80, 70), (60, 60, 60), "capuz")]),
            (2.9, [(-1.5, (66, 56, 76), (22, 18, 16), "lenco"), (-0.8, (90, 84, 64), (36, 26, 20), "nada"),
                   (0.95, (52, 62, 76), (30, 24, 20), "capuz")]),
            (2.0, [(-1.1, (100, 70, 48), (20, 18, 16), "bone"), (0.8, (74, 66, 84), (90, 88, 84), "nada"),
                   (1.35, (58, 58, 56), (30, 22, 18), "coque")]),
            (1.35, [(0.72, (88, 54, 50), (34, 26, 22), "nada")]),
        ]
        self.treze = (-0.74, 1.35)
        luz = _luz([(self.halogenio[0], self.halogenio[1] + 260, 760, 900, (1.0, 0.94, 0.78), 0.95, 1.3),
                    (P(2.8, 1.6, 7.6)[0], P(2.8, 1.6, 7.6)[1], 360, 420, (1.0, 0.72, 0.38), 0.55, 1.6),
                    (540, 1700, 700, 500, (0.55, 0.5, 0.42), 0.35, 1.4)],
                   (0.34, 0.31, 0.27))
        self.conves_luz = luz
        self.conves_fundo = _iluminar(alb, luz)
        self.camadas = []
        for i, (dd, gente) in enumerate(self.fileiras):
            self.camadas.append(_iluminar(self._fileira(dd, gente, i == 3 and False), luz))
        self.camada_treze = _iluminar(self._fileira(1.35, [], True), luz)
        self.camada_banco1_vazio = _iluminar(self._fileira(1.35, [], False), luz)
        # o fundo já leva a fileira mais distante (o marinheiro sempre passa na frente dela)
        self.conves_fundo.paste(self.camadas[0], (0, 0), self.camadas[0])
        self.fundo_borrado = self.conves_fundo.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2)).resize((W, H), Image.BILINEAR)

    def _fileira(self, dd, gente, com_treze):
        """Camada RGBA de uma fileira de bancos (esquerdo e direito) com quem está sentado nela."""
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = F * 0.115 / (dd + 0.25)
        todos = list(gente)
        if com_treze:
            todos = [(self.treze[0], None, None, "treze")] + todos
        for X, roupa, cabelo, tipo in todos:
            cx, cy = P(X, 1.24, dd + 0.25)
            if tipo == "treze":
                _treze_costas(d, cx, cy, r)
            else:
                _costas(d, cx, cy, r, roupa, cabelo, tipo, int(X * 100 + dd * 10))
        # encosto de madeira (mais perto que as pessoas) e pés do banco
        for X0, X1 in ((-3.3, -0.5), (0.5, 3.3)):
            for h0, h1 in ((0.52, 0.66), (0.72, 0.86)):
                a, b = P(X0, h1, dd), P(X1, h0, dd)
                d.rectangle((a[0], a[1], b[0], b[1]), fill=MADEIRA, outline=CONTORNO, width=max(2, int(8 / dd)))
                d.line((a[0], a[1] + 3, b[0], a[1] + 3), fill=_tom(MADEIRA, 1.35), width=max(1, int(6 / dd)))
            for X in (X0 + 0.15, X1 - 0.15):
                a, b = P(X, 0.9, dd), P(X, 0, dd)
                d.rectangle((a[0] - 16 / dd, a[1], a[0] + 16 / dd, b[1]), fill=(58, 56, 52), outline=CONTORNO, width=2)
        _tex(lay, (0, 600, W, 1500), 0.08, int(dd * 10), 40, 3)
        return lay

    def _marinheiro(self, img, dd, t, beat, lanterna_cam):
        """Seu Ivo: boné, colete laranja, lanterna na mão direita. Rosto com expressão (visual.personagem)."""
        X = 0.0 + 0.05 * math.sin(t * 0.7)
        cx, cy = P(X, 1.66, dd)
        s = 0.80 / dd
        pe_y = P(X, 0, dd)[1]
        d = ImageDraw.Draw(img)
        # pernas e calça até o chão
        for lado in (-1, 1):
            d.rounded_rectangle((cx + lado * 85 * s - 60 * s, cy + 560 * s, cx + lado * 85 * s + 60 * s, pe_y), radius=int(30 * s),
                                fill=(44, 46, 52), outline=CONTORNO, width=max(2, int(6 * s)))
            d.ellipse((cx + lado * 85 * s - 74 * s, pe_y - 30 * s, cx + lado * 85 * s + 74 * s, pe_y + 20 * s), fill=(20, 18, 16))
        fala = beat.get("voz") == "marinheiro"
        expr = beat.get("expressao", "medo")
        personagem(img, cx, cy, s, t, pele=_tom(PELE, 0.85), cabelo=(40, 34, 28), roupa=COLETE, falando=fala,
                   olhar=(0.0, 0.3 if not lanterna_cam else 0.0), expressao=expr)
        d = ImageDraw.Draw(img)
        lw = max(2, int(7 * s))
        # boné
        d.chord((cx - 132 * s, cy - 175 * s, cx + 132 * s, cy + 10 * s), 180, 360, fill=(36, 52, 74), outline=CONTORNO, width=lw)
        d.polygon([(cx - 140 * s, cy - 80 * s), (cx + 150 * s, cy - 80 * s), (cx + 120 * s, cy - 50 * s), (cx - 120 * s, cy - 50 * s)],
                  fill=(28, 40, 58), outline=CONTORNO)
        # faixas refletivas do colete
        for k in (330, 430):
            d.rectangle((cx - 200 * s, cy + k * s, cx + 200 * s, cy + (k + 30) * s), fill=(214, 214, 204))
        # braço com a lanterna
        if lanterna_cam:
            lx, ly = cx + 120 * s, cy + 200 * s
        else:
            ang = 0.6 * math.sin(t * 2.4)  # varrendo os bancos, contando
            lx, ly = cx + 230 * s + 60 * s * math.sin(ang), cy + 150 * s
        d.line((cx + 180 * s, cy + 220 * s, lx, ly + 40 * s), fill=COLETE, width=max(4, int(70 * s)))
        d.ellipse((lx - 40 * s, ly - 10 * s, lx + 40 * s, ly + 70 * s), fill=_tom(PELE, 0.85), outline=CONTORNO, width=lw)
        d.rounded_rectangle((lx - 26 * s, ly - 70 * s, lx + 26 * s, ly + 30 * s), radius=int(10 * s), fill=(60, 60, 64), outline=CONTORNO, width=lw)
        # mão esquerda: o dedo contando (aponta para a frente)
        if not lanterna_cam:
            hx, hy = cx - 230 * s, cy + 170 * s + 30 * s * math.sin(t * 3.1)
            d.line((cx - 180 * s, cy + 230 * s, hx, hy + 30 * s), fill=COLETE, width=max(4, int(64 * s)))
            d.ellipse((hx - 34 * s, hy - 10 * s, hx + 34 * s, hy + 60 * s), fill=_tom(PELE, 0.85), outline=CONTORNO, width=lw)
            d.line((hx - 10 * s, hy, hx - 30 * s, hy - 70 * s), fill=_tom(PELE, 0.85), width=max(3, int(22 * s)))
        return (lx, ly - 70 * s, s)

    def plano_conves(self, t, lt, beat, estado):
        img = self.conves_fundo.copy()
        d = ImageDraw.Draw(img)
        prog = self._prog_margem(beat)
        # luzes da outra margem: somem quando a neblina fecha
        rr = random.Random(2)
        for k in range(14):
            x = rr.uniform(20, W - 20)
            y = VPY - 10 - rr.uniform(0, 8)
            a = 0.08 + 0.72 * prog
            if (t * 0.6 + k) % 5 < 4.6:
                g = _ganho(self.glow_margem.split()[3], a)
                img.paste((255, 214, 140), (int(x - 14), int(y - 14)), g)
        # reflexos do holofote no rio, dos dois lados (fora do convés)
        for k in range(46):
            u = (k * 0.618) % 1
            y = VPY + 8 + u ** 1.6 * 260
            lado = -1 if k % 2 else 1
            x = 540 + lado * (380 + u * 900) + 30 * math.sin(t * 1.3 + k)
            borda_y = VPY + F * 1.15 / max(0.1, (3150 / max(1, abs(x - 540))))
            if y > borda_y - 4:
                continue
            comp = 10 + u * 60 * (0.6 + 0.4 * math.sin(t * 2 + k))
            d.line((x - comp / 2, y, x + comp / 2, y), fill=(150, 132, 96), width=max(1, int(1 + u * 3)))
        # neblina alta (passa por trás de tudo)
        self._neblina(img, t, 330, 0.55, 22, self.neb_a)
        # holofote: lâmpada, halo e cone na neblina
        hx, hy = self.halogenio
        pis = 1.0 if (t * 3.1) % 7 > 0.12 else 0.4
        g = self.glow_hal
        img.paste(HALOGENIO, (int(hx - 260), int(hy - 260)), _ganho(g.split()[3], 0.75 * pis))
        cone = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cone).polygon([(hx, hy), (hx + 520, hy + 320 + 30 * math.sin(t * 0.5)), (hx + 260, hy + 420)], fill=int(46 * pis))
        img.paste(HALOGENIO, (0, 0), cone.filter(ImageFilter.GaussianBlur(18)))
        d = ImageDraw.Draw(img)
        d.ellipse((hx - 12, hy - 10, hx + 12, hy + 10), fill=(255, 252, 236))
        # mini contador na cabine
        (ax, ay), (bx, by) = self.mini_led
        n = str(estado.get("contador", 12))
        img.paste(LED, (int(ax - 30), int(ay - 34)), _ganho(self.glow_led.split()[3].resize((int(bx - ax + 100), int(by - ay + 70))), 0.5))
        d = ImageDraw.Draw(img)
        dw = (bx - ax + 30) / 2.4
        for i, c in enumerate(n):
            _seg7(d, ax + i * dw * 1.2, ay, dw, by - ay, c, LED, LED_OFF, max(2, dw * 0.18))
        # luz da cabine piscando de leve (gerador)
        if int(t * 7) % 23 == 0:
            d.polygon(self.jan_cabine, fill=(190, 140, 80))
        mar = beat.get("marinheiro")
        lant_cam = bool(beat.get("lanterna"))
        info = None
        if mar == "longe":
            info = self._marinheiro(img, 3.5, t, beat, lant_cam)
        img.paste(self.camadas[1], (0, 0), self.camadas[1])
        if mar == "meio":
            info = self._marinheiro(img, 2.4, t, beat, lant_cam)
        img.paste(self.camadas[2], (0, 0), self.camadas[2])
        vazio = estado.get("vazio") or beat.get("vazio")
        banco1 = self.camada_banco1_vazio if vazio else self.camada_treze
        img.paste(banco1, (0, 0), banco1)
        img.paste(self.camadas[3], (0, 0), self.camadas[3])
        d = ImageDraw.Draw(img)
        # o 13º pingando: gotas caindo do banco e a poça
        tx, ty = P(self.treze[0], 0.5, self.treze[1] + 0.1)
        px_, py_ = P(self.treze[0], 0, self.treze[1] - 0.1)
        d.ellipse((px_ - 110, py_ - 16, px_ + 110, py_ + 20), fill=(52, 40, 30))
        d.arc((px_ - 100, py_ - 14, px_ + 60, py_ + 12), 200, 330, fill=(150, 140, 112), width=3)
        if not vazio:
            for k in range(4):
                fase = (t * 1.3 + k * 0.27) % 1
                gx = tx - 60 + k * 38
                gy = ty + fase * (py_ - ty)
                d.ellipse((gx - 4, gy - 7, gx + 4, gy + 7), fill=(170, 176, 170))
        # pegadas molhadas vindo pelo corredor até você
        if beat.get("pegadas"):
            for k in range(7):
                aparece = lt - 0.25 - k * 0.42
                if aparece < 0:
                    break
                dd = 1.9 - k * 0.13
                lado = -1 if k % 2 else 1
                fx, fy = P(0.11 * lado, 0, dd)
                sw, sh = F * 0.1 / dd, F * 0.2 / dd * 0.35
                brilho_p = min(1.0, aparece / 0.2)
                d.ellipse((fx - sw, fy - sh, fx + sw, fy + sh), fill=_tom((40, 32, 24), 1 - 0.2 * brilho_p))
                d.ellipse((fx - sw * 0.7, fy - sh * 1.9, fx + sw * 0.7, fy - sh * 0.9), fill=(40, 32, 24))
                d.arc((fx - sw * 0.8, fy - sh * 0.8, fx + sw * 0.6, fy + sh * 0.4), 200, 320, fill=(190, 180, 150), width=4)
                d.ellipse((fx - sw * 1.5, fy - sh * 0.3, fx + sw * 1.5, fy + sh * 1.6), outline=(120, 110, 86), width=2)  # respingo
        if mar == "perto":
            info = self._marinheiro(img, 1.0, t, beat, lant_cam)
        # lanterna: halo, e se aponta para a câmera, estoura a imagem
        if info:
            lx, ly, s = info
            k = 1.0 if lant_cam else 0.6
            gs = int(200 * min(1.6, s * 4 + 0.3))
            g = self.glow_lant.resize((gs * 2, gs * 2))
            img.paste((255, 230, 170), (int(lx - gs), int(ly - gs)), _ganho(g.split()[3], k))
            if lant_cam:
                ofusca = 0.35 + 0.12 * math.sin(t * 9)
                img.paste(Image.new("RGB", (W, H), (255, 236, 196)), (0, 0), _ganho(self._spot_full(lx, ly), ofusca))
            else:
                feixe = Image.new("L", (W, H), 0)
                ang = math.sin(t * 2.4) * 0.6
                fx = lx - 600 * math.cos(1.0 + ang * 0.6)
                ImageDraw.Draw(feixe).polygon([(lx, ly), (fx - 160, ly + 520), (fx + 160, ly + 560)], fill=40)
                img.paste((255, 230, 170), (0, 0), feixe.filter(ImageFilter.GaussianBlur(14)))
        # neblina baixa rolando pelo convés
        self._neblina(img, t, 900, 0.32, 40, self.neb_baixa)
        return img

    def _spot_full(self, cx, cy):
        if not hasattr(self, "_spot"):
            self._spot = _radial(700, 1.6)
        m = Image.new("L", (W, H), 0)
        m.paste(self._spot, (int(cx - 700), int(cy - 700)))
        return m

    # ================================================ CABINE (a tela da série)
    LED_CAIXA = (120, 300, 960, 780)

    def _prep_cabine(self):
        alb = Image.new("RGB", (W, H), CREME)
        d = ImageDraw.Draw(alb)
        _tex(alb, (0, 0, W, 1480), 0.06, 31, 6, 6)
        d = ImageDraw.Draw(alb)
        # emendas de chapa e rebites
        for x in (0, 360, 720, W):
            d.line((x, 0, x, 1480), fill=(150, 140, 116), width=6)
            for y in range(40, 1480, 70):
                d.ellipse((x - 18, y - 6, x - 6, y + 6), fill=(176, 166, 140), outline=(120, 110, 90))
                d.ellipse((x + 6, y - 6, x + 18, y + 6), fill=(176, 166, 140), outline=(120, 110, 90))
        rr = random.Random(9)
        for k in range(26):  # escorridos de ferrugem
            x = rr.uniform(10, W - 10)
            y0 = rr.uniform(0, 1200)
            comp = rr.uniform(60, 260)
            for j in range(int(comp)):
                a = 1 - j / comp
                d.point((x + math.sin(j * 0.05) * 2, y0 + j), fill=_tom((150, 92, 56), 0.9 + 0.1 * a))
                d.point((x + 1 + math.sin(j * 0.05) * 2, y0 + j), fill=(160, 104, 64))
        # teto da cabine e calha
        d.rectangle((0, 0, W, 140), fill=(70, 64, 54))
        d.rectangle((0, 130, W, 160), fill=(96, 88, 74), outline=CONTORNO, width=4)
        # caixa do painel de LED
        x0, y0, x1, y1 = self.LED_CAIXA
        d.rectangle((x0 + 14, y0 + 16, x1 + 14, y1 + 16), fill=(120, 110, 92))  # sombra
        d.rectangle((x0, y0, x1, y1), fill=(36, 34, 32), outline=CONTORNO, width=8)
        d.rectangle((x0 + 20, y0 + 20, x1 - 20, y0 + 110), fill=(232, 228, 214))
        _texto_centro(d, (x0 + x1) / 2, y0 + 34, "PASSAGEIROS A BORDO", fonte("black", 58), (24, 22, 20))
        d.rectangle((x0 + 30, y0 + 130, x1 - 30, y1 - 30), fill=(14, 8, 6))
        for k in range(4):  # parafusos
            px_ = (x0 + 18, x1 - 18)[k % 2]
            py_ = (y0 + 140, y1 - 18)[k // 2]
            d.ellipse((px_ - 8, py_ - 8, px_ + 8, py_ + 8), fill=(120, 116, 110), outline=CONTORNO, width=2)
        # placa 1: lotação
        d.rectangle((126, 826, 556, 1006), fill=(210, 160, 36), outline=CONTORNO, width=6)
        d.rectangle((140, 840, 542, 992), outline=(30, 26, 20), width=4)
        _texto_centro(d, 341, 852, "LOTAÇÃO MÁXIMA", fonte("black", 44), (24, 20, 14))
        _texto_centro(d, 341, 908, "40 PASSAGEIROS", fonte("anton", 62), (24, 20, 14))
        # placa 2: catraca
        d.rectangle((590, 826, 960, 1006), fill=(236, 232, 222), outline=CONTORNO, width=6)
        d.rectangle((600, 836, 950, 996), outline=(196, 40, 30), width=8)
        for i, ln in enumerate(("TODO PASSAGEIRO", "PASSA PELA", "CATRACA")):
            _texto_centro(d, 775, 852 + i * 46, ln, fonte("black", 38), (180, 34, 26) if i == 2 else (30, 26, 22))
        # rádio VHF da balsa
        rx0, ry0, rx1, ry1 = 130, 1060, 700, 1380
        d.rectangle((rx0 - 20, ry0 + 40, rx0, ry1 - 40), fill=(60, 58, 54), outline=CONTORNO, width=4)  # suporte
        d.rectangle((rx1, ry0 + 40, rx1 + 20, ry1 - 40), fill=(60, 58, 54), outline=CONTORNO, width=4)
        d.rectangle((rx0 + 12, ry0 + 14, rx1 + 12, ry1 + 14), fill=(120, 110, 92))
        d.rounded_rectangle((rx0, ry0, rx1, ry1), radius=18, fill=(46, 48, 44), outline=CONTORNO, width=8)
        _tex(alb, (rx0 + 10, ry0 + 10, rx1 - 10, ry1 - 10), 0.08, 34, 2, 2)
        d = ImageDraw.Draw(alb)
        d.rounded_rectangle((rx0 + 36, ry0 + 36, rx0 + 336, ry0 + 176), radius=10, fill=(20, 22, 18), outline=CONTORNO, width=4)
        for i in range(6):  # botões
            bx = rx0 + 46 + i * 50
            d.rounded_rectangle((bx, ry0 + 200, bx + 38, ry0 + 232), radius=6, fill=(84, 86, 80), outline=CONTORNO, width=3)
        d.text((rx0 + 40, ry0 + 250), "AVISO AUTOMÁTICO · CATRACA", font=fonte("xb", 22), fill=(170, 170, 156))
        for i, kx in enumerate((rx0 + 120, rx0 + 250)):  # botões giratórios
            d.ellipse((kx - 34, ry0 + 268, kx + 34, ry0 + 300), fill=(26, 26, 24))
        gx0, gy0 = rx0 + 370, ry0 + 36  # alto-falante
        d.rounded_rectangle((gx0, gy0, rx1 - 30, ry1 - 40), radius=14, fill=(30, 30, 28), outline=CONTORNO, width=4)
        for yy in range(gy0 + 18, ry1 - 50, 18):
            for xx in range(gx0 + 18, rx1 - 40, 18):
                d.ellipse((xx - 4, yy - 4, xx + 4, yy + 4), fill=(12, 12, 10))
        self.radio = (rx0, ry0, rx1, ry1)
        # gancho do microfone
        d.rectangle((60, 1100, 96, 1140), fill=(50, 50, 48), outline=CONTORNO, width=3)
        # prancheta com a lista do marinheiro
        cx0, cy0, cx1, cy1 = 760, 1050, 1030, 1420
        d.rectangle((cx0 + 10, cy0 + 12, cx1 + 10, cy1 + 12), fill=(120, 110, 92))
        d.rectangle((cx0, cy0, cx1, cy1), fill=(132, 96, 60), outline=CONTORNO, width=5)
        d.rectangle((cx0 + 18, cy0 + 40, cx1 - 18, cy1 - 18), fill=(238, 232, 212))
        d.rounded_rectangle((cx0 + 90, cy0 - 10, cx1 - 90, cy0 + 40), radius=6, fill=(170, 170, 166), outline=CONTORNO, width=3)
        d.text((cx0 + 34, cy0 + 60), "TRAVESSIA", font=fonte("black", 30), fill=(40, 40, 70))
        d.text((cx0 + 34, cy0 + 98), "04:50", font=fonte("anton", 56), fill=(40, 40, 70))
        caneta = (34, 44, 120)
        bx, by = cx0 + 40, cy0 + 200
        for g in range(3):  # 12 risquinhos: 5 + 5 + 2
            n = 5 if g < 2 else 2
            for k in range(min(4, n)):
                x = bx + g * 76 + k * 14
                d.line((x, by, x + 3, by + 60), fill=caneta, width=5)
            if n == 5:
                d.line((bx + g * 76 - 8, by + 48, bx + g * 76 + 54, by + 10), fill=caneta, width=5)
        d.text((cx0 + 34, cy0 + 290), "= 12", font=fonte("anton", 60), fill=caneta)
        d.ellipse((cx0 + 20, cy0 + 280, cx0 + 200, cy0 + 370), outline=(190, 40, 34), width=4)
        # piso / borda embaixo (onde fica a legenda)
        d.rectangle((0, 1480, W, H), fill=(84, 60, 46))
        _tex(alb, (0, 1480, W, H), 0.12, 35, 30, 3)
        d = ImageDraw.Draw(alb)
        d.line((0, 1480, W, 1480), fill=CONTORNO, width=8)
        d.rectangle((0, 1490, W, 1520), fill=FAIXA)
        for x in range(-40, W, 80):
            d.polygon([(x, 1490), (x + 40, 1490), (x + 70, 1520), (x + 30, 1520)], fill=(30, 26, 20))
        self.lamp = (540, 214)
        luz = _luz([(540, 240, 700, 900, (1.0, 0.86, 0.6), 0.9, 1.3), (540, 560, 620, 400, (1.0, 0.4, 0.3), 0.35, 1.5),
                    (300, 1150, 400, 300, (0.9, 0.9, 0.7), 0.25, 1.5)], (0.3, 0.29, 0.27))
        self.cabine = _iluminar(alb, luz)
        self.cabine_dim = _iluminar(alb, luz * 0.72)

    def plano_cabine(self, t, lt, beat, estado):
        dim = (t * 2.3) % 9 < 0.15
        img = (self.cabine_dim if dim else self.cabine).copy()
        d = ImageDraw.Draw(img)
        # dígitos do painel
        x0, y0, x1, y1 = self.LED_CAIXA
        n = f"{int(estado.get('contador', 12)):02d}"
        trocou = beat.get("contador") is not None and beat.get("contador") != 12 and lt < 1.2
        pisca = trocou and int(lt * 8) % 2 == 0
        g = self.glow_led.resize((900, 520))
        img.paste(LED, (90, 300), _ganho(g.split()[3], 0.45 if not pisca else 0.8))
        d = ImageDraw.Draw(img)
        dw, dh = 230, 300
        xs = (x0 + x1) / 2 - dw - 40
        for i, c in enumerate(n):
            _seg7(d, xs + i * (dw + 80), y0 + 150, dw, dh, c, (255, 236, 220) if pisca else LED, LED_OFF, 34)
        # ponto de "contando" piscando
        d.ellipse((x1 - 70, y1 - 70, x1 - 46, y1 - 46), fill=LED if int(t * 2) % 2 else LED_OFF)
        # caixa do aviso automático: visor, LEDs e alto-falante
        rx0, ry0, rx1, ry1 = self.radio
        falando = beat.get("voz") == "aviso" or beat.get("sfx") == "estatica"
        d.rounded_rectangle((rx0 + 44, ry0 + 44, rx0 + 328, ry0 + 168), radius=6, fill=LCD if not dim else _tom(LCD, 0.8))
        d.text((rx0 + 58, ry0 + 46), "AVISO", font=fonte("anton", 76), fill=(30, 34, 24))
        d.text((rx0 + 60, ry0 + 134), "FALANDO" if falando else "BALSA 3", font=fonte("black", 26), fill=(30, 34, 24))
        nb = int(3 + 2 * math.sin(t * 17)) if falando else 1
        for k in range(5):
            bx = rx0 + 232 + k * 18
            hgt = 14 + k * 12
            d.rectangle((bx, ry0 + 160 - hgt, bx + 12, ry0 + 160), fill=(30, 34, 24) if k < nb else (190, 188, 150))
        d.text((rx0 + 232, ry0 + 52), "ON" if falando else "", font=fonte("black", 30), fill=(30, 34, 24))
        d.ellipse((rx0 + 340, ry0 + 50, rx0 + 358, ry0 + 68), fill=(80, 255, 110) if falando and int(t * 10) % 2 else (40, 70, 40))
        if falando:
            cxg, cyg = (rx0 + 370 + rx1 - 30) / 2, (ry0 + 36 + ry1 - 40) / 2
            for k in range(3):
                rr_ = 40 + ((t * 90 + k * 40) % 120)
                a = int(140 * (1 - (rr_ - 40) / 120))
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(ov).ellipse((cxg - rr_, cyg - rr_, cxg + rr_, cyg + rr_), outline=(255, 214, 150, a), width=4)
                img.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(img)
        # microfone pendurado no fio espiral, balançando com a balsa
        ang = 0.12 * math.sin(t * 1.1) + 0.04 * math.sin(t * 2.7)
        mx, my = 78 + math.sin(ang) * 300, 1140 + math.cos(ang) * 300
        pts = []
        for k in range(40):
            u = k / 39
            px_ = 78 + (mx - 78) * u + 12 * math.sin(u * 40)
            py_ = 1140 + (my - 1140) * u
            pts.append((px_, py_))
        d.line(pts, fill=CONTORNO, width=7)
        d.line(pts, fill=(54, 54, 52), width=3)
        d.rounded_rectangle((mx - 44, my, mx + 44, my + 130), radius=22, fill=(40, 40, 38), outline=CONTORNO, width=5)
        d.rounded_rectangle((mx - 30, my + 20, mx + 30, my + 70), radius=10, fill=(24, 24, 22))
        d.rectangle((mx + 40, my + 40, mx + 52, my + 90), fill=(150, 40, 30), outline=CONTORNO, width=2)  # PTT
        # lâmpada de casco (tartaruga) com a grade e mariposas
        lx, ly = self.lamp
        img.paste((255, 206, 130), (lx - 180, ly - 180), _ganho(self.glow_lamp.split()[3], 0.6 if not dim else 0.25))
        d = ImageDraw.Draw(img)
        d.ellipse((lx - 70, ly - 46, lx + 70, ly + 46), fill=(255, 226, 160) if not dim else (150, 120, 80), outline=CONTORNO, width=6)
        for k in range(-3, 4):
            d.line((lx + k * 20, ly - 44, lx + k * 20, ly + 44), fill=(60, 56, 50), width=5)
        d.line((lx - 70, ly, lx + 70, ly), fill=(60, 56, 50), width=5)
        for k in range(2):
            ax = lx + 120 * math.sin(t * (1.3 + k * 0.7) + k * 2) + 30 * math.sin(t * 6 + k)
            ay = ly + 70 + 50 * math.sin(t * (2.1 + k) + k)
            asa = 8 + 6 * abs(math.sin(t * 34 + k))
            d.polygon([(ax, ay), (ax - asa * 1.5, ay - asa * 0.5), (ax - asa, ay + asa * 0.6)], fill=(50, 44, 36))
            d.polygon([(ax, ay), (ax + asa * 1.5, ay - asa * 0.5), (ax + asa, ay + asa * 0.6)], fill=(50, 44, 36))
        # gotas de condensação escorrendo pela chapa
        for k in range(6):
            xg = 60 + k * 170 + 30 * math.sin(k * 3.3)
            fase = (t * 0.18 + k * 0.37) % 1
            yg = 170 + fase * 1250
            d.line((xg, 170, xg, yg), fill=(170, 162, 136), width=2)
            d.ellipse((xg - 5, yg - 6, xg + 5, yg + 8), fill=(226, 222, 206))
        # neblina passando na frente
        self._neblina(img, t, 1100, 0.3, 34, self.neb_b)
        return img

    # ================================================ BANCO (o 13º sentado)
    def _prep_banco(self):
        base = Image.new("RGB", (W, H), BARRO)
        base.paste(gradiente_vertical(W, 560, (14, 13, 10), (64, 58, 44)), (0, 0))
        base.paste(gradiente_vertical(W, 420, (60, 52, 38), (30, 26, 18)), (0, 560))
        d = ImageDraw.Draw(base)
        d.polygon([(0, 556)] + [(x, 548 - 8 * abs(math.sin(x * 0.02))) for x in range(0, W + 40, 40)] + [(W, 566), (0, 566)], fill=(26, 24, 18))
        rr = random.Random(4)
        for k in range(90):
            y = 570 + rr.random() ** 1.5 * 380
            x = rr.uniform(-40, W)
            d.line((x, y, x + 10 + (y - 560) * 0.3, y), fill=(84, 72, 50), width=2)
        # borda do casco e guarda-corpo atrás do banco
        d.rectangle((0, 900, W, 1010), fill=CASCO, outline=CONTORNO, width=5)
        _tex(base, (0, 900, W, 1010), 0.14, 41, 3, 20)
        d = ImageDraw.Draw(base)
        d.line((0, 906, W, 906), fill=_tom(CASCO, 1.4), width=6)
        for y in (520, 720):
            d.line((0, y, W, y), fill=CONTORNO, width=22)
            d.line((0, y - 2, W, y - 2), fill=(196, 150, 60), width=12)
        for x in range(60, W, 300):
            d.rectangle((x - 10, 520, x + 10, 900), fill=(176, 134, 54), outline=CONTORNO, width=4)
        # convés embaixo
        d.rectangle((0, 1010, W, H), fill=(104, 72, 54))
        _tex(base, (0, 1010, W, H), 0.10, 42, 8, 2)
        d = ImageDraw.Draw(base)
        for y in (1260, 1560, 1860):
            d.line((0, y, W, y), fill=(80, 56, 42), width=4)
        d.polygon([(700, 1900), (780, 1010), (820, 1010), (780, 1900)], fill=FAIXA)
        # banco: encosto e assento de ripas
        for y0 in (930, 1010):
            d.rectangle((20, y0, 1060, y0 + 58), fill=MADEIRA, outline=CONTORNO, width=6)
            d.line((24, y0 + 6, 1056, y0 + 6), fill=_tom(MADEIRA, 1.35), width=4)
        d.polygon([(10, 1150), (1070, 1150), (1050, 1250), (30, 1250)], fill=_tom(MADEIRA, 1.08), outline=CONTORNO)
        for k in range(1, 4):
            y = 1150 + k * 25
            d.line((10 + k * 5, y, 1070 - k * 5, y), fill=CONTORNO, width=3)
        d.rectangle((30, 1250, 1050, 1276), fill=_tom(MADEIRA, 0.7), outline=CONTORNO, width=4)
        for x in (90, 990):
            d.rectangle((x - 18, 1276, x + 18, 1500), fill=(60, 58, 54), outline=CONTORNO, width=4)
            d.rectangle((x - 18, 1060, x + 18, 1150), fill=(60, 58, 54), outline=CONTORNO, width=4)
        _tex(base, (10, 930, 1070, 1276), 0.10, 43, 80, 3)
        d = ImageDraw.Draw(base)
        # mochila (a sua), na ponta do banco
        d.rounded_rectangle((790, 960, 990, 1180), radius=40, fill=(62, 70, 54), outline=CONTORNO, width=6)
        d.rounded_rectangle((820, 1040, 960, 1150), radius=20, fill=(52, 58, 46), outline=CONTORNO, width=4)
        d.line((830, 1040, 950, 1040), fill=(30, 30, 26), width=4)
        d.arc((840, 920, 940, 1000), 180, 360, fill=CONTORNO, width=12)
        # placa na borda: número do assento
        d.rectangle((560, 940, 700, 990), fill=(230, 226, 212), outline=CONTORNO, width=4)
        _texto_centro(d, 630, 944, "BANCO 4", fonte("black", 30), (30, 26, 22))
        self.banco_vazio_alb = base.copy()
        pessoa = base.copy()
        self._treze_lado(pessoa)
        luz = _luz([(820, -80, 900, 900, (1.0, 0.93, 0.76), 0.75, 1.3), (760, 760, 700, 760, (1.0, 0.9, 0.72), 0.75, 1.2),
                    (300, 1500, 700, 500, (0.5, 0.46, 0.4), 0.3, 1.5)], (0.36, 0.34, 0.3))
        self.banco = {True: _iluminar(pessoa, luz), False: _iluminar(self.banco_vazio_alb, luz)}
        # marca molhada no banco vazio
        mv = self.banco[False]
        dm = ImageDraw.Draw(mv)
        dm.ellipse((300, 1150, 640, 1230), fill=(58, 40, 26))
        dm.polygon([(330, 940), (600, 940), (640, 1060), (300, 1070)], fill=(70, 48, 30))

    def _treze_lado(self, img):
        """O 13º sentado de lado, cabeça baixa, cabelo molhado cobrindo o rosto, colete laranja velho."""
        d = ImageDraw.Draw(img)
        lw = 7
        roupa = (64, 66, 70)
        # pernas: coxas no assento, canelas descendo
        d.rounded_rectangle((240, 1100, 520, 1200), radius=46, fill=(34, 36, 40), outline=CONTORNO, width=lw)
        d.rounded_rectangle((210, 1150, 310, 1500), radius=40, fill=(34, 36, 40), outline=CONTORNO, width=lw)
        d.rounded_rectangle((300, 1150, 390, 1490), radius=40, fill=(30, 32, 36), outline=CONTORNO, width=lw)
        d.ellipse((150, 1470, 320, 1540), fill=(22, 20, 18), outline=CONTORNO, width=lw)
        d.ellipse((260, 1460, 420, 1525), fill=(20, 18, 16), outline=CONTORNO, width=lw)
        # tronco curvado para a frente
        tronco = [(400, 700), (560, 680), (640, 820), (610, 1180), (420, 1190), (360, 900)]
        d.polygon(tronco, fill=roupa, outline=CONTORNO, width=lw)
        colete = [(392, 730), (580, 712), (636, 840), (612, 1150), (420, 1160), (366, 900)]
        d.polygon(colete, fill=COLETE_VELHO, outline=CONTORNO, width=lw)
        _tex(img, (360, 700, 640, 1170), 0.16, 51, 6, 6)
        d = ImageDraw.Draw(img)
        for y in (1000, 1110):  # faixas refletivas gastas
            d.polygon([(372, y), (626, y - 10), (622, y + 28), (378, y + 38)], fill=(156, 150, 134))
        # estêncil apagado no colete
        sten = Image.new("L", (200, 230), 0)
        ds = ImageDraw.Draw(sten)
        _texto_centro(ds, 100, 0, "BALSA 3", fonte("anton", 50), 230)
        _texto_centro(ds, 100, 96, "1958", fonte("anton", 84), 230)
        rng = np.random.default_rng(7)
        falhas = Image.fromarray(((rng.random((46, 40)) > 0.08) * 255).astype(np.uint8), "L").resize((200, 230), Image.NEAREST)
        sten = Image.fromarray(np.minimum(np.asarray(sten), np.asarray(falhas)).astype(np.uint8), "L")
        sten = sten.rotate(-5, expand=False, resample=Image.BICUBIC)
        img.paste((58, 30, 16), (420, 760), sten)
        d = ImageDraw.Draw(img)
        # alças e fivelas
        for x in (470, 580):
            d.rectangle((x - 14, 1036, x + 14, 1084), fill=(30, 28, 26), outline=CONTORNO, width=3)
            d.rectangle((x - 20, 1050, x + 20, 1070), fill=(120, 116, 104))
        # braço caído sobre o joelho, mão pendurada (pela frente do corpo, sem cobrir o estêncil)
        d.polygon([(400, 730), (452, 722), (440, 1110), (384, 1104)], fill=roupa, outline=CONTORNO)
        d.line((452, 726, 444, 1100), fill=(120, 124, 126), width=4)  # contraluz no braço
        d.rounded_rectangle((300, 1100, 470, 1170), radius=34, fill=roupa, outline=CONTORNO, width=lw)
        d.ellipse((248, 1120, 338, 1230), fill=PELE_FRIA, outline=CONTORNO, width=lw)
        for k in range(4):
            d.rounded_rectangle((258 + k * 18, 1200, 276 + k * 18, 1270 - k * 6), radius=9, fill=PELE_FRIA, outline=CONTORNO, width=4)
        # pescoço e cabeça baixa, de lado, com o cabelo molhado na frente do rosto
        d.polygon([(420, 700), (470, 690), (440, 640), (400, 660)], fill=PELE_FRIA, outline=CONTORNO)
        d.ellipse((300, 480, 500, 690), fill=PELE_FRIA, outline=CONTORNO, width=lw)
        d.ellipse((410, 560, 450, 620), fill=_tom(PELE_FRIA, 0.85), outline=CONTORNO, width=4)  # orelha
        d.chord((290, 466, 510, 690), 140, 360, fill=(16, 16, 16), outline=CONTORNO, width=lw)
        for k in range(9):  # mechas pingando na frente do rosto
            x = 300 + k * 12
            d.line((x, 560, x - 14 + k * 2, 700 + (k % 3) * 18), fill=(18, 18, 18), width=12)
        d.ellipse((300, 610, 340, 660), fill=(10, 10, 10))  # rosto escondido
        d.arc((300, 476, 500, 686), 250, 350, fill=(176, 186, 186), width=7)  # brilho molhado
        d.line([(560, 680), (640, 820), (612, 1150)], fill=(236, 170, 110), width=6)  # contraluz no colete
        d.line([(500, 1100), (520, 1200)], fill=(110, 114, 120), width=4)
        self.treze_pingos = [(290, 710), (318, 726), (346, 712), (420, 1166), (520, 1170), (600, 1160), (290, 1270)]

    def plano_banco(self, t, lt, beat, estado):
        vazio = estado.get("vazio") or beat.get("vazio")
        img = self.banco[not vazio].copy()
        d = ImageDraw.Draw(img)
        # reflexos no rio atrás
        for k in range(30):
            u = (k * 0.618) % 1
            y = 580 + u * 300
            x = (k * 137 + t * 30 * (0.5 + u)) % (W + 100) - 50
            if 520 - 14 < y < 520 + 14 or 720 - 14 < y < 720 + 14:
                continue
            d.line((x, y, x + 20 + u * 40, y), fill=(140, 124, 90), width=2)
        self._neblina(img, t, 60, 0.4, 26, self.neb_b)
        d = ImageDraw.Draw(img)
        # poça crescendo embaixo do banco, com anéis
        cresce = 1.0 if vazio else min(1.0, 0.5 + lt * 0.12)
        pw, ph = 280 * cresce, 60 * cresce
        pcx, pcy = 330, 1560
        d.ellipse((pcx - pw, pcy - ph, pcx + pw, pcy + ph), fill=(52, 38, 28))
        d.arc((pcx - pw * 0.9, pcy - ph * 0.8, pcx + pw * 0.4, pcy + ph * 0.5), 200, 320, fill=(150, 140, 112), width=3)
        if not vazio:
            for i, (gx, gy) in enumerate(self.treze_pingos):
                fase = (t * 1.1 + i * 0.31) % 1
                yy = gy + fase ** 1.6 * (pcy - gy)
                d.ellipse((gx - 5, yy - 9, gx + 5, yy + 9), fill=(176, 182, 176))
            for k in range(3):
                fase = (t * 0.9 + k / 3) % 1
                rx, ry = 20 + fase * 140, 4 + fase * 28
                cx = 300 + k * 60
                d.ellipse((cx - rx, pcy - ry, cx + rx, pcy + ry), outline=_tom((170, 160, 130), 1 - fase), width=2)
        # chaveiro da mochila balançando
        ang = 0.4 * math.sin(t * 2.2)
        kx, ky = 940 + math.sin(ang) * 60, 1060 + math.cos(ang) * 60
        d.line((940, 1060, kx, ky), fill=(160, 156, 140), width=3)
        d.ellipse((kx - 14, ky - 6, kx + 14, ky + 26), fill=(220, 90, 40), outline=CONTORNO, width=3)
        self._neblina(img, t, 1180, 0.22, 44, self.neb_baixa)
        if beat.get("close"):  # aproxima no colete (zoom crescendo durante o beat)
            z = 1.9 + 0.12 * min(1.0, lt / 3)
            cw, ch = W / z, H / z
            cx, cy = 520, 900
            img = img.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H), Image.BICUBIC)
        return img

    # ================================================ RIO (olhando pela borda)
    def _prep_rio(self):
        img = Image.new("RGB", (W, H), AGUA)
        img.paste(gradiente_vertical(W, 470, (12, 11, 9), (70, 62, 46)), (0, 0))
        img.paste(gradiente_vertical(W, H - 470, (62, 54, 38), (18, 15, 10)), (0, 470))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 470)] + [(x, 456 - 12 * abs(math.sin(x * 0.011)) - (x % 90) * 0.05) for x in range(0, W + 30, 30)] + [(W, 476), (0, 476)],
                  fill=(22, 20, 15))
        # casco descendo na água (lado esquerdo) e espuma
        d.polygon([(0, 1240), (300, 1240), (140, H), (0, H)], fill=CASCO_ESC, outline=CONTORNO)
        _tex(img, (0, 1240, 300, H), 0.16, 61, 3, 30)
        d = ImageDraw.Draw(img)
        d.text((40, 1300), "BALSA 3", font=fonte("anton", 70), fill=(210, 196, 170))
        # guarda-corpo em primeiro plano
        for y in (1180, 1330):
            d.line((0, y, W, y - 40), fill=CONTORNO, width=40)
            d.line((0, y - 4, W, y - 44), fill=(196, 150, 60), width=26)
            d.line((0, y - 12, W, y - 52), fill=(230, 190, 100), width=6)
        for x in (220, 760):
            d.rectangle((x - 18, 1100, x + 18, H), fill=(176, 134, 54), outline=CONTORNO, width=6)
        d.rectangle((0, 1560, W, H), fill=CASCO)
        _tex(img, (0, 1560, W, H), 0.12, 62, 3, 20)
        d = ImageDraw.Draw(img)
        d.line((0, 1560, W, 1560), fill=_tom(CASCO, 1.4), width=8)
        luz = _luz([(800, 300, 800, 1100, (1.0, 0.93, 0.76), 0.7, 1.3)], (0.36, 0.33, 0.29))
        self.rio = _iluminar(img, luz)

    def plano_rio(self, t, lt, beat, estado):
        img = self.rio.copy()
        d = ImageDraw.Draw(img)
        prog = self._prog_margem(beat)
        # luzes da outra margem, mais fracas conforme a neblina fecha
        rr = random.Random(6)
        for k in range(16):
            x = rr.uniform(30, W - 30)
            y = 452 - rr.uniform(0, 14)
            s = 0.9 + prog * 0.8
            g = self.glow_margem.resize((int(28 * s) + 2, int(28 * s) + 2))
            img.paste((255, 214, 140), (int(x - 14 * s), int(y - 14 * s)), _ganho(g.split()[3], 0.1 + 0.8 * prog))
            # reflexo comprido na água
            for j in range(6):
                yy = 480 + j * 26 + 6 * math.sin(t * 2 + k + j)
                ww = (8 + j * 3) * s
                d.line((x - ww / 2 + 4 * math.sin(t * 3 + j + k), yy, x + ww / 2 + 4 * math.sin(t * 3 + j + k), yy),
                       fill=(190, 160, 100), width=2)
        # correnteza: riscos descendo (a água passa pela balsa)
        for k in range(70):
            u = (k * 0.618) % 1
            v = (u + t * (0.05 + 0.03 * ((k * 7) % 5))) % 1
            y = 500 + v ** 1.4 * 1100
            if y > 1080:
                continue
            x = (k * 151) % W
            comp = 14 + v * 110
            d.line((x, y, x + comp, y + 2), fill=(96, 82, 56), width=max(1, int(1 + v * 4)))
        # colete vazio boiando, passando devagar
        cx = 980 - ((t * 60 + 400) % 1400)
        cy = 820 + 12 * math.sin(t * 1.3)
        if -120 < cx < W + 120:
            d.rounded_rectangle((cx - 70, cy - 26, cx + 70, cy + 26), radius=20, fill=(170, 100, 50), outline=CONTORNO, width=4)
            d.rectangle((cx - 60, cy - 6, cx + 60, cy + 6), fill=(140, 136, 124))
            d.arc((cx - 100, cy - 10, cx + 100, cy + 40), 10, 170, fill=(120, 106, 76), width=3)
        # espuma no casco
        for k in range(18):
            fase = (t * 0.7 + k * 0.13) % 1
            y = 1240 + fase * 300
            x = 300 - (y - 1240) * 0.52 + 30 * math.sin(k * 2.1 + t * 3)
            r = 10 + 16 * (1 - fase)
            d.ellipse((x - r, y - r * 0.5, x + r, y + r * 0.5), fill=(200, 196, 180))
        self._neblina(img, t, 230, 0.38, 30, self.neb_b)
        return img

    # ================================================ BILHETE (mãos do POV)
    def _prep_bilhete(self):
        tw, th = 620, 900
        tk = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        d = ImageDraw.Draw(tk)
        # papel térmico com picote serrilhado no topo
        pts = [(0, 30)] + [(x, 30 + (12 if (x // 20) % 2 else 0)) for x in range(0, tw + 1, 20)] + [(tw, th), (0, th)]
        d.polygon(pts, fill=(238, 236, 226, 255), outline=CONTORNO + (255,))
        tinta = (40, 40, 44, 255)
        apagada = (90, 90, 94, 255)
        _texto_centro(d, tw / 2, 70, "BALSA 3", fonte("anton", 86), tinta)
        _texto_centro(d, tw / 2, 180, "TRAVESSIA 04:50", fonte("black", 44), tinta)
        _texto_centro(d, tw / 2, 236, "PEDESTRE · 22/12", fonte("xb", 34), apagada)
        d.line((40, 300, tw - 40, 300), fill=apagada, width=3)
        _texto_centro(d, tw / 2, 320, "PASSAGEIRO Nº", fonte("black", 50), tinta)
        _texto_centro(d, tw / 2, 380, "13", fonte("anton", 270), tinta)
        d.line((40, 720, tw - 40, 720), fill=apagada, width=3)
        rr = random.Random(13)
        x = 70
        while x < tw - 70:  # código de barras
            wb = rr.choice((3, 4, 7, 9))
            d.rectangle((x, 740, x + wb, 830), fill=tinta)
            x += wb + rr.choice((3, 5, 6))
        _texto_centro(d, tw / 2, 846, "VÁLIDO SÓ PARA ESTA TRAVESSIA", fonte("xb", 24), apagada)
        arr = np.asarray(tk).astype(np.float32)
        rng = np.random.default_rng(4)
        arr[..., :3] *= (1 + rng.standard_normal(arr.shape[:2])[..., None] * 0.025)
        self.ticket = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        self.ticket_lit = _iluminar(self.ticket, np.full((th, tw, 3), 1.0, np.float32) * np.array((1.0, 0.95, 0.84), np.float32) * 0.92)

    def plano_bilhete(self, t, lt, beat, estado):
        img = self.fundo_borrado.copy()
        escuro = Image.new("RGB", (W, H), (10, 9, 7))
        img = Image.blend(img, escuro, 0.25)
        self._neblina(img, t, 500, 0.35, 26, self.neb_b)
        # o bilhete tremendo no vento (e na mão)
        tensao = max(0.0, (estado.get("bpm", 100) - 100) / 50)
        ang = 3 * math.sin(t * 1.4) + 1.2 * math.sin(t * 7.3) * (0.4 + tensao)
        tk = self.ticket_lit.copy()
        dt = ImageDraw.Draw(tk)
        # gota de água pingando no bilhete e espalhando
        fase = (lt - 1.0)
        if fase > 0:
            r = min(46, 10 + fase * 60)
            dt.ellipse((420 - r, 560 - r * 0.8, 420 + r, 560 + r * 0.8), fill=(200, 198, 186, 170))
        rot = tk.rotate(ang, expand=True, resample=Image.BICUBIC)
        cx, cy = 540, 800
        sombra = Image.new("RGBA", rot.size, (0, 0, 0, 0))
        sombra.putalpha(_ganho(rot.split()[3], 0.45))
        img.paste((0, 0, 0), (int(cx - rot.width / 2 + 18), int(cy - rot.height / 2 + 24)), sombra.split()[3])
        img.paste(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)), rot)
        if fase < 0 and lt > 0.5:  # a gota caindo
            yg = 200 + (lt - 0.5) * 720
            d = ImageDraw.Draw(img)
            d.ellipse((cx + 100 - 7, yg - 12, cx + 100 + 7, yg + 12), fill=(210, 212, 204))
        # mãos segurando pela base: dedos atrás, polegares na frente
        d = ImageDraw.Draw(img)
        pele, esc = PELE, _tom(PELE, 0.78)
        tr = math.sin(t * 31) * 3 * tensao
        for lado in (-1, 1):
            bx = cx + lado * 270 + tr
            by = cy + 330 + math.sin(t * 1.4 + lado) * 6
            d.rounded_rectangle((bx - 150, by + 140, bx + 150, H + 40), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.rounded_rectangle((bx - 150, by + 140, bx + 150, by + 190), radius=20, fill=_tom(MANGA, 0.7))
            d.rounded_rectangle((bx - 110, by - 20, bx + 110, by + 200), radius=70, fill=pele, outline=CONTORNO, width=8)
            d.ellipse((bx - 60, by + 120, bx + 60, by + 180), fill=esc)
            # polegar por cima do bilhete
            px0, py0 = bx - lado * 60, by + 40
            px1, py1 = bx - lado * 120, by - 120 + math.sin(t * 1.7 + lado) * 4
            d.line((px0, py0, px1, py1), fill=CONTORNO, width=74)
            d.ellipse((px1 - 37, py1 - 37, px1 + 37, py1 + 37), fill=CONTORNO)
            d.line((px0, py0, px1, py1), fill=pele, width=58)
            d.ellipse((px1 - 29, py1 - 29, px1 + 29, py1 + 29), fill=pele)
            d.ellipse((px1 - 16, py1 - 24, px1 + 16, py1 + 4), fill=_tom(PELE, 1.12))
        return img

    # ================================================ PLANOS NOVOS (22/dez): para as Partes 2 a 5
    # popa (hélice e esteira), maquinas (casa de máquinas), marinheiro (close do rosto do Seu Ivo),
    # catraca (close da catraca com o contador de tambor), cima (convés visto de cima com os 12),
    # rampa (rampa de desembarque e o porto vazio) e submerso (o rio visto de dentro d'água).

    # ------------------------------------------------ POPA
    HZ_POPA = 600

    def _prep_popa(self):
        hz = self.HZ_POPA
        alb = Image.new("RGB", (W, H), AGUA)
        alb.paste(gradiente_vertical(W, hz + 10, (12, 11, 9), (74, 66, 50)), (0, 0))
        alb.paste(gradiente_vertical(W, H - hz, (62, 54, 38), (20, 17, 12)), (0, hz))
        d = ImageDraw.Draw(alb)
        rr = random.Random(71)
        pts = [(0, hz - 4)] + [(x, hz - 7 - 10 * abs(math.sin(x * 0.017 + 1)) - rr.uniform(0, 5)) for x in range(0, W + 30, 30)]
        d.polygon(pts + [(W, hz + 2), (0, hz + 2)], fill=(22, 20, 15))
        for k in range(150):
            y = hz + 6 + rr.random() ** 1.7 * 620
            x = rr.uniform(-40, W)
            d.line((x, y, x + 8 + (y - hz) * 0.3, y), fill=(76, 66, 46), width=max(1, int((y - hz) / 110)))
        d.polygon([(528, hz + 3), (552, hz + 3), (1020, 1240), (60, 1240)], fill=(72, 64, 47))  # esteira
        luz = _luz([(1010, 960, 620, 700, (1.0, 0.95, 0.82), 0.85, 1.3), (540, 1150, 700, 420, (0.9, 0.84, 0.7), 0.4, 1.5),
                    (540, 1700, 800, 400, (0.6, 0.55, 0.45), 0.3, 1.4)], (0.38, 0.35, 0.3))
        self.popa_fundo = _iluminar(alb, luz)
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(fr)
        d.rectangle((0, 1250, W, H), fill=(104, 72, 54, 255))
        _tex(fr, (0, 1250, W, H), 0.10, 72, 6, 2)
        d = ImageDraw.Draw(fr)
        for x in range(-1260, 2400, 200):  # emendas da chapa fugindo para o horizonte
            d.line((540 + (x - 540) * 0.2, 1250, x, H), fill=(80, 56, 42, 255), width=3)
        for y in (1320, 1420, 1570, 1770):
            d.line((0, y, W, y), fill=(80, 56, 42, 255), width=max(2, int((y - 1200) / 70)))
        for a, b in ((488, 330), (592, 750)):  # faixas amarelas
            d.polygon([(a - 8, 1250), (a + 8, 1250), (b + 40, H), (b - 40, H)], fill=FAIXA + (255,))
        d.rectangle((0, 1205, W, 1260), fill=CASCO + (255,), outline=CONTORNO + (255,), width=5)
        d.line((0, 1211, W, 1211), fill=_tom(CASCO, 1.4) + (255,), width=6)
        for x in (90, 330, 750, 990):  # postes da grade
            d.rectangle((x - 13, 1020, x + 13, 1210), fill=(176, 134, 54, 255), outline=CONTORNO + (255,), width=5)
        for y in (1040, 1125):
            d.line((0, y, W, y), fill=CONTORNO + (255,), width=26)
            d.line((0, y - 3, W, y - 3), fill=(196, 150, 60, 255), width=14)
            d.line((0, y - 8, W, y - 8), fill=(232, 192, 104, 255), width=4)
        # placa pendurada na grade
        d.rectangle((112, 1136, 308, 1198), fill=(220, 178, 40, 255), outline=CONTORNO + (255,), width=4)
        _texto_centro(d, 210, 1141, "NÃO SENTE", fonte("black", 24), (24, 20, 14))
        _texto_centro(d, 210, 1168, "NA GRADE", fonte("black", 24), (24, 20, 14))
        # boia pendurada
        bx, by = 870, 1095
        d.ellipse((bx - 66, by - 66, bx + 66, by + 66), fill=(236, 108, 40, 255), outline=CONTORNO + (255,), width=5)
        d.ellipse((bx - 30, by - 30, bx + 30, by + 30), fill=(0, 0, 0, 0), outline=CONTORNO + (255,), width=4)
        for a in (0.4, 2.0, 3.6, 5.2):
            d.line((bx + math.cos(a) * 32, by + math.sin(a) * 32, bx + math.cos(a) * 64, by + math.sin(a) * 64), fill=(235, 232, 220, 255), width=12)
        # cabeços com o cabo amarrado
        for cx, cy, e in ((230, 1430, 1.0), (850, 1460, 1.1)):
            d.ellipse((cx - 110 * e, cy + 20 * e, cx + 110 * e, cy + 70 * e), fill=(60, 58, 52, 255), outline=CONTORNO + (255,), width=4)
            for k in (-1, 1):
                x = cx + k * 55 * e
                d.rectangle((x - 30 * e, cy - 60 * e, x + 30 * e, cy + 45 * e), fill=(70, 68, 62, 255), outline=CONTORNO + (255,), width=4)
                d.ellipse((x - 30 * e, cy - 74 * e, x + 30 * e, cy - 46 * e), fill=(110, 106, 96, 255), outline=CONTORNO + (255,), width=4)
                d.line((x - 18 * e, cy - 50 * e, x - 18 * e, cy + 30 * e), fill=(120, 116, 106, 255), width=4)
            for k in range(3):
                d.line((cx - 85 * e, cy - 30 * e + k * 22 * e, cx + 85 * e, cy - 6 * e + k * 22 * e), fill=CONTORNO + (255,), width=int(20 * e))
                d.line((cx - 85 * e, cy - 30 * e + k * 22 * e, cx + 85 * e, cy - 6 * e + k * 22 * e), fill=(186, 158, 108, 255), width=int(12 * e))
        # cabo enrolado no chão
        for k in range(6):
            r = 150 - k * 22
            d.ellipse((200 - r, 1720 - r * 0.32, 200 + r, 1720 + r * 0.32), outline=CONTORNO + (255,), width=18)
            d.ellipse((200 - r, 1720 - r * 0.32, 200 + r, 1720 + r * 0.32), outline=(186, 158, 108, 255), width=10)
        d.line((350, 1720, 470, 1600, 500, 1470), fill=(186, 158, 108, 255), width=12)
        # mastro da bandeira com a luz de popa
        d.rectangle((1002, 690, 1018, 1250), fill=(60, 58, 52, 255), outline=CONTORNO + (255,), width=3)
        d.rounded_rectangle((986, 940, 1034, 990), radius=8, fill=(70, 68, 60, 255), outline=CONTORNO + (255,), width=4)
        self.popa_frente = _iluminar(fr, luz)
        self.glow_popa = brilho(150, (255, 246, 220), 1.0)

    def plano_popa(self, t, lt, beat, estado):
        hz = self.HZ_POPA
        off = self._desligado(beat, estado)
        img = self.popa_fundo.copy()
        d = ImageDraw.Draw(img)
        prog = self._prog_margem(beat)
        rr = random.Random(12)
        for k in range(10):  # margem de onde a balsa saiu, sumindo
            x, y = rr.uniform(30, W - 30), hz - 10 - rr.uniform(0, 6)
            img.paste((255, 214, 140), (int(x - 14), int(y - 14)), _ganho(self.glow_margem.split()[3], 0.08 + 0.7 * prog))
        d = ImageDraw.Draw(img)
        # espuma da esteira indo embora
        n = 8 if off else 44
        for k in range(n):
            fase = ((0.0 if off else t * 0.09) + k * 0.618) % 1
            dd = 1 + fase * 22
            lado = ((k * 0.37) % 1) * 2 - 1
            sx = 540 + lado * 460 / dd * (1 + dd * 0.12)
            sy = hz + 590 / dd
            r = 22 / dd + 3
            c = _tom((150, 142, 118), 1 - fase * 0.5)
            d.line((sx - r * 2.2, sy, sx + r * 2.2, sy + r * 0.15), fill=c, width=max(1, int(6 / dd ** 0.5)))
        # hélice embaixo d'água, girando no redemoinho
        cx, cy = 540, 985
        ov = Image.new("RGBA", (440, 200), (0, 0, 0, 0))
        do = ImageDraw.Draw(ov)
        a0 = (0.3 if off else t * 7.5)
        for k in range(3):
            a = a0 + k * 2 * math.pi / 3
            tx, ty = 220 + math.cos(a) * 170, 100 + math.sin(a) * 60
            nx, ny = -math.sin(a) * 40, math.cos(a) * 14
            do.polygon([(220, 100), (tx + nx, ty + ny), (tx - nx * 0.4, ty - ny * 0.4)], fill=(18, 16, 12, 150 if off else 110))
        do.ellipse((200, 88, 240, 112), fill=(20, 18, 14, 170))
        img.paste(ov, (cx - 220, cy - 100), ov)
        d = ImageDraw.Draw(img)
        if not off:
            for k in range(22):
                fase = (t * 1.4 + k * 0.29) % 1
                a = k * 2.4 + t * 2
                rx = 40 + fase * 230
                x, y = cx + math.cos(a) * rx, cy - 20 + math.sin(a) * rx * 0.25 - fase * 40
                r = 12 * (1 - fase) + 3
                d.ellipse((x - r, y - r * 0.45, x + r, y + r * 0.45), fill=_tom((176, 168, 146), 1 - fase * 0.4))
        else:  # motor parado: só anéis lentos na água
            for k in range(3):
                fase = (t * 0.25 + k / 3) % 1
                rx = 60 + fase * 260
                d.ellipse((cx - rx, cy - rx * 0.2, cx + rx, cy + rx * 0.2), outline=_tom((150, 140, 112), 1 - fase), width=2)
        img.paste(self.popa_frente, (0, 0), self.popa_frente)
        d = ImageDraw.Draw(img)
        # bandeirola batendo no vento
        pts = [(1004, 700)]
        for k in range(1, 9):
            u = k / 8
            pts.append((1004 - u * 190, 700 + u * 30 + 16 * math.sin(t * 6 - u * 5) * u))
        pts += [(1004 - 190, 760 + 16 * math.sin(t * 6 - 5)), (1004, 760)]
        d.polygon(pts, fill=(150, 46, 34), outline=CONTORNO)
        # luz branca de popa
        pis = 1.0 if (t * 1.7) % 6 > 0.1 else 0.5
        img.paste((255, 246, 220), (1010 - 150, 965 - 150), _ganho(self.glow_popa.split()[3], 0.8 * pis))
        d = ImageDraw.Draw(img)
        d.ellipse((996, 952, 1024, 978), fill=(255, 252, 236))
        # pegadas molhadas indo até a grade
        if beat.get("pegadas"):
            for k in range(8):
                aparece = lt - 0.2 - k * 0.38
                if aparece < 0:
                    break
                u = k / 7
                s = 1 - u * 0.6
                fx = 480 + 60 * u + (22 if k % 2 else -22) * s
                fy = 1860 - u * 590
                sw, sh = 34 * s, 16 * s
                d.ellipse((fx - sw, fy - sh, fx + sw, fy + sh), fill=(28, 20, 14))
                d.ellipse((fx - sw * 0.7, fy - sh * 2.6, fx + sw * 0.7, fy - sh * 1.2), fill=(28, 20, 14))
                d.arc((fx - sw * 0.8, fy - sh, fx + sw * 0.5, fy + sh * 0.5), 200, 320, fill=(180, 170, 140), width=3)
        if beat.get("vulto"):  # o 13º de pé na grade, de costas, olhando o rio
            vx = 560 + 6 * math.sin(t * 0.8)
            d.ellipse((vx - 130, 1250, vx + 130, 1290), fill=(50, 38, 28))
            _treze_em_pe(d, vx, 1262, 600)
            for k in range(5):
                fase = (t * 1.2 + k * 0.23) % 1
                gx = vx - 120 + k * 60
                gy = 1262 - 300 + fase * 300
                d.ellipse((gx - 4, gy - 7, gx + 4, gy + 7), fill=(170, 176, 170))
        self._neblina(img, t, 280, 0.5, 20, self.neb_a)
        self._neblina(img, t, 760, 0.35 if not off else 0.5, 36, self.neb_baixa)
        return img

    # ------------------------------------------------ CASA DE MÁQUINAS
    def _prep_maquinas(self):
        alb = Image.new("RGB", (W, H), (58, 54, 47))
        _tex(alb, (0, 0, W, 1420), 0.08, 81, 8, 8)
        d = ImageDraw.Draw(alb)
        for x in range(90, W, 180):  # cavernas do casco
            d.rectangle((x - 16, 0, x + 16, 1420), fill=(42, 39, 34), outline=CONTORNO, width=3)
            d.line((x - 9, 0, x - 9, 1420), fill=(80, 74, 63), width=3)
            for y in range(60, 1420, 90):
                d.ellipse((x + 22, y - 5, x + 32, y + 5), fill=(86, 80, 68))
        rr = random.Random(83)
        for k in range(30):  # ferrugem escorrendo
            x, y0, comp = rr.uniform(0, W), rr.uniform(200, 1100), rr.uniform(60, 260)
            d.line((x, y0, x + 3, y0 + comp), fill=(110, 64, 38), width=3)
        d.rectangle((0, 0, W, 90), fill=(30, 28, 24))
        for y, cor in ((125, (120, 116, 104)), (180, (142, 58, 34))):  # canos no teto
            d.line((0, y, W, y), fill=CONTORNO, width=40)
            d.line((0, y - 3, W, y - 3), fill=cor, width=28)
            d.line((0, y - 11, W, y - 11), fill=_tom(cor, 1.35), width=5)
            for x in range(140, W, 260):
                d.rectangle((x - 10, y - 26, x + 10, y + 26), fill=_tom(cor, 0.8), outline=CONTORNO, width=3)
        vx, vy = 900, 180  # registro (volante vermelho)
        d.ellipse((vx - 50, vy - 50, vx + 50, vy + 50), outline=CONTORNO, width=16)
        d.ellipse((vx - 50, vy - 50, vx + 50, vy + 50), outline=(190, 40, 30), width=9)
        for a in (0, 1.05, 2.1):
            d.line((vx + math.cos(a) * 48, vy + math.sin(a) * 48, vx - math.cos(a) * 48, vy - math.sin(a) * 48), fill=(160, 34, 26), width=6)
        # escotilha aberta (neblina lá em cima) e escada de marinheiro
        d.rectangle((40, 230, 230, 330), fill=(226, 220, 196), outline=CONTORNO, width=8)
        d.polygon([(40, 230), (230, 230), (200, 210), (70, 210)], fill=(80, 76, 68), outline=CONTORNO)
        for x in (70, 200):
            d.line((x, 300, x, 1430), fill=CONTORNO, width=18)
            d.line((x, 300, x, 1430), fill=(150, 146, 136), width=10)
        for y in range(360, 1430, 90):
            d.line((70, y, 200, y), fill=CONTORNO, width=14)
            d.line((70, y - 2, 200, y - 2), fill=(170, 166, 154), width=7)
        # placas
        d.rectangle((290, 380, 650, 510), fill=(220, 178, 40), outline=CONTORNO, width=6)
        for x in range(290, 650, 40):
            d.polygon([(x, 380), (x + 20, 380), (x + 8, 396), (x - 12, 396)], fill=(24, 20, 14))
        _texto_centro(d, 470, 406, "CASA DE MÁQUINAS", fonte("black", 31), (24, 20, 14))
        _texto_centro(d, 470, 452, "SÓ TRIPULAÇÃO", fonte("black", 30), (150, 30, 24))
        d.rectangle((310, 540, 610, 630), fill=(236, 232, 222), outline=CONTORNO, width=5)
        d.rectangle((318, 548, 602, 622), outline=(196, 40, 30), width=5)
        _texto_centro(d, 460, 552, "PERIGO", fonte("black", 34), (180, 34, 26))
        _texto_centro(d, 460, 592, "PARTES MÓVEIS", fonte("black", 22), (30, 26, 22))
        # painel de relógios
        d.rectangle((730, 380, 1040, 640), fill=(34, 34, 30), outline=CONTORNO, width=6)
        self.manometros = []
        for i, (rot, x) in enumerate((("ÓLEO", 790), ("TEMP", 885), ("RPM", 980))):
            d.ellipse((x - 42, 440, x + 42, 524), fill=(230, 226, 206), outline=(120, 116, 104), width=6)
            for k in range(7):
                a = -2.4 + k * 0.8
                d.line((x + math.cos(a - math.pi / 2) * 30, 482 + math.sin(a - math.pi / 2) * 30,
                        x + math.cos(a - math.pi / 2) * 38, 482 + math.sin(a - math.pi / 2) * 38), fill=(40, 40, 40), width=3)
            d.arc((x - 36, 446, x + 36, 518), -30, 10, fill=(200, 40, 30), width=6)
            _texto_centro(d, x, 540, rot, fonte("black", 22), (210, 204, 180))
            self.manometros.append((x, 482))
        d.text((750, 590), "MOTOR", font=fonte("black", 26), fill=(210, 204, 180))
        self.maq_led = (900, 606)
        d.ellipse((960, 320, 1020, 370), fill=(90, 30, 24), outline=CONTORNO, width=4)  # sinaleiro de alarme
        self.maq_alarme = (990, 345)
        # parada de emergência
        d.rectangle((860, 680, 1010, 830), fill=(220, 178, 40), outline=CONTORNO, width=5)
        _texto_centro(d, 935, 688, "PARADA", fonte("black", 26), (24, 20, 14))
        d.ellipse((895, 730, 975, 810), fill=(110, 20, 16), outline=CONTORNO, width=5)
        d.ellipse((900, 728, 970, 795), fill=(210, 40, 30), outline=CONTORNO, width=4)
        d.arc((910, 738, 960, 780), 200, 300, fill=(255, 140, 120), width=5)
        # piso de chapa xadrez
        d.rectangle((0, 1420, W, H), fill=(72, 67, 58))
        for y in range(1440, H, 34):
            for x in range((y // 34 % 2) * 30, W, 60):
                d.line((x, y, x + 18, y - 10), fill=(98, 92, 80), width=4)
        d.line((0, 1420, W, 1420), fill=CONTORNO, width=8)
        d.ellipse((520, 1620, 1020, 1760), fill=(26, 24, 20))  # poça de óleo e água do porão
        d.arc((560, 1630, 900, 1720), 200, 320, fill=(120, 110, 90), width=4)
        eng = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(eng)
        motor = (124, 56, 36, 255)
        ct = CONTORNO + (255,)
        d.polygon([(300, 900), (880, 900), (840, 830), (340, 830)], fill=_tom(motor[:3], 1.25) + (255,), outline=ct)
        d.rectangle((300, 900, 880, 1400), fill=motor, outline=ct, width=6)
        for x in range(340, 880, 70):
            d.line((x, 920, x, 1380), fill=_tom(motor[:3], 0.8) + (255,), width=6)
            d.line((x + 6, 920, x + 6, 1380), fill=_tom(motor[:3], 1.2) + (255,), width=2)
        for i in range(6):  # tampas de válvula
            x = 360 + i * 80
            d.rounded_rectangle((x, 790, x + 64, 850), radius=12, fill=(132, 130, 120, 255), outline=ct, width=4)
            d.line((x + 10, 800, x + 54, 800), fill=(190, 186, 170, 255), width=3)
        d.rectangle((320, 1400, 860, 1440), fill=_tom(motor[:3], 0.6) + (255,), outline=ct, width=4)
        for x in (340, 820):
            d.rectangle((x - 30, 1436, x + 30, 1470), fill=(50, 48, 44, 255), outline=ct, width=4)
        d.rectangle((470, 990, 710, 1060), fill=(206, 196, 168, 255), outline=ct, width=4)
        _texto_centro(d, 590, 1000, "DIESEL · 6 CIL.", fonte("black", 30), (40, 34, 26))
        _texto_centro(d, 590, 1034, "BALSA 3", fonte("xb", 18), (40, 34, 26))
        d.rectangle((664, 190, 716, 840), fill=(176, 166, 140, 255), outline=ct, width=5)  # escapamento com isolamento
        for y in range(220, 840, 60):
            d.line((664, y, 716, y), fill=(110, 100, 84, 255), width=5)
        d.rectangle((656, 820, 724, 850), fill=(70, 66, 60, 255), outline=ct, width=4)
        d.ellipse((140, 1010, 460, 1330), fill=(40, 38, 34, 255), outline=ct, width=6)  # volante
        d.ellipse((160, 1030, 440, 1310), outline=(84, 80, 72, 255), width=10)
        d.ellipse((245, 825, 355, 935), fill=(70, 68, 62, 255), outline=ct, width=5)  # alternador
        for k in range(5):
            d.line((258, 850 + k * 18, 342, 850 + k * 18), fill=(40, 38, 34, 255), width=3)
        luz = _luz([(470, 330, 640, 780, (1.0, 0.86, 0.6), 0.9, 1.3), (135, 270, 300, 420, (0.85, 0.86, 0.8), 0.55, 1.4),
                    (880, 520, 280, 280, (1.0, 0.9, 0.7), 0.25, 1.5)], (0.26, 0.25, 0.23))
        self.maq_fundo = {False: _iluminar(alb, luz), True: _iluminar(alb, luz * 0.62)}
        self.maq_motor = {False: _iluminar(eng, luz), True: _iluminar(eng, luz * 0.62)}

    def _desligado(self, beat, estado):
        return bool(beat.get("desligado", estado.get("desligado", False)) or beat.get("medidor_parado"))

    def plano_maquinas(self, t, lt, beat, estado):
        off = self._desligado(beat, estado)
        img = self.maq_fundo[off].copy()
        # lâmpada de gaiola balançando
        ang = 0.2 * math.sin(t * 1.1) + 0.05 * math.sin(t * 2.9)
        bx, by = 470 + math.sin(ang) * 230, 90 + math.cos(ang) * 230
        pis = 0.35 if off and int(t * 9) % 5 == 0 else 1.0
        img.paste((255, 206, 130), (int(bx - 180), int(by - 180)), _ganho(self.glow_lamp.split()[3], (0.45 if off else 0.75) * pis))
        d = ImageDraw.Draw(img)
        d.line((470, 90, bx, by - 30), fill=CONTORNO, width=5)
        d.ellipse((bx - 26, by - 30, bx + 26, by + 34), fill=(255, 232, 170) if pis > 0.5 else (150, 120, 80), outline=CONTORNO, width=4)
        for k in (-1, 0, 1):
            d.line((bx + k * 16, by - 30, bx + k * 16, by + 34), fill=(60, 56, 50), width=4)
        # motor tremendo
        sx = 0 if off else int(round(2.2 * math.sin(t * 71)))
        sy = 0 if off else int(round(1.8 * math.sin(t * 53)))
        mot = self.maq_motor[off]
        img.paste(mot, (sx, sy), mot)
        d = ImageDraw.Draw(img)
        # volante girando, correia correndo
        a0 = 0.7 if off else t * 2.6
        cx, cy = 300 + sx, 1170 + sy
        for k in range(6):
            a = a0 + k * math.pi / 3
            d.line((cx, cy, cx + math.cos(a) * 130, cy + math.sin(a) * 130), fill=(96, 92, 84), width=14)
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=(140, 136, 124), outline=CONTORNO, width=4)
        if not off:
            d.arc((cx - 120, cy - 120, cx + 120, cy + 120), math.degrees(a0) % 360, math.degrees(a0) % 360 + 50, fill=(170, 164, 150), width=4)
        for lado in (-1, 1):
            p0, p1 = (cx + lado * 150, cy), (300 + sx + lado * 55, 880 + sy)
            d.line((p0, p1), fill=CONTORNO, width=16)
            d.line((p0, p1), fill=(46, 44, 40), width=10)
            for k in range(5):
                u = ((0 if off else t * 1.6 * lado) + k / 5) % 1
                x, y = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
                d.line((x, y, x, y - 14), fill=(120, 116, 104), width=6)
        # ponteiros dos relógios
        for i, (gx, gy) in enumerate(self.manometros):
            alvo = -2.3 if off else (-0.2 + 0.5 * i + 0.12 * math.sin(t * (3 + i) + i) + 0.05 * math.sin(t * 17 + i))
            a = alvo - math.pi / 2
            d.line((gx, gy, gx + math.cos(a) * 32, gy + math.sin(a) * 32), fill=(190, 30, 24), width=5)
            d.ellipse((gx - 6, gy - 6, gx + 6, gy + 6), fill=(30, 30, 30))
        lx, ly = self.maq_led
        d.ellipse((lx - 12, ly - 12, lx + 12, ly + 12), fill=(255, 70, 40) if off and int(t * 3) % 2 else ((80, 230, 100) if not off else (60, 20, 16)))
        # alarme girando com o motor parado
        if off:
            ax, ay = self.maq_alarme
            a = t * 5
            img.paste(LED, (int(ax - 120), int(ay - 120)), _ganho(self.glow_led.split()[3].resize((240, 240)), 0.55 + 0.35 * math.sin(a)))
            feixe = Image.new("L", (W // 4, H // 4), 0)
            ex, ey = ax / 4 + math.cos(a) * 160, ay / 4 + math.sin(a) * 60 + 30
            ImageDraw.Draw(feixe).polygon([(ax / 4, ay / 4), (ex - 30, ey), (ex + 30, ey + 20)], fill=50)
            img.paste(LED, (0, 0), feixe.resize((W, H), Image.BILINEAR))
            d = ImageDraw.Draw(img)
            d.ellipse((ax - 24, ay - 20, ax + 24, ay + 20), fill=(255, 90, 60))
        else:  # fumaça vazando na junta do escapamento
            ov = Image.new("RGBA", (300, 500), (0, 0, 0, 0))
            do = ImageDraw.Draw(ov)
            for k in range(5):
                fase = (t * 0.35 + k / 5) % 1
                r = 20 + fase * 70
                x, y = 150 + 40 * math.sin(t + k) + fase * 60, 460 - fase * 420
                do.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=(170, 164, 150, int(90 * (1 - fase))))
            img.paste(ov, (560 + sx, 380 + sy), ov)
            d = ImageDraw.Draw(img)
        # água do porão balançando no chão
        for k in range(9):
            u = (k * 0.31 + t * 0.12) % 1
            x = 560 + u * 420
            y = 1650 + 50 * math.sin(k * 1.7 + t * 0.9)
            d.line((x, y, x + 50, y), fill=(130, 120, 96), width=3)
        if beat.get("pegadas"):  # pegadas molhadas descendo a escada até o motor
            for k in range(7):
                aparece = lt - 0.2 - k * 0.4
                if aparece < 0:
                    break
                fx = 150 + k * 70 + (14 if k % 2 else -14)
                fy = 1480 + k * 52
                d.ellipse((fx - 30, fy - 13, fx + 30, fy + 13), fill=(36, 34, 30))
                d.ellipse((fx - 20, fy - 38, fx + 20, fy - 20), fill=(36, 34, 30))
                d.arc((fx - 26, fy - 12, fx + 18, fy + 8), 200, 320, fill=(150, 146, 130), width=3)
        self._neblina(img, t, 180, 0.22, 18, self.neb_b)
        return img

    # ------------------------------------------------ MARINHEIRO (close do rosto do Seu Ivo)
    def _prep_marinheiro(self):
        base = self.fundo_borrado.copy()
        base = Image.blend(base, Image.new("RGB", (W, H), (12, 11, 9)), 0.35)
        d = ImageDraw.Draw(base)
        d.rectangle((40, 300, 330, 620), fill=(150, 112, 70))  # janela da cabine atrás, desfocada
        base = base.filter(ImageFilter.GaussianBlur(10))
        self.mar_fundo = base
        rr = random.Random(55)
        pts = [(540 + rr.uniform(-220, 220), 800 + rr.uniform(60, 260)) for _ in range(260)]
        self.mar_barba = [(x, y) for x, y in pts if ((x - 540) / 215) ** 2 + ((y - 785) / 260) ** 2 < 1
                          and (y > 1035 or abs(x - 540) > 105)][:90]  # queixo e bochechas, sem tampar a boca

    def plano_marinheiro(self, t, lt, beat, estado):
        img = self.mar_fundo.copy()
        self._neblina(img, t, 80, 0.45, 18, self.neb_a)
        s = 1.9
        cx, cy = 540 + 6 * math.sin(t * 0.6), 800
        fala = beat.get("voz") == "marinheiro"
        lant = bool(beat.get("lanterna"))
        expr = beat.get("expressao", "medo")
        olhar = (0.15 * math.sin(t * 0.9), 0.1) if not lant else (0.0, 0.0)
        personagem(img, cx, cy, s, t, pele=_tom(PELE, 0.85), cabelo=(92, 88, 82), roupa=COLETE, falando=fala,
                   olhar=olhar, expressao=expr)
        d = ImageDraw.Draw(img)
        lw = int(7 * s)
        for lado in (-1, 1):  # costeleta grisalha e rugas no canto do olho
            d.rectangle((cx + lado * 112 * s - 10 * s, cy - 60 * s, cx + lado * 112 * s + 10 * s, cy + 10 * s), fill=(150, 146, 138))
            ex = cx + lado * 92 * s
            for k in (-1, 0, 1):
                d.line((ex, cy + 5 * s + k * 12 * s, ex + lado * 22 * s, cy + 5 * s + k * 18 * s), fill=_tom(PELE, 0.6), width=4)
        d.line((cx - 60 * s, cy - 80 * s, cx + 60 * s, cy - 80 * s), fill=_tom(PELE, 0.65), width=4)  # testa franzida
        for x, y in self.mar_barba:  # barba por fazer
            d.ellipse((x - 3 + (cx - 540), y - 3, x + 3 + (cx - 540), y + 3), fill=(110, 92, 80))
        # boné azul úmido de neblina
        d.chord((cx - 140 * s, cy - 185 * s, cx + 140 * s, cy + 40 * s), 180, 360, fill=(36, 52, 74), outline=CONTORNO, width=lw)
        d.line((cx - 20 * s, cy - 180 * s, cx - 14 * s, cy - 86 * s), fill=(28, 40, 58), width=5)
        d.polygon([(cx - 150 * s, cy - 76 * s), (cx + 158 * s, cy - 76 * s), (cx + 128 * s, cy - 50 * s), (cx - 128 * s, cy - 50 * s)],
                  fill=(28, 40, 58), outline=CONTORNO)
        d.arc((cx - 130 * s, cy - 178 * s, cx + 130 * s, cy - 10 * s), 205, 300, fill=(90, 110, 140), width=6)
        for k in range(6):  # gotinhas na aba
            gx = cx - 120 * s + k * 48 * s
            fase = (t * 0.5 + k * 0.37) % 1
            d.ellipse((gx - 5, cy - 52 * s + fase * 30 - 5, gx + 5, cy - 52 * s + fase * 30 + 7), fill=(200, 204, 196))
        for k in (330, 430):  # faixas refletivas do colete
            d.rectangle((cx - 230 * s, cy + k * s, cx + 230 * s, cy + (k + 30) * s), fill=(214, 214, 204))
        # bafo no frio da madrugada
        ov = Image.new("RGBA", (420, 520), (0, 0, 0, 0))
        do = ImageDraw.Draw(ov)
        ritmo = 1.6 if fala else 0.9
        for k in range(3):
            fase = (t * ritmo * 0.5 + k / 3) % 1
            r = 20 + fase * 110
            x, y = 210 + 40 * math.sin(t + k) * fase, 470 - fase * 380
            do.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(226, 222, 206, int(80 * (1 - fase))))
        img.paste(ov, (int(cx - 210), int(cy + 98 * s - 470)), ov)
        d = ImageDraw.Draw(img)
        # lanterna na mão, embaixo: com "lanterna" ela ilumina o rosto por baixo
        lx, ly = cx + 250, 1500 + 10 * math.sin(t * 1.3)
        d.rounded_rectangle((lx - 90, ly + 60, lx + 90, H + 40), radius=50, fill=COLETE, outline=CONTORNO, width=8)
        d.ellipse((lx - 80, ly - 20, lx + 80, ly + 120), fill=_tom(PELE, 0.85), outline=CONTORNO, width=8)
        d.rounded_rectangle((lx - 34, ly - 160, lx + 34, ly + 40), radius=14, fill=(60, 60, 64), outline=CONTORNO, width=6)
        d.ellipse((lx - 40, ly - 182, lx + 40, ly - 146), fill=(255, 240, 200) if lant else (120, 116, 100), outline=CONTORNO, width=5)
        if lant:
            g = self.glow_lant.resize((700, 700))
            img.paste((255, 226, 170), (int(cx - 350), int(cy - 100)), _ganho(g.split()[3], 0.55 + 0.1 * math.sin(t * 9)))
        else:
            img.paste((255, 226, 170), (int(lx - 200), int(ly - 360)), _ganho(self.glow_lant.split()[3], 0.5))
        return img

    # ------------------------------------------------ CATRACA (close do contador de tambor)
    def _prep_catraca(self):
        alb = Image.new("RGB", (W, H), CREME)
        _tex(alb, (0, 0, W, 1500), 0.06, 91, 6, 6)
        d = ImageDraw.Draw(alb)
        for x in (0, 540, W):
            d.line((x, 0, x, 1500), fill=(150, 140, 116), width=6)
            for y in range(40, 1500, 70):
                for o in (-12, 12):
                    d.ellipse((x + o - 6, y - 6, x + o + 6, y + 6), fill=(176, 166, 140), outline=(120, 110, 90))
        rr = random.Random(92)
        for k in range(20):
            x, y0, comp = rr.uniform(10, W - 10), rr.uniform(0, 1100), rr.uniform(80, 300)
            d.line((x, y0, x + 2, y0 + comp), fill=(156, 100, 62), width=3)
        # placas abaixo da faixa do HUD (selo PARTE e medidores ficam em cima, até ~y 230 com o close)
        d.rectangle((70, 330, 640, 540), fill=(210, 160, 36), outline=CONTORNO, width=6)
        d.rectangle((84, 344, 626, 526), outline=(30, 26, 20), width=4)
        _texto_centro(d, 355, 352, "UM GIRO", fonte("anton", 90), (24, 20, 14))
        _texto_centro(d, 355, 464, "UM PASSAGEIRO", fonte("black", 44), (24, 20, 14))
        d.rectangle((690, 380, 1010, 490), fill=(236, 232, 222), outline=CONTORNO, width=5)
        _texto_centro(d, 850, 394, "CATRACA 1", fonte("black", 38), (30, 26, 22))
        _texto_centro(d, 850, 442, "EMBARQUE · BALSA 3", fonte("xb", 24), (120, 30, 24))
        d.rectangle((0, 1500, W, H), fill=(104, 72, 54))
        _tex(alb, (0, 1500, W, H), 0.10, 93, 8, 2)
        d = ImageDraw.Draw(alb)
        d.line((0, 1500, W, 1500), fill=CONTORNO, width=8)
        d.polygon([(650, H), (740, 1500), (790, 1500), (740, H)], fill=FAIXA)
        # pedestal da catraca (frente, lado e tampa)
        d.polygon([(200, 1560), (640, 1560), (740, 1520), (300, 1520)], fill=(40, 30, 24))  # sombra
        d.polygon([(640, 820), (740, 770), (740, 1500), (640, 1540)], fill=(104, 104, 98), outline=CONTORNO)
        d.polygon([(180, 820), (640, 820), (740, 770), (290, 770)], fill=(190, 190, 182), outline=CONTORNO)
        d.rectangle((180, 820, 640, 1540), fill=(150, 150, 144), outline=CONTORNO, width=6)
        _tex(alb, (186, 826, 634, 1534), 0.05, 94, 200, 2)
        d = ImageDraw.Draw(alb)
        d.rectangle((220, 880, 600, 1050), fill=(20, 20, 20), outline=CONTORNO, width=6)  # janela do contador
        d.rectangle((210, 840, 610, 876), fill=(60, 60, 58))
        _texto_centro(d, 410, 842, "PASSAGENS", fonte("black", 28), (220, 216, 200))
        self.cat_janela = (232, 892, 588, 1038)
        d.rectangle((260, 1110, 560, 1136), fill=(14, 14, 14), outline=CONTORNO, width=3)  # boca do bilhete
        d.ellipse((330, 1190, 490, 1350), fill=(40, 40, 42), outline=CONTORNO, width=6)  # leitor
        d.ellipse((370, 1230, 450, 1310), outline=(90, 90, 92), width=6)
        d.rectangle((220, 1400, 600, 1470), fill=(16, 14, 12), outline=CONTORNO, width=5)
        self.cat_led = (220, 1400, 600, 1470)
        for x, y in ((200, 840), (620, 840), (200, 1520), (620, 1520)):
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(120, 116, 110), outline=CONTORNO, width=2)
        self.cat_cubo = (690, 900)
        d.ellipse((640, 850, 740, 950), fill=(120, 120, 114), outline=CONTORNO, width=6)
        luz = _luz([(540, 60, 800, 900, (1.0, 0.88, 0.64), 0.85, 1.3), (410, 960, 360, 260, (1.0, 0.5, 0.4), 0.2, 1.5),
                    (850, 1300, 500, 600, (0.7, 0.66, 0.56), 0.3, 1.4)], (0.32, 0.3, 0.27))
        self.cat_fundo = _iluminar(alb, luz)
        tk = Image.new("RGBA", (220, 260), (0, 0, 0, 0))
        dt = ImageDraw.Draw(tk)
        dt.polygon([(0, 0), (220, 0), (220, 250)] + [(x, 250 + (8 if (x // 20) % 2 else 0)) for x in range(220, -1, -20)], fill=(226, 222, 208, 255),
                   outline=CONTORNO + (255,))
        _texto_centro(dt, 110, 30, "PASSAGEIRO Nº", fonte("black", 22), (50, 50, 54))
        _texto_centro(dt, 110, 64, "13", fonte("anton", 120), (40, 40, 44))
        self.cat_ticket = tk

    def plano_catraca(self, t, lt, beat, estado):
        img = self.cat_fundo.copy()
        d = ImageDraw.Draw(img)
        n = int(estado.get("contador", 12))
        antes = int(estado.get("contador_antes", n))
        # tambores do contador (o último rola quando a contagem muda)
        x0, y0, x1, y1 = self.cat_janela
        jan = Image.new("RGB", (x1 - x0, y1 - y0), (12, 12, 12))
        dj = ImageDraw.Draw(jan)
        f = fonte("anton", 112)
        dw = (x1 - x0) / 4
        hh = y1 - y0
        rola = _ease((lt - 0.3) / 0.6) if antes != n else 1.0
        for i in range(4):
            novo, velho = f"{n:04d}"[i], f"{antes:04d}"[i]
            cx = dw * i + dw / 2
            dj.rectangle((dw * i + 4, 0, dw * (i + 1) - 4, hh), fill=(28, 28, 28))
            if novo != velho and rola < 1:
                _texto_centro(dj, cx, 4 - rola * hh, velho, f, (236, 232, 220))
                _texto_centro(dj, cx, 4 + (1 - rola) * hh, novo, f, (236, 232, 220))
            else:
                _texto_centro(dj, cx, 4, novo, f, (236, 232, 220) if i < 3 or n == 12 else (255, 90, 60))
            dj.rectangle((dw * i + 4, 0, dw * (i + 1) - 4, 14), fill=(6, 6, 6))
            dj.rectangle((dw * i + 4, hh - 14, dw * (i + 1) - 4, hh), fill=(6, 6, 6))
        img.paste(jan, (x0, y0))
        d = ImageDraw.Draw(img)
        d.line((x0 + 10, y0 + 18, x1 - 10, y0 + 18), fill=(90, 90, 86), width=2)
        # LED do pedestal e anel do leitor
        a0, b0, a1, b1 = self.cat_led
        bloqueia = n >= 13
        cor = LED if bloqueia else (80, 230, 110)
        txt = "AGUARDE" if bloqueia else "LIBERADO"
        if not bloqueia or int(t * 2.5) % 2:
            _texto_centro(d, (a0 + a1) / 2, a0 * 0 + b0 + 10, txt, fonte("black", 44), cor)
        d.ellipse((370, 1230, 450, 1310), outline=cor if int(t * 3) % 2 or not bloqueia else (60, 20, 16), width=6)
        # bilhete saindo da boca, tremendo no vento
        rot = self.cat_ticket.rotate(2.5 * math.sin(t * 2.3) + 1.2 * math.sin(t * 7.1), resample=Image.BICUBIC, expand=True)
        img.paste(rot, (300 - (rot.width - 220) // 2, 1124), rot)
        d = ImageDraw.Draw(img)
        # braços da catraca: balançam com a balsa; com "giro" dão uma volta sozinhos (ninguém passou)
        hx, hy = self.cat_cubo
        a = 0.04 * math.sin(t * 1.1)
        if beat.get("giro"):
            a += 2 * math.pi / 3 * _ease((lt - 0.6) / 0.9)
        pontas = []
        for k in range(3):
            ang = a + k * 2 * math.pi / 3
            ex, ey = hx + 120 + math.cos(ang) * 260, hy + math.sin(ang) * 210
            pontas.append((ex, ey))
            d.line((hx, hy, ex, ey), fill=CONTORNO, width=40)
            d.line((hx, hy, ex, ey), fill=(170, 170, 162), width=28)
            d.line((hx, hy - 6, ex, ey - 6), fill=(226, 226, 218), width=6)
            d.ellipse((ex - 24, ey - 24, ex + 24, ey + 24), fill=(150, 150, 144), outline=CONTORNO, width=5)
        d.ellipse((hx - 46, hy - 46, hx + 46, hy + 46), fill=(140, 140, 134), outline=CONTORNO, width=6)
        d.ellipse((hx - 16, hy - 16, hx + 16, hy + 16), fill=(90, 90, 86))
        if beat.get("molhada"):  # mão molhada na tampa
            mx, my = 420, 795
            d.ellipse((mx - 50, my - 22, mx + 50, my + 22), fill=(120, 124, 122))
            for k in range(4):
                d.ellipse((mx - 50 + k * 28, my - 52, mx - 32 + k * 28, my - 20), fill=(120, 124, 122))
            d.ellipse((mx + 46, my - 30, mx + 76, my - 8), fill=(120, 124, 122))
            for k in range(3):
                fase = (t * 0.6 + k * 0.33) % 1
                xx = mx - 30 + k * 30
                d.line((xx, 820, xx, 820 + fase * 160), fill=(120, 126, 124), width=4)
        if beat.get("colete"):  # colete podre pendurado no braço da catraca
            ex, ey = max(pontas, key=lambda p: p[0])
            px_, py_ = hx + (ex - hx) * 0.7, hy + (ey - hy) * 0.7
            bal = 0.08 * math.sin(t * 1.4)
            pts = [(px_ - 70, py_ + 10), (px_ + 70, py_ + 10), (px_ + 90 + 300 * bal, py_ + 330), (px_ - 90 + 300 * bal, py_ + 330)]
            d.polygon(pts, fill=COLETE_VELHO, outline=CONTORNO)
            d.polygon([(px_ - 30, py_ + 10), (px_ + 30, py_ + 10), (px_ + 20 + 120 * bal, py_ + 150), (px_ - 20 + 120 * bal, py_ + 150)], fill=(40, 42, 44))
            for k in (200, 270):
                d.line((px_ - 84 + k * bal, py_ + k, px_ + 84 + k * bal, py_ + k), fill=(150, 146, 132), width=12)
            for k in range(3):
                fase = (t * 1.1 + k * 0.3) % 1
                gx = px_ - 50 + k * 50 + 330 * bal
                gy = py_ + 340 + fase * 250
                d.ellipse((gx - 4, gy - 7, gx + 4, gy + 7), fill=(170, 176, 170))
        # gotas de condensação escorrendo na chapa
        for k in range(5):
            xg = 80 + k * 230
            fase = (t * 0.2 + k * 0.41) % 1
            yg = 380 + fase * 1000
            if 160 < xg < 1010 and 760 < yg < 1540 and 180 < xg < 740:
                continue
            d.line((xg, 380, xg, yg), fill=(170, 162, 136), width=2)
            d.ellipse((xg - 5, yg - 6, xg + 5, yg + 8), fill=(226, 222, 206))
        self._neblina(img, t, 1250, 0.3, 30, self.neb_baixa)
        return img

    # ------------------------------------------------ CIMA (o convés visto de cima)
    CIMA_FILAS = {4.2: 650, 2.9: 810, 2.0: 970, 1.35: 1130}
    CIMA_VOCE = (540, 1310)

    def _cima_x(self, X):
        return 540 + X * 118

    def _prep_cima(self):
        alb = Image.new("RGB", (W, H), AGUA)
        alb.paste(gradiente_vertical(W, H, (54, 47, 34), (28, 24, 17)), (0, 0))
        d = ImageDraw.Draw(alb)
        d.rounded_rectangle((110, 170, 970, 1570), radius=110, fill=CASCO, outline=CONTORNO, width=8)
        _tex(alb, (110, 170, 970, 1570), 0.12, 101, 4, 30)
        d = ImageDraw.Draw(alb)
        d.rounded_rectangle((146, 206, 934, 1534), radius=80, fill=(104, 72, 54), outline=CONTORNO, width=5)
        _tex(alb, (146, 206, 934, 1534), 0.09, 102, 6, 2)
        d = ImageDraw.Draw(alb)
        for y in range(300, 1530, 115):
            d.line((150, y, 930, y), fill=(82, 58, 44), width=3)
        for x in (486, 594):
            d.rectangle((x - 6, 230, x + 6, 1520), fill=FAIXA)
        for x in (160, 920):  # guarda-corpo visto de cima
            d.line((x, 280, x, 1480), fill=CONTORNO, width=16)
            d.line((x, 280, x, 1480), fill=(196, 150, 60), width=9)
            for y in range(300, 1480, 120):
                d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(176, 134, 54), outline=CONTORNO, width=3)
        d.rectangle((300, 30, 780, 186), fill=(84, 76, 66), outline=CONTORNO, width=6)  # rampa
        for y in range(46, 186, 18):
            d.line((310, y, 770, y), fill=(64, 58, 50), width=4)
        d.rectangle((250, 176, 830, 206), fill=(70, 66, 60), outline=CONTORNO, width=4)
        d.rectangle((420, 112, 660, 150), fill=(220, 196, 60), outline=CONTORNO, width=3)
        _texto_centro(d, 540, 116, "PROIBIDO FICAR NA RAMPA", fonte("black", 20), (30, 26, 20))
        d.rectangle((560, 222, 640, 270), fill=(150, 150, 144), outline=CONTORNO, width=4)  # catraca
        self.cima_catraca = (600, 246)
        d.rectangle((806, 300, 936, 540), fill=(40, 34, 26))  # cabine: sombra e telhado
        d.rectangle((790, 284, 920, 524), fill=CREME, outline=CONTORNO, width=6)
        d.rectangle((800, 294, 910, 514), outline=(170, 160, 136), width=3)
        d.ellipse((830, 330, 880, 380), fill=(90, 86, 76), outline=CONTORNO, width=4)
        d.line((870, 450, 900, 300), fill=(50, 48, 44), width=4)
        d.ellipse((190, 400, 250, 460), fill=(50, 48, 44), outline=CONTORNO, width=4)  # mastro do holofote
        d.ellipse((232, 410, 270, 448), fill=(255, 240, 200), outline=CONTORNO, width=3)
        for cx in (230, 850):  # cabeços na popa
            for o in (-28, 28):
                d.ellipse((cx + o - 22, 1470, cx + o + 22, 1514), fill=(90, 88, 80), outline=CONTORNO, width=4)
        d.ellipse((140, 860, 220, 940), fill=(236, 108, 40), outline=CONTORNO, width=5)
        d.ellipse((164, 884, 196, 916), fill=(104, 72, 54), outline=CONTORNO, width=3)
        for y in self.CIMA_FILAS.values():  # bancos: assento e encosto (atrás, para o lado da popa)
            for a, b in ((178, 470), (610, 902)):
                d.rectangle((a, y - 12, b, y + 36), fill=MADEIRA, outline=CONTORNO, width=4)
                for k in range(1, 4):
                    d.line((a + 4, y - 12 + k * 12, b - 4, y - 12 + k * 12), fill=_tom(MADEIRA, 0.8), width=2)
                d.rectangle((a, y + 36, b, y + 50), fill=_tom(MADEIRA, 0.7), outline=CONTORNO, width=3)
        luz = _luz([(300, 640, 560, 700, (1.0, 0.94, 0.78), 0.75, 1.3), (760, 600, 280, 260, (1.0, 0.74, 0.4), 0.45, 1.5),
                    (540, 1250, 700, 500, (0.6, 0.55, 0.46), 0.3, 1.4)], (0.36, 0.33, 0.29))
        self.cima_luz = luz
        self.cima_fundo = _iluminar(alb, luz)
        gente = []
        for (dd, lista) in self.fileiras:
            for X, roupa, cabelo, tipo in lista:
                gente.append((self._cima_x(X), self.CIMA_FILAS[dd], roupa, cabelo, tipo))
        self.cima_frente_dela = gente.pop()  # a do banco da frente (some na Parte 4)
        camadas = {}
        for virados in (False, True):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            for x, y, roupa, cabelo, tipo in gente:
                _de_cima(dl, x, y, 34, roupa, cabelo, tipo, self._olha(x, y, virados))
            camadas[virados] = _iluminar(lay, luz)
        self.cima_gente = camadas
        tz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _de_cima(ImageDraw.Draw(tz), self._cima_x(self.treze[0]), self.CIMA_FILAS[1.35], 34, None, None, "treze", (0, -1))
        self.cima_treze = _iluminar(tz, luz)

    def _olha(self, x, y, virados):
        if not virados:
            return (0.0, -1.0)
        vx, vy = self.CIMA_VOCE
        n = math.hypot(vx - x, vy - y) or 1
        return ((vx - x) / n, (vy - y) / n)

    def plano_cima(self, t, lt, beat, estado):
        img = self.cima_fundo.copy()
        d = ImageDraw.Draw(img)
        off = self._desligado(beat, estado)
        vel = 0 if off else 1
        for k in range(36):  # correnteza dos dois lados
            u = (k * 0.618 + t * 0.12 * vel + (0.02 * t if off else 0)) % 1
            x = (18 + (k * 37) % 80) if k % 2 else (985 + (k * 29) % 80)
            y = u * H
            if 170 < y < 1570 and 100 < x < 980:
                continue
            d.line((x, y, x, y + 30 + 30 * u), fill=(92, 80, 56), width=3)
        if not off:  # esteira atrás da popa
            for k in range(18):
                fase = (t * 0.4 + k * 0.17) % 1
                x = 540 + (k % 5 - 2) * 60 * (0.6 + fase)
                y = 1580 + fase * 340
                r = 16 * (1 - fase) + 4
                d.line((x - r * 1.5, y, x + r * 1.5, y), fill=_tom((150, 142, 118), 1 - fase * 0.5), width=4)
        cx, cy = self.cima_catraca  # LED da catraca
        n = int(estado.get("contador", 12))
        d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=LED if int(t * 2) % 2 or n == 12 else LED_OFF)
        virados = bool(beat.get("virados"))
        if beat.get("pegadas"):  # saíram da água pela borda esquerda e vieram até você
            caminho = [(150, 720), (300, 740), (486, 760), (540, 980), (540, 1240)]
            for k in range(10):
                aparece = lt - 0.2 - k * 0.3
                if aparece < 0:
                    break
                u = k / 9 * (len(caminho) - 1)
                i = min(len(caminho) - 2, int(u))
                f_ = u - i
                x = caminho[i][0] + (caminho[i + 1][0] - caminho[i][0]) * f_
                y = caminho[i][1] + (caminho[i + 1][1] - caminho[i][1]) * f_
                o = 10 if k % 2 else -10
                d.ellipse((x - 11 + o, y - 16, x + 11 + o, y + 16), fill=(40, 32, 24))
        img.paste(self.cima_gente[virados], (0, 0), self.cima_gente[virados])
        if not (estado.get("vazio") or beat.get("vazio")):
            img.paste(self.cima_treze, (0, 0), self.cima_treze)
            tx, ty = self._cima_x(self.treze[0]), self.CIMA_FILAS[1.35]
            d = ImageDraw.Draw(img)
            for k in range(3):
                fase = (t * 0.8 + k / 3) % 1
                r = 30 + fase * 60
                d.ellipse((tx - r, ty + 20 - r * 0.4, tx + r, ty + 20 + r * 0.4), outline=_tom((150, 140, 112), 1 - fase), width=2)
        else:
            tx, ty = self._cima_x(self.treze[0]), self.CIMA_FILAS[1.35]
            d = ImageDraw.Draw(img)
            d.ellipse((tx - 44, ty - 6, tx + 44, ty + 30), fill=(58, 40, 26))
        # a mulher do banco da frente (com "some", ela some na neblina durante o beat)
        x, y, roupa, cabelo, tipo = self.cima_frente_dela
        alfa = 1.0 - (_ease((lt - 0.5) / 1.8) if beat.get("some") else 0.0)
        if alfa > 0.02:
            pe = Image.new("RGBA", (200, 220), (0, 0, 0, 0))
            _de_cima(ImageDraw.Draw(pe), 100, 140, 34, _tom(roupa, 0.85), _tom(cabelo, 0.85), "longo", self._olha(x, y, virados))
            pe.putalpha(_ganho(pe.split()[3], alfa))
            img.paste(pe, (int(x - 100), int(y - 140)), pe)
        # você, de pé no corredor, com o bilhete
        vx, vy = self.CIMA_VOCE
        d = ImageDraw.Draw(img)
        d.ellipse((vx - 70, vy - 30, vx + 70, vy + 36), fill=_tom(MANGA, 0.9), outline=CONTORNO, width=4)
        d.rectangle((vx + 50, vy - 70, vx + 80, vy - 30), fill=(232, 228, 214), outline=CONTORNO, width=2)
        d.ellipse((vx - 34, vy - 34, vx + 34, vy + 30), fill=(46, 36, 28), outline=CONTORNO, width=4)
        # Seu Ivo andando pelo corredor, com a lanterna varrendo os bancos
        if not beat.get("sem_marinheiro"):
            my = 880 + 150 * math.sin(t * 0.35)
            mx = 540 + 8 * math.sin(t * 1.2)
            ang = -math.pi / 2 + 1.1 * math.sin(t * 1.3) + (math.pi if virados else 0)
            feixe = Image.new("L", (W // 4, H // 4), 0)
            ex, ey = mx / 4 + math.cos(ang) * 110, my / 4 + math.sin(ang) * 110
            nx, ny = -math.sin(ang) * 40, math.cos(ang) * 40
            ImageDraw.Draw(feixe).polygon([(mx / 4, my / 4), (ex + nx, ey + ny), (ex - nx, ey - ny)], fill=70)
            img.paste((255, 230, 170), (0, 0), feixe.resize((W, H), Image.BILINEAR).filter(ImageFilter.BoxBlur(6)))
            d = ImageDraw.Draw(img)
            d.ellipse((mx - 62, my - 28, mx + 62, my + 30), fill=COLETE, outline=CONTORNO, width=4)
            d.line((mx - 58, my - 4, mx + 58, my - 4), fill=(214, 214, 204), width=6)
            d.ellipse((mx - 32, my - 32, mx + 32, my + 28), fill=(36, 52, 74), outline=CONTORNO, width=4)
            d.chord((mx - 26 + math.cos(ang) * 30, my - 20 + math.sin(ang) * 30, mx + 26 + math.cos(ang) * 30, my + 20 + math.sin(ang) * 30),
                    0, 360, fill=(28, 40, 58), outline=CONTORNO)
        self._neblina(img, t, 120, 0.42, 26, self.neb_a)
        self._neblina(img, t, 1000, 0.32, 40, self.neb_b)
        return img

    # ------------------------------------------------ RAMPA (desembarque e o porto vazio)
    def _prep_rampa(self):
        hz = 640
        alb = Image.new("RGB", (W, H), AGUA)
        alb.paste(gradiente_vertical(W, hz + 20, (12, 11, 9), (80, 72, 56)), (0, 0))
        alb.paste(gradiente_vertical(W, H - 980, (66, 58, 40), (24, 20, 14)), (0, 980))
        d = ImageDraw.Draw(alb)
        rr = random.Random(111)
        for k in range(26):  # mata atrás do porto
            x = rr.uniform(-60, W + 60)
            r = rr.uniform(50, 120)
            d.ellipse((x - r, hz - 40 - r, x + r, hz + 40), fill=(28, 26, 20))
        d.rectangle((0, hz, W, 990), fill=(60, 54, 42))  # chão do porto
        _tex(alb, (0, hz, W, 990), 0.12, 112, 6, 3)
        d = ImageDraw.Draw(alb)
        # rampa de concreto do porto entrando na água
        d.polygon([(400, 760), (680, 760), (790, 990), (290, 990)], fill=(140, 134, 120), outline=CONTORNO)
        for k in range(1, 9):
            u = k / 9
            y = 760 + u * 230
            d.line((400 - 110 * u, y, 680 + 110 * u, y), fill=(110, 104, 92), width=2 + int(u * 3))
        d.polygon([(310, 950), (770, 950), (790, 990), (290, 990)], fill=(70, 82, 50))  # limo
        # abrigo de espera
        d.polygon([(60, 640), (360, 640), (380, 670), (40, 670)], fill=(100, 94, 84), outline=CONTORNO)
        for x in (80, 340):
            d.rectangle((x - 7, 670, x + 7, 860), fill=(70, 66, 60), outline=CONTORNO, width=2)
        d.rectangle((110, 800, 310, 820), fill=MADEIRA, outline=CONTORNO, width=3)
        d.rectangle((150, 690, 300, 780), fill=(214, 206, 180), outline=CONTORNO, width=4)
        _texto_centro(d, 225, 696, "HORÁRIOS", fonte("black", 20), (30, 26, 22))
        _texto_centro(d, 225, 724, "1ª BALSA 04:50", fonte("black", 18), (150, 30, 24))
        for k in range(2):
            d.line((165, 756 + k * 10, 285, 756 + k * 10), fill=(120, 114, 100), width=3)
        # pórtico do porto com a placa
        for x in (410, 670):
            d.rectangle((x - 9, 650, x + 9, 770), fill=(70, 66, 60), outline=CONTORNO, width=3)
        d.rectangle((380, 640, 700, 690), fill=(220, 178, 40), outline=CONTORNO, width=4)
        _texto_centro(d, 540, 648, "DESEMBARQUE", fonte("black", 32), (24, 20, 14))
        # catraca de terra
        d.rectangle((690, 770, 740, 850), fill=(130, 130, 124), outline=CONTORNO, width=3)
        d.line((740, 790, 800, 800), fill=(170, 170, 162), width=8)
        self.rampa_catraca = (770, 796)
        # poste com a lâmpada de sódio
        d.rectangle((842, 560, 856, 900), fill=(60, 58, 52), outline=CONTORNO, width=2)
        d.line((849, 566, 790, 566), fill=(60, 58, 52), width=8)
        d.polygon([(770, 560), (812, 560), (806, 578), (776, 578)], fill=(70, 66, 60), outline=CONTORNO)
        self.rampa_lamp = (791, 582)
        # pórtico da balsa (primeiro plano) e a rampa de aço abaixada
        d.polygon([(250, 1180), (830, 1180), (1300, H), (-220, H)], fill=(88, 80, 70), outline=CONTORNO)
        for k in range(1, 16):
            u = (k / 16) ** 1.6
            y = 1180 + u * (H - 1180)
            xl, xr = 250 - 470 * u, 830 + 470 * u
            d.line((xl, y, xr, y), fill=CONTORNO, width=3 + int(u * 8))
            d.line((xl, y - 3 - u * 4, xr, y - 3 - u * 4), fill=(124, 116, 102), width=2 + int(u * 3))
        _tex(alb, (0, 1180, W, H), 0.08, 113, 8, 2)
        d = ImageDraw.Draw(alb)
        d.polygon([(250, 1180), (830, 1180), (820, 1200), (260, 1200)], fill=(60, 54, 48))
        for s, x in ((-1, 60), (1, 1020)):
            d.rectangle((x - 30, 260, x + 30, H), fill=(70, 66, 60), outline=CONTORNO, width=5)
            d.line((x - 18 * s, 270, x - 18 * s, H), fill=(110, 106, 96), width=4)
        d.rectangle((0, 250, W, 300), fill=(70, 66, 60), outline=CONTORNO, width=5)
        d.rectangle((330, 256, 750, 296), fill=(220, 196, 60), outline=CONTORNO, width=3)
        _texto_centro(d, 540, 262, "PROIBIDO FICAR NA RAMPA", fonte("black", 26), (30, 26, 20))
        for a, b in (((90, 300), (262, 1182)), ((990, 300), (818, 1182))):  # correntes
            for k in range(26):
                u = k / 25
                x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + math.sin(u * math.pi) * 40
                d.ellipse((x - 9, y - 13, x + 9, y + 13), outline=(40, 36, 32), width=5)
        luz = _luz([(540, 1500, 700, 800, (1.0, 0.94, 0.78), 0.55, 1.3), (791, 600, 360, 420, (1.0, 0.66, 0.3), 0.7, 1.4),
                    (540, 860, 420, 300, (1.0, 0.94, 0.8), 0.4, 1.4)], (0.34, 0.31, 0.27))
        self.rampa_fundo = _iluminar(alb, luz)
        y = np.arange(H, dtype=np.float32)
        perfil = np.clip(1 - (y - 600) / 560, 0, 1) * (y > 320) * 0.6
        self.rampa_neb = Image.fromarray(np.repeat((perfil * 255).astype(np.uint8)[:, None], W, axis=1), "L")
        self.glow_sodio = brilho(220, (255, 170, 80), 0.9)

    def plano_rampa(self, t, lt, beat, estado):
        img = self.rampa_fundo.copy()
        d = ImageDraw.Draw(img)
        for k in range(16):  # marolas entre a balsa e o porto
            u = (k * 0.618) % 1
            y = 995 + u * 180
            x = (k * 173 + t * 25 * (1 + u)) % (W + 200) - 100
            d.line((x, y, x + 30 + u * 70, y), fill=(110, 98, 70), width=1 + int(u * 3))
        for k in range(5):  # reflexo da lâmpada
            yy = 1000 + k * 32
            w_ = 20 + k * 12
            ox = 8 * math.sin(t * 2 + k)
            d.line((791 - w_ + ox, yy, 791 + w_ + ox, yy), fill=(200, 140, 70), width=3)
        for k in range(10):  # espuma batendo na rampa
            fase = (t * 0.8 + k * 0.1) % 1
            x = 300 + k * 50 + 14 * math.sin(k * 2.7 + t)
            y = 988 + (k % 3) * 6 - fase * 8
            d.line((x - 14 * (1 - fase) - 4, y, x + 14 * (1 - fase) + 4, y), fill=_tom((176, 168, 140), 1 - fase * 0.5), width=3)
        lx, ly = self.rampa_lamp
        pis = 0.4 if (t * 2.7) % 5 < 0.15 else 1.0
        img.paste((255, 170, 80), (lx - 220, ly - 220), _ganho(self.glow_sodio.split()[3], 0.7 * pis))
        d = ImageDraw.Draw(img)
        d.ellipse((lx - 12, ly - 6, lx + 12, ly + 8), fill=(255, 220, 150))
        for k in range(3):  # mariposas
            ax = lx + 50 * math.sin(t * (1.6 + k * 0.5) + k) + 10 * math.sin(t * 7 + k)
            ay = ly + 30 + 30 * math.sin(t * (2.3 + k) + k)
            asa = 5 + 4 * abs(math.sin(t * 30 + k))
            d.polygon([(ax, ay), (ax - asa * 1.5, ay - asa * 0.5), (ax - asa, ay + asa * 0.6)], fill=(50, 44, 36))
            d.polygon([(ax, ay), (ax + asa * 1.5, ay - asa * 0.5), (ax + asa, ay + asa * 0.6)], fill=(50, 44, 36))
        if beat.get("pegadas"):  # pegadas saindo da água e subindo a rampa do porto
            for k in range(7):
                if lt - 0.2 - k * 0.4 < 0:
                    break
                u = k / 6
                x, y = 540 + (10 if k % 2 else -10) * (1 - u * 0.5), 975 - u * 200
                s = 1 - u * 0.5
                d.ellipse((x - 14 * s, y - 7 * s, x + 14 * s, y + 7 * s), fill=(58, 50, 40))
        if beat.get("bilhete"):  # um bilhete em branco esperando no chão do porto
            bx, by = 600, 800
            a = 0.4 * math.sin(t * 2.1)
            d.polygon([(bx - 22, by - 8 + 6 * a), (bx + 22, by - 8 - 6 * a), (bx + 22, by + 12), (bx - 22, by + 12)], fill=(230, 226, 210), outline=CONTORNO)
            d.text((bx - 10, by - 6), "13", font=fonte("anton", 16), fill=(60, 60, 64))
        if beat.get("colete"):  # colete pendurado na catraca de terra
            cx, cy = self.rampa_catraca
            b = 4 * math.sin(t * 1.3)
            d.polygon([(cx - 16, cy), (cx + 16, cy), (cx + 22 + b, cy + 64), (cx - 22 + b, cy + 64)], fill=COLETE_VELHO, outline=CONTORNO)
            d.line((cx - 20 + b, cy + 44, cx + 20 + b, cy + 44), fill=(150, 146, 132), width=4)
            fase = (t * 1.2) % 1
            d.ellipse((cx + b - 2, cy + 70 + fase * 60, cx + b + 2, cy + 76 + fase * 60), fill=(170, 176, 170))
        img.paste(NEBLINA, (0, 0), _ganho(self.rampa_neb, 0.2 + 0.7 * self.grossa))
        self._neblina(img, t, 420, 0.35, 18, self.neb_a)
        self._neblina(img, t, 1150, 0.3, 34, self.neb_baixa)
        return img

    # ------------------------------------------------ SUBMERSO (o rio visto de dentro d'água)
    LINHA_AGUA = 780

    def _prep_submerso(self):
        la = self.LINHA_AGUA
        cima = Image.new("RGB", (W, H), AGUA)
        cima.paste(gradiente_vertical(W, la + 60, (10, 10, 8), (82, 74, 58)), (0, 0))
        d = ImageDraw.Draw(cima)
        d.polygon([(560, la + 60), (640, 120), (W, 60), (W, la + 60)], fill=CASCO_ESC, outline=CONTORNO)  # casco enorme
        _tex(cima, (560, 60, W, la + 60), 0.16, 121, 3, 30)
        d = ImageDraw.Draw(cima)
        for y in range(200, la, 110):
            d.line((620, y, W, y - 20), fill=_tom(CASCO_ESC, 0.75), width=4)
        d.text((680, 420), "BALSA 3", font=fonte("anton", 110), fill=(196, 182, 156))
        d.line((640, 120, W, 60), fill=(196, 150, 60), width=14)
        for x in range(680, W, 90):
            d.line((x, 116 - (x - 640) * 0.17, x, 60 - (x - 640) * 0.17), fill=(176, 134, 54), width=8)
        luz_c = _luz([(900, 40, 500, 500, (1.0, 0.94, 0.78), 0.8, 1.3)], (0.4, 0.37, 0.32))
        self.sub_cima = _iluminar(cima, luz_c)
        baixo = Image.new("RGB", (W, H), (20, 18, 12))
        baixo.paste(gradiente_vertical(W, H - la + 40, (70, 66, 42), (6, 6, 4)), (0, la - 40))
        d = ImageDraw.Draw(baixo)
        d.polygon([(560, la - 40), (W, la - 40), (W, 1300), (900, 1220), (700, 1050)], fill=(46, 30, 20), outline=CONTORNO)  # casco submerso
        rr = random.Random(122)
        for k in range(60):  # limo e cracas
            x, y = rr.uniform(620, W), rr.uniform(la, 1200)
            if y < la + (x - 560) * 0.0 + 0 or (x - 560) * 0.9 + la < y - 300:
                pass
            d.ellipse((x - 6, y - 4, x + 6, y + 4), fill=(66, 72, 44))
        for k in range(14):  # plantas no fundo
            x = rr.uniform(0, W)
            d.line((x, H, x + rr.uniform(-60, 60), H - rr.uniform(150, 380)), fill=(26, 30, 18), width=10)
        self.sub_baixo = baixo
        self.sub_casca = []

    def plano_submerso(self, t, lt, beat, estado):
        la = self.LINHA_AGUA
        img = self.sub_baixo.copy()
        # raios de luz do holofote atravessando a água
        raios = Image.new("L", (W // 4, H // 4), 0)
        dr = ImageDraw.Draw(raios)
        forca = int(60 * (1 - 0.6 * self.grossa))
        for k in range(5):
            x = 120 + k * 45 + 20 * math.sin(t * 0.5 + k)
            dr.polygon([(x, la / 4), (x + 18, la / 4), (x - 60 + k * 6, H / 4), (x - 100 + k * 6, H / 4)], fill=forca)
        img.paste((190, 180, 130), (0, 0), raios.resize((W, H), Image.BILINEAR).filter(ImageFilter.BoxBlur(10)))
        d = ImageDraw.Draw(img)
        for k in range(70):  # partículas em suspensão
            u = (k * 0.618) % 1
            x = (k * 151 + t * 14 * (0.5 + u)) % W
            y = la + 40 + ((k * 0.377 + t * 0.02) % 1) * (H - la - 40)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(120, 112, 80))
        for k in range(9):  # bolhas subindo (o seu fôlego)
            fase = (t * 0.6 + k * 0.13) % 1
            x = 520 + 50 * math.sin(k * 2.3 + t * 2) + k * 6
            y = 1600 - fase * (1600 - la)
            r = 6 + (k % 3) * 5
            d.ellipse((x - r, y - r, x + r, y + r), outline=(200, 196, 170), width=3)
            d.arc((x - r * 0.6, y - r * 0.6, x + r * 0.2, y + r * 0.2), 180, 270, fill=(240, 236, 220), width=2)
        if beat.get("mao"):  # a mão de colete podre subindo do escuro
            sobe = _ease(lt / 2.6)
            hx, hy = 330 + 30 * math.sin(t * 0.8), H + 120 - sobe * 640
            d.polygon([(hx - 60, hy + 80), (hx + 50, hy + 80), (hx + 90, H + 300), (hx - 40, H + 300)], fill=(30, 32, 34), outline=CONTORNO)
            d.rectangle((hx - 64, hy + 80, hx + 56, hy + 120), fill=COLETE_VELHO, outline=CONTORNO, width=4)  # alça do colete
            d.ellipse((hx - 58, hy - 40, hx + 52, hy + 100), fill=_tom(PELE_FRIA, 0.8), outline=CONTORNO, width=5)
            for k in range(4):
                ab = 10 * math.sin(t * 2 + k)
                fx = hx - 48 + k * 28
                d.rounded_rectangle((fx, hy - 130 - (k % 2) * 20 + ab, fx + 24, hy - 20), radius=12, fill=_tom(PELE_FRIA, 0.8), outline=CONTORNO, width=4)
            d.rounded_rectangle((hx + 44, hy - 40, hx + 110, hy - 14), radius=12, fill=_tom(PELE_FRIA, 0.8), outline=CONTORNO, width=4)
        # linha d'água ondulando: em cima, o ar com a neblina e o casco
        mask = Image.new("L", (W, H), 0)
        pts = [(0, 0), (W, 0)]
        for x in range(W, -1, -40):
            pts.append((x, la + 14 * math.sin(x * 0.012 + t * 2.2) + 6 * math.sin(x * 0.031 - t * 3.1)))
        ImageDraw.Draw(mask).polygon(pts, fill=255)
        cima = self.sub_cima.copy()
        self._neblina(cima, t, 260, 0.55, 22, self.neb_a)
        dc = ImageDraw.Draw(cima)
        x = 260 - ((t * 30) % 400)  # colete boiando na superfície
        dc.rounded_rectangle((x + 100, la - 30, x + 250, la + 10), radius=14, fill=(170, 100, 50), outline=CONTORNO, width=4)
        img.paste(cima, (0, 0), mask)
        d = ImageDraw.Draw(img)
        d.line(pts[2:], fill=(200, 194, 168), width=5)
        d.line([(px, py + 10) for px, py in pts[2:]], fill=(110, 102, 72), width=3)
        d.rounded_rectangle((x + 100, la + 6, x + 250, la + 40), radius=14, fill=(40, 30, 20))  # o colete visto de baixo
        return img

    # ================================================ ASSENTOS (Parte 2: a fileira que se vira)
    def _prep_assentos(self):
        img = Image.new("RGB", (W, H), BARRO)
        img.paste(gradiente_vertical(W, 700, (16, 14, 11), (62, 56, 42)), (0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1380, W, H), fill=(58, 46, 30))  # piso do convés
        for k in range(8):
            d.line((0, 1400 + k * 70, W, 1400 + k * 70 - 30), fill=(36, 28, 18), width=6)
        d.rectangle((0, 1380, W, 1420), fill=FAIXA)
        # encosto dos bancos com a placa de número, fileira em perspectiva rasa
        self.assento_pos = []
        for k in range(6):
            x = 90 + k * 170
            d.rounded_rectangle((x - 70, 980, x + 70, 1390), radius=26, fill=(86, 70, 46), outline=CONTORNO, width=6)
            d.rounded_rectangle((x - 34, 1040, x + 34, 1086), radius=8, fill=(214, 206, 178), outline=CONTORNO, width=4)
            d.text((x - 20, 1040), str(k * 2 + 1), font=fonte("black", 40), fill=CONTORNO)
            self.assento_pos.append(x)
        luz = _luz([(540, 200, 900, 700, (1.0, 0.93, 0.76), 0.6, 1.3)], (0.34, 0.31, 0.27))
        self.assentos = _iluminar(img, luz)

    def plano_assentos(self, t, lt, beat, estado):
        """Fileira de costas: as cabeças se viram para você, uma a uma (a que se vira com o rosto não aparece)."""
        img = self.assentos.copy()
        d = ImageDraw.Draw(img)
        cores = [(70, 84, 96), (110, 60, 52), (60, 96, 70), (96, 96, 104), (120, 100, 52), (66, 60, 90)]
        tipos = ["bone", "coque", "capuz", "lenco", "bone", "capuz"]
        for k, x in enumerate(self.assento_pos):
            giro = _ease((lt - 0.3 * k) / 0.9) if beat.get("viram") else 0.0
            dx = int(-24 * giro)
            _costas(d, x + dx, 860 + 4 * math.sin(t * 0.7 + k), 62, cores[k], (30, 24, 20), tipos[k], 300 + k)
            if giro > 0.6:  # cabeça virada: o lado do rosto é só sombra
                d.ellipse((x + dx - 60, 800, x + dx + 20, 920), fill=(8, 6, 5))
        # gotas pingando dos bancos e poça escorrendo no piso
        for k in range(7):
            fase = (t * 0.9 + k * 0.21) % 1
            gx = 130 + k * 140
            d.ellipse((gx - 5, 1100 + fase * 280 - 8, gx + 5, 1100 + fase * 280 + 10), fill=(150, 150, 140))
        pw = 260 + 40 * math.sin(t)
        d.ellipse((540 - pw, 1560, 540 + pw, 1640), fill=(22, 24, 24), outline=(70, 72, 66), width=3)
        self._neblina(img, t, 600, 0.35, 26, self.neb_baixa)
        return img

    # ================================================ GRADE (Parte 2: a mão que segura por fora)
    def _prep_grade(self):
        img = Image.new("RGB", (W, H), AGUA)
        img.paste(gradiente_vertical(W, 1000, (14, 12, 9), (72, 64, 48)), (0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1000, W, H), fill=(26, 22, 15))  # água escura embaixo
        d.polygon([(0, 1000), (W, 1000), (W, 1200), (0, 1280)], fill=CASCO_ESC, outline=CONTORNO)  # casco pintado
        _tex(img, (0, 1000, W, 1280), 0.16, 71, 3, 30)
        d = ImageDraw.Draw(img)
        d.text((120, 1060), "BALSA 3", font=fonte("anton", 90), fill=(200, 186, 160))
        for y in (700, 860):  # tubos do guarda-corpo
            d.line((0, y, W, y - 20), fill=CONTORNO, width=44)
            d.line((0, y - 4, W, y - 24), fill=(196, 150, 60), width=30)
            d.line((0, y - 12, W, y - 32), fill=(232, 194, 108), width=7)
        for x in (180, 600, 960):
            d.rectangle((x - 20, 640, x + 20, 1000), fill=(176, 134, 54), outline=CONTORNO, width=6)
        luz = _luz([(300, 260, 800, 900, (1.0, 0.93, 0.76), 0.6, 1.3)], (0.34, 0.31, 0.27))
        self.grade = _iluminar(img, luz)

    def plano_grade(self, t, lt, beat, estado):
        """Guarda-corpo da popa visto de fora: uma mão pálida e molhada agarra o tubo e a água pinga dela."""
        img = self.grade.copy()
        d = ImageDraw.Draw(img)
        sobe = _ease(lt / 1.4) if beat.get("mao") else 0.0
        hx, hy = 640 + 6 * math.sin(t * 1.5), 840 + (1 - sobe) * 360
        d.rounded_rectangle((hx - 40, hy, hx + 60, hy + 420), radius=30, fill=(30, 32, 34), outline=CONTORNO, width=5)  # manga
        d.ellipse((hx - 70, hy - 70, hx + 90, hy + 60), fill=PELE_FRIA, outline=CONTORNO, width=6)
        for k in range(4):
            fx = hx - 66 + k * 40
            d.rounded_rectangle((fx, hy - 130, fx + 34, hy - 10), radius=16, fill=PELE_FRIA, outline=CONTORNO, width=5)
        d.rounded_rectangle((hx + 60, hy - 20, hx + 130, hy + 6), radius=12, fill=PELE_FRIA, outline=CONTORNO, width=5)
        for k in range(5):
            fase = (t * 0.8 + k * 0.2) % 1
            gx = hx - 50 + k * 36
            d.ellipse((gx - 5, hy + 40 + fase * 480, gx + 5, hy + 62 + fase * 480), fill=(170, 170, 160))
        for k in range(14):  # espuma no casco
            fase = (t * 0.6 + k * 0.11) % 1
            x = 100 + k * 70
            d.ellipse((x - 20, 1230 + fase * 60, x + 20, 1250 + fase * 60), fill=(196, 192, 176))
        self._neblina(img, t, 500, 0.4, 24, self.neb_b)
        return img


    # ================================================ PLANOS NOVOS (Parte 3): treze_popa e risquinhos
    def _prep_risquinhos(self):
        img = Image.new("RGB", (W, H), (30, 22, 14))
        img.paste(gradiente_vertical(W, H, (34, 26, 16), (14, 11, 8)), (0, 0))
        _tex(img, (0, 0, W, H), 0.12, 131, 40, 3)
        d = ImageDraw.Draw(img)
        # prancheta de madeira com presilha e papel
        d.rounded_rectangle((90, 330, 990, 1560), radius=34, fill=(120, 84, 50), outline=CONTORNO, width=8)
        _tex(img, (96, 336, 984, 1554), 0.10, 132, 120, 2)
        d = ImageDraw.Draw(img)
        d.rectangle((150, 440, 930, 1500), fill=(226, 220, 198), outline=CONTORNO, width=5)
        d.rounded_rectangle((330, 380, 750, 470), radius=18, fill=(150, 150, 144), outline=CONTORNO, width=6)
        d.ellipse((520, 405, 560, 445), fill=(100, 100, 96), outline=CONTORNO, width=3)
        _texto_centro(d, 540, 500, "BALSA 3 · 04:50", fonte("anton", 64), (40, 36, 30))
        _texto_centro(d, 540, 580, "CONTAGEM DE PASSAGEIROS", fonte("black", 34), (90, 40, 30))
        d.line((190, 650, 890, 650), fill=(120, 110, 96), width=3)
        # doze risquinhos: grupos de 4 com o corte
        self.risc_x = []
        for g in range(3):
            gx = 230 + g * 220
            for k in range(4):
                x = gx + k * 34
                d.line((x, 720, x + 3, 900), fill=(36, 34, 40), width=8)
            d.line((gx - 14, 880, gx + 4 * 34 - 8, 740), fill=(36, 34, 40), width=8)
            self.risc_x.append(gx)
        # lugar do 13º
        self.risc_13 = (230 + 3 * 220 - 40, 720)
        d.line((190, 1010, 890, 1010), fill=(120, 110, 96), width=3)
        _texto_centro(d, 540, 1050, "RESPONSÁVEL: IVO", fonte("xb", 40), (60, 54, 46))
        _texto_centro(d, 540, 1120, "BALSEIRO HÁ 30 ANOS", fonte("xb", 30), (110, 100, 86))
        d.rectangle((190, 1230, 890, 1450), outline=(150, 40, 28), width=6)
        _texto_centro(d, 540, 1250, "SÓ DESEMBARCA", fonte("anton", 70), (150, 40, 28))
        _texto_centro(d, 540, 1340, "QUEM ESTÁ CONTADO", fonte("anton", 70), (150, 40, 28))
        luz = _luz([(540, 520, 760, 800, (1.0, 0.86, 0.6), 0.9, 1.2), (900, 300, 400, 500, (1.0, 0.3, 0.2), 0.35, 1.5)],
                   (0.3, 0.27, 0.24))
        self.risc_fundo = _iluminar(img, luz)

    def plano_risquinhos(self, t, lt, beat, estado):
        """Prancheta do Seu Ivo: doze risquinhos e o treze se riscando sozinho, com o lápis fantasma."""
        img = self.risc_fundo.copy()
        d = ImageDraw.Draw(img)
        x13, y13 = self.risc_13
        prog = _ease((lt - 0.25) / 1.1) if beat.get("risca") else 0.0
        tinta = (150, 24, 18)
        if prog > 0:
            d.line((x13, y13 + 20, x13 + 3 + 0, y13 + 20 + 190 * prog), fill=tinta, width=10)
            # o lápis aparece sozinho, só a ponta e um fio de grafite
            lx, ly = x13 + 3, y13 + 20 + 190 * prog
            d.polygon([(lx, ly), (lx + 34, ly - 130), (lx + 68, ly - 112)], fill=(230, 180, 60), outline=CONTORNO)
            d.polygon([(lx, ly), (lx + 10, ly - 38), (lx + 26, ly - 30)], fill=(220, 200, 160), outline=CONTORNO)
            d.polygon([(lx, ly), (lx + 4, ly - 12), (lx + 9, ly - 10)], fill=(40, 36, 40))
        # luz de aviso piscando na lateral e vibração do papel
        pisca = 0.5 + 0.5 * math.sin(t * 5)
        img.paste((255, 58, 32), (900 - 120, 340 - 120), _ganho(self.glow_led.split()[3], 0.35 + 0.35 * pisca))
        d = ImageDraw.Draw(img)
        for k in range(6):  # pingos caindo na folha
            fase = (t * 0.7 + k * 0.17) % 1
            gx = 250 + k * 120
            d.ellipse((gx - 5, 440 + fase * 1000 - 8, gx + 5, 440 + fase * 1000 + 10), fill=(150, 150, 142))
        self._neblina(img, t, 1100, 0.30, 20, self.neb_baixa)
        return img

    def _prep_treze_popa(self):
        self.tp_luz = _luz([(540, 900, 620, 900, (0.8, 0.8, 0.72), 0.35, 1.3)], (0.82, 0.8, 0.76))

    def plano_treze_popa(self, t, lt, beat, estado):
        """Popa vista de dentro da balsa: o 13º de pé na beira, de costas, pingando; a água corre atrás dele."""
        hz = self.HZ_POPA
        img = self.popa_fundo.copy()
        d = ImageDraw.Draw(img)
        for k in range(26):  # esteira
            fase = (t * 0.07 + k * 0.618) % 1
            dd = 1 + fase * 20
            lado = ((k * 0.37) % 1) * 2 - 1
            sx = 540 + lado * 460 / dd * (1 + dd * 0.12)
            sy = hz + 590 / dd
            d.line((sx - 9, sy, sx + 9, sy + 1), fill=_tom((150, 142, 118), 1 - fase * 0.5), width=2)
        ov = Image.new("RGB", (W, H), (0, 0, 0))
        dm = ImageDraw.Draw(ov)
        giro = _ease((lt - 0.4) / 1.2) if beat.get("vira") else 0.0
        cx = 540 + 8 * math.sin(t * 0.9) - 40 * giro
        _treze_em_pe(dm, cx, 1520, 1180)
        # máscara: tudo que a figura desenhou fora do preto puro
        arr = np.asarray(ov).sum(axis=2)
        figura = Image.fromarray(((arr > 3) * 255).astype(np.uint8), "L")
        escuro = _iluminar(ov, self.tp_luz)
        img.paste(escuro, (0, 0), figura)
        d = ImageDraw.Draw(img)
        for k in range(8):  # pingos da roupa
            fase = (t * 0.9 + k * 0.13) % 1
            gx = cx - 150 + k * 44
            d.ellipse((gx - 5, 1180 + fase * 330 - 8, gx + 5, 1180 + fase * 330 + 10), fill=(160, 160, 150))
        img.paste(self.popa_frente, (0, 0), self.popa_frente)
        pis = 1.0 if (t * 1.7) % 6 > 0.1 else 0.5
        img.paste((255, 246, 220), (1010 - 150, 965 - 150), _ganho(self.glow_popa.split()[3], 0.6 * pis))
        self._neblina(img, t, 560, 0.45, 22, self.neb_b)
        return img

    # ================================================ PLANOS NOVOS (Parte 4): frente e vidro
    def plano_frente(self, t, lt, beat, estado):
        """Fileira de costas: o banco da frente tem uma mulher que vai ficando transparente e some na neblina."""
        img = self.assentos.copy()
        d = ImageDraw.Draw(img)
        cores = [(70, 84, 96), (110, 60, 52), (60, 96, 70), (96, 96, 104), (120, 100, 52), (66, 60, 90)]
        tipos = ["bone", "coque", "capuz", "lenco", "bone", "capuz"]
        some = _ease((lt - 0.4) / 1.6) if beat.get("some") else 0.0
        for k, x in enumerate(self.assento_pos):
            if k == 1 and some > 0.95:
                continue
            ov = Image.new("RGB", (W, H), (0, 0, 0))
            dm = ImageDraw.Draw(ov)
            _costas(dm, x, 860 + 4 * math.sin(t * 0.7 + k), 62, cores[k], (30, 24, 20), tipos[k], 300 + k)
            if k == 1 and some > 0:
                arr = np.asarray(ov).astype(float) * (1 - some)
                ov = Image.fromarray(arr.astype(np.uint8))
            img.paste(ov, (0, 0), Image.fromarray(((np.asarray(ov).sum(axis=2) > 3) * 255).astype(np.uint8), "L"))
        d = ImageDraw.Draw(img)
        for k in range(7):
            fase = (t * 0.9 + k * 0.21) % 1
            gx = 130 + k * 140
            d.ellipse((gx - 5, 1100 + fase * 280 - 8, gx + 5, 1100 + fase * 280 + 10), fill=(150, 150, 140))
        self._neblina(img, t, 600, 0.35 + 0.35 * some, 26, self.neb_baixa)
        return img

    def plano_vidro(self, t, lt, beat, estado):
        """Vidro embaçado da cabine: um dedo escreve um nome que vai se apagando, letra por letra."""
        img = gradiente_vertical(W, H, (40, 42, 38), (18, 18, 16))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((90, 300, 990, 1500), radius=40, fill=(120, 126, 116), outline=CONTORNO, width=12)
        for k in range(9):  # gotas escorrendo no vidro
            fase = (t * 0.25 + k * 0.13) % 1
            gx = 150 + k * 100
            d.line((gx, 340 + fase * 700, gx + 3, 400 + fase * 760), fill=(170, 176, 166), width=5)
        nome = beat.get("nome", "MARLI")
        f = fonte("anton", 190)
        apaga = _ease((lt - 0.8) / 1.8) if beat.get("apaga") else 0.0
        n = len(nome)
        for i, ch in enumerate(nome):
            cor_v = int(236 - 100 * min(1.0, max(0.0, apaga * n - i * 0.7)))
            if cor_v <= 140:
                continue
            d.text((150 + i * 150, 760 + 6 * math.sin(t * 2 + i)), ch, font=f, fill=(cor_v, cor_v, cor_v - 6))
        dx = 150 + min(n, int(1 + lt * 3)) * 150
        d.rounded_rectangle((dx, 1010, dx + 54, 1240), radius=24, fill=PELE_FRIA, outline=CONTORNO, width=6)
        self._neblina(img, t, 800, 0.35, 22, self.neb_baixa)
        return img

    # ------------------------------------------------
    def desenhar(self, plano, t, lt, beat, estado):
        self.grossa = self._grossa(beat)
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
