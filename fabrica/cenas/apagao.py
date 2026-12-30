"""Cenário da série Apagão: a Rua das Acácias às 23h40, bairro inteiro no escuro e uma casa só acesa, a sua, que
está com a luz cortada desde terça. No escuro, os vizinhos com o celular na cara; no meio da rua, um poste que não
estava ali.

Planos (14, em 7 espaços):
- rua: rua (geral, da calçada da frente: a casa 27 acesa no meio do bairro apagado; "coisa": true põe o poste novo no
  portão), poste (a rua em perspectiva vista do seu portão: o poste novo parado no meio do asfalto, na beira da luz),
  fios (olhando pra cima: cruzeta, transformador, tênis e pipa presos, os fios vibrando sem energia), cerco (da sua
  porta: a poça de luz com a borda marcada e os vizinhos de pijama parados logo depois dela; plano do voto).
- muro: medidor (o relógio de luz da casa: lacre de corte, fio cortado e o disco girando), correio (POV: a conta de
  luz de 2001, no nome do Osvaldo, tirada da caixa de correio; a sombra de um poste passa por cima).
- celular: celular (POV: o grupo da rua, 31 vizinhos mandando "apaga a luz agora" no mesmo minuto; a tela da série),
  foto (POV: a foto que a Casa 20 mandou, com o poste no seu portão).
- vizinhos: neide (Dona Neide, de bobes, na janela da frente, com a luz do celular embaixo do rosto), janelas (os
  sobrados apagados e uma cara iluminada pelo celular em cada janela, olhando pra você).
- casa: disjuntor (a mão baixa a chave geral e a lâmpada não apaga), lampada (POV: a lâmpada acesa na mão, fora do
  soquete, que balança vazio), janela (a sala por dentro: a cabeça do poste desce e olha pelo vidro).
- quintal: quintal (o varal com os lençóis ao vento e a sombra do poste em cima deles).

Placas: "RUA DAS ACÁCIAS" (parede da casa), "LIGAÇÃO CORTADA · TERÇA, 14H" (relógio de luz), "INSTALADO POR OSVALDO · 2001"
(quadro de luz) e "27" (casa).

Paleta própria: grafite da noite sem lua (#16181E), amarelo-limão da luz errada (#FFE95C), verde-pistache da casa
(#A9C28C), telha queimada (#A4502E), cinza de concreto do poste (#9A968C) e lavanda das telas de celular (#B8A8FF).
Nenhuma outra série usa limão, pistache nem lavanda.

Campos de beat: "coisa": true (plano rua: o poste novo no portão). Dona Neide mexe a boca em todo beat com
"voz": "neide". O que é estático é pintado e iluminado uma vez no __init__; desenhar() cola e anima o resto.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, fonte, personagem

NOITE = (22, 24, 30)
CEU_BAIXO = (74, 78, 92)
LIMAO = (255, 233, 92)
LIMAO_CLARO = (255, 250, 206)
PISTACHE = (169, 194, 140)
TELHA = (164, 80, 46)
CONCRETO = (154, 150, 140)
LAVANDA = (184, 168, 255)
ASFALTO = (74, 74, 80)
CALCADA = (132, 128, 122)
CONTORNO = (12, 11, 14)
PELE = (168, 112, 82)
MANGA = (62, 78, 96)
PELE_NEIDE = (188, 140, 116)
METAL = (150, 156, 164)
PAPEL = (240, 234, 212)
VERMELHO_LACRE = (206, 52, 44)
MADEIRA = (128, 84, 54)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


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
    arr = np.asarray(img.convert("RGB"), np.float32) * luz
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _tex(img, caixa, forca, seed, sx=1, sy=1):
    x0, y0, x1, y1 = (int(v) for v in caixa)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    w, h = x1 - x0, y1 - y0
    if w < 2 or h < 2:
        return
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((max(1, h // sy), max(1, w // sx))).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((w, h), Image.BILINEAR))
    n = n + rng.standard_normal((h, w)).astype(np.float32) * 0.35
    reg = np.asarray(img.crop((x0, y0, x1, y1)).convert("RGB"), np.float32) * (1 + forca * n)[..., None]
    img.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), "RGB"), (x0, y0))


def _radial(raio, ex=2.0, ry=None):
    ry = ry or raio
    y, x = np.mgrid[0:ry * 2, 0:raio * 2].astype(np.float32)
    d = np.sqrt(((x - raio) / raio) ** 2 + ((y - ry) / ry) ** 2)
    return Image.fromarray((np.clip(1 - d, 0, 1) ** ex * 255).astype(np.uint8), "L")


def _brilhar(img, mascara, cor, cx, cy, g):
    if g <= 0.01:
        return
    m = mascara.point([min(255, int(v * g)) for v in range(256)])
    img.paste(cor, (int(cx - mascara.width / 2), int(cy - mascara.height / 2)), m)


def _txt(d, xy, s, tam, cor, nome="black", centro=False):
    f = fonte(nome, tam)
    x, y = xy
    if centro:
        x -= d.textlength(s, font=f) / 2
    d.text((x, y), s, font=f, fill=cor)


def _girado(img, xy, texto, tam, cor, ang, fundo=None, pad=12, nome="black"):
    f = fonte(nome, tam)
    w, h = int(f.getlength(texto)) + pad * 2, int(tam * 1.3) + pad * 2
    cam = Image.new("RGBA", (w, h), (0, 0, 0, 0) if fundo is None else tuple(fundo) + (255,))
    ImageDraw.Draw(cam).text((pad, pad), texto, font=f, fill=tuple(cor) + (255,))
    cam = cam.rotate(ang, expand=True, resample=Image.BICUBIC)
    img.paste(cam, (int(xy[0] - cam.width / 2), int(xy[1] - cam.height / 2)), cam)


def _ceu(img, y1, seed=0):
    """Céu grafite sem lua, mais claro perto do horizonte, com estrelas (o apagão deixa ver)."""
    t = np.linspace(0, 1, y1)[:, None] ** 1.5
    arr = np.zeros((y1, W, 3), np.float32)
    for i in range(3):
        arr[..., i] = NOITE[i] + (CEU_BAIXO[i] - NOITE[i]) * t
    img.paste(Image.fromarray(arr.astype(np.uint8), "RGB"), (0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(90):
        x, y = rng.uniform(0, W), rng.uniform(0, y1 * 0.8)
        r = rng.uniform(1, 2.8)
        d.ellipse((x - r, y - r, x + r, y + r), fill=_tom((200, 204, 220), rng.uniform(0.4, 1.0)))


def _morro(d, y0, y1, seed=0, cor=(44, 46, 56)):
    """Morro ao fundo cheio de casinhas apagadas."""
    rng = np.random.default_rng(seed)
    for lin in range(7):
        y = y0 + (y1 - y0) * lin / 7
        x = -40 + rng.uniform(0, 40)
        while x < W + 40:
            w, h = rng.uniform(60, 110), rng.uniform(50, 90)
            topo = y + 70 * math.cos((x - 420) / 340.0) * -1 + rng.uniform(-14, 14)
            c = _tom(cor, rng.uniform(0.85, 1.25))
            d.rectangle((x, topo, x + w, topo + h + 90), fill=c, outline=(22, 23, 28), width=3)
            for k in range(int(w // 45)):
                d.rectangle((x + 14 + k * 42, topo + 18, x + 32 + k * 42, topo + 42), fill=(20, 21, 26))
            if rng.uniform() < 0.3:  # caixa d'água
                d.rectangle((x + 10, topo - 22, x + 46, topo), fill=_tom((70, 84, 110), 0.8), outline=(22, 23, 28), width=2)
            x += w - 6


def _telhado(d, x0, x1, y_beiral, y_cume, cor=TELHA):
    """Telhado de duas águas com fileiras de telha."""
    cx = (x0 + x1) / 2
    d.polygon([(x0 - 30, y_beiral), (cx, y_cume), (x1 + 30, y_beiral)], fill=cor, outline=CONTORNO)
    n = 6
    for k in range(1, n):
        u = k / n
        y = y_cume + (y_beiral - y_cume) * u
        meia = ((x1 - x0) / 2 + 30) * u
        x = cx - meia
        while x < cx + meia - 6:
            d.arc((x, y - 9, x + 30, y + 13), 0, 180, fill=_tom(cor, 0.62), width=4)
            x += 30
    d.line((x0 - 30, y_beiral, cx, y_cume, x1 + 30, y_beiral), fill=CONTORNO, width=7)
    d.line((x0 - 30, y_beiral, x1 + 30, y_beiral), fill=CONTORNO, width=9)


def _casa_escura(d, x0, y0, x1, yb, cor, seed=0, andares=2):
    """Sobrado apagado: janelas pretas, sacada, ar-condicionado, portão."""
    rng = np.random.default_rng(seed)
    d.rectangle((x0, y0, x1, yb), fill=cor, outline=CONTORNO, width=6)
    d.rectangle((x0 - 10, y0 - 18, x1 + 10, y0 + 6), fill=_tom(cor, 0.7), outline=CONTORNO, width=5)
    alt = (yb - y0) / andares
    larg = x1 - x0
    jan = []
    for a in range(andares):
        for k in range(2):
            wx = x0 + larg * (0.14 + 0.44 * k)
            wy = y0 + a * alt + alt * 0.22
            ww, wh = larg * 0.28, alt * 0.4
            if a == andares - 1 and k == 1:  # porta
                d.rectangle((wx, wy, wx + ww * 0.8, yb), fill=_tom(MADEIRA, 0.6), outline=CONTORNO, width=5)
                continue
            d.rectangle((wx - 5, wy - 5, wx + ww + 5, wy + wh + 5), fill=_tom(cor, 1.3))
            d.rectangle((wx, wy, wx + ww, wy + wh), fill=(16, 16, 22), outline=CONTORNO, width=4)
            d.line((wx + ww / 2, wy, wx + ww / 2, wy + wh), fill=_tom(cor, 0.8), width=4)
            jan.append((wx + ww / 2, wy + wh * 0.55, ww))
    if rng.uniform() < 0.7:
        d.rectangle((x0 + larg * 0.4, y0 + alt * 0.7, x0 + larg * 0.4 + 60, y0 + alt * 0.7 + 38), fill=_tom(METAL, 0.8), outline=CONTORNO, width=3)
    return jan


def _poste(d, x, yb, alt, s, cor=CONCRETO, lamp=1):
    """Poste de rua comum, apagado. Devolve os pontos dos isoladores (para os fios)."""
    wt, wb = 11 * s, 19 * s
    topo = yb - alt
    d.polygon([(x - wt, topo), (x + wt, topo), (x + wb, yb), (x - wb, yb)], fill=cor, outline=CONTORNO)
    d.line((x + wt * 0.4, topo, x + wb * 0.4, yb), fill=_tom(cor, 0.75), width=max(2, int(6 * s)))
    yc = topo + 46 * s
    d.rectangle((x - 130 * s, yc, x + 130 * s, yc + 16 * s), fill=_tom(MADEIRA, 0.8), outline=CONTORNO, width=max(2, int(4 * s)))
    pts = []
    for k in (-116, -56, 56, 116):
        d.rounded_rectangle((x + k * s - 8 * s, yc - 26 * s, x + k * s + 8 * s, yc), radius=max(2, int(4 * s)), fill=(190, 196, 190),
                            outline=CONTORNO, width=max(1, int(3 * s)))
        pts.append((x + k * s, yc - 26 * s))
    if lamp:
        y = topo + 170 * s
        d.line((x, y + 40 * s, x + lamp * 60 * s, y, x + lamp * 130 * s, y - 6 * s), fill=METAL, width=max(3, int(10 * s)), joint="curve")
        d.ellipse((x + lamp * 165 * s - 50 * s, y - 24 * s, x + lamp * 165 * s + 50 * s, y + 16 * s), fill=_tom(METAL, 0.7),
                  outline=CONTORNO, width=max(2, int(4 * s)))
    return pts


def _coisa(d, x, yb, alt, s, t, curva=0.0, lado=-1, cor=CONCRETO, mono=None, rim=None, fios=1.0):
    """O poste que não estava ali: fino demais, comprido demais, com a ponta que se dobra. A cruzeta são os braços, com
    dedos de cabo; a luminária é a cabeça, com o vidro apagado. mono = cor única (sombra). rim = luz na borda."""
    n = 26
    px, py, ang = x, yb, 0.0
    centro = []
    for k in range(n + 1):
        u = k / n
        centro.append((px, py, ang, u))
        ang = lado * curva * _ease((u - 0.5) / 0.5) + math.sin(t * 1.3 + u * 3) * 0.012 * u
        px += math.sin(ang) * alt / n
        py -= math.cos(ang) * alt / n
    esq, dire = [], []
    for cx, cy, a, u in centro:
        w = (17 - 8 * u) * s
        esq.append((cx - math.cos(a) * w, cy - math.sin(a) * w))
        dire.append((cx + math.cos(a) * w, cy + math.sin(a) * w))
    c = mono or cor
    cont = mono or CONTORNO
    lw = max(2, int(5 * s))
    # pés: raízes de cabo que se abrem no chão
    for k in range(-3, 4):
        b = k * 26 * s
        d.line((x + k * 4 * s, yb - 40 * s, x + b * 0.6, yb - 8 * s, x + b * 1.5, yb + 10 * s + abs(k) * 2), fill=mono or (30, 29, 32),
               width=max(2, int(8 * s)), joint="curve")
    d.polygon(esq + dire[::-1], fill=c, outline=cont)
    d.line(esq, fill=cont, width=lw, joint="curve")
    d.line(dire, fill=rim or cont, width=lw, joint="curve")
    if not mono:  # rachaduras
        for k in (4, 9, 13):
            cx, cy, a, u = centro[k]
            d.line((cx - 9 * s, cy, cx + 2 * s, cy + 12 * s, cx - 3 * s, cy + 26 * s), fill=_tom(cor, 0.5), width=max(2, int(3 * s)))
    # braços: cruzeta partida em dois cotovelos, com cabos compridos no lugar dos dedos
    cx, cy, a, u = centro[int(n * 0.74)]
    for ld in (-1, 1):
        ab = math.sin(t * 0.9 + ld) * 0.05
        e = (cx + math.cos(a + ab) * ld * 120 * s, cy + math.sin(a + ab) * ld * 120 * s + 34 * s)
        m = (e[0] + ld * 34 * s, e[1] + 150 * s)
        d.line((cx, cy, e[0], e[1], m[0], m[1]), fill=cont, width=max(4, int(22 * s)), joint="curve")
        d.line((cx, cy, e[0], e[1], m[0], m[1]), fill=c, width=max(3, int(13 * s)), joint="curve")
        for k in range(4):
            bal = math.sin(t * 1.7 + k * 0.9 + ld) * 16 * s * fios
            comp = (190 + 46 * ((k * 7) % 3)) * s
            d.line((m[0] + (k - 1.5) * 9 * s, m[1], m[0] + (k - 1.5) * 15 * s + bal * 0.4, m[1] + comp * 0.5,
                    m[0] + (k - 1.5) * 20 * s + bal, m[1] + comp), fill=mono or (26, 25, 28), width=max(2, int(5 * s)), joint="curve")
    # cabeça: a luminária
    cx, cy, a, u = centro[-1]
    a += lado * 0.9 * (1 if curva < 0.4 else 0.3)
    hx, hy = cx + math.sin(a) * 40 * s, cy - math.cos(a) * 40 * s
    d.line((cx, cy, hx, hy), fill=cont, width=max(4, int(20 * s)))
    d.ellipse((hx - 62 * s, hy - 40 * s, hx + 62 * s, hy + 34 * s), fill=mono or _tom(METAL, 0.75), outline=cont, width=lw)
    d.ellipse((hx - 40 * s, hy - 8 * s, hx + 40 * s, hy + 44 * s), fill=mono or (20, 20, 24), outline=cont, width=lw)
    if not mono:
        g = 0.5 + 0.5 * math.sin(t * 2.1)
        d.ellipse((hx - 9 * s, hy + 10 * s, hx + 9 * s, hy + 28 * s), fill=_mix((90, 84, 40), LIMAO, 0.35 + 0.65 * g))
    return hx, hy


def _mariposas(d, cx, cy, t, n=6, raio=120, cor=(250, 244, 214), s=1.0, seed=0):
    for k in range(n):
        a = t * (1.8 + 0.37 * k) + k * 2.1 + seed
        r = raio * (0.45 + 0.55 * abs(math.sin(t * 0.8 + k * 1.3)))
        x, y = cx + math.cos(a) * r, cy + math.sin(a * 1.4) * r * 0.7
        b = (4 + 7 * abs(math.sin(t * 21 + k))) * s
        d.polygon([(x, y), (x - b * 1.6, y - b), (x - b * 1.2, y + b * 0.6)], fill=cor)
        d.polygon([(x, y), (x + b * 1.6, y - b), (x + b * 1.2, y + b * 0.6)], fill=cor)


def _cara(d, x, y, s, t, seed=0, olho=(0.0, 0.0), pele=None):
    """Cara de vizinho iluminada de baixo pela tela lavanda do celular. s=1 dá um rosto de ~120 px."""
    rng = np.random.default_rng(seed)
    pele = pele or [(196, 152, 130), (150, 104, 84), (112, 76, 62), (214, 176, 156)][int(rng.integers(0, 4))]
    cab = [(34, 28, 28), (92, 88, 92), (66, 44, 34), (150, 146, 150)][int(rng.integers(0, 4))]
    p = _mix(pele, LAVANDA, 0.38)
    lw = max(2, int(5 * s))
    tipo = int(rng.integers(0, 3))
    if tipo == 1:
        d.rounded_rectangle((x - 66 * s, y - 60 * s, x + 66 * s, y + 70 * s), radius=int(40 * s), fill=cab, outline=CONTORNO, width=lw)
    d.ellipse((x - 55 * s, y - 64 * s, x + 55 * s, y + 66 * s), fill=p, outline=CONTORNO, width=lw)
    d.chord((x - 59 * s, y - 72 * s, x + 59 * s, y + 26 * s), 180, 360, fill=cab, outline=CONTORNO, width=lw)
    pisca = ((t + seed * 0.77) % 4.1) < 0.13
    for ld in (-1, 1):
        ex, ey = x + ld * 22 * s, y + 4 * s
        if pisca:
            d.line((ex - 12 * s, ey, ex + 12 * s, ey), fill=CONTORNO, width=lw)
        else:
            d.ellipse((ex - 13 * s, ey - 12 * s, ex + 13 * s, ey + 12 * s), fill=(246, 244, 255), outline=CONTORNO, width=max(1, lw - 2))
            d.ellipse((ex - 5 * s + olho[0] * 6 * s, ey - 5 * s + olho[1] * 5 * s, ex + 5 * s + olho[0] * 6 * s, ey + 5 * s + olho[1] * 5 * s), fill=CONTORNO)
    d.line((x - 14 * s, y + 40 * s, x + 14 * s, y + 40 * s), fill=CONTORNO, width=max(2, int(4 * s)))


def _vizinho(img, d, x, yb, s, t, seed, halo):
    """Vizinho de pijama, de pé, com o celular aceso no peito. yb = chão."""
    rng = np.random.default_rng(seed + 50)
    roupa = _tom([(96, 104, 130), (130, 96, 104), (104, 122, 106), (128, 118, 96), (90, 90, 104)][int(rng.integers(0, 5))], 0.85)
    bal = math.sin(t * 1.5 + seed) * 4 * s
    cx, cy = x + bal, yb - 430 * s
    lw = max(3, int(6 * s))
    for ld in (-1, 1):
        d.rounded_rectangle((x + ld * 32 * s - 26 * s, yb - 170 * s, x + ld * 32 * s + 26 * s, yb), radius=int(12 * s), fill=_tom(roupa, 0.8), outline=CONTORNO, width=lw)
        d.ellipse((x + ld * 34 * s - 32 * s, yb - 18 * s, x + ld * 34 * s + 32 * s, yb + 14 * s), fill=_tom(PELE, 0.8), outline=CONTORNO, width=max(2, lw - 2))
    d.rounded_rectangle((cx - 82 * s, cy + 58 * s, cx + 82 * s, yb - 140 * s), radius=int(44 * s), fill=roupa, outline=CONTORNO, width=lw)
    _cara(d, cx, cy, s * 1.05, t, seed)
    _brilhar(img, halo, LAVANDA, cx, cy + 110 * s, 0.42 + 0.06 * math.sin(t * 5 + seed))
    d.rounded_rectangle((cx - 26 * s, cy + 100 * s, cx + 26 * s, cy + 186 * s), radius=int(8 * s), fill=(26, 26, 34), outline=CONTORNO, width=max(2, lw - 2))
    d.ellipse((cx - 44 * s, cy + 140 * s, cx - 8 * s, cy + 190 * s), fill=_mix(PELE, LAVANDA, 0.3), outline=CONTORNO, width=max(2, lw - 2))
    d.ellipse((cx + 8 * s, cy + 140 * s, cx + 44 * s, cy + 190 * s), fill=_mix(PELE, LAVANDA, 0.3), outline=CONTORNO, width=max(2, lw - 2))


def _mao_segura(d, cx, cy, s, lado, t, tensao=0.0):
    """Mão do POV segurando a borda do celular ou do papel: polegar por cima, com unha e dobra."""
    tre = math.sin(t * 29 + lado) * 3 * tensao
    x, y = cx + tre, cy + tre * 0.5
    d.rounded_rectangle((x - 118 * s, y + 150 * s, x + 118 * s, y + 620 * s), radius=int(60 * s), fill=MANGA, outline=CONTORNO, width=8)
    d.rounded_rectangle((x - 118 * s, y + 150 * s, x + 118 * s, y + 196 * s), radius=20, fill=_tom(MANGA, 0.7))
    d.rounded_rectangle((x - 100 * s, y - 20 * s, x + 100 * s, y + 200 * s), radius=int(70 * s), fill=PELE, outline=CONTORNO, width=8)
    px = x - lado * 38 * s
    d.rounded_rectangle((px - 32 * s, y - 150 * s, px + 32 * s, y + 60 * s), radius=int(30 * s), fill=PELE, outline=CONTORNO, width=7)
    d.rounded_rectangle((px - 18 * s, y - 138 * s, px + 18 * s, y - 100 * s), radius=12, fill=_tom(PELE, 1.25))
    d.line((px - 18 * s, y - 60 * s, px + 14 * s, y - 60 * s), fill=_tom(PELE, 0.7), width=5)


class Cenario:
    Y_LEGENDA = {"rua": 1620, "medidor": 1640, "celular": 1690, "neide": 1690, "janelas": 1690, "disjuntor": 1650,
                 "lampada": 1690, "fios": 1660, "poste": 1650, "foto": 1690, "correio": 1540, "quintal": 1700,
                 "janela": 1650, "cerco": 1690}
    PLANOS_DE_TEXTO = ("celular", "foto", "correio", "medidor")
    LUGAR = {"rua": "rua", "poste": "rua", "fios": "rua", "cerco": "portao", "medidor": "muro", "correio": "muro",
             "celular": "celular", "foto": "celular", "neide": "vizinhos", "janelas": "vizinhos", "disjuntor": "casa",
             "lampada": "casa", "janela": "casa", "quintal": "quintal"}
    PLANO_FINAL = "cerco"
    MAOS = {}  # as mãos do POV são desenhadas aqui (celular, conta, chave geral, lâmpada)
    MAOS_CORES = {"pele": PELE, "manga": MANGA}
    BALANCO = 0.35
    ESTADO_INICIAL = {"relogio": "23:40", "bpm": 90}
    COR_FALA = {"neide": (255, 182, 39)}
    POEIRA = 20
    COR_POEIRA = (255, 246, 190)
    GRAO = 7.0

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.6, 0, 1) * 1.5).clip(0, 0.8) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_gr = _radial(520, 1.7)
        self.g_med = _radial(260, 1.7)
        self.g_peq = _radial(90, 1.5)
        self.g_min = _radial(46, 1.4)
        for nome in ("rua", "medidor", "celular", "neide", "janelas", "disjuntor", "lampada", "fios", "poste", "foto",
                     "correio", "quintal", "janela", "cerco"):
            getattr(self, f"_prep_{nome}")()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        grilo = np.sin(2 * np.pi * 4100 * tt) * 0.010 * ((tt * 9 % 1) < 0.4) * ((tt % 2.6) < 1.5)
        vento = np.convolve(rng.standard_normal(n), np.ones(500) / 500, "same") * 1.7 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * tt))
        sobe = np.clip(tt / 45, 0.15, 1.0)  # o zumbido do poste cresce com a história
        zumbido = (np.sin(2 * np.pi * 100 * tt) + 0.5 * np.sin(2 * np.pi * 200.7 * tt)) * 0.035 * sobe * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * tt))
        return (grilo + vento + zumbido).astype(np.float32)

    def inicio_beat(self, beat, estado):
        estado["coisa"] = bool(beat.get("coisa"))

    def _pulso(self, t):
        """A luz errada não pisca como lâmpada: ela respira."""
        return 0.88 + 0.12 * math.sin(t * 2.4) + 0.03 * math.sin(t * 17)

    # ================================================ CASA 27 (usada na rua e na foto)
    def _minha_casa(self, d):
        x0, x1, yt, yb = 270, 810, 830, 1190
        d.rectangle((x0, yt, x1, yb), fill=PISTACHE, outline=CONTORNO, width=7)
        _telhado(d, x0, x1, yt, yt - 180)
        d.rectangle((x0, yb - 70, x1, yb), fill=_tom(PISTACHE, 0.7))
        # janela grande com cortina, porta e cobogó acesos
        d.rectangle((318, 900, 538, 1070), fill=(250, 248, 240), outline=CONTORNO, width=6)
        d.rectangle((332, 914, 524, 1056), fill=LIMAO_CLARO)
        d.line((428, 914, 428, 1056), fill=(230, 226, 214), width=8)
        d.polygon([(332, 914), (372, 914), (350, 1056), (332, 1056)], fill=LIMAO)
        d.polygon([(524, 914), (484, 914), (506, 1056), (524, 1056)], fill=LIMAO)
        d.rectangle((590, 890, 694, 1180), fill=_tom(MADEIRA, 1.25), outline=CONTORNO, width=6)
        d.rectangle((610, 910, 674, 990), fill=LIMAO_CLARO, outline=CONTORNO, width=4)
        for i in range(2):
            for j in range(4):
                a, b = 724 + i * 36, 900 + j * 36
                d.rectangle((a, b, a + 32, b + 32), fill=LIMAO_CLARO, outline=_tom(PISTACHE, 0.6), width=6)
        d.ellipse((520, 716, 560, 756), fill=LIMAO_CLARO, outline=CONTORNO, width=5)  # óculo do forro
        # lâmpada da varanda, número e capacho
        d.line((642, 830, 642, 850), fill=CONTORNO, width=4)
        d.ellipse((630, 848, 654, 876), fill=(255, 255, 240))
        # muro baixo e portão
        for a, b in ((x0 - 20, 560), (720, x1 + 20)):
            d.rectangle((a, 1120, b, 1216), fill=_tom(PISTACHE, 0.85), outline=CONTORNO, width=6)
            d.rectangle((a - 4, 1106, b + 4, 1124), fill=(210, 206, 196), outline=CONTORNO, width=4)
        d.rectangle((452, 1136, 528, 1192), fill=(40, 70, 130), outline=CONTORNO, width=4)
        _txt(d, (490, 1136), "27", 44, (246, 246, 250), "anton", centro=True)
        for k in range(8):
            d.line((568 + k * 20, 1110, 568 + k * 20, 1212), fill=(48, 48, 54), width=6)
        d.line((560, 1130, 720, 1130), fill=(48, 48, 54), width=7)
        d.line((560, 1200, 720, 1200), fill=(48, 48, 54), width=7)

    # ================================================ RUA (geral)
    def _prep_rua(self):
        img = Image.new("RGB", (W, H), NOITE)
        _ceu(img, 1000, 3)
        d = ImageDraw.Draw(img)
        _morro(d, 520, 900, 5)
        self.jan_rua = []
        self.jan_rua += _casa_escura(d, -70, 700, 226, 1200, (86, 88, 104), 1)
        self.jan_rua += _casa_escura(d, 868, 660, 1160, 1200, (98, 88, 92), 2)
        d.rectangle((0, 1200, W, 1262), fill=CALCADA, outline=CONTORNO, width=5)
        for k in range(12):
            d.line((k * 100 + 20, 1204, k * 100 - 10, 1258), fill=_tom(CALCADA, 0.7), width=3)
        d.rectangle((0, 1262, W, H), fill=ASFALTO)
        d.rectangle((0, 1262, W, 1282), fill=_tom(CALCADA, 0.6))
        for k in range(4):
            d.polygon([(k * 330 - 60, 1500), (k * 330 + 120, 1500), (k * 330 + 90, 1530), (k * 330 - 100, 1530)], fill=(176, 170, 140))
        _tex(img, (0, 1262, W, H), 0.10, 7, 3, 2)
        _tex(img, (0, 500, W, 1262), 0.05, 8, 4, 4)
        d = ImageDraw.Draw(img)
        self._minha_casa(d)
        luz = _luz([(540, 1000, 620, 560, (1.0, 0.93, 0.45), 1.05, 1.1), (540, 1420, 800, 460, (1.0, 0.92, 0.4), 1.15, 1.1)],
                   (0.52, 0.54, 0.64))
        img = _iluminar(img, luz)
        d = ImageDraw.Draw(img)
        # a luz sai da casa: o que é aceso não escurece
        d.rectangle((332, 914, 524, 1056), fill=LIMAO_CLARO)
        d.line((428, 914, 428, 1056), fill=(214, 200, 120), width=8)
        d.polygon([(332, 914), (372, 914), (350, 1056), (332, 1056)], fill=LIMAO)
        d.polygon([(524, 914), (484, 914), (506, 1056), (524, 1056)], fill=LIMAO)
        self.base_rua = img
        # placa da rua, pregada na parede da casa da esquina
        d.rounded_rectangle((300, 842, 560, 886), radius=6, fill=(34, 62, 122), outline=(226, 230, 240), width=4)
        _txt(d, (430, 847), "RUA DAS ACÁCIAS", 27, (240, 242, 250), "black", centro=True)
        self.pts_rua = _poste(d, 956, 1240, 700, 0.95, cor=(110, 108, 106), lamp=-1)
        # poça de luz na rua
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(300, 1230), (780, 1230), (1010, 1690), (70, 1690)], fill=112)
        self.poca = m.filter(ImageFilter.GaussianBlur(34))

    def plano_rua(self, t, lt, beat, estado):
        img = self.base_rua.copy()
        g = self._pulso(t)
        acende = 0.25 + 0.75 * _ease(lt / 0.35) if t < 3 else 1.0
        img.paste(LIMAO, (0, 0), self.poca.point([int(v * g * acende) for v in range(256)]))
        _brilhar(img, self.g_gr, LIMAO, 540, 980, 0.5 * g * acende)
        _brilhar(img, self.g_med, LIMAO_CLARO, 428, 985, 0.55 * g * acende)
        d = ImageDraw.Draw(img)
        for k, (px, py) in enumerate(self.pts_rua):  # fios até fora do quadro
            bal = math.sin(t * 1.2 + k) * 6
            d.line((px, py, 620, py + 74 + bal, 280, py + 66 + bal, -20, py + 6 + k * 6), fill=(18, 18, 22), width=4, joint="curve")
        for k, (jx, jy, jw) in enumerate(self.jan_rua):  # celulares acendendo nas janelas escuras
            if lt > 0.5 + 0.3 * k or t > 4:
                f = 0.6 + 0.4 * math.sin(t * 3 + k * 2)
                _brilhar(img, self.g_peq, LAVANDA, jx, jy, 0.65 * f)
                d.ellipse((jx - 15, jy - 32, jx + 15, jy + 2), fill=_mix((130, 100, 90), LAVANDA, 0.4))
                d.rectangle((jx - 8, jy + 6, jx + 8, jy + 24), fill=(226, 218, 255))
        _mariposas(d, 642, 862, t, 7, 90, s=0.9)
        # saco plástico rolando no asfalto
        sx = (t * 90) % (W + 200) - 100
        sy = 1400 - abs(math.sin(t * 2.2)) * 46
        d.polygon([(sx, sy), (sx + 34, sy - 18), (sx + 58, sy + 6), (sx + 40, sy + 34), (sx + 6, sy + 28)], fill=(214, 210, 190), outline=CONTORNO)
        if estado.get("coisa"):
            _coisa(d, 640, 1262, 900, 1.0, t, curva=0.5, lado=-1, rim=LIMAO)
        return img

    # ================================================ MEDIDOR (relógio de luz)
    def _prep_medidor(self):
        img = Image.new("RGB", (W, H), PISTACHE)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.09, 11, 6, 6)
        # reboco caído mostrando tijolo
        d.polygon([(0, 1180), (130, 1220), (210, 1340), (160, 1500), (0, 1560)], fill=(172, 96, 64))
        for k in range(6):
            d.line((0, 1220 + k * 56, 190 - abs(k - 2) * 20, 1220 + k * 56), fill=(206, 176, 150), width=8)
        # eletroduto e caixa
        d.rectangle((496, 0, 556, 330), fill=METAL, outline=CONTORNO, width=6)
        d.rounded_rectangle((200, 320, 880, 1330), radius=26, fill=(118, 124, 130), outline=CONTORNO, width=9)
        d.rounded_rectangle((236, 356, 844, 1294), radius=18, fill=(70, 74, 80), outline=CONTORNO, width=6)
        d.polygon([(880, 340), (1050, 290), (1050, 1380), (880, 1310)], fill=(134, 140, 146), outline=CONTORNO)  # portinha
        for k in range(5):
            d.line((915, 420 + k * 40, 1015, 398 + k * 40), fill=(80, 84, 90), width=8)
        # placa 27
        d.rectangle((82, 420, 190, 530), fill=(40, 70, 130), outline=CONTORNO, width=6)
        _txt(d, (136, 428), "27", 68, (246, 246, 250), "anton", centro=True)
        # corpo do relógio
        d.ellipse((290, 410, 790, 910), fill=(196, 198, 196), outline=CONTORNO, width=10)
        d.ellipse((326, 446, 754, 874), fill=(238, 236, 224), outline=CONTORNO, width=6)
        _txt(d, (540, 488), "kWh", 40, (50, 50, 56), "black", centro=True)
        d.rectangle((370, 690, 710, 762), fill=(40, 40, 44), outline=CONTORNO, width=6)  # fenda do disco
        _txt(d, (540, 786), "RELÓGIO DE LUZ", 26, (90, 90, 96), "black", centro=True)
        # fio de entrada cortado (duas pontas com cobre à mostra)
        for x, y0, y1 in ((380, 900, 985), (380, 1130, 1294), (700, 900, 1294)):
            d.line((x, y0, x, y1), fill=(24, 24, 28), width=30)
            d.line((x - 7, y0, x - 7, y1), fill=(70, 70, 78), width=5)
        for ld in (-1, 0, 1):
            d.line((380 + ld * 4, 985, 380 + ld * 13, 1020), fill=(226, 140, 70), width=6)
            d.line((380 + ld * 4, 1130, 380 + ld * 13, 1096), fill=(226, 140, 70), width=6)
        luz = _luz([(860, 260, 1100, 1300, (1.0, 0.92, 0.45), 0.85, 1.1)], (0.40, 0.42, 0.48))
        self.base_medidor = _iluminar(img, luz)
        # adesivo do corte (camada própria, sempre legível)
        ad = Image.new("RGBA", (570, 210), PAPEL + (255,))
        da = ImageDraw.Draw(ad)
        da.rectangle((0, 0, 569, 74), fill=VERMELHO_LACRE + (255,))
        _txt(da, (285, 2), "LIGAÇÃO CORTADA", 56, (255, 250, 240), "anton", centro=True)
        _txt(da, (285, 88), "TERÇA, 14H", 70, (40, 36, 40), "anton", centro=True)
        da.rectangle((0, 0, 569, 209), outline=CONTORNO + (255,), width=6)
        self.adesivo = ad.rotate(-4, expand=True, resample=Image.BICUBIC)

    def plano_medidor(self, t, lt, beat, estado):
        img = self.base_medidor.copy()
        d = ImageDraw.Draw(img)
        g = self._pulso(t)
        # dígitos rolando
        val = 27410 + int(t * 9)
        for k, c in enumerate(str(val)):
            x = 380 + k * 66
            d.rectangle((x, 570, x + 56, 650), fill=(24, 24, 28) if k < 4 else VERMELHO_LACRE, outline=CONTORNO, width=4)
            _txt(d, (x + 28, 570), c, 60, (246, 244, 232), "anton", centro=True)
        # disco girando depressa: marcas correndo na fenda
        d.rounded_rectangle((382, 712, 698, 740), radius=8, fill=(206, 208, 210))
        for k in range(4):
            u = ((t * 1.7 + k / 4) % 1)
            x = 540 - math.cos(u * math.pi) * 150
            w = 5 + 20 * math.sin(u * math.pi)
            d.rectangle((x - w / 2, 712, x + w / 2, 740), fill=VERMELHO_LACRE if k == 0 else (110, 112, 116))
        # brilho no vidro
        d.arc((350, 470, 730, 850), 200 + 8 * math.sin(t), 246 + 8 * math.sin(t), fill=(255, 255, 250), width=16)
        # faísca limão entre as pontas cortadas, sem encostar
        if (t * 5) % 1 < 0.55:
            pts = [(380, 1020)]
            for k in range(1, 5):
                pts.append((380 + math.sin(t * 90 + k * 5) * 22, 1020 + k * 16))
            pts.append((380, 1096))
            _brilhar(img, self.g_peq, LIMAO, 380, 1058, 0.9)
            d.line(pts, fill=LIMAO_CLARO, width=6, joint="curve")
        img.paste(self.adesivo, (420, int(985 + math.sin(t * 2.2) * 4)), self.adesivo)
        _brilhar(img, self.g_gr, LIMAO, 990, 330, 0.34 * g)
        _mariposas(d, 830, 470, t, 4, 120, s=1.6)
        return img

    # ================================================ CELULAR (o grupo da rua)
    TELA = (170, 262, 910, 1500)
    CASAS = (12, 9, 33, 20, 41, 16, 8, 25, 30, 14, 37, 11, 22, 5, 18, 29, 40, 7)

    def _prep_celular(self):
        fundo = self.base_rua.filter(ImageFilter.GaussianBlur(16))
        self.fundo_cel = Image.blend(fundo, Image.new("RGB", (W, H), (10, 10, 16)), 0.35)
        x0, y0, x1, y1 = self.TELA
        for nome in ("base_celular", "base_foto"):
            img = self.fundo_cel.copy()
            _brilhar(img, self.g_gr, LAVANDA, 540, 880, 0.5)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((x0 - 24, y0 - 24, x1 + 24, y1 + 24), radius=74, fill=(16, 16, 20), outline=(88, 88, 100), width=6)
            d.rounded_rectangle(self.TELA, radius=54, fill=(34, 31, 48))
            d.rounded_rectangle((x0, y0, x1, y0 + 170), radius=54, fill=(62, 54, 96))
            d.rectangle((x0, y0 + 100, x1, y0 + 170), fill=(62, 54, 96))
            d.ellipse((x0 + 34, y0 + 48, x0 + 134, y0 + 148), fill=LAVANDA)
            d.polygon([(x0 + 58, y0 + 98), (x0 + 84, y0 + 70), (x0 + 110, y0 + 98)], fill=(62, 54, 96))
            d.rectangle((x0 + 66, y0 + 98, x0 + 102, y0 + 126), fill=(62, 54, 96))
            _txt(d, (x0 + 158, y0 + 44), "Rua das Acácias", 50, (250, 248, 255))
            _txt(d, (x0 + 158, y0 + 106), "31 vizinhos", 34, (206, 196, 246), "xb")
            setattr(self, nome, img)

    def _moldura_cel(self, img, t, estado):
        d = ImageDraw.Draw(img)
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        _mao_segura(d, 122, 1440, 0.92, -1, t, tens)
        _mao_segura(d, 958, 1440, 0.92, 1, t, tens)

    def plano_celular(self, t, lt, beat, estado):
        img = self.base_celular.copy()
        x0, y0, x1, y1 = self.TELA
        area = Image.new("RGB", (x1 - x0, y1 - y0 - 200), (34, 31, 48))
        d = ImageDraw.Draw(area)
        alt = 166
        n = 3.0 + max(0.0, lt - 0.15) * 4.2  # uma mensagem a cada ~0,25 s
        inteiro = int(n)
        frac = _ease((n - inteiro) * 2.2)
        for k in range(inteiro + 1):
            y = area.height - 20 - (inteiro - k + frac) * alt
            if k == inteiro:
                y = area.height - 20 - frac * alt
            if y < -alt or y > area.height:
                continue
            c = self.CASAS[k % len(self.CASAS)]
            d.ellipse((28, y + 26, 108, y + 106), fill=_mix((90, 84, 130), LAVANDA, (c % 5) / 6), outline=(20, 18, 30), width=3)
            _txt(d, (68, y + 40), str(c), 40, (20, 18, 30), centro=True)
            d.rounded_rectangle((126, y + 8, 690, y + 148), radius=30, fill=(74, 66, 108))
            _txt(d, (152, y + 16), f"Casa {c}", 32, LAVANDA)
            _txt(d, (152, y + 62), "apaga a luz agora", 54, (255, 255, 255))
            _txt(d, (596, y + 18), estado["relogio"], 26, (190, 182, 226), "xb")
        img.paste(area, (x0, y0 + 176))
        img.paste((255, 255, 255), (0, 0), Image.new("L", (W, H), int(14 * abs(math.sin(t * 9)))))  # tela pulsando
        dx = int(math.sin(t * 70) * 7) if (lt % 0.5) < 0.28 else 0  # vibração
        if dx:
            img.paste(img.crop((140, 230, 940, 1530)), (140 + dx, 230))
        self._moldura_cel(img, t, estado)
        return img

    # ================================================ FOTO (mensagem com a foto)
    def _prep_foto(self):
        cena = self.base_rua.copy()
        img_l = self.poca
        cena.paste(LIMAO, (0, 0), img_l)
        _brilhar(cena, self.g_gr, LIMAO, 540, 980, 0.42)
        d = ImageDraw.Draw(cena)
        _coisa(d, 612, 1276, 800, 1.0, 0.7, curva=0.75, lado=-1, rim=LIMAO)
        self.foto_img = cena.crop((190, 440, 850, 1330)).resize((640, 863), Image.LANCZOS)

    def plano_foto(self, t, lt, beat, estado):
        img = self.base_foto.copy()
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.TELA
        d.rounded_rectangle((x0 + 26, y0 + 196, x1 - 26, y1 - 72), radius=34, fill=(74, 66, 108))
        _txt(d, (x0 + 56, y0 + 208), "Casa 20", 40, LAVANDA)
        _txt(d, (x1 - 150, y0 + 212), estado["relogio"], 32, (200, 192, 236), "xb")
        foto = self.foto_img
        k = _ease(lt / 0.5)
        if k < 0.98:
            foto = foto.resize((max(8, int(16 + 300 * k)), max(10, int(22 + 400 * k)))).resize(foto.size, Image.BILINEAR)
        img.paste(foto, (x0 + 50, y0 + 270))
        d.rectangle((x0 + 50, y0 + 270, x0 + 690, y0 + 1133), outline=(26, 24, 38), width=5)
        # círculo de caneta em volta do poste
        if lt > 0.7:
            p = _ease((lt - 0.7) / 0.7)
            d.arc((x0 + 226, y0 + 290, x0 + 616, y0 + 1115), -100, -100 + 364 * p, fill=(255, 90, 80), width=11)
        # alguém digitando
        for j in range(3):
            r = 7 + 4 * max(0, math.sin(t * 7 - j * 0.9))
            cx, cy = x0 + 70 + j * 34, y1 - 34
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=LAVANDA)
        self._moldura_cel(img, t, estado)
        return img

    # ================================================ NEIDE (janela da frente)
    def _prep_neide(self):
        img = Image.new("RGB", (W, H), (108, 100, 116))
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.08, 21, 5, 5)
        d.rectangle((130, 250, 950, 1500), fill=(196, 188, 178), outline=CONTORNO, width=10)
        d.rectangle((176, 296, 904, 1460), fill=(26, 25, 34), outline=CONTORNO, width=8)
        # venezianas abertas
        for a, b in ((-70, 128), (952, 1150)):
            d.rectangle((a, 270, b, 1480), fill=(92, 118, 104), outline=CONTORNO, width=8)
            for k in range(22):
                d.line((a + 16, 320 + k * 52, b - 16, 320 + k * 52), fill=(60, 80, 70), width=12)
        # sala dela no escuro: santo no oratório, relógio parado, cristaleira
        d.rectangle((210, 560, 330, 1200), fill=(48, 44, 56), outline=CONTORNO, width=4)
        for k in range(4):
            d.line((214, 700 + k * 130, 326, 700 + k * 130), fill=(74, 68, 86), width=5)
            d.ellipse((236, 650 + k * 130, 270, 696 + k * 130), fill=(80, 76, 96))
            d.ellipse((284, 660 + k * 130, 310, 696 + k * 130), fill=(80, 76, 96))
        d.ellipse((770, 480, 870, 580), fill=(66, 62, 78), outline=CONTORNO, width=5)
        d.line((820, 530, 820, 496), fill=(150, 146, 160), width=5)
        d.line((820, 530, 846, 540), fill=(150, 146, 160), width=5)
        # peitoril e vasinhos
        d.rectangle((100, 1460, 980, 1530), fill=(210, 204, 192), outline=CONTORNO, width=8)
        for x in (190, 890):
            d.polygon([(x - 56, 1360), (x + 56, 1360), (x + 40, 1466), (x - 40, 1466)], fill=TELHA, outline=CONTORNO)
            for k in range(7):
                a = -1.57 + (k - 3) * 0.36
                d.line((x, 1364, x + math.cos(a) * 110, 1364 + math.sin(a) * 120), fill=(84, 130, 78), width=14)
        luz = _luz([(540, 1250, 620, 700, (0.72, 0.66, 1.0), 0.85, 1.2), (1080, 1500, 900, 900, (1.0, 0.92, 0.45), 0.35, 1.3)],
                   (0.34, 0.35, 0.44))
        self.base_neide = _iluminar(img, luz)

    def plano_neide(self, t, lt, beat, estado):
        img = self.base_neide.copy()
        falando = beat.get("voz") == "neide"
        cx, cy, s = 540 + math.sin(t * 1.1) * 8, 850, 1.45
        d = ImageDraw.Draw(img)
        cab = (120, 110, 122)
        personagem(img, cx, cy, s, t, pele=_mix(PELE_NEIDE, LAVANDA, 0.22), cabelo=cab, roupa=(142, 84, 116), falando=falando,
                   olhar=(0.1, 0.35), expressao="medo")
        d = ImageDraw.Draw(img)
        # bobes no cabelo
        for k in range(5):
            a = math.pi * (1.14 + k * 0.18)
            bx, by = cx + math.cos(a) * 142 * s, cy - 24 * s + math.sin(a) * 126 * s
            d.rounded_rectangle((bx - 34 * s, by - 24 * s, bx + 34 * s, by + 24 * s), radius=int(20 * s), fill=(214, 128, 164), outline=CONTORNO, width=8)
            for j in (-14, 0, 14):
                d.line((bx + j * s, by - 18 * s, bx + j * s, by + 18 * s), fill=(150, 76, 110), width=5)
        # rugas e brinco
        for ld in (-1, 1):
            d.arc((cx + ld * 52 * s - 34 * s, cy + 12 * s, cx + ld * 52 * s + 34 * s, cy + 54 * s), 20, 160, fill=(120, 84, 84), width=5)
            d.line((cx + ld * 44 * s, cy + 74 * s, cx + ld * 58 * s, cy + 108 * s), fill=(120, 84, 84), width=5)
            d.ellipse((cx + ld * 118 * s - 9, cy + 44 * s, cx + ld * 118 * s + 9, cy + 44 * s + 22), fill=(246, 214, 120), outline=CONTORNO, width=3)
        # robe florido
        for k in range(9):
            fx, fy = cx - 190 * s + (k * 97) % int(380 * s), cy + 270 * s + (k * 61) % int(170 * s)
            if fy < 1440:
                for j in range(5):
                    a = j * 1.257 + k
                    d.ellipse((fx + math.cos(a) * 14 - 9, fy + math.sin(a) * 14 - 9, fx + math.cos(a) * 14 + 9, fy + math.sin(a) * 14 + 9), fill=(232, 196, 214))
                d.ellipse((fx - 7, fy - 7, fx + 7, fy + 7), fill=LIMAO)
        # celular na mão, gravando o áudio: a única luz dela
        mx, my = cx + 190, 1300 + math.sin(t * 2.3) * 8
        _brilhar(img, self.g_gr, LAVANDA, mx - 90, my - 160, 0.34 + 0.05 * math.sin(t * 6))
        d.rounded_rectangle((mx - 62, my - 120, mx + 62, my + 120), radius=20, fill=(24, 24, 32), outline=(214, 204, 255), width=6)
        d.rounded_rectangle((mx - 80, my + 10, mx + 80, my + 150), radius=50, fill=_mix(PELE_NEIDE, LAVANDA, 0.25), outline=CONTORNO, width=8)
        for k in range(3):
            d.line((mx - 40 + k * 40, my + 20, mx - 40 + k * 40, my + 74), fill=(120, 84, 84), width=5)
        # peitoril por cima do robe, cortina de crochê balançando no alto
        img.paste(self.base_neide.crop((0, 1455, W, H)), (0, 1455))
        for lado in (0, 1):
            pts = []
            base = 180 if lado == 0 else 900
            sg = 1 if lado == 0 else -1
            for k in range(13):
                y = 300 + k * 60
                pts.append((base + sg * (150 - k * 7 + math.sin(t * 1.4 + k * 0.5) * 9), y))
            d.polygon([(base, 300)] + pts + [(base, 1020)], fill=(150, 144, 172), outline=CONTORNO)
            for k in range(1, 12, 2):
                x, y = pts[k]
                for j in range(3):
                    ex = base + (x - base) * (0.25 + 0.28 * j)
                    d.ellipse((ex - 11, y - 11, ex + 11, y + 11), fill=(48, 45, 62))
        return img

    # ================================================ JANELAS (os vizinhos)
    def _prep_janelas(self):
        img = Image.new("RGB", (W, H), NOITE)
        d = ImageDraw.Draw(img)
        cores = [(118, 104, 112), (96, 112, 124), (126, 116, 98)]
        self.jans = []
        for c in range(3):
            x0 = c * 360
            topo = (150, 90, 190)[c]
            d.rectangle((x0, topo, x0 + 360, H), fill=cores[c], outline=CONTORNO, width=8)
            for r in range(4):
                y0 = 250 + r * 370 + (0, -44, 26)[c]
                d.rectangle((x0 + 50, y0 - 14, x0 + 310, y0 + 256), fill=_tom(cores[c], 1.35), outline=CONTORNO, width=6)
                d.rectangle((x0 + 68, y0, x0 + 292, y0 + 236), fill=(22, 21, 30), outline=CONTORNO, width=6)
                d.rectangle((x0 + 40, y0 + 250, x0 + 320, y0 + 274), fill=_tom(cores[c], 1.5), outline=CONTORNO, width=5)
                self.jans.append((x0 + 180, y0 + 120, r * 3 + c))
        # ar-condicionado, antena, roupa e fios na fachada
        for x, y in ((250, 560), (640, 900), (990, 1270)):
            d.rectangle((x, y, x + 90, y + 56), fill=METAL, outline=CONTORNO, width=5)
            d.ellipse((x + 22, y + 6, x + 66, y + 50), outline=(80, 84, 90), width=5)
        d.ellipse((330, 500, 420, 570), fill=(170, 172, 178), outline=CONTORNO, width=5)
        _tex(img, (0, 0, W, H), 0.07, 31, 5, 5)
        luz = _luz([(540, 2000, 1100, 1300, (1.0, 0.92, 0.42), 0.75, 1.1)], (0.50, 0.50, 0.62))
        self.base_janelas = _iluminar(img, luz)

    def plano_janelas(self, t, lt, beat, estado):
        img = self.base_janelas.copy()
        d = ImageDraw.Draw(img)
        for x, y, i in self.jans:
            entra = _ease((lt + 0.35 - (i * 5 % 12) * 0.07) / 0.3)
            if entra <= 0 or i == 4 and lt < 1.4:  # a do meio aparece por último
                continue
            yy = y + (1 - entra) * 130
            cel = Image.new("RGB", (212, 224), (22, 21, 30))
            dc = ImageDraw.Draw(cel)
            _brilhar(cel, self.g_med, LAVANDA, 106, 200, 0.55 + 0.08 * math.sin(t * 5 + i))
            cx, cy = 106 + math.sin(t * 0.9 + i) * 6, 112 + (yy - y)
            roupa = _tom([(110, 90, 120), (90, 104, 120), (120, 104, 90)][i % 3], 0.9)
            dc.rounded_rectangle((cx - 88, cy + 62, cx + 88, cy + 250), radius=40, fill=roupa, outline=CONTORNO, width=5)
            _cara(dc, cx, cy, 1.08, t, seed=i + 3, olho=(0.0, 0.5))
            dc.rounded_rectangle((cx + 26, cy + 72, cx + 70, cy + 140), radius=8, fill=(228, 220, 255), outline=CONTORNO, width=4)
            img.paste(cel, (x - 106, y - 114))
            if i % 4 == 1:  # cortina entreaberta se mexendo
                w = 40 + 10 * math.sin(t * 1.6 + i)
                d.polygon([(x - 106, y - 114), (x - 106 + w, y - 114), (x - 106 + w * 0.7, y + 110), (x - 106, y + 110)], fill=(96, 90, 122), outline=CONTORNO)
        for k in range(3):
            y = 212 + k * 14
            d.line((0, y, 540, y + 40 + math.sin(t * 1.3 + k) * 8, W, y - 10), fill=(16, 16, 20), width=5, joint="curve")
        return img

    # ================================================ DISJUNTOR (quadro de luz)
    def _prep_disjuntor(self):
        img = Image.new("RGB", (W, H), (214, 206, 172))
        d = ImageDraw.Draw(img)
        for r in range(12):  # azulejo antigo de cozinha
            for c in range(7):
                x, y = c * 160 - 20, r * 170 - 40
                d.rectangle((x, y, x + 156, y + 166), fill=_tom((222, 218, 190), 0.94 + 0.05 * ((r * 3 + c) % 3)))
                if (r + c) % 2 == 0:
                    for a in range(4):
                        ang = a * math.pi / 2
                        ex, ey = x + 78 + math.cos(ang) * 30, y + 83 + math.sin(ang) * 30
                        d.ellipse((ex - 18, ey - 18, ex + 18, ey + 18), fill=(150, 172, 120))
                    d.ellipse((x + 66, y + 71, x + 90, y + 95), fill=(196, 120, 70))
        # porta aberta com a etiqueta do eletricista
        d.polygon([(250, 330), (20, 270), (20, 1400), (250, 1330)], fill=(168, 172, 176), outline=CONTORNO)
        # caixa
        d.rounded_rectangle((250, 330, 900, 1330), radius=18, fill=(186, 190, 192), outline=CONTORNO, width=10)
        d.rounded_rectangle((290, 370, 860, 1290), radius=12, fill=(120, 126, 130), outline=CONTORNO, width=6)
        d.rounded_rectangle((330, 395, 820, 465), radius=8, fill=PAPEL, outline=CONTORNO, width=4)
        _txt(d, (575, 402), "CHAVE GERAL", 48, (40, 38, 44), "anton", centro=True)
        d.rounded_rectangle((430, 490, 720, 850), radius=14, fill=(38, 38, 44), outline=CONTORNO, width=8)
        _txt(d, (575, 498), "LIGADO", 34, (236, 236, 236), centro=True)
        _txt(d, (575, 800), "DESLIGADO", 34, (236, 236, 236), centro=True)
        d.rectangle((520, 556, 630, 790), fill=(14, 14, 18), outline=CONTORNO, width=5)
        for k, nome in enumerate(("SALA", "COZINHA", "QUARTO", "QUINTAL")):
            x = 322 + k * 128
            d.rounded_rectangle((x, 920, x + 112, 1150), radius=10, fill=(44, 44, 50), outline=CONTORNO, width=6)
            d.rectangle((x + 34, 960, x + 78, 1100), fill=(16, 16, 20))
            d.rounded_rectangle((x + 28, 1040, x + 84, 1094), radius=8, fill=(90, 92, 100), outline=CONTORNO, width=4)
            d.rectangle((x, 1166, x + 112, 1206), fill=PAPEL, outline=CONTORNO, width=3)
            _txt(d, (x + 56, 1172), nome, 22, (50, 46, 60), centro=True)
        _tex(img, (0, 0, W, H), 0.05, 41, 4, 4)
        luz = _luz([(930, 420, 1000, 1200, (1.0, 0.93, 0.5), 0.75, 1.1)], (0.44, 0.44, 0.46))
        img = _iluminar(img, luz)
        _girado(img, (134, 840), "INSTALADO POR OSVALDO · 2001", 34, (60, 50, 40), 90, fundo=PAPEL, pad=14)
        self.base_disjuntor = img

    def plano_disjuntor(self, t, lt, beat, estado):
        img = self.base_disjuntor.copy()
        d = ImageDraw.Draw(img)
        dur = estado.get("dur_beat", 3.0)
        p = _ease((lt - 0.35) / 0.16)
        volta = 0.12 * math.sin(t * 30) * max(0.0, 1 - abs(lt - dur * 0.55) / 0.5)  # chacoalha a chave: nada
        y = 580 + (p + volta) * 118
        d.rounded_rectangle((500, y, 650, y + 80), radius=14, fill=VERMELHO_LACRE, outline=CONTORNO, width=8)
        d.line((520, y + 18, 630, y + 18), fill=(250, 150, 140), width=6)
        # a lâmpada do teto, pendurada ao lado: continua acesa
        g = self._pulso(t)
        bx = 946 + math.sin(t * 1.5) * 12
        d.line((946, 0, bx, 480), fill=(30, 28, 32), width=8)
        d.rectangle((bx - 26, 470, bx + 26, 528), fill=(60, 56, 50), outline=CONTORNO, width=4)
        _brilhar(img, self.g_gr, LIMAO, bx, 600, 0.75 * g)
        _brilhar(img, self.g_med, LIMAO_CLARO, bx, 600, 0.9 * g)
        d.ellipse((bx - 64, 520, bx + 64, 662), fill=(255, 254, 236), outline=(214, 180, 60), width=5)
        _mariposas(d, bx - 20, 600, t, 4, 130, s=1.5)
        # mão do POV puxando a alavanca pra baixo
        tre = math.sin(t * 31) * 3 * max(0.0, (estado["bpm"] - 100) / 40)
        hx, hy = 700 + tre, y + 60
        d.line((hx + 100, hy + 130, 1130, hy + 660), fill=CONTORNO, width=216)
        d.line((hx + 100, hy + 130, 1130, hy + 660), fill=MANGA, width=200)
        d.rounded_rectangle((hx - 60, hy - 40, hx + 180, hy + 210), radius=80, fill=PELE, outline=CONTORNO, width=9)
        for k in range(4):
            fy = hy - 36 + k * 54
            comp = (150, 128, 112, 88)[k]
            d.rounded_rectangle((hx - comp, fy, hx + 60, fy + 52), radius=26, fill=PELE, outline=CONTORNO, width=7)
            d.rounded_rectangle((hx - comp + 8, fy + 10, hx - comp + 38, fy + 40), radius=12, fill=_tom(PELE, 1.25))
        d.rounded_rectangle((hx - 40, hy - 26, hx + 90, hy + 180), radius=50, fill=PELE)
        return img

    # ================================================ LÂMPADA (acesa na mão)
    def _prep_lampada(self):
        img = Image.new("RGB", (W, H), (190, 196, 158))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 250), fill=(206, 200, 184))  # forro
        for k in range(7):
            d.line((k * 180, 0, 540 + (k * 180 - 540) * 0.8, 250), fill=(160, 154, 140), width=5)
        d.line((0, 250, W, 250), fill=CONTORNO, width=6)
        # quadro torto, estante e sofá
        d.polygon([(90, 520), (330, 500), (344, 760), (104, 782)], fill=MADEIRA, outline=CONTORNO)
        d.polygon([(114, 544), (308, 526), (320, 738), (126, 756)], fill=(150, 176, 190))
        d.polygon([(118, 740), (190, 620), (240, 680), (270, 640), (318, 736)], fill=(104, 134, 90))
        d.rectangle((800, 480, 1080, 1240), fill=MADEIRA, outline=CONTORNO, width=8)
        rng = np.random.default_rng(4)
        for r in range(4):
            y = 640 + r * 180
            d.rectangle((816, y, 1080, y + 16), fill=_tom(MADEIRA, 0.6))
            x = 824
            while x < 1070:
                w, h = rng.uniform(22, 44), rng.uniform(90, 136)
                d.rectangle((x, y - h, x + w, y), fill=[(150, 70, 60), (70, 100, 130), (190, 160, 90), (100, 130, 90)][int(rng.integers(0, 4))], outline=CONTORNO, width=3)
                x += w + 2
        d.rounded_rectangle((-60, 1160, 700, 1560), radius=60, fill=(104, 122, 140), outline=CONTORNO, width=9)
        d.rounded_rectangle((-60, 1330, 740, 1640), radius=50, fill=(120, 140, 158), outline=CONTORNO, width=9)
        d.rectangle((0, 1640, W, H), fill=(130, 100, 76))
        _tex(img, (0, 0, W, H), 0.05, 51, 5, 5)
        img = img.filter(ImageFilter.GaussianBlur(3))
        luz = _luz([(540, 900, 900, 1000, (1.0, 0.92, 0.5), 1.0, 1.2)], (0.30, 0.31, 0.38))
        self.base_lampada = _iluminar(img, luz)

    def plano_lampada(self, t, lt, beat, estado):
        img = self.base_lampada.copy()
        d = ImageDraw.Draw(img)
        g = self._pulso(t)
        # soquete vazio balançando
        a = math.sin(t * 2.6) * 0.16
        sx, sy = 690 + math.sin(a) * 420, 60 + math.cos(a) * 420
        d.line((690, 0, sx, sy), fill=(26, 24, 28), width=10)
        d.rounded_rectangle((sx - 48, sy - 10, sx + 48, sy + 86), radius=14, fill=(60, 54, 50), outline=CONTORNO, width=7)
        d.ellipse((sx - 40, sy + 62, sx + 40, sy + 102), fill=(12, 11, 14), outline=CONTORNO, width=6)
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        sobe = (1 - _ease(lt / 0.4)) * 260
        bx, by = 480 + math.sin(t * 27) * 4 * tens, 850 + sobe + math.sin(t * 1.7) * 10
        _brilhar(img, self.g_gr, LIMAO, bx, by, 0.95 * g)
        # raios girando devagar
        raios = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(raios)
        for k in range(12):
            an = k * math.pi / 6 + t * 0.15
            dr.polygon([(bx, by), (bx + math.cos(an - 0.07) * 760, by + math.sin(an - 0.07) * 760),
                        (bx + math.cos(an + 0.07) * 760, by + math.sin(an + 0.07) * 760)], fill=int(30 * g))
        img.paste(LIMAO_CLARO, (0, 0), raios.filter(ImageFilter.BoxBlur(10)))
        d = ImageDraw.Draw(img)
        # rosca, bulbo e filamento
        d.polygon([(bx - 80, by + 130), (bx + 80, by + 130), (bx + 62, by + 230), (bx - 62, by + 230)], fill=LIMAO_CLARO, outline=(190, 160, 50))
        d.ellipse((bx - 172, by - 180, bx + 172, by + 164), fill=LIMAO_CLARO, outline=(200, 170, 60), width=8)
        d.ellipse((bx - 130, by - 140, bx + 130, by + 122), fill=(255, 255, 244))
        fil = [(bx - 40, by + 150), (bx - 60, by - 10)]
        fil += [(bx - 60 + k * 15, by - 10 + (-22 if k % 2 else 22) + math.sin(t * 40 + k) * 4) for k in range(1, 8)]
        fil += [(bx + 60, by - 10), (bx + 40, by + 150)]
        d.line(fil, fill=(226, 150, 30), width=9, joint="curve")
        d.rectangle((bx - 62, by + 226, bx + 62, by + 320), fill=METAL, outline=CONTORNO, width=7)
        for k in range(3):
            d.line((bx - 62, by + 250 + k * 26, bx + 62, by + 240 + k * 26), fill=(90, 94, 100), width=7)
        # punho e antebraço
        d.line((bx + 30, by + 520, bx + 150, H + 260), fill=CONTORNO, width=268)
        d.line((bx + 30, by + 520, bx + 150, H + 260), fill=MANGA, width=250)
        d.rounded_rectangle((bx - 150, by + 270, bx + 170, by + 600), radius=110, fill=PELE, outline=CONTORNO, width=10)
        for k in range(4):
            fy = by + 282 + k * 68
            d.rounded_rectangle((bx - 176, fy, bx + 60, fy + 64), radius=32, fill=_mix(PELE, LIMAO, 0.18 - 0.04 * k), outline=CONTORNO, width=8)
            d.line((bx - 90, fy + 14, bx - 90, fy + 46), fill=_tom(PELE, 0.7), width=5)
        d.rounded_rectangle((bx + 44, by + 220, bx + 118, by + 460), radius=36, fill=_mix(PELE, LIMAO, 0.2), outline=CONTORNO, width=8)
        d.rounded_rectangle((bx + 60, by + 232, bx + 102, by + 282), radius=16, fill=_tom(PELE, 1.35))
        _mariposas(d, bx, by - 40, t, 7, 300, s=1.7)
        return img

    # ================================================ FIOS (olhando pra cima)
    def _prep_fios(self):
        img = Image.new("RGB", (W, H), NOITE)
        _ceu(img, H, 9)
        d = ImageDraw.Draw(img)
        # copa de árvore num canto e beiral no outro
        rng = np.random.default_rng(6)
        for _ in range(70):
            x, y, r = rng.uniform(-60, 330), rng.uniform(1330, 1980), rng.uniform(40, 90)
            d.ellipse((x - r, y - r, x + r, y + r), fill=_tom((58, 78, 58), rng.uniform(0.7, 1.15)))
        d.polygon([(W, 1420), (820, 1560), (820, 1620), (W, 1500)], fill=TELHA, outline=CONTORNO)
        d.rectangle((850, 1590, W, H), fill=(92, 96, 110), outline=CONTORNO, width=6)
        # poste visto de baixo
        d.polygon([(516, 330), (566, 330), (636, H), (446, H)], fill=(136, 132, 124), outline=CONTORNO)
        d.polygon([(545, 330), (566, 330), (636, H), (560, H)], fill=(106, 102, 98))
        for y, m in ((440, 380), (760, 340)):
            d.polygon([(540 - m, y - 16), (540 + m, y + 14), (540 + m, y + 52), (540 - m, y + 22)], fill=MADEIRA, outline=CONTORNO)
        self.iso = []
        for y, m in ((440, 380), (760, 340)):
            for k in (-0.9, -0.5, 0.5, 0.9):
                x, yy = 540 + m * k, y + 15 * k
                d.rounded_rectangle((x - 17, yy - 62, x + 17, yy), radius=8, fill=(176, 190, 178), outline=CONTORNO, width=5)
                d.rectangle((x - 25, yy - 46, x + 25, yy - 34), fill=(130, 146, 134), outline=CONTORNO, width=3)
                self.iso.append((x, yy - 62))
        # transformador
        d.rounded_rectangle((630, 850, 900, 1230), radius=40, fill=(128, 134, 138), outline=CONTORNO, width=9)
        for k in range(6):
            d.line((660 + k * 42, 900, 660 + k * 42, 1200), fill=(92, 98, 102), width=10)
        d.ellipse((630, 826, 900, 886), fill=(150, 156, 160), outline=CONTORNO, width=7)
        d.rounded_rectangle((668, 1010, 862, 1090), radius=8, fill=LIMAO, outline=CONTORNO, width=6)
        _txt(d, (765, 1014), "PERIGO", 52, (30, 28, 30), "anton", centro=True)
        _tex(img, (430, 330, 910, H), 0.07, 61, 4, 4)
        luz = _luz([(540, 2000, 1000, 1500, (1.0, 0.92, 0.42), 0.85, 1.2)], (0.62, 0.64, 0.76))
        self.base_fios = _iluminar(img, luz)

    def plano_fios(self, t, lt, beat, estado):
        img = self.base_fios.copy()
        d = ImageDraw.Draw(img)
        amp = 5 + 9 * _ease(lt / 1.2)
        for k, (x, y) in enumerate(self.iso):
            for ld in (-1, 1):
                fim = -40 if ld < 0 else W + 40
                pts = []
                for j in range(23):
                    u = j / 22
                    xx = x + (fim - x) * u
                    yy = y + math.sin(u * math.pi * 0.6) * 66 + (k % 4) * 5 * u
                    yy += math.sin(t * 85 + j * 1.3 + k) * amp * math.sin(u * math.pi) + math.sin(t * 9 - j * 0.6) * amp * 0.8 * u
                    pts.append((xx, yy))
                d.line(pts, fill=(12, 12, 16), width=7, joint="curve")
        # tênis pendurado e pipa presa, sacudindo
        a = math.sin(t * 3.1) * 0.22
        ox, oy = 150, 832
        for k, dx in enumerate((-26, 24)):
            px, py = ox + dx + math.sin(a + k * 0.3) * 170, oy + 170 + k * 26
            d.line((ox, oy - 10, px, py), fill=(230, 226, 214), width=5)
            d.polygon([(px - 24, py), (px + 24, py), (px + 34, py + 46), (px + 76, py + 66), (px + 74, py + 90), (px - 28, py + 90)], fill=(204, 74, 62), outline=CONTORNO)
            d.rectangle((px - 28, py + 82, px + 76, py + 98), fill=(244, 240, 230), outline=CONTORNO, width=3)
        kx, ky = 900 + math.sin(t * 2.7) * 12, 610
        d.polygon([(kx, ky - 84), (kx + 66, ky), (kx, ky + 100), (kx - 66, ky)], fill=LAVANDA, outline=CONTORNO)
        d.line((kx, ky - 84, kx, ky + 100), fill=CONTORNO, width=4)
        d.line((kx - 66, ky, kx + 66, ky), fill=CONTORNO, width=4)
        rab = [(kx + math.sin(t * 5 + j * 0.8) * 10 * j / 3, ky + 100 + j * 26) for j in range(8)]
        d.line(rab, fill=(226, 220, 240), width=6, joint="curve")
        # o zumbido
        for k in range(3):
            f = (t * 0.9 + k / 3) % 1
            c = _mix((70, 72, 84), LIMAO, math.sin(f * math.pi))
            _txt(d, (250 - 30 * k + math.sin(t * 40 + k) * 5, 1250 - f * 210 + k * 30), "zzzz", 58 + 10 * k, c, "anton")
        return img

    # ================================================ POSTE (a rua em perspectiva)
    def _prep_poste(self):
        img = Image.new("RGB", (W, H), NOITE)
        _ceu(img, 1000, 13)
        d = ImageDraw.Draw(img)
        vx, vy = 540, 930
        # clarão frio no fim da rua para recortar a silhueta
        _brilhar(img, self.g_gr, (128, 134, 160), vx, vy - 40, 0.8)
        d.polygon([(vx - 40, vy), (vx + 40, vy), (W + 420, H), (-420, H)], fill=ASFALTO)
        d.polygon([(vx - 40, vy), (-420, H), (-900, H), (vx - 70, vy)], fill=CALCADA)
        d.polygon([(vx + 40, vy), (W + 420, H), (W + 900, H), (vx + 70, vy)], fill=CALCADA)
        # casas dos dois lados, em faixas que fogem para o fundo
        self.jan_poste = []
        cores = [(104, 100, 118), (92, 106, 114), (118, 104, 102), (100, 98, 96)]
        for ld in (-1, 1):
            for k in range(3, -1, -1):
                u0, u1 = 0.62 ** k, 0.62 ** (k + 1)
                xa, xb = vx + ld * (70 + 640 * u0), vx + ld * (70 + 640 * u1)
                ta, tb = vy - 760 * u0, vy - 760 * u1
                ba, bb = vy + 470 * u0, vy + 470 * u1
                c = cores[(k + (ld > 0)) % 4]
                d.polygon([(xa, ta), (xb, tb), (xb, bb), (xa, ba)], fill=c, outline=CONTORNO)
                d.line((xa, ta, xb, tb), fill=CONTORNO, width=6)
                d.line((xb, tb, xb, bb), fill=CONTORNO, width=5)
                for r in range(2):
                    for q in range(2):
                        f0, f1 = 0.16 + q * 0.44, 0.44 + q * 0.44
                        g0, g1 = 0.16 + r * 0.4, 0.40 + r * 0.4

                        def P(f, g):
                            x = xa + (xb - xa) * f
                            return x, (ta + (tb - ta) * f) * (1 - g) + (ba + (bb - ba) * f) * g
                        pol = [P(f0, g0), P(f1, g0), P(f1, g1), P(f0, g1)]
                        d.polygon(pol, fill=(20, 20, 28), outline=CONTORNO)
                        cx, cy = P((f0 + f1) / 2, (g0 + g1) / 2)
                        self.jan_poste.append((cx, cy, u0))
        for k in range(6):  # faixa do meio da rua
            u0, u1 = 0.66 ** k, 0.66 ** k * 0.82
            ya, yb = vy + 990 * u0, vy + 990 * u1
            d.polygon([(vx - 16 * u1, yb), (vx + 16 * u1, yb), (vx + 16 * u0 * 1.4, ya), (vx - 16 * u0 * 1.4, ya)], fill=(190, 182, 140))
        self.pts_p = []
        for k in range(3, -1, -1):  # postes de verdade, na calçada da direita
            u = 0.6 ** k
            self.pts_p.append(_poste(d, vx + 50 + 370 * u, vy + 330 * u, 1010 * u, 1.0 * u, cor=(116, 112, 108), lamp=-1 if k else 0))
        _tex(img, (0, 930, W, H), 0.09, 71, 3, 2)
        luz = _luz([(540, 1980, 1050, 860, (1.0, 0.92, 0.42), 1.25, 1.0)], (0.60, 0.62, 0.74))
        self.base_poste = _iluminar(img, luz)

    def plano_poste(self, t, lt, beat, estado):
        img = self.base_poste.copy()
        d = ImageDraw.Draw(img)
        for a, b in zip(self.pts_p[1:], self.pts_p[:-1]):
            for k, (p, q) in enumerate(zip(a, b)):
                m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 24 + math.sin(t * 1.4 + k) * 5)
                d.line((*p, *m, *q), fill=(14, 14, 18), width=4, joint="curve")
        for k, (x, y, u) in enumerate(self.jan_poste):
            if k % 3 == 0 and 20 < x < W - 20:
                f = 0.55 + 0.4 * math.sin(t * 2.6 + k)
                _brilhar(img, self.g_peq, LAVANDA, x, y, 0.8 * f * (0.4 + u))
                r = 26 * u
                d.ellipse((x - r, y - r * 1.2, x + r, y + r * 1.2), fill=_mix((120, 90, 84), LAVANDA, 0.45))
        # respingo de luz na beira do asfalto respira
        _brilhar(img, self.g_gr, LIMAO, 540, 1760, 0.30 * self._pulso(t))
        _brilhar(img, self.g_med, (8, 8, 10), 500, 1352, 0.75)  # sombra no pé
        d = ImageDraw.Draw(img)
        for k in range(7):  # asfalto rachado em volta
            a = k * 0.9 + 0.3
            d.line((500, 1346, 500 + math.cos(a) * 90, 1346 + math.sin(a) * 26, 500 + math.cos(a + 0.2) * 170, 1346 + math.sin(a + 0.2) * 48), fill=(18, 18, 22), width=6)
        dur = estado.get("dur_beat", 4.0)
        cur = 0.9 * _ease((lt - dur * 0.62) / 0.6)  # no fim da fala, a ponta se dobra um pouco
        _coisa(d, 500, 1340, 1060, 1.35, t, curva=cur, lado=-1, cor=(142, 138, 128), rim=_tom(LIMAO, 0.95))
        return img

    # ================================================ CORREIO (a conta de 2001)
    def _prep_correio(self):
        img = Image.new("RGB", (W, H), PISTACHE)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.09, 81, 6, 6)
        d.rectangle((0, 240, W, 290), fill=(206, 202, 190), outline=CONTORNO, width=6)
        d.rectangle((0, 0, W, 240), fill=(40, 42, 50))
        # caixa de correio no muro, aberta, cheia
        d.rounded_rectangle((250, 330, 830, 700), radius=24, fill=(150, 62, 48), outline=CONTORNO, width=10)
        d.rounded_rectangle((300, 380, 780, 660), radius=14, fill=(26, 24, 28), outline=CONTORNO, width=7)
        rng = np.random.default_rng(8)
        for k in range(9):
            x, y = 310 + k * 46, 440 + rng.uniform(0, 70)
            c = _tom((222, 206, 160), rng.uniform(0.75, 1.05))
            d.polygon([(x, y), (x + 90, y - 24), (x + 104, 656), (x + 6, 656)], fill=c, outline=CONTORNO)
        d.rounded_rectangle((420, 300, 660, 356), radius=10, fill=(222, 214, 190), outline=CONTORNO, width=5)
        _txt(d, (540, 306), "CORREIO", 38, (50, 40, 40), "anton", centro=True)
        # hera subindo
        d.line([(60 + 34 * math.sin(k * 0.8), 1500 - k * 74) for k in range(16)], fill=(70, 88, 54), width=12, joint="curve")
        for k in range(16):
            x, y = 60 + 34 * math.sin(k * 0.8), 1500 - k * 74
            d.ellipse((x - 34, y - 24, x + 34, y + 24), fill=_tom((84, 124, 74), 0.8 + 0.3 * (k % 2)), outline=CONTORNO, width=3)
        luz = _luz([(1000, 700, 1300, 1400, (1.0, 0.92, 0.45), 0.9, 1.1)], (0.36, 0.38, 0.44))
        self.base_correio = _iluminar(img, luz)
        # a conta
        c = Image.new("RGBA", (780, 640), (232, 218, 172, 255))
        dc = ImageDraw.Draw(c)
        rgb = c.convert("RGB")
        _tex(rgb, (0, 0, 780, 640), 0.05, 82, 5, 5)
        c = rgb.convert("RGBA")
        dc = ImageDraw.Draw(c)
        for x, y, r in ((700, 560, 90), (60, 80, 60), (400, 620, 70)):
            dc.arc((x - r, y - r, x + r, y + r), 0, 360, fill=(196, 170, 112, 255), width=12)
        dc.rectangle((0, 0, 780, 104), fill=(120, 104, 62, 255))
        _txt(dc, (390, 14), "CONTA DE LUZ", 64, (250, 242, 210), "anton", centro=True)
        _txt(dc, (44, 128), "Rua das Acácias, 27", 40, (80, 68, 50))
        _txt(dc, (44, 196), "OSVALDO", 128, (36, 30, 30), "anton")
        _txt(dc, (44, 378), "NOVEMBRO DE", 40, (80, 68, 50))
        _txt(dc, (74, 420), "2001", 140, (178, 44, 38), "anton")
        for k in range(26):  # código de barras
            dc.rectangle((440 + k * 11, 400, 444 + k * 11 + (k * 7) % 5, 560), fill=(40, 34, 32, 255))
        dc.rectangle((0, 0, 779, 639), outline=CONTORNO + (255,), width=7)
        dc.line((390, 104, 390, 636), fill=(200, 182, 134, 255), width=4)
        self.conta = c.rotate(3, expand=True, resample=Image.BICUBIC)
        self.sombra_conta = None

    def plano_correio(self, t, lt, beat, estado):
        img = self.base_correio.copy()
        d = ImageDraw.Draw(img)
        sobe = int((1 - _ease(lt / 0.45)) * 300)
        cx, cy = 540, 1060 + sobe + int(math.sin(t * 1.9) * 7)
        img.paste(self.conta, (cx - self.conta.width // 2, cy - self.conta.height // 2), self.conta)
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        _mao_segura(d, 92, cy + 270, 0.95, -1, t, tens)
        _mao_segura(d, 988, cy + 270, 0.95, 1, t, tens)
        # a sombra de um poste atravessa o muro e a conta
        dur = estado.get("dur_beat", 4.0)
        m = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(m)
        x = 1240 - 900 * _ease((lt - 0.5) / max(1.0, dur - 0.4))
        dm.polygon([(x - 40, 0), (x + 40, 0), (x - 60, H), (x - 200, H)], fill=150)
        dm.polygon([(x - 330, 420), (x + 300, 330), (x + 300, 380), (x - 330, 470)], fill=150)
        img.paste((14, 14, 18), (0, 0), m.filter(ImageFilter.BoxBlur(9)))
        _mariposas(ImageDraw.Draw(img), 880, 380, t, 4, 150, s=1.5)
        return img

    # ================================================ QUINTAL (o varal)
    def _prep_quintal(self):
        img = Image.new("RGB", (W, H), NOITE)
        _ceu(img, 900, 17)
        d = ImageDraw.Draw(img)
        _morro(d, 470, 760, 12)
        # muro dos fundos com cacos, bananeira, tanque
        d.rectangle((0, 760, W, 1330), fill=(150, 142, 128), outline=CONTORNO, width=8)
        for r in range(7):
            for c in range(8):
                x, y = c * 150 - (75 if r % 2 else 0), 770 + r * 80
                d.rectangle((x, y, x + 146, y + 76), outline=(112, 104, 94), width=4)
        for k in range(28):
            x = k * 40
            d.polygon([(x, 760), (x + 12, 726 - (k * 7) % 18), (x + 26, 760)], fill=(120, 170, 130), outline=CONTORNO)
        d.rectangle((0, 1330, W, H), fill=(126, 116, 104))
        for k in range(7):
            d.line((540 + (k - 3) * 130, 1330, 540 + (k - 3) * 330, H), fill=(98, 90, 82), width=5)
        for k in range(3):
            d.line((0, 1420 + k * 150, W, 1420 + k * 150), fill=(98, 90, 82), width=5)
        d.rectangle((60, 1130, 300, 1420), fill=(190, 192, 188), outline=CONTORNO, width=8)  # tanque
        d.polygon([(60, 1130), (300, 1130), (270, 1190), (90, 1190)], fill=(110, 114, 116), outline=CONTORNO)
        for k in range(4):
            d.line((110 + k * 45, 1200, 110 + k * 45, 1390), fill=(150, 152, 150), width=8)
        d.ellipse((840, 1360, 1020, 1430), fill=(70, 110, 150), outline=CONTORNO, width=7)  # bacia
        d.polygon([(840, 1395), (1020, 1395), (990, 1500), (870, 1500)], fill=(70, 110, 150), outline=CONTORNO)
        _tex(img, (0, 700, W, H), 0.07, 91, 4, 4)
        luz = _luz([(540, 1700, 1000, 1200, (1.0, 0.92, 0.42), 0.95, 1.1)], (0.46, 0.48, 0.58))
        self.base_quintal = _iluminar(img, luz)

    def plano_quintal(self, t, lt, beat, estado):
        img = self.base_quintal.copy()
        d = ImageDraw.Draw(img)
        m_tot = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(m_tot)

        def corda(x):
            return 520 + 34 * math.sin(math.pi * x / W) + math.sin(t * 1.5) * 4
        d.line([(x, corda(x)) for x in range(-20, W + 60, 40)], fill=(226, 222, 206), width=7)
        for i, (xa, xb, comp, cor) in enumerate(((60, 330, 560, (228, 222, 196)), (360, 760, 800, (248, 244, 224)), (800, 1030, 520, (206, 218, 178)))):
            topo, base = [], []
            for k in range(13):
                u = k / 12
                x = xa + (xb - xa) * u
                topo.append((x, corda(x)))
                onda = math.sin(t * 2.6 + u * 5 + i) * 22 + math.sin(t * 1.3 + i) * 30
                base.append((x + onda, corda(x) + comp + math.sin(t * 2.1 + u * 7 + i * 2) * 20))
            pol = topo + base[::-1]
            d.polygon(pol, fill=cor)
            for k in range(2, 12, 3):  # dobras
                d.line((*topo[k], (topo[k][0] + base[k][0]) / 2 + 10, (topo[k][1] + base[k][1]) / 2, *base[k]), fill=_tom(cor, 0.86), width=10)
            if i != 1:
                for k in range(1, 6):
                    p = [(a[0] + (b[0] - a[0]) * k / 6, a[1] + (b[1] - a[1]) * k / 6) for a, b in zip(topo, base)]
                    d.line(p, fill=(LAVANDA if i == 0 else (150, 172, 110)), width=12, joint="curve")
            d.line(pol + [pol[0]], fill=CONTORNO, width=7, joint="curve")
            dm.polygon(pol, fill=255)
            for x in (xa + 20, (xa + xb) / 2, xb - 20):
                d.rectangle((x - 8, corda(x) - 22, x + 8, corda(x) + 26), fill=TELHA, outline=CONTORNO, width=3)
        # a sombra: só aparece em cima dos lençóis (e um pouco no muro)
        s = Image.new("L", (W, H), 0)
        ds = ImageDraw.Draw(s)
        cresce = _ease(lt / 1.6)
        _coisa(ds, 600, 1420, 610 + 190 * cresce, 1.45, t, curva=0.8 * cresce, lado=-1, mono=175)
        s = s.filter(ImageFilter.BoxBlur(5))
        so = Image.new("L", (W, H), 0)
        so.paste(s, (0, 0), m_tot)
        img.paste((22, 22, 30), (0, 0), so)
        img.paste((16, 16, 20), (0, 0), s.point([int(v * 0.32) for v in range(256)]))
        _brilhar(img, self.g_gr, LIMAO, 540, 1880, 0.30 * self._pulso(t))
        # bacia pingando, folhas rolando
        for k in range(3):
            fx = (t * (110 + 30 * k) + k * 400) % (W + 160) - 80
            fy = 1560 + k * 60 - abs(math.sin(t * 3 + k)) * 30
            d.ellipse((fx - 18, fy - 8, fx + 18, fy + 8), fill=(130, 140, 70), outline=CONTORNO, width=3)
        return img

    # ================================================ JANELA (a cabeça olha pra dentro)
    JAN = (170, 330, 910, 1130)

    def _prep_janela(self):
        fora = Image.new("RGB", (W, H), NOITE)
        _ceu(fora, 1100, 23)
        d = ImageDraw.Draw(fora)
        _morro(d, 760, 1000, 14)
        _casa_escura(d, 130, 780, 420, 1200, (86, 88, 104), 5)
        _casa_escura(d, 690, 740, 960, 1200, (98, 88, 92), 6)
        self.fora_janela = _iluminar(fora, _luz([(540, 1150, 700, 500, (1.0, 0.92, 0.42), 0.5, 1.2)], (0.62, 0.64, 0.76)))
        img = Image.new("RGB", (W, H), (190, 196, 158))
        d = ImageDraw.Draw(img)
        for k in range(0, W, 90):  # papel de parede listrado
            d.rectangle((k, 0, k + 44, 1330), fill=(178, 186, 146))
        _tex(img, (0, 0, W, 1330), 0.05, 95, 5, 5)
        d.rectangle((0, 1330, W, H), fill=(136, 100, 72))
        for k in range(8):
            d.line((0, 1400 + k * 74, W, 1400 + k * 74), fill=(104, 76, 56), width=5)
        d.rectangle((0, 1300, W, 1340), fill=(226, 222, 206), outline=CONTORNO, width=6)
        x0, y0, x1, y1 = self.JAN
        d.rectangle((x0 - 40, y0 - 40, x1 + 40, y1 + 40), fill=(232, 228, 214), outline=CONTORNO, width=9)
        d.rectangle((x0 - 60, y1 + 30, x1 + 60, y1 + 70), fill=(240, 236, 224), outline=CONTORNO, width=7)
        # sofá de costas para nós e mesinha com o telefone desligado
        d.rounded_rectangle((60, 1240, 720, 1620), radius=60, fill=(104, 122, 140), outline=CONTORNO, width=10)
        d.rounded_rectangle((20, 1330, 170, 1660), radius=46, fill=(90, 106, 124), outline=CONTORNO, width=9)
        d.rounded_rectangle((620, 1330, 770, 1660), radius=46, fill=(90, 106, 124), outline=CONTORNO, width=9)
        d.rectangle((830, 1330, 1060, 1360), fill=MADEIRA, outline=CONTORNO, width=6)
        d.line((860, 1360, 850, 1640), fill=MADEIRA, width=18)
        d.line((1030, 1360, 1040, 1640), fill=MADEIRA, width=18)
        d.rectangle((900, 1240, 990, 1330), fill=(214, 128, 96), outline=CONTORNO, width=6)  # vaso
        for k in range(5):
            a = -1.57 + (k - 2) * 0.4
            d.line((945, 1244, 945 + math.cos(a) * 110, 1244 + math.sin(a) * 120), fill=(84, 130, 78), width=16)
        luz = _luz([(540, 180, 1100, 1700, (1.0, 0.93, 0.5), 0.75, 1.0)], (0.38, 0.39, 0.42))
        self.base_janela = _iluminar(img, luz)

    def plano_janela(self, t, lt, beat, estado):
        img = self.base_janela.copy()
        x0, y0, x1, y1 = self.JAN
        fora = self.fora_janela.copy()
        d = ImageDraw.Draw(fora)
        # pescoço de concreto descendo do alto e a cabeça de luminária se virando pra você
        k = _ease(lt / 1.1)
        hx = 560 + math.sin(t * 0.8) * 18
        hy = 420 + 310 * k + math.sin(t * 1.4) * 8
        px, py = 900, 300 + 90 * (1 - k)
        curva = [(960, 1200), (950, 800), (930, 460), (860, py), (740, py - 20 + 60 * k), (hx + 60, hy - 130)]
        pts = []
        for i in range(len(curva) - 1):
            a, b = curva[i], curva[i + 1]
            for j in range(6):
                pts.append((a[0] + (b[0] - a[0]) * j / 6, a[1] + (b[1] - a[1]) * j / 6))
        pts.append(curva[-1])
        d.line(pts, fill=CONTORNO, width=74, joint="curve")
        d.line(pts, fill=CONCRETO, width=58, joint="curve")
        d.line([(x - 14, y + 4) for x, y in pts], fill=_mix(CONCRETO, LIMAO, 0.45), width=10, joint="curve")
        for j in range(4, len(pts) - 2, 5):
            x, y = pts[j]
            d.line((x - 18, y - 16, x + 4, y, x - 8, y + 22), fill=(90, 86, 80), width=5)
        for j in range(9):  # cabos soltos como cabelo
            bx = hx - 150 + j * 38
            bal = math.sin(t * 1.9 + j * 0.8) * 22
            comp = 260 + 60 * ((j * 5) % 4)
            d.line((bx, hy - 70, bx - 20 + bal * 0.5, hy + comp * 0.5, bx + bal, hy + comp), fill=(20, 19, 24), width=9, joint="curve")
        d.polygon([(hx - 200, hy + 10), (hx - 150, hy - 110), (hx + 150, hy - 130), (hx + 210, hy - 10), (hx + 170, hy + 50), (hx - 170, hy + 60)],
                  fill=_tom(METAL, 0.95), outline=CONTORNO)
        d.line((hx - 200, hy + 10, hx - 150, hy - 110, hx + 150, hy - 130, hx + 210, hy - 10), fill=CONTORNO, width=9, joint="curve")
        d.line((hx - 130, hy - 92, hx + 130, hy - 108), fill=(206, 210, 214), width=8)
        # o vidro da luminária: apagado, com a sua sala acesa refletida dentro
        d.ellipse((hx - 176, hy - 50, hx + 176, hy + 196), fill=(18, 18, 24), outline=CONTORNO, width=11)
        d.ellipse((hx - 150, hy - 28, hx + 150, hy + 172), fill=(38, 36, 44))
        ol = math.sin(t * 1.1) * 26
        _brilhar(fora, self.g_peq, LIMAO, hx + ol, hy + 74, 1.0)
        d.rectangle((hx + ol - 32, hy + 34, hx + ol + 32, hy + 112), fill=LIMAO_CLARO, outline=(120, 100, 30), width=4)
        d.line((hx + ol, hy + 34, hx + ol, hy + 112), fill=(120, 100, 30), width=4)
        d.line((hx + ol - 32, hy + 73, hx + ol + 32, hy + 73), fill=(120, 100, 30), width=4)
        d.arc((hx - 130, hy - 10, hx + 130, hy + 150), 200, 250, fill=(190, 190, 206), width=9)
        # bafo no vidro
        if lt > 1.0:
            _brilhar(fora, self.g_med, (196, 200, 206), hx - 10, hy + 250, 0.4 * (0.5 + 0.5 * math.sin(t * 2.6)))
        img.paste(fora.crop(self.JAN), (x0, y0))
        d = ImageDraw.Draw(img)
        d.rectangle(self.JAN, outline=CONTORNO, width=8)
        for x in (x0 + 247, x0 + 494):  # grade de ferro
            d.line((x, y0, x, y1), fill=(46, 46, 52), width=12)
        d.line((x0, y0 + 660, x1, y0 + 660), fill=(46, 46, 52), width=12)
        for lado in (-1, 1):  # cortinas
            base = x0 - 66 if lado < 0 else x1 + 66
            borda = [(base - lado * (150 + math.sin(t * 1.3 + k * 0.6) * 12 - k * 3), 290 + k * 82) for k in range(12)]
            d.polygon([(base + lado * 60, 290)] + borda + [(base + lado * 60, 290 + 11 * 82)], fill=(196, 112, 84), outline=CONTORNO)
            for j in range(1, 4):
                d.line([(base + (x - base) * j / 4, y) for x, y in borda], fill=(150, 80, 62), width=8, joint="curve")
            d.line(borda, fill=CONTORNO, width=7, joint="curve")
        d.line((60, 286, 1020, 286), fill=MADEIRA, width=20)
        g = self._pulso(t)
        _brilhar(img, self.g_gr, LIMAO, 300, 1180, 0.18 * g)
        d.line((430, 0, 430 + math.sin(t * 1.6) * 8, 232), fill=(30, 28, 32), width=8)
        _brilhar(img, self.g_gr, LIMAO, 430, 270, 0.6 * g)
        d.ellipse((390, 222, 470, 318), fill=(255, 254, 236), outline=(200, 170, 60), width=5)
        return img

    # ================================================ CERCO (os vizinhos na beira da luz)
    def _prep_cerco(self):
        img = Image.new("RGB", (W, H), NOITE)
        _ceu(img, 900, 29)
        d = ImageDraw.Draw(img)
        _morro(d, 520, 820, 15)
        _brilhar(img, self.g_gr, (120, 126, 150), 540, 800, 0.5)
        cores = [(92, 90, 108), (84, 98, 108), (108, 96, 94), (92, 92, 90)]
        for k in range(4):
            _casa_escura(d, k * 280 - 20, 590 + (k * 37) % 70, k * 280 + 250, 1100, cores[k], 20 + k)
        d.rectangle((0, 1100, W, 1140), fill=CALCADA, outline=CONTORNO, width=4)
        d.rectangle((0, 1140, W, H), fill=ASFALTO)
        _tex(img, (0, 1140, W, H), 0.10, 97, 3, 2)
        img = _iluminar(img, _luz([(540, 1000, 900, 500, (0.7, 0.66, 1.0), 0.15, 1.2)], (0.50, 0.52, 0.64)))
        # poça de luz com a borda marcada: ninguém pisa nela
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse((-330, 1300, W + 330, 2500), fill=205)
        self.m_poca = m.filter(ImageFilter.GaussianBlur(5))
        claro = Image.new("RGB", (W, H), (214, 192, 96))
        _tex(claro, (0, 1280, W, H), 0.06, 98, 3, 2)
        dc = ImageDraw.Draw(claro)
        for k in range(5):  # sombra da grade do portão no chão
            dc.line((360 + k * 90, H, 440 + k * 50, 1330), fill=(150, 132, 62), width=12)
        self.claro = claro
        self.base_cerco = img

    def plano_cerco(self, t, lt, beat, estado):
        img = self.base_cerco.copy()
        d = ImageDraw.Draw(img)
        for k in range(3):
            d.line((0, 470 + k * 16, 540, 530 + k * 16 + math.sin(t * 1.4 + k) * 7, W, 450 + k * 16), fill=(14, 14, 18), width=5, joint="curve")
        _coisa(d, 812, 1200, 940, 1.15, t, curva=1.0, lado=-1, cor=(150, 146, 136), rim=_tom(LIMAO, 0.9))
        anda = 1 - _ease(lt / 1.0)  # chegam do escuro e param
        for k in range(6):
            _vizinho(img, d, 60 + k * 192, 1218 - 40 * anda, 0.62, t, 30 + k, self.g_peq)
        img.paste(self.claro, (0, 0), self.m_poca.point([int(v * (0.92 + 0.08 * self._pulso(t))) for v in range(256)]))
        d = ImageDraw.Draw(img)
        d.arc((-330, 1300, W + 330, 2500), 180, 360, fill=LIMAO_CLARO, width=7)
        for k, x in enumerate((110, 330, 545, 760, 975)):
            borda = 1900 - 600 * math.sqrt(max(0.0, 1 - ((x - 540) / 870) ** 2))
            _vizinho(img, d, x, borda - 14 - 90 * anda, 0.98 + 0.05 * (k % 2), t, k + 2, self.g_med)
            if k == 2:  # Dona Neide no meio deles, de bobes
                hx, hy = x + math.sin(t * 1.5 + 4) * 4, borda - 14 - 90 * anda - 422
                for j in range(5):
                    a = math.pi * (1.12 + j * 0.19)
                    bx, by = hx + math.cos(a) * 64, hy - 6 + math.sin(a) * 66
                    d.rounded_rectangle((bx - 17, by - 13, bx + 17, by + 13), radius=11, fill=(204, 118, 154), outline=CONTORNO, width=5)
        _mariposas(d, 540, 1560, t, 6, 330, s=1.3)
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
