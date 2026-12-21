"""Cenário da série Alerta Extremo: apartamento escuro no 7º andar, prédio da frente pela janela,
alerta vermelho no celular, lanterna que acende sozinha.

Paleta própria: azul-gelo da noite (#0A1220) + vermelho de alerta (#E8323C) + amarelo de janela acesa (#FFD36B).
Tudo o que é estático (céu, cidade, fachada, quarto, telas de fundo) é pintado uma vez no __init__;
desenhar() só anima por cima (chuva, neblina, cortinas, varal, LEDs, pombo, mariposas, sirene, a Moça).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, brilho, gradiente_vertical, fonte, personagem

# ------------------------------------------------------------------ paleta
CEU_ALTO = (5, 9, 18)
CEU_BAIXO = (20, 32, 54)
NUVEM = (14, 22, 38)
NUVEM_CL = (24, 36, 60)
CIDADE = (17, 27, 45)
CIDADE_JAN = (24, 36, 58)
FACHADA = (36, 48, 70)
REJUNTE = (24, 32, 48)
LAJE = (48, 62, 88)
ESCORRIDO = (27, 36, 54)
MOLDURA = (58, 70, 96)
VIDRO = (11, 17, 29)
REFLEXO = (40, 56, 84)
PERSIANA = (52, 58, 70)
CONTORNO = (5, 7, 12)
JANELA_ACESA = (255, 211, 107)
VERMELHO = (232, 50, 60)
PAREDE = (19, 25, 42)
PAREDE_FAIXA = (16, 21, 36)
CORTINA = (30, 38, 66)
CORTINA_ESC = (20, 26, 46)
MOLD_Q = (40, 48, 68)
PELE = (176, 124, 92)
MANGA = (26, 30, 46)
CORES_CORTINA = [(62, 38, 50), (36, 58, 60), (64, 58, 42), (44, 40, 70), (70, 48, 38), (40, 52, 44)]
CORES_ROUPA = [(84, 62, 96), (52, 84, 88), (104, 74, 60), (120, 116, 108), (60, 70, 110)]

LINHAS, COLUNAS = 7, 5
ALVO = (2, 2)  # janela da Moça (linha, coluna)

# quadro alto do quarto (sobra embaixo para "olhar pro chão")
HC = H + 300
OY = 60
JAN = (130, 360, 950, 1350)  # vão da janela do quarto
QX0, QY0, QCW, QCH = 250, 700, 116, 100  # prédio da frente visto do quarto
PCX, PCY, PCW, PCH = 540, 830, 560, 500  # prédio da frente de perto
SW, SH = 652, 1412  # tela do celular no plano alerta


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _c(cor, f):
    return tuple(max(0, min(255, int(v * f))) for v in cor)


def _mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _rot(pts, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def _cel_q(li, co):
    return (QX0 + co * QCW, QY0 + li * QCH, QCW, QCH)


def _cel_p(li, co):
    return (PCX - PCW / 2 + (co - ALVO[1]) * PCW, PCY - PCH / 2 + (li - ALVO[0]) * PCH, PCW, PCH)


def _geo(cel):
    x0, y0, cw, ch = cel
    wx0, wy0, wx1, wy1 = x0 + 0.19 * cw, y0 + 0.2 * ch, x0 + 0.81 * cw, y0 + 0.76 * ch
    fw = cw * 0.035
    return (wx0, wy0, wx1, wy1), (wx0 + fw, wy0 + fw, wx1 - fw, wy1 - fw)


def _ar_caixa(cel):
    x0, y0, cw, ch = cel
    (wx0, wy0, wx1, wy1), _ = _geo(cel)
    return (wx1 + cw * 0.035, wy1 - ch * 0.15, wx1 + cw * 0.185, wy1 - ch * 0.02)


def _desloca(cel, ox, oy):
    return (cel[0] - ox, cel[1] - oy, cel[2], cel[3])


def _layout():
    rnd = random.Random(7)
    tab = {}
    for li in range(LINHAS):
        for co in range(COLUNAS):
            tab[(li, co)] = {
                "cob": rnd.choice(["cortina", "cortina", "persiana", "vazia", "persiana"]),
                "acc": rnd.choice([None, None, "planta", "ar", "grade", "toldo", "sacada", "varal"]),
                "cor": rnd.choice(CORES_CORTINA), "abre": rnd.uniform(0.15, 0.5), "fase": rnd.uniform(0, 6.28),
            }
    # vizinhança da Moça, desenhada à mão (é o que aparece de perto)
    mao = {(1, 1): ("cortina", "planta"), (1, 2): ("persiana", "varal"), (1, 3): ("cortina", "ar"),
           (2, 1): ("vazia", "ar"), (2, 2): ("vazia", None), (2, 3): ("persiana", "toldo"),
           (3, 1): ("cortina", "sacada"), (3, 2): ("cortina", "grade"), (3, 3): ("cortina", "planta"),
           (0, 2): ("persiana", "ar"), (4, 2): ("persiana", None)}
    for k, (cob, acc) in mao.items():
        tab[k]["cob"], tab[k]["acc"] = cob, acc
    tab[(1, 2)]["abre"] = 0.35
    return tab


def _pastilha(w, h, ts, seed):
    """Fachada de pastilha com rejunte e manchas de umidade (numpy, uma vez só)."""
    rng = np.random.default_rng(seed)
    var = rng.uniform(-1, 1, (h // ts + 2, w // ts + 2)).astype(np.float32)
    tile = var[(np.arange(h) // ts)[:, None], (np.arange(w) // ts)[None, :]]
    m = Image.fromarray(rng.uniform(0, 255, (5, 4)).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    mancha = np.asarray(m).astype(np.float32) / 255
    f = 1 + 0.07 * tile - 0.22 * mancha
    arr = np.empty((h, w, 3), np.float32)
    for i in range(3):
        arr[..., i] = FACHADA[i] * f
    g = max(1, ts // 7)
    rej = ((np.arange(h) % ts) < g)[:, None] | ((np.arange(w) % ts) < g)[None, :]
    for i in range(3):
        canal = arr[..., i]
        canal[rej] = REJUNTE[i] * (1 - 0.2 * mancha[rej])
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


def _chuva(w, h, n, comp, alfa, seed, larg=2, cor=(170, 190, 225)):
    """Textura de chuva repetível na vertical (altura 2h), para rolar com crop."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rng.uniform(-40, w + 40), rng.uniform(0, h)
        L = comp * rng.uniform(0.6, 1.4)
        a = int(alfa * rng.uniform(0.35, 1))
        for dy in (-h, 0):
            d.line((x, y + dy, x - L * 0.16, y + dy + L), fill=cor + (a,), width=larg)
    dupla = Image.new("RGBA", (w, 2 * h))
    dupla.paste(im, (0, 0))
    dupla.paste(im, (0, h))
    return dupla


def _neblina(w, h, alfa, seed, cor=(110, 130, 165)):
    """Faixa de neblina repetível na horizontal (largura 2w)."""
    rng = np.random.default_rng(seed)
    baixa = rng.uniform(0, 1, (3, 6))
    baixa = np.concatenate([baixa, baixa, baixa[:, :1]], axis=1)
    m = Image.fromarray((baixa * 255).astype(np.uint8)).resize((2 * w + 2 * w // 6, h), Image.BICUBIC)
    a = np.asarray(m).astype(np.float32)[:, : 2 * w] / 255
    perfil = np.sin(np.linspace(0, math.pi, h))[:, None] ** 1.5
    arr = np.zeros((h, 2 * w, 4), np.uint8)
    arr[..., :3] = cor
    arr[..., 3] = (a * perfil * alfa).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _tinge(img, caixa, cor, a):
    caixa = tuple(int(v) for v in caixa)
    if caixa[2] <= caixa[0] or caixa[3] <= caixa[1] or a <= 0.01:
        return
    sub = img.crop(caixa)
    img.paste(Image.blend(sub, Image.new("RGB", sub.size, cor), min(1.0, a)), caixa[:2])


def _zoom(img, z, fx, fy):
    if z <= 1.001:
        return img
    x0, y0 = fx - fx / z, fy - fy / z
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + W / z, y0 + H / z))


# ------------------------------------------------------------------ janelas do prédio da frente
def _janela(d, cel, info, lw):
    """Janela estática (moldura, vidro, cortina/persiana, peitoril, escorrido, acessório)."""
    x0, y0, cw, ch = cel
    (wx0, wy0, wx1, wy1), (gx0, gy0, gx1, gy1) = _geo(cel)
    gw, gh = gx1 - gx0, gy1 - gy0
    lw2 = max(1, lw // 2)
    fase = info["fase"]
    acc = info["acc"]
    # escorrido de umidade abaixo do peitoril
    for k in range(3):
        sx = wx0 + (wx1 - wx0) * (0.14 + 0.3 * k) + (fase % 1) * cw * 0.04
        comp = ch * (0.08 + 0.06 * ((k + int(fase * 3)) % 3))
        d.rectangle((sx, wy1, sx + cw * 0.014, wy1 + comp), fill=ESCORRIDO)
    if acc == "sacada":
        d.rectangle((wx0 - cw * 0.07, wy0 - ch * 0.04, wx1 + cw * 0.07, wy1 + ch * 0.05), fill=_c(FACHADA, 0.7),
                    outline=CONTORNO, width=lw2)
    d.rectangle((wx0, wy0, wx1, wy1), fill=MOLDURA, outline=CONTORNO, width=lw)
    d.rectangle((gx0, gy0, gx1, gy1), fill=VIDRO, outline=CONTORNO, width=lw2)
    cob = info["cob"]
    if cob == "cortina":
        cor, ab = info["cor"], info["abre"]
        meio = (gx0 + gx1) / 2
        for lado in (-1, 1):
            borda = meio + lado * gw * ab / 2
            ext = gx0 if lado < 0 else gx1
            pts = [(ext, gy0), (borda, gy0), (borda - lado * gw * 0.05, gy0 + gh * 0.55), (borda + lado * gw * 0.04, gy1), (ext, gy1)]
            d.polygon(pts, fill=cor, outline=CONTORNO, width=lw2)
            for f in (0.35, 0.7):
                fx = ext + (borda - ext) * f
                d.line((fx, gy0 + 2, fx + lado * gw * 0.02, gy1 - 2), fill=_c(cor, 0.65), width=lw2 + 1)
        d.rectangle((gx0, gy0, gx1, gy0 + gh * 0.07), fill=_c(cor, 0.8))  # bandô
    elif cob == "persiana":
        desce = gh * (1 - info["abre"])
        d.rectangle((gx0, gy0, gx1, gy0 + desce), fill=PERSIANA)
        n = max(3, int(desce / max(3, gh * 0.085)))
        for k in range(1, n):
            y = gy0 + desce * k / n
            d.line((gx0, y, gx1, y), fill=_c(PERSIANA, 0.6), width=lw2)
        d.line((gx0, gy0 + desce, gx1, gy0 + desce), fill=CONTORNO, width=lw)
    else:  # vazia: só o escuro de dentro e a silhueta de uma luminária
        lx = gx0 + gw * 0.32
        d.line((lx, gy0, lx, gy0 + gh * 0.2), fill=(20, 28, 44), width=lw2)
        d.polygon([(lx - gw * 0.09, gy0 + gh * 0.34), (lx - gw * 0.04, gy0 + gh * 0.2), (lx + gw * 0.04, gy0 + gh * 0.2),
                   (lx + gw * 0.09, gy0 + gh * 0.34)], fill=(20, 28, 44))
        d.rectangle((gx0, gy0 + gh * 0.78, gx1, gy1), fill=(15, 22, 36))
    # montante da janela de correr e reflexos no vidro
    mx = (gx0 + gx1) / 2 + gw * 0.03
    d.line((mx, gy0, mx, gy1), fill=MOLDURA, width=max(2, int(cw * 0.018)))
    d.line((gx0 + gw * 0.66, gy0 + 3, gx0 + gw * 0.46, gy1 - 3), fill=REFLEXO, width=max(1, int(cw * 0.014)))
    d.line((gx0 + gw * 0.8, gy0 + 3, gx0 + gw * 0.64, gy1 - 3), fill=REFLEXO, width=lw2)
    # peitoril
    d.rectangle((wx0 - cw * 0.03, wy1 - ch * 0.005, wx1 + cw * 0.03, wy1 + ch * 0.035), fill=LAJE, outline=CONTORNO, width=lw2)
    if acc == "grade":
        n = 6
        for k in range(1, n):
            x = wx0 + (wx1 - wx0) * k / n
            d.line((x, wy0 - ch * 0.01, x, wy1), fill=(18, 22, 32), width=max(2, lw))
        for f in (0.25, 0.75):
            y = wy0 + (wy1 - wy0) * f
            d.line((wx0, y, wx1, y), fill=(18, 22, 32), width=max(2, lw))
        d.rectangle((wx0 - cw * 0.01, wy0 - ch * 0.02, wx1 + cw * 0.01, wy1 + ch * 0.005), outline=(18, 22, 32), width=max(2, lw))
    elif acc == "planta":
        for k, (fx, esc) in enumerate(((0.2, 1.0), (0.42, 0.7), (0.82, 0.85))):
            px = wx0 + (wx1 - wx0) * fx
            pw, ph = cw * 0.07 * esc, ch * 0.1 * esc
            base = wy1 + ch * 0.002
            for j in range(5):
                ang = -math.pi / 2 + (j - 2) * 0.45
                L = ch * (0.13 + 0.04 * ((j + k) % 3)) * esc
                tx, ty = px + math.cos(ang) * L, base - ph + math.sin(ang) * L
                d.polygon([(px - pw * 0.25, base - ph), (tx, ty), (px + pw * 0.25, base - ph)], fill=(30, 58, 48),
                          outline=CONTORNO, width=lw2)
            d.polygon([(px - pw, base - ph), (px + pw, base - ph), (px + pw * 0.75, base), (px - pw * 0.75, base)],
                      fill=(84, 46, 36), outline=CONTORNO, width=lw2)
    elif acc == "toldo":
        ty0, ty1 = wy0 - ch * 0.07, wy0 + ch * 0.08
        a0, a1 = wx0 - cw * 0.03, wx1 + cw * 0.03
        b0, b1 = wx0 - cw * 0.07, wx1 + cw * 0.07
        n = 8
        for k in range(n):
            ta, tb = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            ba, bb = b0 + (b1 - b0) * k / n, b0 + (b1 - b0) * (k + 1) / n
            d.polygon([(ta, ty0), (tb, ty0), (bb, ty1), (ba, ty1)], fill=(84, 40, 46) if k % 2 == 0 else (90, 86, 80))
        d.polygon([(a0, ty0), (a1, ty0), (b1, ty1), (b0, ty1)], outline=CONTORNO, width=lw)
        for k in range(n):  # babado
            ba = b0 + (b1 - b0) * k / n
            d.chord((ba, ty1 - ch * 0.025, ba + (b1 - b0) / n, ty1 + ch * 0.025), 0, 180,
                    fill=(84, 40, 46) if k % 2 == 0 else (90, 86, 80), outline=CONTORNO, width=lw2)
    elif acc == "sacada":
        top = wy0 + (wy1 - wy0) * 0.5
        sx0, sx1 = wx0 - cw * 0.07, wx1 + cw * 0.07
        d.rectangle((sx0, wy1 + ch * 0.02, sx1, wy1 + ch * 0.06), fill=LAJE, outline=CONTORNO, width=lw2)
        n = 14
        for k in range(n + 1):
            x = sx0 + (sx1 - sx0) * k / n
            d.line((x, top, x, wy1 + ch * 0.02), fill=(20, 24, 34), width=max(2, lw2 + 1))
        d.line((sx0, top, sx1, top), fill=(20, 24, 34), width=max(3, lw + 1))
    elif acc == "ar":
        ax0, ay0, ax1, ay1 = _ar_caixa(cel)
        aw, ah = ax1 - ax0, ay1 - ay0
        d.line((ax0 + aw * 0.15, ay1, ax0 + aw * 0.15 - aw * 0.15, ay1 + ah * 0.35), fill=CONTORNO, width=lw2 + 1)
        d.line((ax1 - aw * 0.15, ay1, ax1 - aw * 0.15 + aw * 0.15, ay1 + ah * 0.35), fill=CONTORNO, width=lw2 + 1)
        d.rectangle((ax0, ay0, ax1, ay1), fill=(70, 78, 96), outline=CONTORNO, width=lw)
        r = min(aw, ah) * 0.36
        cx, cy = ax0 + aw * 0.42, (ay0 + ay1) / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(34, 40, 54), outline=CONTORNO, width=lw2)
        for k in range(3):
            ang = k * 2.1
            d.line((cx, cy, cx + math.cos(ang) * r * 0.8, cy + math.sin(ang) * r * 0.8), fill=(60, 66, 82), width=lw2 + 1)
        for k in range(4):
            gx = ax0 + aw * (0.78 + k * 0.045)
            d.line((gx, ay0 + ah * 0.18, gx, ay1 - ah * 0.18), fill=(44, 50, 64), width=lw2)
        # cano de dreno descendo
        d.line((ax1 - aw * 0.1, ay1, ax1 - aw * 0.1, ay1 + ch * 0.22), fill=(22, 28, 40), width=lw2 + 1)
    elif acc == "varal":
        ly = wy1 + ch * 0.1
        for xx in (wx0 + (wx1 - wx0) * 0.04, wx1 - (wx1 - wx0) * 0.04):
            d.line((xx, wy1 + ch * 0.03, xx, ly), fill=(22, 26, 36), width=lw2 + 1)
        d.line((wx0 + (wx1 - wx0) * 0.04, ly, wx1 - (wx1 - wx0) * 0.04, ly), fill=(80, 88, 104), width=lw2)


ROUPAS = {
    "camiseta": [(-1, 0), (1, 0), (1.6, 0.45), (1.15, 0.8), (0.9, 0.55), (0.9, 2.0), (-0.9, 2.0), (-0.9, 0.55),
                 (-1.15, 0.8), (-1.6, 0.45)],
    "toalha": [(-0.9, 0), (0.9, 0), (0.95, 2.4), (-0.85, 2.35)],
    "meia": [(-0.3, 0), (0.3, 0), (0.3, 1.1), (0.85, 1.25), (0.8, 1.6), (-0.3, 1.5)],
    "bermuda": [(-0.9, 0), (0.9, 0), (1.0, 1.4), (0.15, 1.45), (0, 0.7), (-0.15, 1.45), (-1.0, 1.4)],
}


def _anima_janela(d, cel, info, t, lw, perto=False):
    """O que mexe em cada janela: LED do ar-condicionado, gota do dreno, roupa no varal."""
    acc = info["acc"]
    fase = info["fase"]
    x0, y0, cw, ch = cel
    if acc == "ar":
        ax0, ay0, ax1, ay1 = _ar_caixa(cel)
        on = ((t * 0.7 + fase) % 1.0) < 0.5
        r = max(1.5, cw * 0.009)
        lx, ly = ax1 - (ax1 - ax0) * 0.12, ay0 + (ay1 - ay0) * 0.2
        d.ellipse((lx - r, ly - r, lx + r, ly + r), fill=(110, 255, 150) if on else (30, 70, 44))
        if perto:  # gota do dreno caindo
            gx = ax1 - (ax1 - ax0) * 0.1
            k = (t * 0.9 + fase) % 1.0
            gy = ay1 + ch * 0.22 + k * k * ch * 0.6
            d.ellipse((gx - 4, gy - 6, gx + 4, gy + 6), fill=(120, 150, 190))
    elif acc == "varal":
        (wx0, wy0, wx1, wy1), _ = _geo(cel)
        ly = wy1 + ch * 0.1
        u = cw * 0.055
        vento = math.sin(t * 0.9 + fase) * 0.5 + 0.5
        for k, (fx, tipo) in enumerate(((0.16, "camiseta"), (0.42, "toalha"), (0.62, "meia"), (0.82, "bermuda"))):
            px = wx0 + (wx1 - wx0) * fx
            ang = (math.sin(t * 1.7 + k * 1.3 + fase) * 0.10 + 0.06) * (0.6 + 0.8 * vento)
            cor = _c(CORES_ROUPA[(k + int(fase)) % len(CORES_ROUPA)], 0.62)
            pts = _rot([(x * u, y * u) for x, y in ROUPAS[tipo]], px, ly, ang)
            d.polygon(pts, fill=cor, outline=CONTORNO, width=max(1, lw // 2 + 1))
            for s in (-0.5, 0.5):  # pregadores
                cx, cy = _rot([(s * u, 0)], px, ly, ang)[0]
                d.rectangle((cx - u * 0.12, cy - u * 0.25, cx + u * 0.12, cy + u * 0.15), fill=(200, 120, 70))


# ------------------------------------------------------------------ cenário
class Cenario:
    Y_LEGENDA = {"quarto": 1660, "predio": 1730, "alerta": 330, "lanterna": 1735}
    BALANCO = 0.4
    PLANO_FINAL = "lanterna"
    ESTADO_INICIAL = {"relogio": "03:00", "bpm": 90, "luz_frente": False}
    MAOS = {}  # as mãos do POV são desenhadas aqui, segurando o celular (alerta e lanterna)
    POEIRA = 22
    COR_POEIRA = (190, 205, 235)

    def __init__(self):
        self.tab = _layout()
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del x, y, dist, v
        # sprites de luz
        self.sp_verm = [brilho(640, VERMELHO, k) for k in (0.22, 0.36, 0.5)]
        self.sp_jan_q = brilho(150, JANELA_ACESA, 0.7)
        self.sp_jan_p = [brilho(460, JANELA_ACESA, k) for k in (0.2, 0.75)]
        self.sp_sirene_q = brilho(240, VERMELHO, 0.2)
        self.sp_sirene_p = brilho(560, VERMELHO, 0.14)
        self.sp_aviao = brilho(16, (255, 70, 70), 0.9)
        self.sp_tela = brilho(560, VERMELHO, 0.55)
        self.sp_flash = brilho(300, (235, 242, 255), 0.95)
        self.sp_halo = brilho(420, (220, 232, 255), 0.6)
        # camadas
        self.avioes = []
        self.base_q = self._base_quarto()
        jw, jh = JAN[2] - JAN[0], JAN[3] - JAN[1]
        self.chuva_q = _chuva(jw, jh, 260, 60, 80, 1)
        self.chuva_q_clara = _chuva(jw, jh, 260, 60, 200, 1, cor=(225, 235, 255))
        self.neb_q = _neblina(jw, 260, 70, 2)
        self.base_p = self._base_predio()
        self.chuva_p = _chuva(W, H, 420, 120, 70, 3, larg=3)
        self.neb_p = _neblina(W, 520, 60, 4)
        self._prep_lanterna()
        self._prep_alerta()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        vento = np.convolve(ruido, np.ones(300) / 300, "same") * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
        chuva = (ruido - np.convolve(ruido, np.ones(6) / 6, "same")) * 0.035 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * tt))
        transito = np.sin(2 * np.pi * 70 * tt) * 0.02 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * tt))
        return vento * 1.4 + transito + chuva

    def inicio_beat(self, beat, estado):
        antes = estado.get("luz_frente", False)
        depois = beat.get("luz_frente", antes)
        estado["luz_frente"] = depois
        estado["luz_evento"] = "acendeu" if depois and not antes else ("apagou" if antes and not depois else None)
        tela = beat.get("tela")
        if beat.get("tipo") == "tela" and tela:
            lista = estado.setdefault("alertas", [])
            if all(c != tela.get("corpo") for c, _ in lista):
                lista.append((tela.get("corpo", ""), estado.get("relogio", "03:00")))

    # ------------------------------------------------ pintura estática: quarto + vista
    def _base_quarto(self):
        fora = gradiente_vertical(W, HC, CEU_ALTO, CEU_BAIXO).convert("RGBA")
        d = ImageDraw.Draw(fora)
        rnd = random.Random(3)
        # nuvens baixas e pesadas
        for _ in range(9):
            cx, cy = rnd.uniform(0, W), rnd.uniform(380, 560)
            rw, rh = rnd.uniform(160, 340), rnd.uniform(22, 44)
            d.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=NUVEM)
            d.ellipse((cx - rw * 0.8, cy - rh * 1.1, cx + rw * 0.7, cy + rh * 0.1), fill=NUVEM_CL)
        # cidade ao fundo, toda apagada
        x = 90
        while x < 1000:
            bw, top = rnd.uniform(40, 110), rnd.uniform(470, 640)
            d.rectangle((x, top, x + bw, 1400), fill=CIDADE, outline=(12, 18, 30), width=2)
            for yy in range(int(top) + 12, 1300, 20):
                for xx in range(int(x) + 7, int(x + bw) - 8, 15):
                    if rnd.random() < 0.4:
                        d.rectangle((xx, yy, xx + 6, yy + 8), fill=CIDADE_JAN)
            if bw > 65 and rnd.random() < 0.6:
                ax = x + bw / 2
                d.line((ax, top, ax, top - 55), fill=(12, 18, 30), width=3)
                d.line((ax - 10, top - 30, ax + 10, top - 30), fill=(12, 18, 30), width=2)
                self.avioes.append((ax, top - 55, rnd.uniform(0, 6)))
            x += bw + rnd.uniform(-12, 18)
        # prédios do meio (mais perto, laterais)
        for (mx0, mx1, mt) in ((150, 262, 590), (818, 940, 560)):
            d.rectangle((mx0, mt, mx1, 1400), fill=(15, 23, 39), outline=CONTORNO, width=3)
            for yy in range(int(mt) + 20, 1380, 62):
                for xx in range(mx0 + 12, mx1 - 30, 44):
                    d.rectangle((xx, yy, xx + 26, yy + 34), fill=(11, 17, 29), outline=CONTORNO, width=2)
            d.rectangle((mx0 + 20, mt - 40, mx0 + 70, mt), fill=(22, 30, 48), outline=CONTORNO, width=3)
        # prédio da frente
        px1 = QX0 + COLUNAS * QCW
        tex = _pastilha(px1 - QX0, HC - 660, 7, 11)
        fora.paste(tex, (QX0, 660))
        d.polygon([(px1, 660), (px1 + 22, 676), (px1 + 22, HC), (px1, HC)], fill=(22, 30, 46), outline=CONTORNO)
        d.rectangle((QX0 - 6, 640, px1 + 6, 672), fill=LAJE, outline=CONTORNO, width=4)
        for li in range(LINHAS + 1):
            yy = QY0 + li * QCH
            d.rectangle((QX0, yy - 4, px1, yy + 4), fill=LAJE)
            d.line((QX0, yy + 4, px1, yy + 4), fill=CONTORNO, width=2)
        d.line((QX0 + 2 * QCW + 4, 672, QX0 + 2 * QCW + 4, HC), fill=(20, 26, 40), width=4)  # cano
        for li in range(LINHAS):
            for co in range(COLUNAS):
                _janela(d, _cel_q(li, co), self.tab[(li, co)], 2)
        d.rectangle((QX0, 660, px1, HC), outline=CONTORNO, width=4)
        # telhado: caixa d'água, casa de máquinas, antenas
        d.rectangle((300, 600, 312, 642), fill=CONTORNO)
        d.rectangle((388, 600, 400, 642), fill=CONTORNO)
        d.rectangle((290, 548, 410, 606), fill=(40, 58, 80), outline=CONTORNO, width=4)
        d.ellipse((290, 536, 410, 562), fill=(52, 72, 98), outline=CONTORNO, width=4)
        for k in range(3):
            d.line((290, 566 + k * 13, 410, 566 + k * 13), fill=(30, 44, 64), width=2)
        d.rectangle((470, 582, 610, 642), fill=(30, 40, 58), outline=CONTORNO, width=4)
        d.rectangle((520, 600, 556, 642), fill=(18, 24, 36), outline=CONTORNO, width=3)
        d.line((720, 500, 720, 642), fill=CONTORNO, width=4)
        for k in range(5):
            yy = 510 + k * 14
            d.line((720 - 26 + k * 3, yy, 720 + 26 - k * 3, yy), fill=CONTORNO, width=3)
        d.chord((752, 588, 800, 640), 110, 290, fill=(44, 54, 72), outline=CONTORNO, width=3)
        d.line((776, 614, 792, 600), fill=CONTORNO, width=3)
        # gotas paradas no vidro do quarto
        jw, jh = JAN[2] - JAN[0], JAN[3] - JAN[1]
        gotas = Image.new("RGBA", (jw, jh), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gotas)
        for _ in range(90):
            gx, gy, r = rnd.uniform(0, jw), rnd.uniform(0, jh), rnd.uniform(2, 6)
            gd.ellipse((gx - r, gy - r * 1.2, gx + r, gy + r * 1.2), fill=(140, 160, 200, 50), outline=(8, 12, 20, 110))
            gd.ellipse((gx - r * 0.4, gy - r * 0.8, gx + r * 0.1, gy - r * 0.2), fill=(220, 230, 255, 120))
        fora.alpha_composite(gotas, JAN[:2])

        # quarto (primeiro plano), com o vão da janela vazado
        q = Image.new("RGBA", (W, HC), PAREDE + (255,))
        d = ImageDraw.Draw(q)
        for xx in range(0, W, 46):
            d.rectangle((xx, 140, xx + 14, 1580), fill=PAREDE_FAIXA)
        d.rectangle((0, 0, W, 130), fill=(12, 16, 28))
        d.rectangle((0, 126, W, 142), fill=(26, 32, 50), outline=CONTORNO, width=3)
        # split do ar-condicionado
        d.rounded_rectangle((640, 170, 940, 268), radius=18, fill=(44, 52, 74), outline=CONTORNO, width=7)
        d.line((660, 240, 920, 240), fill=(30, 36, 54), width=5)
        d.line((660, 252, 920, 252), fill=(30, 36, 54), width=3)
        # tomada com carregador
        d.rounded_rectangle((690, 1462, 734, 1516), radius=8, fill=(40, 46, 64), outline=CONTORNO, width=4)
        d.rectangle((700, 1474, 724, 1500), fill=(56, 60, 76), outline=CONTORNO, width=3)
        # moldura da janela, peitoril
        d.rectangle((106, 338, 974, 1374), fill=MOLD_Q, outline=CONTORNO, width=10)
        d.rectangle((JAN[0] - 6, JAN[1] - 6, JAN[2] + 6, JAN[3] + 6), outline=(28, 34, 50), width=6)
        d.rectangle((84, 1350, 996, 1384), fill=(52, 60, 84), outline=CONTORNO, width=7)
        d.rectangle((96, 1384, 984, 1404), fill=(30, 36, 54), outline=CONTORNO, width=5)
        # varão da cortina
        d.rectangle((0, 316, W, 332), fill=(58, 60, 74), outline=CONTORNO, width=4)
        for xx in (14, W - 14):
            d.ellipse((xx - 18, 306, xx + 18, 342), fill=(66, 68, 82), outline=CONTORNO, width=4)
        # rodapé e piso de tacos
        d.rectangle((0, 1560, W, 1590), fill=(28, 32, 48), outline=CONTORNO, width=4)
        d.rectangle((0, 1590, W, HC), fill=(15, 17, 28))
        yy, passo = 1610, 34
        while yy < HC:
            d.line((0, yy, W, yy), fill=(10, 12, 20), width=3)
            for xx in range(int((yy * 7) % 160) - 160, W, 160):
                d.line((xx, yy, xx, yy + passo), fill=(10, 12, 20), width=3)
            yy += passo
            passo = int(passo * 1.12)
        # tapete
        d.rounded_rectangle((180, 1880, 900, 2160), radius=40, fill=(34, 24, 42), outline=CONTORNO, width=6)
        d.rounded_rectangle((210, 1906, 870, 2134), radius=28, outline=(52, 36, 60), width=6)
        # roupa jogada no chão
        d.polygon([(590, 1960), (720, 1945), (760, 2010), (700, 2060), (610, 2050), (570, 2010)], fill=(38, 52, 70),
                  outline=CONTORNO, width=5)
        d.line((640, 1960, 660, 2040), fill=(26, 36, 50), width=4)
        # cama (canto de baixo à esquerda)
        d.polygon([(-20, 1640), (480, 1650), (560, 1760), (640, 2220), (-20, 2220)], fill=(36, 44, 78), outline=CONTORNO, width=9)
        d.polygon([(480, 1650), (560, 1760), (640, 2220), (590, 2220), (520, 1770), (460, 1668)], fill=(52, 60, 96))
        for k, (a, b) in enumerate((((60, 1700), (300, 1980)), ((200, 1690), (420, 2100)), ((-10, 1900), (330, 2200)))):
            d.line((a, b), fill=(24, 30, 56), width=7)
        d.rounded_rectangle((-40, 1560, 250, 1690), radius=50, fill=(60, 68, 100), outline=CONTORNO, width=8)
        d.line((30, 1600, 180, 1640), fill=(44, 50, 80), width=5)
        # criado-mudo com copo d'água, relógio digital e cabo do carregador
        d.rectangle((770, 1500, 1080, 1900), fill=(34, 30, 40), outline=CONTORNO, width=8)
        d.rectangle((758, 1486, 1080, 1516), fill=(48, 42, 54), outline=CONTORNO, width=6)
        d.line((770, 1680, 1080, 1680), fill=CONTORNO, width=5)
        d.rounded_rectangle((900, 1580, 960, 1600), radius=8, fill=(64, 56, 66), outline=CONTORNO, width=3)
        d.rounded_rectangle((900, 1750, 960, 1770), radius=8, fill=(64, 56, 66), outline=CONTORNO, width=3)
        d.polygon([(806, 1404), (858, 1404), (852, 1488), (812, 1488)], fill=(28, 40, 64), outline=(96, 116, 156))
        d.polygon([(810, 1436), (855, 1436), (852, 1486), (812, 1486)], fill=(40, 70, 112))
        d.line((816, 1414, 818, 1478), fill=(170, 190, 230), width=3)
        d.ellipse((806, 1398, 858, 1412), outline=(96, 116, 156), width=3)
        d.rounded_rectangle((896, 1432, 1046, 1488), radius=10, fill=(16, 14, 20), outline=CONTORNO, width=5)
        d.line([(712, 1516), (708, 1560), (740, 1600), (760, 1640)], fill=(20, 22, 32), width=6, joint="curve")
        d.line([(760, 1640), (700, 1760), (560, 1900), (520, 2060), (540, 2220)], fill=(20, 22, 32), width=6, joint="curve")
        # pés de meia (só aparecem quando olha pro chão)
        for cx in (430, 650):
            d.rounded_rectangle((cx - 58, 2080, cx + 58, 2300), radius=56, fill=(46, 50, 70), outline=CONTORNO, width=8)
            d.rounded_rectangle((cx - 58, 2080, cx + 58, 2140), radius=56, fill=(60, 64, 86), outline=CONTORNO, width=6)
        # luar frio entrando pela janela
        luar = Image.new("RGBA", (W, HC), (0, 0, 0, 0))
        ImageDraw.Draw(luar).polygon([(260, 1590), (820, 1590), (1000, HC), (120, HC)], fill=(120, 150, 210, 16))
        q.alpha_composite(luar)
        q.paste((0, 0, 0, 0), JAN)
        fora.alpha_composite(q)
        # escurece a faixa de baixo (legenda legível)
        arr = np.asarray(fora.convert("RGB")).astype(np.float32)
        ramp = np.ones(HC, np.float32)
        ramp[1480:] = np.clip(1 - (np.arange(HC - 1480) / 380.0) * 0.42, 0.58, 1)
        arr *= ramp[:, None, None]
        return Image.fromarray(arr.astype(np.uint8), "RGB")

    # ------------------------------------------------ pintura estática: prédio de perto
    def _base_predio(self):
        img = _pastilha(W, H, 20, 21)
        d = ImageDraw.Draw(img)
        # lajes entre os andares, com sombra embaixo
        for li in range(-1, LINHAS + 1):
            yy = PCY - PCH / 2 + (li - ALVO[0]) * PCH
            d.rectangle((0, yy - 14, W, yy + 18), fill=LAJE)
            d.rectangle((0, yy + 18, W, yy + 36), fill=_c(FACHADA, 0.72))
            d.line((0, yy - 14, W, yy - 14), fill=CONTORNO, width=5)
            d.line((0, yy + 18, W, yy + 18), fill=CONTORNO, width=4)
        # cano de água pluvial com abraçadeiras, e eletroduto
        d.rectangle((290, 0, 316, H), fill=(28, 36, 52), outline=CONTORNO, width=5)
        for yy in range(60, H, 210):
            d.rectangle((282, yy, 324, yy + 14), fill=(46, 54, 70), outline=CONTORNO, width=3)
        d.line([(760, 0), (768, 520), (780, 600), (850, 640)], fill=(16, 20, 30), width=8, joint="curve")
        for li in range(LINHAS):
            for co in range(COLUNAS):
                _janela(d, _cel_p(li, co), self.tab[(li, co)], 9)
        # gotas no meu vidro (primeiro plano)
        rnd = random.Random(9)
        gotas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gotas)
        for _ in range(110):
            gx, gy, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(3, 11)
            gd.ellipse((gx - r, gy - r * 1.25, gx + r, gy + r * 1.25), fill=(150, 170, 210, 40), outline=(6, 10, 18, 90), width=2)
            gd.ellipse((gx - r * 0.45, gy - r * 0.85, gx + r * 0.1, gy - r * 0.25), fill=(230, 238, 255, 110))
        img = img.convert("RGBA")
        img.alpha_composite(gotas)
        arr = np.asarray(img.convert("RGB")).astype(np.float32)
        ramp = np.ones(H, np.float32)
        ramp[1500:] = np.clip(1 - np.arange(H - 1500) / 300.0 * 0.5, 0.48, 1)
        ramp[:200] = np.linspace(0.6, 1, 200)
        arr *= ramp[:, None, None]
        return Image.fromarray(arr.astype(np.uint8), "RGB")

    # ------------------------------------------------ pintura estática: lanterna e alerta
    def _prep_lanterna(self):
        esc = np.asarray(self.base_q.crop((0, OY, W, OY + H))).astype(np.float32)
        claro = np.clip(esc * 2.4 + np.array([30, 34, 46], np.float32), 0, 255)
        self.lant_escuro = Image.fromarray((esc * 0.72).astype(np.uint8), "RGB")
        self.lant_claro = Image.fromarray(claro.astype(np.uint8), "RGB")
        del esc, claro
        m = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(m)
        md.polygon([(500, 1060), (580, 1060), (1010, 300), (70, 300)], fill=120)
        md.ellipse((210, 440, 870, 1080), fill=220)
        md.ellipse((380, 900, 700, 1200), fill=170)
        self.lant_mask = m.filter(ImageFilter.GaussianBlur(60))
        self.lant_mask_arr = np.asarray(self.lant_mask)
        rng = np.random.default_rng(13)
        self.particulas = rng.uniform(0, 1, (70, 5))

    def _prep_alerta(self):
        quarto = self.base_q.crop((0, OY, W, OY + H)).resize((270, 480)).filter(ImageFilter.GaussianBlur(5))
        quarto = quarto.resize((W, H), Image.BILINEAR)
        arr = np.asarray(quarto).astype(np.float32) * 0.5
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        rad = np.clip(1 - np.sqrt(((x - 540) / 900) ** 2 + ((y - 1150) / 1000) ** 2), 0, 1) ** 1.6
        topo = np.clip((y - 200) / 500, 0.35, 1)
        verm = np.clip(arr * 0.7 + np.array(VERMELHO, np.float32) * (rad * 0.55)[..., None], 0, 255)
        self.al_fundo = Image.fromarray((arr * topo[..., None]).astype(np.uint8), "RGB")
        self.al_fundo_verm = Image.fromarray((verm * topo[..., None]).astype(np.uint8), "RGB")
        del y, x, rad, topo, arr, verm
        self.tela_bg = gradiente_vertical(SW, SH, (150, 22, 34), (54, 6, 14))
        td = ImageDraw.Draw(self.tela_bg)
        td.ellipse((-200, 100, SW + 200, 700), fill=(170, 30, 42))
        self.tela_bg = self.tela_bg.filter(ImageFilter.GaussianBlur(40))
        self.tela_dif = gradiente_vertical(SW, SH, (22, 4, 8), (6, 2, 4))
        self.mask_tela = Image.new("L", (SW, SH), 0)
        ImageDraw.Draw(self.mask_tela).rounded_rectangle((0, 0, SW - 1, SH - 1), radius=74, fill=255)
        self.tela_lock = gradiente_vertical(240, 476, (14, 20, 38), (8, 10, 20))
        ld = ImageDraw.Draw(self.tela_lock)
        for k in range(6):  # papel de parede: ondas escuras
            ld.arc((-120 + k * 20, 220 + k * 30, 360 - k * 10, 600 + k * 20), 180, 360, fill=(24, 32, 56), width=6)

    # ------------------------------------------------ peças animadas
    def _cortinas(self, d, t, cor=CORTINA, cor_esc=CORTINA_ESC):
        for lado in (-1, 1):
            s1 = math.sin(t * 0.55 + lado) * 10
            s2 = math.sin(t * 0.83 + lado * 2) * 18

            def X(v):
                return v if lado < 0 else W - v
            topo, base = 334, 1430
            borda = [(215, topo), (205 + s1 * 0.3, topo + 280), (170 + s1, topo + 600), (192 + s2 * 0.7, topo + 880),
                     (228 + s2, base)]
            pts = [(X(-12), topo)] + [(X(x), y) for x, y in borda] + [(X(-12), base)]
            d.polygon(pts, fill=cor, outline=CONTORNO, width=8)
            for k, f in enumerate((0.22, 0.48, 0.74)):
                linha = [(X(x * f + 6 * k), y) for x, y in borda]
                d.line(linha, fill=cor_esc, width=14, joint="curve")
            d.line([(X(x - 8), y) for x, y in borda], fill=_c(cor, 1.35), width=4, joint="curve")
            for k in range(5):
                rx = X(20 + k * 46)
                d.ellipse((rx - 12, 314, rx + 12, 338), outline=(80, 82, 96), width=4)

    def _peitoril(self, d, t):
        # suculenta no vaso
        d.polygon([(232, 1300), (300, 1300), (292, 1352), (240, 1352)], fill=(70, 44, 40), outline=CONTORNO)
        d.line((232, 1300, 300, 1300), fill=CONTORNO, width=6)
        for k in range(7):
            ang = -math.pi / 2 + (k - 3) * 0.42 + math.sin(t * 0.8 + k) * 0.03
            L = 52 - abs(k - 3) * 7
            tx, ty = 266 + math.cos(ang) * L, 1298 + math.sin(ang) * L
            d.polygon([(258, 1298), (tx, ty), (274, 1298)], fill=(42, 72, 64), outline=CONTORNO, width=4)
        # vela apagada num pote
        d.rounded_rectangle((800, 1290, 850, 1352), radius=8, fill=(40, 46, 66), outline=CONTORNO, width=5)
        d.rectangle((806, 1312, 844, 1346), fill=(120, 112, 100))
        d.line((825, 1312, 825, 1300), fill=CONTORNO, width=3)
        # montante da janela de correr, com trinco
        d.rectangle((748, JAN[1], 772, JAN[3]), fill=MOLD_Q, outline=CONTORNO, width=6)
        d.rounded_rectangle((740, 830, 780, 900), radius=8, fill=(70, 76, 96), outline=CONTORNO, width=4)

    def _silhueta(self, d, caixa, t):
        gx0, gy0, gx1, gy1 = caixa
        gw, gh = gx1 - gx0, gy1 - gy0
        cx = gx0 + gw * 0.46 + math.sin(t * 0.45) * 1.2
        d.ellipse((cx - gw * 0.13, gy0 + gh * 0.18, cx + gw * 0.13, gy0 + gh * 0.52), fill=(26, 18, 20))
        d.rounded_rectangle((cx - gw * 0.26, gy0 + gh * 0.52, cx + gw * 0.26, gy1 + 4), radius=int(gw * 0.12), fill=(30, 24, 28))
        d.ellipse((cx - gw * 0.075, gy0 + gh * 0.25, cx + gw * 0.075, gy0 + gh * 0.47), fill=(190, 170, 150))

    def _interior(self, gw, gh, t, lt, moca, placa, luz):
        """A sala acesa da Moça (vista de perto): parede com lâmpada balançando, porta para o escuro, ela."""
        gw, gh = int(gw), int(gh)
        s = gw / 300
        lw = max(2, int(5 * s))
        fundo = (228, 170, 80) if luz else (96, 70, 36)
        im = Image.new("RGB", (gw, gh), fundo)
        d = ImageDraw.Draw(im)
        bx = gw * 0.5 + math.sin(t * 1.15) * gw * 0.06
        by = gh * 0.14
        if luz:
            for k, cor in enumerate(((238, 186, 94), (248, 204, 114), (255, 222, 140))):
                r = gw * (0.72 - 0.18 * k)
                d.ellipse((bx - r, by - r * 0.7, bx + r, by + r * 0.8), fill=cor)
        d.rectangle((0, gh * 0.86, gw, gh), fill=_c(fundo, 0.66))
        d.line((0, gh * 0.86, gw, gh * 0.86), fill=_c(fundo, 0.45), width=lw)
        # quadro na parede
        d.rectangle((gw * 0.06, gh * 0.22, gw * 0.24, gh * 0.44), fill=_c(fundo, 0.8), outline=CONTORNO, width=lw)
        d.polygon([(gw * 0.08, gh * 0.42), (gw * 0.14, gh * 0.29), (gw * 0.22, gh * 0.42)], fill=_c(fundo, 0.55))
        # porta entreaberta para um corredor escuro
        d.rectangle((gw * 0.75, gh * 0.16, gw * 0.98, gh + 4), fill=_c(fundo, 0.7), outline=CONTORNO, width=lw)
        d.rectangle((gw * 0.78, gh * 0.2, gw * 0.95, gh + 4), fill=(18, 12, 14))
        d.polygon([(gw * 0.78, gh * 0.2), (gw * 0.85, gh * 0.25), (gw * 0.85, gh + 4), (gw * 0.78, gh + 4)],
                  fill=_c(fundo, 0.58), outline=CONTORNO, width=max(1, lw // 2))
        # fio e lâmpada
        d.line((gw * 0.5, 0, bx, by), fill=CONTORNO, width=max(2, int(3 * s)))
        rb = gw * 0.035
        d.rectangle((bx - rb * 0.5, by - 2, bx + rb * 0.5, by + rb * 0.6), fill=(60, 56, 50))
        d.ellipse((bx - rb, by + rb * 0.4, bx + rb, by + rb * 2.6), fill=(255, 252, 230) if luz else (130, 116, 84),
                  outline=CONTORNO, width=max(1, lw // 2))
        if moca:
            cx = gw * 0.45 + math.sin(t * 0.45) * gw * 0.012
            cy = gh * 0.4
            personagem(im, cx, cy, 0.45 * s, t, pele=(224, 206, 192), cabelo=(22, 16, 18), roupa=(84, 90, 112),
                       olhar=(0.0, 0.25), expressao="medo", cabelo_longo=True, piscar=False,
                       sombra_rosto=0.32 if luz else 0.7)
            if placa:
                self._placa(im, gw / 2, gw, gh, s, t, lt, placa)
        # voil fino nas laterais, mexendo com o vento
        voil = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        vd = ImageDraw.Draw(voil)
        for lado in (-1, 1):
            sw = math.sin(t * 0.9 + lado) * gw * 0.03
            e = 0 if lado < 0 else gw
            larg = gw * 0.16
            pts = [(e, 0), (e - lado * larg, 0), (e - lado * (larg * 0.8 + sw), gh * 0.5), (e - lado * (larg + sw * 1.6), gh),
                   (e, gh)]
            vd.polygon(pts, fill=(255, 244, 214, 120))
            vd.line(pts[1:4], fill=(255, 250, 230, 170), width=max(1, lw // 2))
        im.paste(voil, (0, 0), voil)
        return im

    def _placa(self, im, cx, gw, gh, s, t, lt, txt):
        sobe = _ease(lt / 0.35)
        pw, ph = int(gw * 0.84), int(112 * s)
        folha = Image.new("RGBA", (pw + 24, ph + 24), (0, 0, 0, 0))
        fd = ImageDraw.Draw(folha)
        fd.polygon([(12, 14), (pw + 12, 10), (pw + 10, ph + 12), (14, ph + 14)], fill=(246, 243, 232, 255),
                   outline=(14, 10, 12, 255), width=max(2, int(4 * s)))
        fd.line((pw * 0.5 + 12, 12, pw * 0.5 + 12, ph + 12), fill=(214, 208, 194, 255), width=2)
        f = fonte("anton", int(ph * 0.66))
        while fd.textlength(txt, font=f) > pw * 0.88 and f.size > 10:
            f = fonte("anton", f.size - 2)
        fd.text(((pw + 24) / 2, (ph + 24) / 2 + 2), txt, font=f, fill=(22, 14, 18, 255), anchor="mm")
        folha = folha.rotate(-2.5 + math.sin(t * 1.3) * 1.2, resample=Image.BICUBIC, expand=True)
        x0 = int(cx - folha.width / 2)
        y0 = int(gh * 0.5 + (1 - sobe) * gh * 0.7)
        im.paste(folha, (x0, y0), folha)
        d = ImageDraw.Draw(im)
        for fx in (0.08, 0.92):  # dedos segurando a folha
            hx, hy = x0 + folha.width * fx, y0 + folha.height * 0.16
            d.ellipse((hx - 11 * s, hy - 9 * s, hx + 11 * s, hy + 13 * s), fill=(200, 182, 168), outline=CONTORNO, width=2)

    def _pombo(self, d, x, y, u, t):
        """Pombo dormindo em cima do ar-condicionado; de vez em quando levanta a cabeça."""
        acorda = max(0.0, math.sin(t * 0.6)) ** 6
        d.ellipse((x - 1.3 * u, y - 1.3 * u, x + 1.2 * u, y), fill=(74, 82, 102), outline=CONTORNO, width=4)
        d.chord((x - 1.1 * u, y - 1.15 * u, x + 0.8 * u, y - 0.1 * u), 160, 340, fill=(58, 64, 84), outline=CONTORNO, width=3)
        d.polygon([(x - 1.2 * u, y - 0.6 * u), (x - 2.0 * u, y - 0.9 * u), (x - 1.9 * u, y - 0.4 * u)], fill=(50, 56, 74),
                  outline=CONTORNO)
        hx, hy = x + 0.9 * u, y - 1.25 * u - acorda * 0.45 * u
        d.ellipse((hx - 0.45 * u, hy - 0.45 * u, hx + 0.45 * u, hy + 0.45 * u), fill=(80, 90, 110), outline=CONTORNO, width=3)
        d.polygon([(hx + 0.4 * u, hy), (hx + 0.75 * u, hy + 0.12 * u), (hx + 0.38 * u, hy + 0.2 * u)], fill=(200, 160, 120))
        if acorda > 0.3:
            d.ellipse((hx + 0.05 * u, hy - 0.15 * u, hx + 0.22 * u, hy + 0.02 * u), fill=(255, 140, 60))
        else:
            d.line((hx + 0.02 * u, hy - 0.05 * u, hx + 0.24 * u, hy - 0.05 * u), fill=CONTORNO, width=2)
        d.ellipse((x + 0.2 * u, y - 1.0 * u, x + 0.7 * u, y - 0.55 * u), fill=(70, 110, 100))  # brilho verde do pescoço
        for fx in (-0.3, 0.3):
            d.line((x + fx * u, y, x + fx * u, y + 0.25 * u), fill=(170, 90, 80), width=3)

    def _celular_frente(self, img, t, aceso, estado, x0=410, y0=1020):
        """Celular na mão, tela virada para mim (tela de bloqueio), lanterna atrás apontada para a janela."""
        d = ImageDraw.Draw(img)
        pw, ph = 260, 520
        luz = (235, 240, 255)
        borda = (150, 160, 190) if aceso else (60, 64, 82)
        # palma atrás do aparelho, manga descendo para o canto
        pele = _c(PELE, 0.62 if aceso else 0.4)
        d.polygon([(x0 + 150, y0 + 470), (x0 + 330, y0 + 420), (x0 + 520, H + 20), (x0 + 120, H + 20)], fill=MANGA,
                  outline=CONTORNO, width=8)
        d.line((x0 + 330, y0 + 560, x0 + 410, y0 + 780), fill=(18, 22, 34), width=6)
        d.rounded_rectangle((x0 + 120, y0 + 330, x0 + 330, y0 + 560), radius=90, fill=pele, outline=CONTORNO, width=8)
        # corpo e tela
        d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=44, fill=(16, 16, 22), outline=CONTORNO, width=9)
        d.rounded_rectangle((x0 + 4, y0 + 4, x0 + pw - 4, y0 + ph - 4), radius=40, outline=borda, width=3)
        tela = self.tela_lock.copy()
        td = ImageDraw.Draw(tela)
        td.rounded_rectangle((90, 12, 150, 30), radius=9, fill=(0, 0, 0))
        td.text((120, 110), estado.get("relogio", "03:04"), font=fonte("black", 60), fill=(200, 210, 235), anchor="mm")
        td.rounded_rectangle((18, 168, 222, 214), radius=14, fill=(120, 18, 28))
        td.text((120, 191), f"ALERTA EXTREMO · {len(estado.get('alertas', [])) or 3}", font=fonte("xb", 18),
                fill=BRANCO, anchor="mm")
        # botão da lanterna (aceso sozinho) e câmera
        cor_b = (245, 245, 250) if aceso else (40, 46, 66)
        td.ellipse((26, 396, 82, 452), fill=cor_b)
        ic = (20, 20, 26) if aceso else (150, 156, 180)
        td.rectangle((48, 406, 60, 420), fill=ic)
        td.polygon([(46, 420), (62, 420), (58, 442), (50, 442)], fill=ic)
        td.ellipse((158, 396, 214, 452), fill=(40, 46, 66))
        td.rounded_rectangle((172, 414, 200, 436), radius=4, outline=(150, 156, 180), width=3)
        td.rounded_rectangle((70, 462, 170, 468), radius=3, fill=(170, 176, 200))
        img.paste(tela, (x0 + 10, y0 + 22))
        d = ImageDraw.Draw(img)
        # dedos dando a volta pela borda esquerda, polegar na direita
        for k in range(4):
            fy = y0 + 270 + k * 62
            d.rounded_rectangle((x0 - 30, fy, x0 + 40, fy + 54), radius=26, fill=pele, outline=CONTORNO, width=6)
            d.rounded_rectangle((x0 + 12, fy + 12, x0 + 32, fy + 40), radius=8, fill=_c(pele, 1.25))
        tx = x0 + pw + 22 + math.sin(t * 2.2) * 4
        d.line((x0 + pw + 50, y0 + 450, tx, y0 + 330), fill=CONTORNO, width=74)
        d.line((x0 + pw + 50, y0 + 450, tx, y0 + 330), fill=pele, width=58)
        d.ellipse((tx - 29, y0 + 301, tx + 29, y0 + 359), fill=pele)
        d.arc((tx - 37, y0 + 293, tx + 37, y0 + 367), 180, 360, fill=CONTORNO, width=8)
        if aceso:  # contorno de luz vazando por trás
            d.line((x0 + 30, y0 + 2, x0 + pw - 30, y0 + 2), fill=luz, width=4)

    # ------------------------------------------------ planos
    def plano_quarto(self, t, lt, beat, estado):
        img = self.base_q.copy()
        luz = estado.get("luz_frente", False)
        evento = estado.get("luz_evento")
        alarme = estado.get("relogio") == "03:00"
        on = luz
        if evento == "acendeu":
            on = lt > 0.28 and not (0.4 < lt < 0.52)
        elif evento == "apagou":
            on = lt < 0.55 and not (0.28 < lt < 0.36)
        ox, oy = JAN[0], JAN[1]
        reg = img.crop(JAN)
        d = ImageDraw.Draw(reg)
        # luzes de aviso das torres
        for ax, ay, fase in self.avioes:
            if (t * 0.8 + fase) % 1.0 < 0.35:
                reg.paste(self.sp_aviao, (int(ax - ox - 16), int(ay - oy - 16)), self.sp_aviao)
        # celulares tocando: janelas piscando vermelho
        if alarme:
            for k, (li, co) in enumerate(((0, 1), (1, 4), (3, 0), (4, 3), (5, 1), (6, 4), (1, 2), (5, 3), (2, 0), (6, 2))):
                _, g = _geo(_desloca(_cel_q(li, co), ox, oy))
                a = 0.45 * max(0.0, math.sin(t * (7 + k % 3) + k * 1.7)) + 0.12
                _tinge(reg, g, VERMELHO, a)
        for (li, co), info in self.tab.items():
            if info["acc"] in ("ar", "varal"):
                _anima_janela(d, _desloca(_cel_q(li, co), ox, oy), info, t, 2)
        # janela da Moça
        (wx0, wy0, wx1, wy1), g = _geo(_desloca(_cel_q(*ALVO), ox, oy))
        gcx, gcy = (g[0] + g[2]) / 2, (g[1] + g[3]) / 2
        if on:
            reg.paste(self.sp_jan_q, (int(gcx - 150), int(gcy - 150)), self.sp_jan_q)
            d = ImageDraw.Draw(reg)
            d.rectangle(g, fill=(236, 178, 84))
            d.ellipse((gcx - 26, g[1] - 14, gcx + 26, g[1] + 24), fill=(255, 224, 140))
            d.line((g[0] + (g[2] - g[0]) * 0.8, g[1] + 4, g[0] + (g[2] - g[0]) * 0.8, g[3]), fill=(120, 80, 40), width=3)
            self._silhueta(d, g, t)
            d.rectangle(g, outline=CONTORNO, width=2)
            for k in range(3):  # mariposas na luz
                a = t * (2.4 + k) + k * 2
                mx, my = gcx + math.cos(a) * 46 + math.sin(t * 13 + k) * 3, gcy + math.sin(a * 1.3) * 34
                d.ellipse((mx - 2, my - 2, mx + 2, my + 2), fill=(255, 236, 190))
        elif evento == "apagou" or estado.get("relogio", "") >= "03:03":
            d.rectangle(g, fill=(8, 12, 22), outline=CONTORNO, width=2)
            sw = math.sin(t * 0.7) * 3
            d.polygon([(g[0], g[1]), (g[0] + 16 + sw, g[1]), (g[0] + 12 + sw * 1.5, g[3]), (g[0], g[3])], fill=(20, 26, 40))
        # sirene ao longe varrendo a fachada
        fase = (t % 8.0) / 8.0
        if fase < 0.4:
            sx = -200 + fase / 0.4 * (JAN[2] - JAN[0] + 400)
            reg.paste(self.sp_sirene_q, (int(sx - 240), int(JAN[3] - oy - 300)), self.sp_sirene_q)
        # neblina e chuva
        nx = int((t * 14) % (JAN[2] - JAN[0]))
        neb = self.neb_q.crop((nx, 0, nx + JAN[2] - JAN[0], 260))
        reg.paste(neb, (0, 560), neb)
        jh = JAN[3] - JAN[1]
        cy = int(jh - (t * 900) % jh)
        ch = self.chuva_q.crop((0, cy, JAN[2] - JAN[0], cy + jh))
        reg.paste(ch, (0, 0), ch)
        d = ImageDraw.Draw(reg)
        for k in range(5):  # gotas escorrendo no vidro
            gx = 60 + k * 167 + (k % 2) * 40
            gy = ((t * (38 + k * 9) + k * 211) % (jh + 120)) - 60
            d.line((gx, gy - 70, gx + 1, gy), fill=(70, 90, 130), width=3)
            d.ellipse((gx - 5, gy - 6, gx + 6, gy + 7), fill=(150, 170, 210), outline=CONTORNO)
        img.paste(reg, JAN[:2])
        d = ImageDraw.Draw(img)
        self._peitoril(d, t)
        self._cortinas(d, t)
        # LED do split e relógio digital
        d.ellipse((900, 248, 910, 258), fill=(90, 230, 140) if (t % 3.0) < 2.2 else (30, 70, 44))
        d.text((971, 1460), estado.get("relogio", "03:00"), font=fonte("black", 36), fill=(200, 40, 50), anchor="mm")
        # brilho vermelho do meu celular tocando (no colo)
        if alarme:
            k = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2)
            sp = self.sp_verm[min(2, int(k * 3))]
            img.paste(sp, (540 - 640, 2160 - 640), sp)
            _tinge(img, (106, 338, 974, 360), VERMELHO, 0.12 * k)
        off = OY
        if beat.get("olhar_chao"):
            off = OY + 240 * _ease((lt - 0.4) / 1.6)
        return img.crop((0, int(off), W, int(off) + H))

    def plano_predio(self, t, lt, beat, estado):
        img = self.base_p.copy()
        moca = beat.get("moca", True)
        placa = beat.get("placa")
        susto = placa is not None
        luz = True
        if susto and lt < 0.45:
            luz = int(lt * 24) % 3 != 1
        cel = _cel_p(*ALVO)
        (wx0, wy0, wx1, wy1), g = _geo(cel)
        gcx, gcy = (g[0] + g[2]) / 2, (g[1] + g[3]) / 2
        sp = self.sp_jan_p[1 if luz else 0]
        img.paste(sp, (int(gcx - 460), int(gcy - 440)), sp)
        interior = self._interior(g[2] - g[0], g[3] - g[1], t, lt, moca, placa, luz)
        img.paste(interior, (int(g[0]), int(g[1])))
        d = ImageDraw.Draw(img)
        d.rectangle(g, outline=CONTORNO, width=6)
        # a luz dela no peitoril e na fachada logo abaixo
        d.rectangle((wx0 - PCW * 0.03, wy1 - 2, wx1 + PCW * 0.03, wy1 + 10), fill=(150, 130, 96))
        for (li, co), info in self.tab.items():
            c = _cel_p(li, co)
            if -PCW < c[0] < W and -PCH < c[1] < H:
                _anima_janela(d, c, info, t, 9, perto=True)
        # pombo no ar-condicionado do vizinho
        ax0, ay0, ax1, ay1 = _ar_caixa(_cel_p(ALVO[0], ALVO[1] - 1))
        self._pombo(d, (ax0 + ax1) / 2 + 4, ay0, 26, t)
        # mariposas em volta da luz
        if luz:
            for k in range(5):
                a = t * (1.7 + k * 0.4) + k * 1.9
                mx = gcx + math.cos(a) * (190 + 30 * k) + math.sin(t * 17 + k) * 6
                my = gcy - 40 + math.sin(a * 1.4) * (130 + 10 * k)
                asa = 4 + 3 * abs(math.sin(t * 25 + k))
                d.ellipse((mx - asa, my - 3, mx + asa, my + 3), fill=(255, 232, 180))
        # sirene ao longe varrendo a fachada
        fase = (t % 9.0) / 9.0
        if fase < 0.35:
            sx = -400 + fase / 0.35 * (W + 800)
            img.paste(self.sp_sirene_p, (int(sx - 560), 1300 - 560), self.sp_sirene_p)
        # neblina baixa e chuva
        nx = int((t * 22) % W)
        neb = self.neb_p.crop((nx, 0, nx + W, 520))
        img.paste(neb, (0, 1180), neb)
        cy = int(H - (t * 1300) % H)
        ch = self.chuva_p.crop((0, cy, W, cy + H))
        img.paste(ch, (0, 0), ch)
        # beirada da minha cortina (primeiro plano)
        d = ImageDraw.Draw(img)
        sw = math.sin(t * 0.6) * 14
        pts = [(-10, -10), (70 + sw * 0.3, -10), (58 + sw, 700), (84 + sw * 1.4, 1400), (70 + sw, H + 10), (-10, H + 10)]
        d.polygon(pts, fill=(10, 13, 24), outline=CONTORNO, width=6)
        d.line([(28 + sw * 0.4, 0), (22 + sw, 900), (36 + sw * 1.2, H)], fill=(6, 8, 16), width=10, joint="curve")
        # no susto a câmera "dá um passo" para a folha (no resto, o empurrão da câmera do render basta)
        return _zoom(img, 1.05 + 0.15 * _ease(lt / 0.45), gcx, gcy) if susto else img

    def _tela_alerta(self, beat, estado, n, lt, t, pulso, dif):
        tela = beat.get("tela", {})
        im = (self.tela_dif if dif else self.tela_bg).copy()
        d = ImageDraw.Draw(im)
        rel = estado.get("relogio", "03:00")
        verm_cl = (255, 196, 200)
        txt = (255, 214, 214) if dif else BRANCO
        d.rounded_rectangle((6, 6, SW - 6, SH - 6), radius=70, outline=_mix((110, 16, 26), (255, 96, 106), pulso), width=10)
        # barra de status
        d.text((64, 46), rel, font=fonte("xb", 32), fill=BRANCO, anchor="lm")
        d.rounded_rectangle((SW / 2 - 78, 24, SW / 2 + 78, 66), radius=21, fill=(0, 0, 0))
        for i in range(4):
            bx = SW - 196 + i * 13
            d.rectangle((bx, 58 - (i + 1) * 7, bx + 8, 58), fill=BRANCO if i < 2 else (150, 120, 124))
        d.rounded_rectangle((SW - 120, 34, SW - 66, 58), radius=6, outline=BRANCO, width=3)
        d.rectangle((SW - 64, 41, SW - 59, 51), fill=BRANCO)
        d.rectangle((SW - 115, 39, SW - 100, 53), fill=(255, 80, 80))  # bateria baixa
        # faixa de perigo rolando
        d.rectangle((0, 84, SW, 112), fill=(210, 30, 42) if not dif else (40, 6, 10))
        off = (t * 50) % 40
        for k in range(-2, SW // 40 + 2):
            x = k * 40 + off
            d.polygon([(x, 84), (x + 20, 84), (x + 8, 112), (x - 12, 112)], fill=(30, 4, 8) if not dif else (200, 24, 36))
        d.text((44, 160), "ALERTAS DE EMERGÊNCIA", font=fonte("xb", 27), fill=verm_cl, anchor="lm")
        d.text((SW - 44, 160), "agora", font=fonte("xb", 27), fill=verm_cl, anchor="rm")
        # ícone com anéis pulsando
        icx, icy = SW / 2, 300
        for k in range(3):
            f = (t * 1.1 + k / 3) % 1.0
            r = 84 + f * 150
            cor = _mix((255, 150, 160), (90, 10, 20) if not dif else (20, 4, 6), f)
            d.ellipse((icx - r, icy - r, icx + r, icy + r), outline=cor, width=6)
        d.ellipse((icx - 84, icy - 84, icx + 84, icy + 84), fill=BRANCO if not dif else (20, 4, 8),
                  outline=CONTORNO if not dif else VERMELHO, width=7)
        d.polygon([(icx, icy - 56), (icx + 60, icy + 46), (icx - 60, icy + 46)], fill=VERMELHO)
        d.text((icx, icy + 14), "!", font=fonte("black", 70), fill=BRANCO if not dif else (20, 4, 8), anchor="mm")
        d.text((SW / 2, 452), tela.get("titulo", "ALERTA EXTREMO"), font=fonte("anton", 94),
               fill=VERMELHO if dif else BRANCO, anchor="mm")
        d.text((SW / 2, 526), f"ALERTA Nº {n}  ·  {rel}  ·  ATÉ 04:00", font=fonte("xb", 27), fill=verm_cl, anchor="mm")
        d.line((44, 566, SW - 44, 566), fill=(255, 130, 140) if not dif else (120, 20, 30), width=3)
        # corpo digitando
        f = fonte("black", 52)
        corpo = tela.get("corpo", "")
        nchar = int(min(len(corpo), max(0.0, lt - 0.35) * 42))
        linhas, atual = [], []
        for p in corpo[:nchar].split():
            if atual and d.textlength(" ".join(atual + [p]), font=f) > SW - 100:
                linhas.append(atual)
                atual = [p]
            else:
                atual.append(p)
        if atual:
            linhas.append(atual)
        yy = 600
        ult = (50, yy)
        for ln in linhas[:6]:
            s = " ".join(ln)
            d.text((50, yy), s, font=f, fill=txt)
            ult = (50 + d.textlength(s, font=f), yy)
            yy += 68
        if nchar < len(corpo) or (t * 2) % 1 < 0.5:
            d.rectangle((ult[0] + 8, ult[1] + 8, ult[0] + 34, ult[1] + 60), fill=txt)
        # alertas anteriores, empilhados
        anteriores = [a for a in estado.get("alertas", []) if a[0] != corpo][-2:][::-1]
        cy = max(yy + 40, 960)
        for k, (c, hora) in enumerate(anteriores):
            d.rounded_rectangle((36, cy, SW - 36, cy + 104), radius=22, fill=(90, 12, 22) if not dif else (34, 6, 10),
                                outline=(200, 60, 72) if not dif else (90, 16, 24), width=3)
            d.text((62, cy + 28), f"ALERTA EXTREMO · {hora}", font=fonte("xb", 24), fill=verm_cl, anchor="lm")
            resumo = c
            fr = fonte("xb", 28)
            while d.textlength(resumo + "…", font=fr) > SW - 130 and len(resumo) > 4:
                resumo = resumo[:-1]
            d.text((62, cy + 70), resumo + "…", font=fr, fill=(240, 220, 222), anchor="lm")
            cy += 118
        # botão
        by = max(cy + 20, 1200)
        d.rounded_rectangle((70, by, SW - 70, by + 90), radius=45, fill=(255, 255, 255) if not dif else (60, 8, 14))
        d.text((SW / 2, by + 45), "OK", font=fonte("black", 44), fill=VERMELHO if not dif else (255, 200, 200), anchor="mm")
        if dif:  # a tela falha: fatias deslocadas
            rnd = random.Random(int(t * 14))
            if rnd.random() < 0.45:
                for _ in range(4):
                    y0 = rnd.randint(150, SH - 200)
                    h = rnd.randint(14, 60)
                    faixa = im.crop((0, y0, SW, y0 + h))
                    im.paste(faixa, (rnd.randint(-40, 40), y0))
        return im

    def plano_alerta(self, t, lt, beat, estado):
        tela = beat.get("tela", {})
        lista = estado.get("alertas", [])
        n = next((i + 1 for i, (c, _) in enumerate(lista) if c == tela.get("corpo")), 1)
        dif = n >= 3
        pulso = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2)
        img = Image.blend(self.al_fundo, self.al_fundo_verm, 0.3 + 0.7 * pulso)
        subida = _ease(lt / 0.3)
        vibra = lt < 2.6 and (lt % 1.0) < 0.6
        vib = (math.sin(t * 70) * 8 + math.sin(t * 53) * 4) if vibra else 0.0
        pw, ph = 700, 1460
        px0, py0 = 190 + vib, 520 + (1 - subida) * 800
        img.paste(self.sp_tela, (int(px0 + pw / 2 - 560), int(py0 + 520 - 560)), self.sp_tela)
        d = ImageDraw.Draw(img)
        pele = _mix(_c(PELE, 0.5), VERMELHO, 0.28 + 0.22 * pulso)
        pele_cl = _mix(pele, (255, 170, 160), 0.22)
        # palmas e mangas atrás do aparelho
        for lado in (-1, 1):
            cx = px0 + (0 if lado < 0 else pw)
            d.polygon([(cx - 130 + lado * 40, py0 + 1180), (cx + 130 + lado * 40, py0 + 1150), (cx + 230 * lado + 150, H + 20),
                       (cx + 230 * lado - 190, H + 20)], fill=MANGA, outline=CONTORNO, width=8)
            d.line((cx + 190 * lado, py0 + 1260, cx + 260 * lado, H), fill=(16, 20, 32), width=6)
            d.rounded_rectangle((cx - 120 + lado * 40, py0 + 900, cx + 120 + lado * 40, py0 + 1220), radius=100, fill=pele,
                                outline=CONTORNO, width=8)
            d.rounded_rectangle((cx - 126 + lado * 40, py0 + 1150, cx + 126 + lado * 40, py0 + 1200), radius=20,
                                fill=_c(MANGA, 1.4), outline=CONTORNO, width=6)  # punho da blusa
        # linhas de vibração
        if vibra:
            for lado in (-1, 1):
                bx = px0 - 50 if lado < 0 else px0 + pw + 50
                for k in range(3):
                    yy = py0 + 140 + k * 70
                    d.line((bx, yy, bx + lado * 40, yy - 20), fill=(255, 120, 130), width=8)
        # aparelho
        d.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=96, fill=(14, 14, 18), outline=CONTORNO, width=10)
        d.rounded_rectangle((px0 + 7, py0 + 7, px0 + pw - 7, py0 + ph - 7), radius=90, outline=(110, 70, 80), width=3)
        for (yy, hh) in ((260, 90), (380, 140), (560, 140)):
            d.rounded_rectangle((px0 - 13, py0 + yy, px0 + 2, py0 + yy + hh), radius=5, fill=(40, 34, 42), outline=CONTORNO, width=3)
        d.rounded_rectangle((px0 + pw - 2, py0 + 420, px0 + pw + 13, py0 + 600), radius=5, fill=(40, 34, 42), outline=CONTORNO, width=3)
        tela_img = self._tela_alerta(beat, estado, n, lt, t, pulso, dif)
        img.paste(tela_img, (int(px0 + 24), int(py0 + 24)), self.mask_tela)
        d = ImageDraw.Draw(img)
        # dedos da mão esquerda na borda, polegar direito por cima da tela
        for k in range(3):
            fy = py0 + 930 + k * 74
            d.rounded_rectangle((px0 - 40, fy, px0 + 30, fy + 64), radius=30, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((px0 + 4, fy + 12, px0 + 24, fy + 46), radius=8, fill=pele_cl)
        tx, ty = px0 + pw - 60 + math.sin(t * 1.6) * 5, py0 + 1000
        bx, by = px0 + pw + 60, py0 + 1130
        d.line((bx, by, tx, ty), fill=CONTORNO, width=92)
        d.ellipse((tx - 46, ty - 46, tx + 46, ty + 46), fill=CONTORNO)
        d.ellipse((bx - 46, by - 46, bx + 46, by + 46), fill=CONTORNO)
        d.line((bx, by, tx, ty), fill=pele, width=74)
        d.ellipse((bx - 37, by - 37, bx + 37, by + 37), fill=pele)
        d.line(((bx + tx) / 2 + 10, (by + ty) / 2 + 14, (bx + tx) / 2 + 34, (by + ty) / 2 - 4), fill=_c(pele, 0.7), width=5)
        d.ellipse((tx - 37, ty - 37, tx + 37, ty + 37), fill=pele)
        d.ellipse((tx - 22, ty - 30, tx + 14, ty + 2), fill=pele_cl)
        return img

    def plano_lanterna(self, t, lt, beat, estado):
        aceso = lt > 0.35 and not (0.5 < lt < 0.62) and not (0.8 < lt < 0.86)
        if aceso:
            k = 0.92 + 0.08 * math.sin(t * 23) * math.sin(t * 7)
            m = self.lant_mask if k > 0.99 else self.lant_mask.point(lambda v: int(v * k))
            img = Image.composite(self.lant_claro, self.lant_escuro, m)
        else:
            img = self.lant_escuro.copy()
        ox, oy = JAN[0], JAN[1] - OY
        jw, jh = JAN[2] - JAN[0], JAN[3] - JAN[1]
        cy = int(jh - (t * 900) % jh)
        fonte_chuva = self.chuva_q_clara if aceso else self.chuva_q
        ch = fonte_chuva.crop((0, cy, jw, cy + jh))
        img.paste(ch, (ox, oy), ch)
        # o quarto foi pintado em coordenadas do quadro alto: desloca o desenho
        camada = img.crop((0, 0, W, H))
        alto = Image.new("RGB", (W, HC))
        alto.paste(camada, (0, OY))
        d = ImageDraw.Draw(alto)
        self._peitoril(d, t)
        if aceso:
            self._cortinas(d, t, cor=(44, 54, 86), cor_esc=(30, 38, 64))
        else:
            self._cortinas(d, t, cor=_c(CORTINA, 0.72), cor_esc=_c(CORTINA_ESC, 0.72))
        d.text((971, 1460), estado.get("relogio", "03:04"), font=fonte("black", 36), fill=(170, 34, 44), anchor="mm")
        img = alto.crop((0, OY, W, OY + H))
        d = ImageDraw.Draw(img)
        if aceso:
            # o facho batendo no vidro: brilho, estrela e reflexos
            hx, hy = 540, 760
            img.paste(self.sp_flash, (hx - 300, hy - 300), self.sp_flash)
            d = ImageDraw.Draw(img)
            d.ellipse((hx - 30, hy - 30, hx + 30, hy + 30), fill=(250, 252, 255))
            d.line((hx - 330, hy, hx + 330, hy), fill=(230, 238, 255), width=4)
            d.line((hx, hy - 180, hx, hy + 180), fill=(230, 238, 255), width=3)
            d.line((hx - 120, hy - 120, hx + 120, hy + 120), fill=(200, 214, 245), width=2)
            d.line((hx - 120, hy + 120, hx + 120, hy - 120), fill=(200, 214, 245), width=2)
            for k, (fx, r) in enumerate(((0.35, 26), (0.7, 14), (1.2, 40))):
                gx, gy = hx + (540 - hx) * fx, hy + (1180 - hy) * fx
                d.ellipse((gx - r, gy - r, gx + r, gy + r), outline=(160, 190, 240), width=3)
            # poeira dentro do facho
            for px, py, tam, vel, fase in self.particulas:
                x = (px * W + math.sin(t * 0.5 + fase * 9) * 30) % W
                y = (py * 1100 + 150 - t * (12 + vel * 20)) % 1100 + 150
                b = self.lant_mask_arr[int(y), int(x)] / 255.0
                if b > 0.25:
                    r = 1.5 + tam * 3
                    cor = _mix((90, 100, 130), (255, 255, 255), b)
                    d.ellipse((x - r, y - r, x + r, y + r), fill=cor)
            img.paste(self.sp_halo, (540 - 420, 1010 - 420), self.sp_halo)
        self._celular_frente(img, t, aceso, estado)
        return img

    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
