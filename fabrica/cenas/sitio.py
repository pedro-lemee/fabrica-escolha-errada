"""Cenário da série Rádio do Sítio: sítio no interior às 2h10, cozinha de roça com fogão a lenha, o rádio AM de
válvula na prateleira (desligado da tomada), a varanda olhando o pasto e a porteira lá embaixo.

Planos: radio (close do rádio de válvula com o dial aceso, o relógio da cozinha, o calendário de 1987, a tomada
vazia e o fio solto: a tela da série), cozinha (fogão a lenha, janela com cortina de chita, mesa com lamparina,
caneca), varanda (esteios, rede, lâmpada pendurada, pasto ao luar, curral e a porteira a 200 m) e porteira
(close da porteira de madeira, corrente e cadeado, a sua mão na corrente e o que espera do outro lado).

Paleta própria: azul-anil da barra da parede (#3460A0), cal (#DED6C0), vermelhão do piso de cimento (#962E20),
mel do dial e da lamparina (#F6B24A) e o verde-noite do pasto (#10221A) sob a lua azulada (#BED4EC).
Diferente do roxo/laranja do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV do O 1204, dos bordôs
de Grupo, Câmera e Wi-Fi, do verde-musgo do Regras do Apartamento e do café/ciano da Chamada de Vídeo.

Campos de beat: "caneca" (a caneca cai e fica quebrada no chão), "tomada" (a sua mão segura o plugue solto),
"luz_varanda": false (a lâmpada da varanda apaga), "chocalho": 1 (lampião vindo pela estrada) ou 2 (parado na
porteira), "vulto" (o que segura o lampião aparece do outro lado da porteira). O rádio "fala" (dial pulsando,
olho mágico abrindo, pano do alto-falante vibrando) em todo beat com "voz": "locutor".
Tudo que é estático é desenhado e iluminado uma vez no __init__; desenhar() só cola as camadas e anima o resto.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, brilho, fonte, maos_pov

ANIL = (52, 96, 160)
ANIL_ESC = (30, 58, 104)
CAL = (222, 214, 192)
VERMELHAO = (150, 46, 32)
MEL = (246, 178, 74)
BRASA = (255, 98, 34)
PASTO = (16, 34, 26)
LUA = (190, 212, 236)
CEU_TOPO = (6, 12, 30)
CEU_BASE = (26, 46, 70)
MADEIRA = (124, 80, 46)
MADEIRA_ESC = (72, 46, 28)
CONTORNO = (12, 9, 8)
PELE = (168, 112, 78)
MANGA = (104, 64, 48)  # camisa de flanela
OLHO_MAGICO = (150, 236, 96)
CHITA_FUNDO = (40, 70, 150)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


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
    """Textura multiplicativa (cal, madeira, barro) numa região; sx/sy esticam o ruído."""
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


def _ganho(mascara, g):
    g = max(0.0, g)
    return mascara.point([min(255, int(v * g)) for v in range(256)])


def _brilhar(img, mascara, cor, cx, cy, g):
    """Cola um brilho (máscara L) centrado em (cx, cy) com intensidade g."""
    if g <= 0.01:
        return
    img.paste(cor, (int(cx - mascara.width / 2), int(cy - mascara.height / 2)), _ganho(mascara, g))


def _hora(relogio):
    try:
        h, m = (int(v) for v in relogio.split(":"))
    except (ValueError, AttributeError):
        h, m = 2, 10
    return h, m


def _relogio_parede(d, cx, cy, r, relogio, t, f_num):
    """Relógio de cozinha: aro de lata, mostrador creme, números legíveis, ponteiro de segundos que anda aos saltos."""
    d.ellipse((cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16), fill=(150, 40, 34), outline=CONTORNO, width=7)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(242, 232, 206), outline=(60, 40, 30), width=4)
    for k in range(60):
        a = math.radians(k * 6)
        r0 = r * (0.84 if k % 5 == 0 else 0.9)
        d.line((cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r * 0.95, cy - math.cos(a) * r * 0.95),
               fill=(40, 30, 26), width=5 if k % 5 == 0 else 2)
    for n in (12, 3, 6, 9):
        a = math.radians(n * 30)
        tx, ty = cx + math.sin(a) * r * 0.66, cy - math.cos(a) * r * 0.66
        s = str(n)
        wv = d.textlength(s, font=f_num)
        d.text((tx - wv / 2, ty - f_num.size * 0.62), s, font=f_num, fill=(40, 30, 26))
    h, m = _hora(relogio)
    seg = int(t) % 60
    ah = math.radians((h % 12 + m / 60) * 30)
    am = math.radians((m + seg / 60) * 6)
    as_ = math.radians(seg * 6 + 6 * min(1.0, (t % 1) * 8) - 6)
    d.line((cx, cy, cx + math.sin(ah) * r * 0.5, cy - math.cos(ah) * r * 0.5), fill=(20, 16, 14), width=max(6, int(r * 0.09)))
    d.line((cx, cy, cx + math.sin(am) * r * 0.78, cy - math.cos(am) * r * 0.78), fill=(20, 16, 14), width=max(4, int(r * 0.06)))
    d.line((cx - math.sin(as_) * r * 0.15, cy + math.cos(as_) * r * 0.15, cx + math.sin(as_) * r * 0.86,
            cy - math.cos(as_) * r * 0.86), fill=(200, 30, 30), width=3)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(200, 30, 30))


def _texto_girado(img, xy, linhas, tam, cor, ang, fundo=None, pad=14, nome="xb", entre=1.15):
    """Bilhete/placa com texto girado (cola um RGBA pronto)."""
    f = fonte(nome, tam)
    d0 = ImageDraw.Draw(img)
    larg = max(d0.textlength(s, font=f) for s in linhas) + pad * 2
    alt = int(tam * entre * len(linhas) + pad * 2)
    camada = Image.new("RGBA", (int(larg), alt), fundo + (255,) if fundo else (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    for i, s in enumerate(linhas):
        dc.text((pad, pad + i * tam * entre), s, font=f, fill=cor + (255,))
    camada = camada.rotate(ang, resample=Image.BICUBIC, expand=True)
    img.paste(camada, (int(xy[0]), int(xy[1])), camada)
    return camada.size


def _punho(img, cx, cy, s, ate, tensao=0.0, t=0.0, segura="corrente"):
    """Mão do POV fechada segurando algo (fio, corrente), com antebraço de flanela vindo da borda da tela."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    tremor = math.sin(t * 29) * 4 * tensao + math.sin(t * 1.4) * 5
    cx += tremor
    cy += tremor * 0.6
    bx, by = ate
    ang = math.atan2(by - cy, bx - cx)
    nx, ny = -math.sin(ang), math.cos(ang)
    lw = max(4, int(8 * s))
    for larg, cor in ((132 * s, MANGA),):
        pts = [(cx + nx * larg * 0.8 + math.cos(ang) * 70 * s, cy + ny * larg * 0.8 + math.sin(ang) * 70 * s),
               (cx - nx * larg * 0.8 + math.cos(ang) * 70 * s, cy - ny * larg * 0.8 + math.sin(ang) * 70 * s),
               (bx - nx * larg * 1.25, by - ny * larg * 1.25), (bx + nx * larg * 1.25, by + ny * larg * 1.25)]
        d.polygon(pts, fill=cor + (255,), outline=CONTORNO + (255,), width=lw)
        # xadrez da flanela
        for k in range(1, 6):
            f = k / 6
            p0 = (pts[0][0] + (pts[3][0] - pts[0][0]) * f, pts[0][1] + (pts[3][1] - pts[0][1]) * f)
            p1 = (pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)
            d.line((p0, p1), fill=(70, 40, 32, 200), width=int(10 * s))
        d.line(((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2, (pts[2][0] + pts[3][0]) / 2,
                (pts[2][1] + pts[3][1]) / 2), fill=(150, 98, 70, 180), width=int(8 * s))
    # punho da manga
    mx, my = cx + math.cos(ang) * 95 * s, cy + math.sin(ang) * 95 * s
    d.line((mx + nx * 120 * s, my + ny * 120 * s, mx - nx * 120 * s, my - ny * 120 * s), fill=_tom(MANGA, 0.7) + (255,), width=int(34 * s))
    # dorso da mão
    pe, cl, esc = PELE + (255,), _tom(PELE, 1.13) + (255,), _tom(PELE, 0.78) + (255,)
    d.rounded_rectangle((cx - 104 * s, cy - 86 * s, cx + 104 * s, cy + 92 * s), radius=int(70 * s), fill=pe,
                        outline=CONTORNO + (255,), width=lw)
    d.ellipse((cx - 64 * s, cy - 50 * s, cx + 54 * s, cy + 40 * s), fill=cl)
    # dedos dobrados por cima do que segura (nós dos dedos na frente)
    for k in range(4):
        fy = cy - 84 * s + k * 46 * s
        d.rounded_rectangle((cx - 150 * s, fy, cx - 40 * s, fy + 50 * s), radius=int(24 * s), fill=pe,
                            outline=CONTORNO + (255,), width=lw)
        d.ellipse((cx - 146 * s, fy + 10 * s, cx - 118 * s, fy + 40 * s), fill=cl)  # unha
        d.line((cx - 82 * s, fy + 8 * s, cx - 82 * s, fy + 42 * s), fill=esc, width=max(2, int(4 * s)))
    # polegar por cima
    d.rounded_rectangle((cx - 120 * s, cy - 120 * s, cx + 10 * s, cy - 70 * s), radius=int(25 * s), fill=pe,
                        outline=CONTORNO + (255,), width=lw)
    d.ellipse((cx - 118 * s, cy - 114 * s, cx - 84 * s, cy - 78 * s), fill=cl)
    for k in range(4):  # veias e tendões
        d.line((cx - 20 * s + k * 18 * s, cy - 40 * s, cx + 10 * s + k * 22 * s, cy + 60 * s), fill=esc, width=max(2, int(3 * s)))
    img.paste(camada, (0, 0), camada)


def _folhinha(s):
    """Folhinha da agropecuária (dezembro de 1987, dia 22 circulado) na escala s, para os closes."""
    w, h = int(300 * s), int(400 * s)
    cal = Image.new("RGB", (w, h), (236, 230, 214))
    dc = ImageDraw.Draw(cal)

    def S(*v):
        return tuple(x * s for x in v)
    dc.rectangle(S(0, 0, 300, 150), fill=(70, 120, 70))
    dc.polygon([S(0, 150), S(0, 90), S(80, 60), S(170, 100), S(300, 70), S(300, 150)], fill=(40, 90, 50))
    dc.ellipse(S(220, 20, 270, 70), fill=(250, 220, 140))
    for cx_v in (70, 150):  # vaquinhas da folhinha
        dc.ellipse(S(cx_v, 108, cx_v + 46, 130), fill=(240, 240, 236))
        dc.rectangle(S(cx_v + 40, 100, cx_v + 56, 116), fill=(240, 240, 236))
        dc.line(S(cx_v + 6, 128, cx_v + 6, 142), fill=(240, 240, 236), width=int(4 * s))
        dc.line(S(cx_v + 36, 128, cx_v + 36, 142), fill=(240, 240, 236), width=int(4 * s))
    dc.rectangle(S(0, 150, 300, 186), fill=(170, 40, 34))
    f1 = fonte("xb", int(17 * s))
    tx = "AGROPECUÁRIA BOA ESPERANÇA"
    dc.text(((w - dc.textlength(tx, font=f1)) / 2, 156 * s), tx, font=f1, fill=(250, 240, 220))
    f2 = fonte("black", int(34 * s))
    tx = "DEZEMBRO 1987"
    dc.text(((w - dc.textlength(tx, font=f2)) / 2, 192 * s), tx, font=f2, fill=(30, 24, 22))
    f3 = fonte("xb", int(19 * s))
    circ = (0, 0)
    for lin in range(5):
        for col in range(7):
            k = lin * 7 + col - 2  # dezembro de 1987 começa numa terça
            if 1 <= k <= 31:
                xx, yy = (18 + col * 39) * s, (246 + lin * 30) * s
                dc.text((xx, yy), str(k), font=f3, fill=(190, 30, 30) if col == 0 else (40, 34, 30))
                if k == 22:
                    circ = (xx, yy)
    cx2, cy2 = circ
    dc.ellipse((cx2 - 12 * s, cy2 - 8 * s, cx2 + 36 * s, cy2 + 30 * s), outline=(200, 20, 20), width=int(4 * s))
    return cal


def _mostrador(d, cx, cy, r, f_num):
    """Mostrador do relógio de cozinha (sem ponteiros), para pré-desenhar no __init__."""
    d.ellipse((cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16), fill=(150, 40, 34), outline=CONTORNO, width=9)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(242, 232, 206), outline=(60, 40, 30), width=5)
    for k in range(60):
        a = math.radians(k * 6)
        r0 = r * (0.84 if k % 5 == 0 else 0.9)
        d.line((cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r * 0.95, cy - math.cos(a) * r * 0.95),
               fill=(40, 30, 26), width=8 if k % 5 == 0 else 3)
    for n in range(1, 13):
        a = math.radians(n * 30)
        tx, ty = cx + math.sin(a) * r * 0.68, cy - math.cos(a) * r * 0.68
        s = str(n)
        wv = d.textlength(s, font=f_num)
        d.text((tx - wv / 2, ty - f_num.size * 0.62), s, font=f_num, fill=(40, 30, 26))


def _ponteiros(d, cx, cy, r, relogio, t):
    """Ponteiros do relógio; o dos segundos anda aos saltos."""
    h, m = _hora(relogio)
    seg = int(t) % 60
    ah = math.radians((h % 12 + m / 60) * 30)
    am = math.radians((m + seg / 60) * 6)
    as_ = math.radians(seg * 6 + 6 * min(1.0, (t % 1) * 8) - 6)
    d.line((cx, cy, cx + math.sin(ah) * r * 0.5, cy - math.cos(ah) * r * 0.5), fill=(20, 16, 14), width=max(6, int(r * 0.07)))
    d.line((cx, cy, cx + math.sin(am) * r * 0.78, cy - math.cos(am) * r * 0.78), fill=(20, 16, 14), width=max(4, int(r * 0.045)))
    d.line((cx - math.sin(as_) * r * 0.15, cy + math.cos(as_) * r * 0.15, cx + math.sin(as_) * r * 0.86,
            cy - math.cos(as_) * r * 0.86), fill=(200, 30, 30), width=6)
    d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(200, 30, 30))


def _lagartixa(d, x, y, ang, t):
    """Lagartixa de parede, desenhada a partir do centro e do rumo (ang)."""
    c, s = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    cor, cont = (206, 196, 168), (70, 60, 50)
    passo = math.sin(t * 18) * 6
    for u, lado in ((18, 1), (18, -1), (-16, 1), (-16, -1)):
        k = passo * (1 if (u > 0) == (lado > 0) else -1)
        d.line((P(u, 0), P(u + 10 + k, lado * 22), P(u + 16 + k, lado * 26)), fill=cont, width=5)
    d.line([P(-26, 0), P(-44, 6), P(-62, 0 + math.sin(t * 3) * 6), P(-80, -6)], fill=cor, width=8)
    d.polygon([P(30, 0), P(10, 11), P(-28, 7), P(-28, -7), P(10, -11)], fill=cor, outline=cont)
    d.ellipse([P(40, -9)[0] - 2, P(40, -9)[1] - 2, P(40, -9)[0] + 2, P(40, -9)[1] + 2], fill=cont)
    d.polygon([P(46, 0), P(32, 9), P(26, 0), P(32, -9)], fill=cor, outline=cont)
    for v in (-5, 5):
        q = P(36, v)
        d.ellipse((q[0] - 2, q[1] - 2, q[0] + 2, q[1] + 2), fill=(20, 16, 14))


def _cabeca_vaca(img, d, cx, cy, s, cor, t, k, vira, malhada):
    """Cabeça de vaca de frente, por cima da cerca: orelhas que espantam mosca, olhos que brilham no escuro,
    bafo de frio saindo do focinho. vira (-1 a 1) gira a cabeça para o lado (a estrada fica à direita)."""
    cont = CONTORNO
    dx = vira * 26 * s
    flick = math.exp(-((t + k * 1.7) % 3.1) * 7)
    for lado in (-1, 1):  # orelhas e chifres
        oy = cy - 70 * s - 16 * flick * (1 if lado == 1 else 0.3)
        ox = cx + lado * 92 * s + dx * 0.3
        d.ellipse((ox - 44 * s, oy - 18 * s, ox + 44 * s, oy + 18 * s), fill=cor, outline=cont, width=4)
        d.ellipse((ox - 26 * s, oy - 8 * s, ox + 26 * s, oy + 8 * s), fill=_tom(cor, 0.7))
        d.line((cx + lado * 40 * s + dx * 0.5, cy - 100 * s, cx + lado * 64 * s + dx * 0.5, cy - 140 * s,
                cx + lado * 52 * s + dx * 0.5, cy - 162 * s), fill=(200, 190, 160), width=int(12 * s))
    d.polygon([(cx - 76 * s + dx * 0.4, cy - 110 * s), (cx + 76 * s + dx * 0.4, cy - 110 * s),
               (cx + 52 * s + dx, cy + 60 * s), (cx - 52 * s + dx, cy + 60 * s)], fill=cor, outline=cont)
    d.ellipse((cx - 78 * s + dx * 0.4, cy - 136 * s, cx + 78 * s + dx * 0.4, cy - 70 * s), fill=cor)
    if malhada:
        d.polygon([(cx - 14 * s + dx * 0.5, cy - 120 * s), (cx + 14 * s + dx * 0.5, cy - 120 * s), (cx + 8 * s + dx, cy + 20 * s),
                   (cx - 8 * s + dx, cy + 20 * s)], fill=(240, 236, 226))
        d.ellipse((cx - 70 * s + dx * 0.4, cy - 100 * s, cx - 20 * s + dx * 0.4, cy - 40 * s), fill=(40, 34, 30))
    my = cy + 64 * s
    d.ellipse((cx - 62 * s + dx, my - 36 * s, cx + 62 * s + dx, my + 40 * s), fill=(120, 84, 84), outline=cont, width=4)
    for lado in (-1, 1):
        d.ellipse((cx + lado * 26 * s + dx - 9 * s, my - 4 * s, cx + lado * 26 * s + dx + 9 * s, my + 12 * s), fill=(40, 24, 24))
    pisca = ((t + k * 1.3) % 5.1) < 0.14
    for lado in (-1, 1):
        ex, ey = cx + lado * 52 * s + dx * 0.7, cy - 40 * s
        if pisca:
            d.line((ex - 14 * s, ey, ex + 14 * s, ey), fill=cont, width=4)
        else:
            d.ellipse((ex - 15 * s, ey - 12 * s, ex + 15 * s, ey + 12 * s), fill=(20, 16, 14), outline=cont, width=3)
            gx = ex + (4 + vira * 6) * s
            d.ellipse((gx - 6 * s, ey - 6 * s, gx + 6 * s, ey + 4 * s), fill=(190, 236, 150))  # olho brilhando
    for j in range(2):  # bafo de frio
        fase = (t * 0.45 + k * 0.31 + j * 0.5) % 1
        if fase < 0.7:
            bx = cx + dx * 1.3 + (j * 2 - 1) * 26 * s + vira * fase * 60
            by = my + 20 * s + fase * 40
            rr = (14 + fase * 60) * s
            m = Image.new("L", (int(rr * 2) + 2, int(rr * 2) + 2), 0)
            ImageDraw.Draw(m).ellipse((0, 0, rr * 2, rr * 2), fill=int(90 * (1 - fase / 0.7)))
            img.paste((190, 200, 220), (int(bx - rr), int(by - rr)), m.filter(ImageFilter.GaussianBlur(5)))


class Cenario:
    Y_LEGENDA = {"radio": 1700, "cozinha": 1740, "varanda": 1720, "porteira": 1700,
                 "dial": 1720, "relogio": 1720, "caneca": 1420, "terreiro": 1720, "curral": 1770,
                 "estrada": 1720, "esteio": 1740}
    PLANOS_DE_TEXTO = ("dial", "relogio")  # closes com números e a folhinha: câmera leve no automático
    LUGAR = {"radio": "cozinha", "cozinha": "cozinha", "dial": "cozinha", "relogio": "cozinha", "caneca": "cozinha",
             "varanda": "varanda", "esteio": "varanda", "terreiro": "terreiro", "curral": "curral",
             "estrada": "estrada", "porteira": "porteira"}
    BALANCO = 0.4
    PLANO_FINAL = "porteira"
    ESTADO_INICIAL = {"relogio": "02:10", "bpm": 90, "caneca": False, "luz_varanda": True, "chocalho": 0,
                      "vulto": False}
    COR_FALA = {"locutor": MEL}
    POEIRA = 26
    COR_POEIRA = (255, 226, 170)
    GRAO = 7.5

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_chama = _radial(150, 1.6)
        self.g_dial = _radial(330, 1.8, 150)
        self.g_dial_peq = _radial(110, 1.8, 60)
        self.g_lampiao = _radial(260, 1.6)
        self.g_lampiao_peq = _radial(40, 1.4)
        self.g_brasa = _radial(200, 1.5, 120)
        self.g_lampada = _radial(380, 1.7)
        self.g_vaga = _radial(16, 1.2)
        self.g_olho = _radial(60, 1.6)
        self.sprite_lua = brilho(170, LUA, 0.55)
        self.f_num = fonte("black", 40)
        self.f_num_peq = fonte("black", 26)
        self._prep_radio()
        self._prep_cozinha()
        self._prep_varanda()
        self._prep_porteira()
        self._prep_dial()
        self._prep_relogio()
        self._prep_caneca()
        self._prep_terreiro()
        self._prep_curral()
        self._prep_estrada()
        self._prep_esteio()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        grilos = np.sin(2 * np.pi * 4600 * tt) * 0.007 * ((tt * 22 % 1) < 0.3) * ((tt % 2.6) < 1.4)
        grilo2 = np.sin(2 * np.pi * 3900 * tt) * 0.005 * ((tt * 17 % 1) < 0.35) * (((tt + 1.1) % 3.3) < 1.6)
        sapo = np.sin(2 * np.pi * 190 * tt) * np.sign(np.sin(2 * np.pi * 26 * tt)) * 0.03 * ((tt % 4.1) < 0.35)
        chiado = np.convolve(rng.standard_normal(n), np.ones(6) / 6, "same").astype(np.float32) * 0.035
        hum = np.sin(2 * np.pi * 60 * tt) * 0.02 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * tt))
        vento = np.convolve(rng.standard_normal(n), np.ones(300) / 300, "same") * 1.4 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
        return grilos + grilo2 + sapo + chiado + hum + vento

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        if beat.get("caneca"):
            estado["caneca"] = True
        if "luz_varanda" in beat:
            estado["luz_varanda"] = bool(beat["luz_varanda"])
        if "chocalho" in beat:
            estado["chocalho"] = int(beat["chocalho"])
        if beat.get("vulto"):
            estado["vulto"] = True

    def _falando(self, beat, lt):
        return beat.get("voz") == "locutor"

    def _pisca_chama(self, t, seed=0.0):
        return 0.82 + 0.1 * math.sin(t * 11 + seed) + 0.06 * math.sin(t * 23.7 + seed * 2) + 0.05 * math.sin(t * 3.1)

    # ================================================ RÁDIO (tela da série)
    RADIO = (180, 640, 900, 1250)
    DIAL = (262, 1000, 818, 1112)

    def _prep_radio(self):
        img = Image.new("RGB", (W, H), CAL)
        d = ImageDraw.Draw(img)
        # parede: cal em cima, barra anil embaixo, piso vermelhão
        d.rectangle((0, 1290, W, 1600), fill=ANIL)
        d.line((0, 1290, W, 1290), fill=ANIL_ESC, width=8)
        d.rectangle((0, 1600, W, H), fill=VERMELHAO)
        for xx in range(-200, W + 200, 160):
            d.line((xx, 1600, xx + (xx - 540) * 0.6, H), fill=_tom(VERMELHAO, 0.82), width=3)
        for yy in (1680, 1780, 1900):
            d.line((0, yy, W, yy), fill=_tom(VERMELHAO, 0.82), width=3)
        _tex(img, (0, 0, W, 1290), 0.06, 1, 3, 3)
        _tex(img, (0, 1290, W, 1600), 0.08, 2, 4, 2)
        _tex(img, (0, 1600, W, H), 0.09, 3, 2, 2)
        # rachaduras e manchas da cal
        r = random.Random(4)
        for _ in range(5):
            x0, y0 = r.uniform(40, 1040), r.uniform(200, 1200)
            pts = [(x0, y0)]
            for _k in range(6):
                x0 += r.uniform(-30, 30)
                y0 += r.uniform(10, 40)
                pts.append((x0, y0))
            d.line(pts, fill=_tom(CAL, 0.72), width=2)
        # tomada velha na parede (vazia!)
        d.rounded_rectangle((250, 1370, 370, 1490), radius=14, fill=(226, 218, 196), outline=CONTORNO, width=5)
        d.ellipse((270, 1390, 350, 1470), fill=(200, 192, 170), outline=(90, 80, 70), width=3)
        d.ellipse((290, 1418, 304, 1442), fill=CONTORNO)
        d.ellipse((316, 1418, 330, 1442), fill=CONTORNO)
        d.line((310, 1370, 310, 1300), fill=(60, 56, 50), width=6)  # fio aparente subindo
        # prateleira com mão-francesa
        d.rectangle((60, 1240, 1020, 1282), fill=MADEIRA, outline=CONTORNO, width=6)
        d.rectangle((60, 1268, 1020, 1282), fill=MADEIRA_ESC)
        for bx in (150, 930):
            d.polygon([(bx - 14, 1282), (bx + 14, 1282), (bx + 14, 1420), (bx - 14, 1420)], fill=MADEIRA_ESC, outline=CONTORNO)
            d.line((bx + 12, 1290, bx + 80 * (1 if bx < 540 else -1), 1290), fill=CONTORNO, width=4)
        _tex(img, (60, 1240, 1020, 1282), 0.15, 5, 8, 1)
        # relógio da cozinha (o ponteiro anda em desenhar)
        self.rel_c = (250, 400, 132)
        # calendário (placa: dezembro de 1987, dia 22 circulado)
        cal = Image.new("RGB", (300, 400), (236, 230, 214))
        dc = ImageDraw.Draw(cal)
        dc.rectangle((0, 0, 300, 150), fill=(70, 120, 70))
        dc.polygon([(0, 150), (0, 90), (80, 60), (170, 100), (300, 70), (300, 150)], fill=(40, 90, 50))
        dc.ellipse((220, 20, 270, 70), fill=(250, 220, 140))
        for cx_v in (70, 150):  # vaquinhas da folhinha
            dc.ellipse((cx_v, 108, cx_v + 46, 130), fill=(240, 240, 236))
            dc.rectangle((cx_v + 40, 100, cx_v + 56, 116), fill=(240, 240, 236))
            dc.line((cx_v + 6, 128, cx_v + 6, 142), fill=(240, 240, 236), width=4)
            dc.line((cx_v + 36, 128, cx_v + 36, 142), fill=(240, 240, 236), width=4)
        dc.rectangle((0, 150, 300, 186), fill=(170, 40, 34))
        f1 = fonte("xb", 17)
        tx = "AGROPECUÁRIA BOA ESPERANÇA"
        dc.text(((300 - dc.textlength(tx, font=f1)) / 2, 156), tx, font=f1, fill=(250, 240, 220))
        f2 = fonte("black", 34)
        tx = "DEZEMBRO 1987"
        dc.text(((300 - dc.textlength(tx, font=f2)) / 2, 192), tx, font=f2, fill=(30, 24, 22))
        f3 = fonte("xb", 19)
        dia = 1
        for lin in range(5):
            for col in range(7):
                k = lin * 7 + col - 2  # dezembro de 1987 começa numa terça
                if 1 <= k <= 31:
                    s = str(k)
                    xx, yy = 18 + col * 39, 246 + lin * 30
                    dc.text((xx, yy), s, font=f3, fill=(190, 30, 30) if col == 0 else (40, 34, 30))
                    if k == 22:
                        self._circ22 = (xx, yy)
                dia += 1
        cx2, cy2 = self._circ22
        dc.ellipse((cx2 - 12, cy2 - 8, cx2 + 36, cy2 + 30), outline=(200, 20, 20), width=4)
        cal = cal.rotate(-3, resample=Image.BICUBIC, expand=True, fillcolor=CAL)
        img.paste(cal, (640, 270))
        d.ellipse((782, 254, 798, 270), fill=(60, 50, 40))  # prego
        d.line((790, 264, 740, 282), fill=(60, 50, 40), width=2)
        d.line((790, 264, 840, 278), fill=(60, 50, 40), width=2)
        # rádio de válvula, tipo capelinha
        x0, y0, x1, y1 = self.RADIO
        d.rounded_rectangle((x0 + 18, y1 - 8, x1 + 18, y1 + 6), radius=6, fill=(40, 26, 18))  # sombra na prateleira
        d.chord((x0, y0, x1, y0 + 440), 180, 360, fill=MADEIRA, outline=CONTORNO, width=8)
        d.rectangle((x0, y0 + 220, x1, y1), fill=MADEIRA)
        d.line((x0, y0 + 220, x0, y1), fill=CONTORNO, width=8)
        d.line((x1, y0 + 220, x1, y1), fill=CONTORNO, width=8)
        d.line((x0, y1, x1, y1), fill=CONTORNO, width=8)
        _tex(img, (x0, y0, x1, y1), 0.14, 7, 10, 1)
        d.chord((x0 + 34, y0 + 34, x1 - 34, y0 + 400), 180, 360, outline=MADEIRA_ESC, width=10)
        d.line((x0 + 34, y0 + 216, x0 + 34, y1 - 30), fill=MADEIRA_ESC, width=10)
        d.line((x1 - 34, y0 + 216, x1 - 34, y1 - 30), fill=MADEIRA_ESC, width=10)
        # pano do alto-falante + grade de madeira
        gx0, gy0, gx1, gy1 = x0 + 90, y0 + 80, x1 - 90, 960
        self.grade = (gx0, gy0, gx1, gy1)
        m = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(m)
        dm.chord((gx0, gy0, gx1, gy0 + 360), 180, 360, fill=255)
        dm.rectangle((gx0, gy0 + 180, gx1, gy1), fill=255)
        self.m_grade = m
        pano = Image.new("RGB", (W, H), (150, 116, 66))
        dp = ImageDraw.Draw(pano)
        for yy in range(gy0, gy1, 6):
            dp.line((gx0, yy, gx1, yy), fill=(128, 98, 56), width=2)
        for xx in range(gx0, gx1, 6):
            dp.line((xx, gy0, xx, gy1), fill=(138, 104, 60), width=1)
        img.paste(pano, (0, 0), m)
        d.chord((gx0, gy0, gx1, gy0 + 360), 180, 360, outline=CONTORNO, width=6)
        d.line((gx0, gy0 + 180, gx0, gy1), fill=CONTORNO, width=6)
        d.line((gx1, gy0 + 180, gx1, gy1), fill=CONTORNO, width=6)
        d.line((gx0, gy1, gx1, gy1), fill=CONTORNO, width=6)
        for k in range(1, 6):  # ripas da grade
            xx = gx0 + (gx1 - gx0) * k / 6
            topo = gy0 + 180 - math.sqrt(max(0, 1 - ((xx - (gx0 + gx1) / 2) / ((gx1 - gx0) / 2)) ** 2)) * 180
            d.rectangle((xx - 9, topo + 6, xx + 9, gy1), fill=MADEIRA, outline=CONTORNO, width=3)
        # janela do dial (vidro creme; as marcas vão aqui, o brilho vem por cima)
        dx0, dy0, dx1, dy1 = self.DIAL
        d.rounded_rectangle((dx0 - 14, dy0 - 14, dx1 + 14, dy1 + 14), radius=20, fill=(196, 170, 110), outline=CONTORNO, width=6)
        d.rounded_rectangle(self.DIAL, radius=12, fill=(246, 214, 140))
        f_d = fonte("black", 30)
        f_t = fonte("xb", 18)
        d.text((dx0 + 16, dy0 + 6), "ONDAS MÉDIAS", font=f_t, fill=(110, 60, 30))
        d.text((dx1 - 70, dy0 + 6), "kHz", font=f_t, fill=(110, 60, 30))
        self.escala = []
        for i, fr in enumerate((540, 600, 700, 800, 1000, 1200, 1400, 1600)):
            xx = dx0 + 34 + (dx1 - dx0 - 68) * i / 7
            self.escala.append((fr, xx))
            s = str(fr // 10)
            d.text((xx - d.textlength(s, font=f_d) / 2, dy0 + 34), s, font=f_d, fill=(60, 30, 18))
            d.line((xx, dy0 + 76, xx, dy1 - 8), fill=(80, 40, 20), width=3)
        for k in range(36):
            xx = dx0 + 34 + (dx1 - dx0 - 68) * k / 35
            d.line((xx, dy0 + 86, xx, dy1 - 10), fill=(120, 70, 36), width=1)
        # botões e olho mágico
        for bx in (330, 750):
            d.ellipse((bx - 46, 1140, bx + 46, 1232), fill=(52, 34, 22), outline=CONTORNO, width=6)
            for k in range(16):
                a = k * math.pi / 8
                d.line((bx + math.cos(a) * 30, 1186 + math.sin(a) * 30, bx + math.cos(a) * 42, 1186 + math.sin(a) * 42),
                       fill=(90, 62, 40), width=4)
            d.ellipse((bx - 16, 1170, bx + 16, 1202), fill=(170, 150, 110))
        d.ellipse((508, 1146, 572, 1210), fill=(40, 40, 30), outline=CONTORNO, width=6)
        f_p = fonte("xb", 16)
        d.text((300, 1212), "VOLUME", font=f_p, fill=(220, 190, 130))
        d.text((716, 1212), "SINTONIA", font=f_p, fill=(220, 190, 130))
        # bilhete de fita crepe (placa): "NÃO LIGA! DÁ CHOQUE — Tonho"
        _texto_girado(img, (720, 860), ["NÃO LIGA!", "DÁ CHOQUE", "— Tonho"], 30, (40, 50, 120), 6,
                      fundo=(238, 222, 168), pad=16)
        # luz: lamparina fora de quadro à esquerda, dial na frente, luar frio pela direita
        luz = _luz([(-80, 1250, 900, 900, (1.0, 0.62, 0.3), 0.75, 1.3),
                    (540, 1050, 560, 300, (1.0, 0.75, 0.38), 0.7, 1.6),
                    (1150, 400, 700, 1100, (0.35, 0.45, 0.7), 0.4, 1.4)], (0.16, 0.17, 0.26))
        self.base_radio = _iluminar(img, luz)
        # mão com o plugue (pré-desenhada)
        self.mao_plugue = None

    def _fio(self, d, t, plugue_mao=None):
        """Fio do rádio: sai de trás, desce da prateleira e balança com o plugue solto (ou vai até a mão)."""
        x0, y0 = 880, 1236
        if plugue_mao:
            px, py = plugue_mao
            pts = [(x0 + (px - x0) * k / 12, y0 + (py - y0) * k / 12 + math.sin(k / 12 * math.pi) * 70) for k in range(13)]
        else:
            ang = math.sin(t * 1.3) * 0.12
            px, py = x0 + 60 + math.sin(ang) * 220, 1290 + math.cos(ang) * 200
            pts = [(x0 + (px - x0) * k / 12 + math.sin(k / 12 * math.pi) * 20, y0 + (py - y0) * (k / 12) ** 0.8) for k in range(13)]
        d.line(pts, fill=(14, 12, 10), width=11)
        d.line(pts, fill=(52, 46, 40), width=5)
        return pts[-1], ang if not plugue_mao else 0.0

    def _plugue(self, d, x, y, ang=0.0, esc=1.0):
        c, s = math.cos(ang), math.sin(ang)

        def R(px, py):
            return (x + (px * c - py * s) * esc, y + (px * s + py * c) * esc)
        d.polygon([R(-26, 0), R(26, 0), R(30, 64), R(-30, 64)], fill=(30, 26, 22), outline=(120, 110, 96))
        for px in (-12, 12):
            d.line((R(px, 64), R(px, 104)), fill=(190, 170, 120), width=int(9 * esc))

    def plano_radio(self, t, lt, beat, estado):
        img = self.base_radio.copy()
        d = ImageDraw.Draw(img)
        fala = self._falando(beat, lt)
        # dial: brilho mel que pulsa com a voz, e agulha que procura a estação
        pulso = 0.55 + 0.1 * math.sin(t * 2.3)
        if fala:
            pulso += 0.28 * abs(math.sin(t * 13)) * abs(math.sin(t * 5.1))
        if beat.get("sfx") == "estatica" and lt < 1.2:
            pulso = 0.3 + 0.7 * (int(t * 24) % 2)
        _brilhar(img, self.g_dial, MEL, 540, 1056, pulso * 0.55)
        dx0, dy0, dx1, dy1 = self.DIAL
        alvo = 0.905 if lt > 0.8 or beat.get("sfx") != "estatica" else 0.905 - 0.5 * (1 - _ease(lt / 0.8))
        agx = dx0 + 34 + (dx1 - dx0 - 68) * (alvo + 0.004 * math.sin(t * 3.7))
        d.line((agx, dy0 + 4, agx, dy1 - 4), fill=(210, 30, 24), width=6)
        d.text((agx - 52, dy1 - 32), "1540", font=self.f_num_peq, fill=(170, 20, 20))
        # olho mágico: verde, a fatia escura fecha quando tem sinal forte
        ab = 0.7 - (0.55 * abs(math.sin(t * 9)) if fala else 0.1 * math.sin(t * 2))
        _brilhar(img, self.g_olho, OLHO_MAGICO, 540, 1178, 0.45 + (0.25 if fala else 0))
        d.ellipse((516, 1154, 564, 1202), fill=OLHO_MAGICO)
        d.pieslice((516, 1154, 564, 1202), -90 - 50 * ab, -90 + 50 * ab, fill=(20, 40, 14))
        d.ellipse((532, 1170, 548, 1186), fill=(30, 50, 20))
        # pano do alto-falante vibrando com a voz
        if fala:
            gx0, gy0, gx1, gy1 = self.grade
            cxg, cyg = (gx0 + gx1) / 2, gy0 + 240
            camada = Image.new("L", (W, H), 0)
            dc = ImageDraw.Draw(camada)
            for k in range(4):
                rr = ((t * 160 + k * 60) % 240) + 20
                dc.ellipse((cxg - rr * 1.3, cyg - rr, cxg + rr * 1.3, cyg + rr), outline=90, width=10)
            camada.paste(0, (0, 0), Image.eval(self.m_grade, lambda v: 255 - v))
            img.paste((70, 50, 24), (0, 0), camada.filter(ImageFilter.GaussianBlur(4)))
        # relógio da cozinha
        cx, cy, r = self.rel_c
        _relogio_parede(d, cx, cy, r, estado["relogio"], t, self.f_num)
        # fio e plugue
        if beat.get("tomada"):
            sub = _ease(lt / 0.5)
            mx, my = 600 - 40 * (1 - sub), 1470 - 120 * sub
            self._fio(d, t, (mx + 70, my - 70))
            self._plugue(d, mx + 64, my - 160, 0.0, 1.25)
            _punho(img, mx, my, 1.0, (180, H + 200), tensao=max(0, (estado["bpm"] - 100) / 50), t=t)
        else:
            (px, py), ang = self._fio(d, t)
            self._plugue(d, px, py, -ang, 1.0)
        # mariposa batendo no vidro do dial
        mx = 540 + math.sin(t * 2.6) * 230 + math.sin(t * 7.1) * 30
        my = 1020 + math.cos(t * 3.3) * 60
        asa = abs(math.sin(t * 38)) * 20 + 4
        d.polygon([(mx, my), (mx - 26, my - asa), (mx - 30, my + 6)], fill=(120, 100, 80))
        d.polygon([(mx, my), (mx + 26, my - asa), (mx + 30, my + 6)], fill=(120, 100, 80))
        d.ellipse((mx - 5, my - 8, mx + 5, my + 10), fill=(60, 48, 38))
        # tremida da lamparina fora de quadro
        f = self._pisca_chama(t)
        if f < 0.9:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int((0.9 - f) * 160)))
        return img

    # ================================================ COZINHA
    def _prep_cozinha(self):
        img = Image.new("RGB", (W, H), CAL)
        d = ImageDraw.Draw(img)
        # telhado vã e caibros
        d.rectangle((0, 0, W, 210), fill=(60, 38, 28))
        for xx in range(-40, W, 90):
            d.polygon([(xx, 0), (xx + 70, 0), (xx + 86, 210), (xx + 16, 210)], fill=(150, 70, 44), outline=(40, 24, 18))
        d.rectangle((0, 196, W, 236), fill=MADEIRA_ESC, outline=CONTORNO, width=5)
        _tex(img, (0, 0, W, 236), 0.12, 11, 6, 2)
        # barra anil e piso vermelhão em perspectiva
        d.rectangle((0, 1180, W, 1440), fill=ANIL)
        d.line((0, 1180, W, 1180), fill=ANIL_ESC, width=8)
        d.polygon([(0, 1440), (W, 1440), (W, H), (0, H)], fill=VERMELHAO)
        for k in range(-8, 9):
            d.line((540 + k * 90, 1440, 540 + k * 260, H), fill=_tom(VERMELHAO, 0.8), width=3)
        for yy in (1490, 1560, 1660, 1800):
            d.line((0, yy, W, yy), fill=_tom(VERMELHAO, 0.8), width=3)
        _tex(img, (0, 236, W, 1180), 0.06, 12, 3, 3)
        _tex(img, (0, 1180, W, 1440), 0.08, 13, 4, 2)
        _tex(img, (0, 1440, W, H), 0.1, 14, 2, 2)
        # janela de madeira aberta para a noite
        jx0, jy0, jx1, jy1 = 420, 470, 720, 960
        self.janela = (jx0, jy0, jx1, jy1)
        ceu = Image.new("RGB", (jx1 - jx0, jy1 - jy0), CEU_TOPO)
        dc = ImageDraw.Draw(ceu)
        for yy in range(jy1 - jy0):
            f = yy / (jy1 - jy0)
            dc.line((0, yy, jx1 - jx0, yy), fill=tuple(int(CEU_TOPO[i] + (CEU_BASE[i] - CEU_TOPO[i]) * f) for i in range(3)))
        rr = random.Random(21)
        for _ in range(40):
            sx, sy = rr.uniform(0, 300), rr.uniform(0, 260)
            dc.point((sx, sy), fill=(220, 230, 255))
        dc.ellipse((200, 50, 250, 100), fill=(230, 236, 246))
        dc.polygon([(0, 330), (80, 300), (180, 320), (300, 290), (300, 490), (0, 490)], fill=(14, 28, 24))
        dc.polygon([(0, 380), (120, 360), (300, 372), (300, 490), (0, 490)], fill=PASTO)
        for xx in range(0, 300, 40):
            dc.line((xx, 404, xx, 430), fill=(40, 46, 44), width=3)
        dc.line((0, 410, 300, 410), fill=(40, 46, 44), width=1)
        dc.rectangle((132, 398, 168, 420), outline=(150, 150, 140), width=2)  # porteira lá longe
        img.paste(ceu, (jx0, jy0))
        d.rectangle((jx0 - 20, jy0 - 20, jx1 + 20, jy1 + 20), outline=MADEIRA_ESC, width=22)
        d.rectangle((jx0 - 30, jy1 + 10, jx1 + 30, jy1 + 40), fill=MADEIRA, outline=CONTORNO, width=5)
        d.line(((jx0 + jx1) / 2, jy0, (jx0 + jx1) / 2, jy1), fill=MADEIRA_ESC, width=10)
        for lado, xb in ((-1, jx0 - 30), (1, jx1 + 30)):  # folhas abertas
            xf = xb + lado * 110
            d.polygon([(xb, jy0 - 20), (xf, jy0 + 10), (xf, jy1 - 10), (xb, jy1 + 20)], fill=(70, 110, 90), outline=CONTORNO)
            for k in range(1, 4):
                yy0 = jy0 - 20 + (jy1 - jy0 + 40) * k / 4
                d.line((xb, yy0, xf, yy0 + 10 * (1 - 2 * k / 4)), fill=CONTORNO, width=4)
        # fogão a lenha
        d.rectangle((40, 236, 140, 980), fill=(200, 196, 182), outline=CONTORNO, width=6)  # chaminé
        _tex(img, (40, 236, 140, 980), 0.1, 15, 3, 3)
        d.rectangle((0, 980, 380, 1460), fill=(214, 206, 188), outline=CONTORNO, width=7)
        d.rectangle((0, 980, 380, 1010), fill=(170, 46, 36))
        d.rectangle((0, 1010, 380, 1050), fill=(36, 34, 34), outline=CONTORNO, width=4)  # chapa
        for cx_ in (100, 250):
            d.ellipse((cx_ - 56, 1014, cx_ + 56, 1046), outline=(80, 76, 72), width=4)
        d.rectangle((60, 1180, 210, 1300), fill=(30, 20, 16), outline=CONTORNO, width=6)  # boca do fogo
        d.rectangle((250, 1200, 340, 1260), fill=(50, 40, 34), outline=CONTORNO, width=4)  # forno
        _tex(img, (0, 1050, 380, 1460), 0.1, 16, 3, 3)
        for k in range(5):  # lenha
            d.ellipse((30 + k * 60, 1330, 90 + k * 60, 1390), fill=(120, 80, 50), outline=CONTORNO, width=4)
            d.ellipse((46 + k * 60, 1346, 74 + k * 60, 1374), outline=(80, 52, 30), width=3)
        # bule e panela no fogão
        d.ellipse((60, 900, 150, 1012), fill=(176, 180, 186), outline=CONTORNO, width=6)
        d.polygon([(148, 940), (196, 912), (200, 924), (152, 966)], fill=(176, 180, 186), outline=CONTORNO)
        d.rectangle((210, 930, 320, 1012), fill=(160, 166, 172), outline=CONTORNO, width=6)
        d.line((198, 944, 332, 944), fill=CONTORNO, width=5)
        # relógio e calendário pequeno
        self.rel_coz = (560, 330, 88)
        d.rectangle((200, 300, 330, 470), fill=(236, 230, 214), outline=CONTORNO, width=3)
        d.rectangle((200, 300, 330, 360), fill=(70, 120, 70))
        f_c = fonte("black", 20)
        d.text((212, 370), "DEZ 1987", font=f_c, fill=(30, 24, 22))
        for k in range(12):
            d.rectangle((212 + (k % 4) * 28, 400 + (k // 4) * 20, 228 + (k % 4) * 28, 410 + (k // 4) * 20), fill=(120, 110, 100))
        # prateleira com o rádio (pequeno, dial aceso)
        d.rectangle((720, 800, 1080, 826), fill=MADEIRA, outline=CONTORNO, width=5)
        d.chord((780, 610, 980, 770), 180, 360, fill=MADEIRA, outline=CONTORNO, width=5)
        d.rectangle((780, 690, 980, 800), fill=MADEIRA, outline=CONTORNO, width=5)
        d.chord((810, 640, 950, 740), 180, 360, fill=(150, 116, 66), outline=CONTORNO, width=3)
        d.rectangle((810, 690, 950, 730), fill=(150, 116, 66))
        d.rounded_rectangle((812, 742, 948, 778), radius=6, fill=(246, 214, 140))
        d.line((900, 744, 900, 776), fill=(200, 30, 24), width=3)
        d.line((960, 800, 990, 900, 960, 1000, 980, 1060), fill=(20, 16, 14), width=6)  # fio pendurado, solto
        d.rectangle((966, 1060, 994, 1100), fill=(30, 26, 22))
        # panelas de alumínio penduradas
        for k, (px, rr_) in enumerate(((800, 60), (900, 50), (990, 44))):
            d.line((px, 236, px, 380 - rr_), fill=(60, 50, 40), width=3)
            d.ellipse((px - rr_, 380 - rr_, px + rr_, 380 + rr_), fill=(170, 176, 184), outline=CONTORNO, width=5)
            d.ellipse((px - rr_ * 0.5, 380 - rr_ * 0.6, px - rr_ * 0.1, 380 - rr_ * 0.2), fill=(230, 236, 240))
        # mesa com toalha xadrez
        d.rectangle((600, 1290, W, 1340), fill=(176, 40, 40), outline=CONTORNO, width=6)
        for xx in range(600, W, 40):
            d.rectangle((xx, 1290, xx + 20, 1340), fill=(236, 226, 214))
        for xx in range(620, W, 40):
            d.rectangle((xx, 1290, xx + 20, 1315), fill=(200, 120, 110))
        d.rectangle((640, 1340, 670, 1600), fill=MADEIRA_ESC, outline=CONTORNO, width=5)
        d.rectangle((1010, 1340, 1040, 1600), fill=MADEIRA_ESC, outline=CONTORNO, width=5)
        # filtro de barro
        d.rectangle((452, 1180, 568, 1440), fill=(64, 44, 30), outline=CONTORNO, width=5)
        d.ellipse((440, 1000, 580, 1120), fill=(176, 92, 56), outline=CONTORNO, width=5)
        d.rectangle((440, 1060, 580, 1180), fill=(176, 92, 56), outline=CONTORNO, width=5)
        d.ellipse((440, 1130, 580, 1220), fill=(166, 84, 50), outline=CONTORNO, width=5)
        d.line((568, 1150, 590, 1150), fill=(200, 200, 200), width=6)
        # lamparina (lata) na mesa
        d.polygon([(840, 1290), (900, 1290), (890, 1230), (850, 1230)], fill=(150, 150, 140), outline=CONTORNO)
        d.line((870, 1230, 870, 1214), fill=(40, 30, 20), width=5)
        self.chama_coz = (870, 1196)
        luz = _luz([(870, 1220, 640, 560, (1.0, 0.66, 0.32), 0.95, 1.2),
                    (135, 1240, 420, 360, (1.0, 0.45, 0.18), 0.8, 1.4),
                    (880, 760, 240, 160, (1.0, 0.75, 0.38), 0.5, 1.6),
                    (570, 720, 260, 380, (0.4, 0.5, 0.8), 0.35, 1.5)], (0.14, 0.15, 0.24))
        self.base_cozinha = _iluminar(img, luz)
        # cortina de chita (textura pronta; o recorte ondula em desenhar)
        chita = Image.new("RGB", (220, 560), CHITA_FUNDO)
        dc = ImageDraw.Draw(chita)
        rr = random.Random(9)
        for _ in range(26):
            fx, fy = rr.uniform(0, 220), rr.uniform(0, 560)
            cor = rr.choice(((220, 50, 50), (250, 190, 40), (240, 120, 160)))
            for k in range(5):
                a = k * 2 * math.pi / 5
                dc.ellipse((fx + math.cos(a) * 12 - 9, fy + math.sin(a) * 12 - 9, fx + math.cos(a) * 12 + 9,
                            fy + math.sin(a) * 12 + 9), fill=cor)
            dc.ellipse((fx - 6, fy - 6, fx + 6, fy + 6), fill=(250, 240, 200))
            dc.line((fx + 14, fy + 14, fx + 30, fy + 34), fill=(60, 140, 70), width=5)
        self.chita = chita.point(lambda v: int(v * 0.5))
        # caneca: inteira na mesa / quebrada no chão
        self.caneca_xy = (740, 1252)

    def plano_cozinha(self, t, lt, beat, estado):
        img = self.base_cozinha.copy()
        d = ImageDraw.Draw(img)
        jx0, jy0, jx1, jy1 = self.janela
        # lampião lá na porteira, visto pela janela
        if estado.get("chocalho"):
            lx = jx0 + 150 + (0 if estado["chocalho"] == 2 else math.sin(t * 2.2) * 6)
            _brilhar(img, self.g_lampiao_peq, (255, 190, 90), lx, jy0 + 402, 0.9)
            d.ellipse((lx - 3, jy0 + 399, lx + 3, jy0 + 405), fill=(255, 230, 170))
        # cortina de chita balançando na janela
        for lado in (-1, 1):
            xf = jx0 + 10 if lado < 0 else jx1 - 10
            larg = 120 + math.sin(t * 0.9 + lado) * 18
            pts = [(xf, jy0 - 6)]
            for k in range(13):
                yy = jy0 - 6 + (jy1 - jy0 + 20) * k / 12
                pts.append((xf - lado * (larg * (0.6 + 0.4 * k / 12) + math.sin(t * 1.4 + k * 0.6 + lado) * 14), yy))
            pts.append((xf, jy1 + 14))
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).polygon(pts, fill=255)
            bx = int(min(p[0] for p in pts))
            img.paste(self.chita.crop((0, 0, 220, 560)).resize((int(max(p[0] for p in pts)) - bx + 2, jy1 - jy0 + 26)),
                      (bx, jy0 - 6), m.crop((bx, jy0 - 6, bx + int(max(p[0] for p in pts)) - bx + 2, jy1 + 20)))
            d.line(pts[1:-1], fill=(20, 26, 50), width=4)
        d.line((jx0 - 40, jy0 - 14, jx1 + 40, jy0 - 14), fill=(60, 50, 40), width=8)  # varão
        # brasa do fogão
        fb = 0.6 + 0.25 * math.sin(t * 5.3) + 0.15 * math.sin(t * 13.1)
        _brilhar(img, self.g_brasa, BRASA, 135, 1250, 0.55 * fb)
        for k in range(7):
            bx = 80 + k * 18
            by = 1270 - abs(math.sin(t * 6 + k * 1.7)) * (26 + k % 3 * 10)
            d.polygon([(bx - 9, 1296), (bx + 9, 1296), (bx, by)], fill=(255, 150 + k * 10, 40))
        # vapor do bule
        for k in range(4):
            fase = (t * 0.45 + k / 4) % 1
            vx, vy = 196 + math.sin(t * 1.5 + k) * 20 + fase * 30, 900 - fase * 240
            a = int(70 * (1 - fase))
            sz = 16 + fase * 40
            m = Image.new("L", (int(sz * 2), int(sz * 2)), 0)
            ImageDraw.Draw(m).ellipse((0, 0, sz * 2, sz * 2), fill=a)
            img.paste((200, 200, 196), (int(vx - sz), int(vy - sz)), m.filter(ImageFilter.GaussianBlur(6)))
        # dial do radinho na prateleira
        pulso = 0.5 + (0.35 * abs(math.sin(t * 13)) if self._falando(beat, lt) else 0.1 * math.sin(t * 2))
        _brilhar(img, self.g_dial_peq, MEL, 880, 760, pulso)
        # relógio
        cx, cy, r = self.rel_coz
        _relogio_parede(d, cx, cy, r, estado["relogio"], t, self.f_num_peq)
        # caneca
        cx_, cy_ = self.caneca_xy
        if estado.get("caneca"):
            cai = _ease(lt / 0.35) if beat.get("caneca") else 1.0
            if cai < 1:
                yy = cy_ + (1560 - cy_) * cai * cai
                d.rounded_rectangle((cx_ - 34, yy - 40, cx_ + 34, yy + 40), radius=10, fill=(230, 230, 222), outline=CONTORNO, width=5)
            else:
                d.ellipse((560, 1530, 900, 1600), fill=(64, 34, 20))  # café no chão
                d.ellipse((620, 1520, 700, 1570), fill=(230, 230, 222), outline=CONTORNO, width=5)
                d.polygon([(760, 1540), (820, 1520), (830, 1570), (770, 1580)], fill=(230, 230, 222), outline=CONTORNO)
                d.polygon([(700, 1586), (730, 1570), (748, 1600)], fill=(230, 230, 222), outline=CONTORNO)
                d.arc((640, 1530, 690, 1575), 200, 340, fill=(40, 60, 140), width=6)
        else:
            d.rounded_rectangle((cx_ - 34, cy_ - 40, cx_ + 34, cy_ + 40), radius=10, fill=(230, 230, 222), outline=CONTORNO, width=5)
            d.arc((cx_ + 20, cy_ - 20, cx_ + 60, cy_ + 20), 270, 90, fill=CONTORNO, width=8)
            d.rectangle((cx_ - 34, cy_ - 10, cx_ + 34, cy_ + 6), fill=(40, 60, 140))
            for k in range(2):
                fase = (t * 0.6 + k / 2) % 1
                d.line([(cx_ - 8 + k * 14 + math.sin(t * 3 + j + k) * 6, cy_ - 46 - j * 12 - fase * 30) for j in range(5)],
                       fill=(190, 186, 176), width=3)
        # chama da lamparina + mariposa
        fx, fy = self.chama_coz
        fc = self._pisca_chama(t)
        _brilhar(img, self.g_chama, (255, 170, 70), fx, fy, 0.5 * fc)
        alt = 30 * fc
        d.polygon([(fx - 9, fy + 14), (fx + 9, fy + 14), (fx + math.sin(t * 9) * 5, fy - alt)], fill=(255, 196, 80))
        d.polygon([(fx - 4, fy + 12), (fx + 4, fy + 12), (fx + math.sin(t * 9) * 3, fy - alt * 0.5)], fill=(255, 246, 200))
        mx = fx + math.sin(t * 3.1) * 90 + math.sin(t * 8.3) * 14
        my = fy - 60 + math.cos(t * 2.4) * 50
        asa = abs(math.sin(t * 40)) * 14 + 3
        d.polygon([(mx, my), (mx - 18, my - asa), (mx - 20, my + 4)], fill=(110, 92, 70))
        d.polygon([(mx, my), (mx + 18, my - asa), (mx + 20, my + 4)], fill=(110, 92, 70))
        if fc < 0.9:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int((0.9 - fc) * 150)))
        return img

    # ================================================ VARANDA
    def _ceu(self, w, h, lua_xy, seed):
        img = Image.new("RGB", (w, h), CEU_TOPO)
        d = ImageDraw.Draw(img)
        for yy in range(h):
            f = (yy / h) ** 1.4
            d.line((0, yy, w, yy), fill=tuple(int(CEU_TOPO[i] + (CEU_BASE[i] - CEU_TOPO[i]) * f) for i in range(3)))
        r = random.Random(seed)
        estrelas = []
        for _ in range(170):
            x, y = r.uniform(0, w), r.uniform(0, h * 0.8)
            b = r.choice((140, 170, 210, 250))
            sz = 1 if b < 200 else 2
            d.ellipse((x - sz, y - sz, x + sz, y + sz), fill=(b, b, min(255, b + 20)))
            if b >= 210:
                estrelas.append((x, y, r.uniform(0, 6)))
        lx, ly = lua_xy
        img.paste(LUA, (lx - 170, ly - 170), self.sprite_lua.split()[3])
        d.ellipse((lx - 56, ly - 56, lx + 56, ly + 56), fill=(236, 240, 246))
        d.ellipse((lx - 20, ly - 26, lx + 4, ly - 4), fill=(206, 214, 226))
        d.ellipse((lx + 14, ly + 8, lx + 36, ly + 28), fill=(212, 220, 230))
        return img, estrelas

    def _vaca(self, d, x, y, s, cor, olhando=True):
        d.ellipse((x - 60 * s, y - 30 * s, x + 60 * s, y + 30 * s), fill=cor)
        for lx in (-44, -24, 26, 46):
            d.rectangle((x + lx * s - 6 * s, y + 10 * s, x + lx * s + 6 * s, y + 62 * s), fill=cor)
        hx = x + 66 * s if olhando else x - 66 * s
        d.ellipse((hx - 26 * s, y - 50 * s, hx + 26 * s, y), fill=cor)
        d.line((hx - 22 * s, y - 50 * s, hx - 36 * s, y - 62 * s), fill=cor, width=max(2, int(5 * s)))
        d.line((hx + 22 * s, y - 50 * s, hx + 36 * s, y - 62 * s), fill=cor, width=max(2, int(5 * s)))
        return hx, y - 30 * s

    def _prep_varanda(self):
        ceu, self.estrelas_v = self._ceu(W, 1000, (820, 420), 31)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        # morros ao fundo
        d.polygon([(0, 860), (160, 790), (330, 830), (520, 770), (760, 820), (900, 780), (W, 820), (W, 1000), (0, 1000)], fill=(14, 26, 34))
        d.polygon([(0, 920), (240, 880), (460, 905), (700, 870), (W, 900), (W, 1060), (0, 1060)], fill=(12, 30, 26))
        # pasto descendo até a porteira
        for yy in range(900, 1400):
            f = (yy - 900) / 500
            d.line((0, yy, W, yy), fill=(int(12 + 14 * f), int(28 + 22 * f), int(24 + 10 * f)))
        d.polygon([(0, 960), (240, 930), (460, 950), (700, 925), (W, 950), (W, 1400), (0, 1400)], fill=PASTO)
        _tex(img, (0, 930, W, 1400), 0.18, 32, 6, 2)
        r = random.Random(33)
        for _ in range(500):  # capim
            x, y = r.uniform(0, W), r.uniform(960, 1390)
            hh = 6 + (y - 960) / 430 * 26
            d.line((x, y, x + r.uniform(-4, 4), y - hh), fill=(30, 60, 40), width=2)
        # estrada de terra até a porteira
        d.polygon([(470, 1400), (610, 1400), (566, 990), (546, 990)], fill=(84, 62, 48))
        _tex(img, (470, 990, 610, 1400), 0.15, 34, 2, 4)
        # mangueira (árvore) à esquerda
        d.rectangle((150, 760, 190, 1000), fill=(10, 14, 12))
        for cx, cy, rr in ((170, 700, 150), (80, 760, 110), (270, 760, 120), (170, 610, 110), (60, 660, 90), (300, 650, 90)):
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(8, 16, 14))
        # cerca de arame até a porteira
        for lado in (-1, 1):
            pts = []
            for k in range(9):
                f = k / 8
                x = 556 + lado * (30 + 520 * f ** 1.2)
                y = 980 + 300 * f ** 1.5
                pts.append((x, y))
                hh = 18 + 60 * f
                d.line((x, y, x, y - hh), fill=(50, 40, 34), width=int(3 + 6 * f))
            for fio in (0.35, 0.7):
                d.line([(x, y - (18 + 60 * ((x - 556) * lado - 30) / 520) * fio) for x, y in pts], fill=(90, 90, 92), width=2)
        # porteira lá embaixo (branca, a 200 m)
        d.rectangle((486, 930, 500, 1000), fill=(170, 160, 150), outline=CONTORNO)
        d.rectangle((614, 930, 628, 1000), fill=(170, 160, 150), outline=CONTORNO)
        for yy in (942, 958, 974, 990):
            d.line((500, yy, 614, yy), fill=(196, 190, 178), width=5)
        d.line((500, 996, 614, 940), fill=(196, 190, 178), width=5)
        # curral com o gado preso, à direita
        for k in range(6):
            d.line((740 + k * 60, 1010, 740 + k * 60, 1072), fill=(60, 46, 36), width=6)
        d.line((730, 1030, 1050, 1030), fill=(70, 54, 40), width=5)
        d.line((730, 1056, 1050, 1056), fill=(70, 54, 40), width=5)
        self.olhos_gado = []
        for k, (vx, vy) in enumerate(((800, 1040), (880, 1050), (960, 1036), (1020, 1052))):
            hx, hy = self._vaca(d, vx, vy, 0.5, (8, 12, 12), olhando=False)
            self.olhos_gado.append((hx, hy))
        d.line((730, 1042, 1050, 1042), fill=(70, 54, 40), width=5)
        # varanda: mureta anil, piso vermelhão, esteios, beiral
        d.rectangle((0, 1380, W, 1470), fill=ANIL, outline=CONTORNO, width=6)
        d.rectangle((0, 1380, W, 1396), fill=CAL)
        d.rectangle((452, 1380, 628, 1470), fill=VERMELHAO)  # vão da escada
        d.polygon([(0, 1470), (W, 1470), (W, H), (0, H)], fill=VERMELHAO)
        for k in range(-7, 8):
            d.line((540 + k * 100, 1470, 540 + k * 300, H), fill=_tom(VERMELHAO, 0.8), width=3)
        for yy in (1540, 1640, 1790):
            d.line((0, yy, W, yy), fill=_tom(VERMELHAO, 0.8), width=3)
        _tex(img, (0, 1380, W, 1470), 0.08, 35, 4, 2)
        _tex(img, (0, 1470, W, H), 0.1, 36, 2, 2)
        # banco de madeira
        d.rectangle((700, 1560, 1040, 1600), fill=MADEIRA, outline=CONTORNO, width=6)
        d.rectangle((720, 1600, 750, 1720), fill=MADEIRA_ESC)
        d.rectangle((990, 1600, 1020, 1720), fill=MADEIRA_ESC)
        # botina e chapéu de palha no banco
        d.ellipse((780, 1500, 940, 1560), fill=(200, 170, 90), outline=CONTORNO, width=5)
        d.ellipse((820, 1466, 900, 1536), fill=(210, 180, 100), outline=CONTORNO, width=5)
        d.line((820, 1512, 900, 1512), fill=(120, 40, 30), width=6)
        for lado, (x0, x1) in ((-1, (20, 110)), (1, (970, 1060))):
            d.rectangle((x0, 140, x1, H), fill=MADEIRA, outline=CONTORNO, width=8)
            _tex(img, (x0, 140, x1, H), 0.18, 37 + lado, 1, 10)
        d.rectangle((0, 0, W, 120), fill=(46, 30, 20))
        d.rectangle((0, 110, W, 150), fill=MADEIRA_ESC, outline=CONTORNO, width=6)
        for xx in range(0, W + 60, 60):
            d.chord((xx - 30, 130, xx + 30, 190), 0, 180, fill=(150, 66, 40), outline=CONTORNO, width=3)
        d.line((540, 150, 540, 250), fill=(20, 18, 16), width=4)  # fio da lâmpada
        d.rectangle((526, 246, 554, 270), fill=(60, 56, 50))
        luz_on = _luz([(540, 300, 760, 900, (1.0, 0.72, 0.4), 0.9, 1.15),
                       (820, 420, 800, 900, (0.45, 0.55, 0.8), 0.45, 1.0)], (0.38, 0.42, 0.55))
        luz_off = _luz([(820, 420, 900, 1000, (0.45, 0.55, 0.8), 0.55, 1.0)], (0.3, 0.34, 0.48))
        ceu_mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(ceu_mask).rectangle((110, 150, 970, 900), fill=255)
        on = _iluminar(img, luz_on)
        off = _iluminar(img, luz_off)
        # o céu fica com a cor dele
        on.paste(img, (0, 0), Image.composite(ceu_mask, Image.new("L", (W, H), 0),
                                              Image.fromarray((np.asarray(img.convert("L")) < 80).astype(np.uint8) * 255)))
        off.paste(img, (0, 0), Image.composite(ceu_mask, Image.new("L", (W, H), 0),
                                               Image.fromarray((np.asarray(img.convert("L")) < 80).astype(np.uint8) * 255)))
        self.base_varanda = {True: on, False: off}
        self.g_lua_chao = _radial(300, 1.2, 60)
        rng = np.random.default_rng(40)
        self.vagalumes = rng.uniform(0, 1, (14, 4))

    def _rede(self, d, t):
        """Rede listrada amarrada no esteio esquerdo, com o corpo dentro do quadro, balançando devagar."""
        bal = math.sin(t * 0.8) * 26
        a, b = (112, 330), (-80, 380)  # ganchos: esteio e parede fora de quadro
        c, e = (300 + bal, 860 + bal * 0.2), (40 + bal, 960 + bal * 0.2)  # ponta de baixo (o pano caído)
        cores = ((200, 60, 50), (240, 190, 60), (60, 120, 160), (230, 230, 220))
        n = 10
        for k in range(n):
            f0, f1 = k / n, (k + 1) / n

            def borda(p, q, f):
                return (p[0] + (q[0] - p[0]) * f + math.sin(f * math.pi) * 40, p[1] + (q[1] - p[1]) * f + math.sin(f * math.pi) * 60)
            pts = [borda(a, c, f0), borda(a, c, f1), borda(b, e, f1), borda(b, e, f0)]
            d.polygon(pts, fill=cores[k % 4], outline=CONTORNO)
        for k in range(9):  # franja
            f = k / 8
            x0, y0 = c[0] + (e[0] - c[0]) * f, c[1] + (e[1] - c[1]) * f
            d.line((x0, y0, x0 + math.sin(t * 1.3 + k) * 8, y0 + 50), fill=(236, 226, 200), width=5)
        d.line((112, 330, 112, 300), fill=(200, 190, 160), width=8)

    def _samambaia(self, d, t):
        """Vaso de samambaia pendurado no beiral, folhas balançando com o vento."""
        cx, cy = 860, 360
        for k in range(3):
            d.line((cx, 150, cx - 40 + k * 40, cy - 20), fill=(60, 50, 40), width=3)
        for k in range(14):
            ang = -math.pi * 0.95 + k * math.pi * 0.95 / 13 + math.sin(t * 1.1 + k) * 0.06
            comp = 150 + (k % 3) * 40
            pts = [(cx + math.cos(ang) * comp * f + math.sin(t + k) * 6 * f, cy + 20 + abs(math.sin(ang)) * 0 + f * f * comp * 0.9 + math.sin(ang) * comp * f * 0.2)
                   for f in (0, 0.25, 0.5, 0.75, 1.0)]
            d.line(pts, fill=(34, 90, 44), width=12)
            d.line(pts, fill=(60, 130, 60), width=4)
        d.polygon([(cx - 60, cy - 30), (cx + 60, cy - 30), (cx + 44, cy + 40), (cx - 44, cy + 40)], fill=(150, 70, 44), outline=CONTORNO)

    def plano_varanda(self, t, lt, beat, estado):
        acesa = estado.get("luz_varanda", True)
        if beat.get("luz_varanda") is False and lt < 0.5:  # a lâmpada pisca antes de apagar
            acesa = int(lt * 14) % 2 == 0
        img = self.base_varanda[acesa].copy()
        d = ImageDraw.Draw(img)
        # estrelas piscando
        for x, y, fase in self.estrelas_v:
            if math.sin(t * 2.2 + fase * 3) > 0.6:
                d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255))
        # neblina rasteira no pasto
        neb = Image.new("L", (W, H), 0)
        dn = ImageDraw.Draw(neb)
        for k in range(5):
            x = ((t * (14 + k * 5) + k * 260) % 1500) - 300
            y = 930 + k * 50
            dn.ellipse((x, y, x + 520, y + 60 + k * 10), fill=60 + k * 6)
        img.paste((150, 170, 190), (0, 0), neb.filter(ImageFilter.GaussianBlur(18)))
        # olhos do gado brilhando no escuro (o gado preso no curral)
        for k, (ox, oy) in enumerate(self.olhos_gado):
            if (t + k * 0.9) % 4.2 > 0.15:
                d.ellipse((ox - 8, oy - 3, ox - 3, oy + 2), fill=(190, 230, 160))
                d.ellipse((ox + 2, oy - 3, ox + 7, oy + 2), fill=(190, 230, 160))
        # lampião na estrada (o chocalho)
        if estado.get("chocalho"):
            if estado["chocalho"] == 1:
                avan = min(1.0, (lt / max(1.0, estado.get("dur_beat", 4))) if beat.get("chocalho") == 1 else 1.0)
                lx, ly = 640 - 70 * avan + math.sin(t * 2.4) * 8, 880 + 50 * avan
            else:
                lx, ly = 572 + math.sin(t * 0.9) * 3, 930
            _brilhar(img, self.g_lampiao_peq, (255, 190, 90), lx, ly, 1.0)
            _brilhar(img, self.g_lampiao_peq, (255, 190, 90), lx, ly, 0.8)
            d.ellipse((lx - 6, ly - 6, lx + 6, ly + 6), fill=(255, 236, 180))
            d.line((lx, ly - 8, lx + 2, ly - 30), fill=(4, 6, 8), width=3)
            d.polygon([(lx + 4, ly - 30), (lx + 16, ly - 30), (lx + 14, ly - 110), (lx + 2, ly - 110)], fill=(4, 6, 8))  # algo alto
            d.ellipse((lx - 2, ly - 132, lx + 20, ly - 106), fill=(4, 6, 8))
        # vaga-lumes
        for px, py, vel, fase in self.vagalumes:
            x = 120 + px * 840 + math.sin(t * (0.6 + vel) + fase * 9) * 40
            y = 1000 + py * 360 + math.cos(t * (0.5 + vel) + fase * 7) * 30
            luz_v = max(0.0, math.sin(t * (1.5 + vel * 2) + fase * 10))
            if luz_v > 0.2:
                _brilhar(img, self.g_vaga, (200, 255, 120), x, y, luz_v)
                d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(230, 255, 170))
        # rede e samambaia
        self._rede(d, t)
        self._samambaia(d, t)
        # lâmpada
        if acesa:
            _brilhar(img, self.g_lampada, (255, 200, 120), 540, 290, 0.32)
            d.ellipse((518, 266, 562, 318), fill=(255, 236, 170), outline=(80, 60, 40), width=3)
            mx = 540 + math.sin(t * 3.4) * 70
            my = 300 + math.cos(t * 2.7) * 50
            asa = abs(math.sin(t * 40)) * 12 + 3
            d.polygon([(mx, my), (mx - 16, my - asa), (mx - 18, my + 4)], fill=(90, 76, 60))
            d.polygon([(mx, my), (mx + 16, my - asa), (mx + 18, my + 4)], fill=(90, 76, 60))
        else:
            d.ellipse((518, 266, 562, 318), fill=(60, 64, 70), outline=(30, 30, 30), width=3)
            d.arc((524, 272, 548, 296), 180, 270, fill=(140, 150, 170), width=3)
        return img

    # ================================================ PORTEIRA
    def _prep_porteira(self):
        ceu, self.estrelas_p = self._ceu(W, 1100, (220, 330), 51)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        # eucaliptos dos dois lados da estrada
        r = random.Random(52)
        for lado in (-1, 1):
            for k in range(7):
                f = k / 6
                x = 540 + lado * (90 + 430 * (1 - f) ** 1.3)
                base = 1000 + 260 * (1 - f)
                alt = 260 + 520 * (1 - f)
                lg = 10 + 30 * (1 - f)
                d.rectangle((x - lg / 2, base - alt, x + lg / 2, base), fill=(14, 18, 20))
                for _ in range(5):
                    cx, cy = x + r.uniform(-60, 60) * (1.2 - f), base - alt + r.uniform(-40, 120) * (1.2 - f)
                    rr = 50 + 70 * (1 - f)
                    d.ellipse((cx - rr, cy - rr * 0.7, cx + rr, cy + rr * 0.7), fill=(10, 16, 16))
        # chão e estrada de terra sumindo no escuro
        d.polygon([(0, 1000), (W, 1000), (W, H), (0, H)], fill=(18, 30, 24))
        d.polygon([(500, 1000), (580, 1000), (1000, H), (80, H)], fill=(96, 70, 52))
        for k in range(14):
            yy = 1010 + k * k * 4.6
            d.line((540 - (yy - 1000) * 0.5, yy, 540 + (yy - 1000) * 0.5, yy), fill=(84, 60, 44), width=2)
        d.line((520, 1000, 160, H), fill=(70, 50, 38), width=10)  # sulco de roda
        d.line((560, 1000, 900, H), fill=(70, 50, 38), width=10)
        _tex(img, (0, 1000, W, H), 0.16, 53, 3, 2)
        # pórtico e placa do sítio
        d.rectangle((0, 470, W, 520), fill=MADEIRA, outline=CONTORNO, width=6)
        _tex(img, (0, 470, W, 520), 0.2, 54, 10, 1)
        d.line((380, 520, 380, 560), fill=(50, 40, 30), width=5)
        d.line((700, 520, 700, 560), fill=(50, 40, 30), width=5)
        d.rounded_rectangle((300, 556, 780, 650), radius=10, fill=(214, 176, 120), outline=CONTORNO, width=6)
        _tex(img, (300, 556, 780, 650), 0.1, 55, 12, 1)
        f_s = fonte("black", 38)
        tx = "SÍTIO BOA ESPERANÇA"
        d.text((540 - d.textlength(tx, font=f_s) / 2, 582), tx, font=f_s, fill=(40, 20, 10))
        # mourões
        for x0, x1 in ((0, 130), (950, W)):
            d.rectangle((x0, 440, x1, 1560), fill=MADEIRA, outline=CONTORNO, width=8)
            _tex(img, (x0, 440, x1, 1560), 0.2, 56 + x0, 1, 12)
            for k in range(5):
                yy = 520 + k * 210
                d.arc((x0 + 10, yy, x1 - 10, yy + 40), 0, 180, fill=MADEIRA_ESC, width=4)
        # placa de lata: FAVOR FECHAR A PORTEIRA
        # porteira: tábuas caiadas
        self.tabuas = []
        tab = Image.new("RGB", (W, H), (196, 192, 178))
        mt = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(mt)
        for k in range(5):
            yy = 820 + k * 118
            dm.rectangle((130, yy, 950, yy + 58), fill=255)
            self.tabuas.append(yy)
        dm.rectangle((500, 800, 560, 1350), fill=255)
        dm.line((160, 1340, 930, 830), fill=255, width=60)
        _tex(tab, (130, 790, 950, 1360), 0.22, 57, 12, 1)
        img.paste(tab, (0, 0), mt)
        contorno = mt.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
        img.paste(CONTORNO, (0, 0), contorno)
        # tinta descascada
        for _ in range(40):
            x, y = r.uniform(140, 940), r.uniform(820, 1340)
            if mt.getpixel((int(x), int(y))) > 0:
                d.ellipse((x, y, x + r.uniform(8, 30), y + r.uniform(4, 12)), fill=(120, 96, 70))
        # dobradiças no mourão esquerdo
        for yy in (850, 1250):
            d.rectangle((110, yy, 190, yy + 24), fill=(60, 56, 54), outline=CONTORNO, width=4)
        # placa de lata pregada na porteira: FAVOR FECHAR A PORTEIRA
        pw, ph = _texto_girado(img, (560, 690), ["FAVOR FECHAR", "A PORTEIRA"], 40, (190, 30, 26), -3,
                               fundo=(226, 222, 206), pad=18)
        for px, py in ((590, 712), (560 + pw - 30, 700)):
            d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(110, 80, 50))
        dm.rectangle((560, 690, 560 + pw, 690 + ph), fill=255)
        dm.rectangle((0, 440, 130, 1560), fill=255)  # mourões, pórtico e placa do sítio ficam na frente
        dm.rectangle((950, 440, W, 1560), fill=255)
        dm.rectangle((0, 470, W, 520), fill=255)
        dm.rectangle((300, 520, 780, 650), fill=255)
        self.base_porteira_sem = img
        self.m_tabuas = mt
        luz = _luz([(220, 330, 900, 1300, (0.5, 0.6, 0.85), 0.5, 1.0)], (0.34, 0.38, 0.52))
        self.base_porteira = _iluminar(img, luz)
        # o vulto do outro lado (pré-desenhado): alto, magro, sem rosto, chapéu largo
        v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dv = ImageDraw.Draw(v)
        cor = (6, 8, 10, 255)
        dv.polygon([(290, 1520), (470, 1520), (456, 960), (434, 790), (326, 790), (304, 960)], fill=cor)  # corpo
        dv.ellipse((336, 690, 424, 806), fill=cor)  # cabeça
        dv.ellipse((262, 700, 498, 742), fill=cor)  # aba do chapéu
        dv.rectangle((342, 662, 418, 720), fill=cor)
        dv.polygon([(330, 810), (300, 830), (230, 980), (256, 990), (320, 880)], fill=cor)  # braço do lampião
        dv.polygon([(430, 810), (460, 830), (520, 1130), (494, 1136), (440, 890)], fill=cor)  # braço do chocalho
        self.vulto = v.filter(ImageFilter.GaussianBlur(2))
        self.vulto_borda = v.split()[3].filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        rng = np.random.default_rng(60)
        self.vagalumes_p = rng.uniform(0, 1, (8, 4))

    def plano_porteira(self, t, lt, beat, estado):
        img = self.base_porteira.copy()
        d = ImageDraw.Draw(img)
        for x, y, fase in self.estrelas_p:
            if math.sin(t * 2.0 + fase * 3) > 0.65:
                d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255))
        vulto = estado.get("vulto") or beat.get("vulto")
        # neblina na estrada
        neb = Image.new("L", (W, H), 0)
        dn = ImageDraw.Draw(neb)
        for k in range(4):
            x = ((t * (18 + k * 6) + k * 330) % 1600) - 400
            dn.ellipse((x, 900 + k * 60, x + 600, 990 + k * 70), fill=70)
        img.paste((140, 156, 180), (0, 0), neb.filter(ImageFilter.GaussianBlur(22)))
        if vulto:
            ap = _ease(lt / 0.6) if beat.get("vulto") and beat.get("sfx") == "susto" else 1.0
            # o lampião balança na mão do vulto, do outro lado da porteira
            ang = math.sin(t * 1.6) * 0.18
            lx, ly = 243 + math.sin(ang) * 120, 990 + (1 - math.cos(ang)) * 120
            m_v = _ganho(self.vulto.split()[3], ap)
            img.paste((5, 7, 9), (0, 0), m_v)
            img.paste((255, 170, 80), (0, 0), _ganho(self.vulto_borda, 0.5 * ap))  # contraluz do lampião
            _brilhar(img, self.g_lampiao, (255, 170, 80), lx, ly + 60, 0.55 * ap * self._pisca_chama(t, 2))
            d.line((243, 990, lx, ly), fill=(30, 26, 22), width=4)
            d.rectangle((lx - 22, ly, lx + 22, ly + 16), fill=(60, 50, 36))
            d.polygon([(lx - 24, ly + 16), (lx + 24, ly + 16), (lx + 20, ly + 86), (lx - 20, ly + 86)],
                      fill=(255, 214, 140), outline=(40, 30, 20))
            d.ellipse((lx - 8, ly + 36, lx + 8, ly + 70), fill=(255, 250, 220))
            d.rectangle((lx - 26, ly + 86, lx + 26, ly + 100), fill=(60, 50, 36))
            # chocalho parado na outra mão
            d.polygon([(500, 1130), (530, 1130), (546, 1200), (484, 1200)], fill=(150, 110, 50), outline=CONTORNO)
            d.ellipse((508, 1194, 522, 1212), fill=(60, 40, 20))
            # a porteira por cima do vulto (ele está do outro lado)
            frente = self.base_porteira.copy()
            img.paste(frente, (0, 0), self.m_tabuas)
            img.paste((255, 170, 80), (0, 0), _ganho(self.m_tabuas.filter(ImageFilter.FIND_EDGES), 0.4 * ap))
        # vaga-lumes
        for px, py, vel, fase in self.vagalumes_p:
            x = 80 + px * 920 + math.sin(t * (0.6 + vel) + fase * 9) * 40
            y = 1020 + py * 300 + math.cos(t * (0.5 + vel) + fase * 7) * 30
            lv = max(0.0, math.sin(t * (1.5 + vel * 2) + fase * 10))
            if lv > 0.2:
                _brilhar(img, self.g_vaga, (200, 255, 120), x, y, lv)
        # corrente com o cadeado aberto, presa no mourão direito
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        balanca = math.sin(t * 2.0) * 6 + math.sin(t * 27) * 3 * tens
        elos = []
        for k in range(15):
            f = k / 14
            x = 945 - 240 * f
            y = 1000 + math.sin(f * math.pi) * (90 + balanca)
            elos.append((x, y))
        for k, (x, y) in enumerate(elos):
            if k % 2 == 0:
                d.ellipse((x - 16, y - 10, x + 16, y + 10), outline=(150, 150, 156), width=6)
            else:
                d.ellipse((x - 7, y - 14, x + 7, y + 14), outline=(120, 120, 126), width=6)
        cx_, cy_ = elos[-1]
        d.arc((cx_ - 26, cy_ - 6, cx_ + 14, cy_ + 50), 180, 360, fill=(170, 170, 176), width=8)  # aro aberto
        d.rounded_rectangle((cx_ - 36, cy_ + 26, cx_ + 24, cy_ + 96), radius=10, fill=(196, 160, 60), outline=CONTORNO, width=5)
        d.ellipse((cx_ - 12, cy_ + 50, cx_, cy_ + 64), fill=CONTORNO)
        # a sua mão na corrente
        if estado.get("vulto") or beat.get("mao"):
            hx, hy = elos[6]
            _punho(img, hx + 40, hy + 10, 1.0, (W + 160, H + 80), tensao=tens, t=t)
        return img

    # ================================================ planos novos (22/dez: cenas variadas)
    # Espaços: cozinha (dial, relogio, caneca), terreiro (terreiro, curral), varanda (esteio), estrada (estrada).
    # Tudo que é fixo nasce iluminado no __init__; aqui só anima o que mexe.

    def _ceu_cru(self, img, ate_y, limiar=80):
        """Máscara do céu (escuro, acima de ate_y) para colar o céu sem a luz da cena por cima."""
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle((0, 0, W, ate_y), fill=255)
        escuro = Image.fromarray((np.asarray(img.convert("L")) < limiar).astype(np.uint8) * 255)
        return Image.composite(m, Image.new("L", (W, H), 0), escuro)

    def _neblina(self, img, t, y0, faixas, cor, forca=60, vel=14):
        """Neblina rasteira em baixa resolução (rápida), andando devagar para o lado."""
        e = 6
        neb = Image.new("L", (W // e, H // e), 0)
        dn = ImageDraw.Draw(neb)
        for k in range(faixas):
            x = ((t * (vel + k * 5) + k * 260) % 1500) - 300
            y = y0 + k * 46
            dn.ellipse((x / e, y / e, (x + 520) / e, (y + 60 + k * 10) / e), fill=forca + k * 6)
        neb = neb.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
        img.paste(cor, (0, 0), neb)

    def _vaga(self, img, t, pontos, x0, larg, y0, alt):
        for px, py, vel, fase in pontos:
            x = x0 + px * larg + math.sin(t * (0.6 + vel) + fase * 9) * 40
            y = y0 + py * alt + math.cos(t * (0.5 + vel) + fase * 7) * 30
            lv = max(0.0, math.sin(t * (1.5 + vel * 2) + fase * 10))
            if lv > 0.2:
                _brilhar(img, self.g_vaga, (200, 255, 120), x, y, lv)

    def _estrelas(self, d, t, estrelas):
        for x, y, fase in estrelas:
            if math.sin(t * 2.1 + fase * 3) > 0.62:
                d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255))

    def _mariposa(self, d, mx, my, t, esc=1.0):
        asa = (abs(math.sin(t * 38)) * 14 + 3) * esc
        d.polygon([(mx, my), (mx - 20 * esc, my - asa), (mx - 22 * esc, my + 5 * esc)], fill=(116, 96, 74))
        d.polygon([(mx, my), (mx + 20 * esc, my - asa), (mx + 22 * esc, my + 5 * esc)], fill=(116, 96, 74))
        d.ellipse((mx - 4 * esc, my - 7 * esc, mx + 4 * esc, my + 9 * esc), fill=(60, 48, 38))

    def _lampiao_longe(self, img, d, lx, ly, g=1.0, vulto=True):
        _brilhar(img, self.g_lampiao_peq, (255, 190, 90), lx, ly, g)
        d.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=(255, 236, 180))
        if vulto:  # algo alto e magro segurando a luz
            d.line((lx, ly - 7, lx + 2, ly - 26), fill=(4, 6, 8), width=3)
            d.polygon([(lx + 4, ly - 26), (lx + 14, ly - 26), (lx + 12, ly - 96), (lx + 3, ly - 96)], fill=(4, 6, 8))
            d.ellipse((lx - 1, ly - 116, lx + 18, ly - 92), fill=(4, 6, 8))
            d.line((lx - 6, ly - 104, lx + 24, ly - 104), fill=(4, 6, 8), width=4)  # aba do chapéu

    # ------------------------------------------------ DIAL (close da tela da série)
    DIAL_G = (100, 590, 980, 970)

    def _prep_dial(self):
        img = Image.new("RGB", (W, H), MADEIRA)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, 1500), 0.16, 101, 14, 1)
        gx0, gy0, gx1, gy1 = 70, 0, 1010, 450
        self.grade_d = (gx0, gy0, gx1, gy1)
        d.rectangle((gx0, gy0, gx1, gy1), fill=(150, 116, 66))
        for yy in range(gy0, gy1, 9):
            d.line((gx0, yy, gx1, yy), fill=(128, 98, 56), width=3)
        for xx in range(gx0, gx1, 9):
            d.line((xx, gy0, xx, gy1), fill=(138, 104, 60), width=2)
        for k in range(1, 7):
            xx = gx0 + (gx1 - gx0) * k / 7
            d.rectangle((xx - 16, gy0 - 10, xx + 16, gy1), fill=MADEIRA, outline=CONTORNO, width=4)
        d.rectangle((gx0, gy0 - 10, gx1, gy1), outline=CONTORNO, width=8)
        d.rectangle((0, gy1 + 14, W, gy1 + 60), fill=MADEIRA_ESC, outline=CONTORNO, width=6)  # friso
        x0, y0, x1, y1 = self.DIAL_G
        d.rounded_rectangle((x0 - 30, y0 - 30, x1 + 30, y1 + 30), radius=36, fill=(196, 170, 110), outline=CONTORNO, width=8)
        d.rounded_rectangle((x0, y0, x1, y1), radius=22, fill=(246, 214, 140), outline=(120, 80, 40), width=4)
        f_t, f_d = fonte("xb", 34), fonte("black", 48)
        d.text((x0 + 30, y0 + 18), "ONDAS MÉDIAS", font=f_t, fill=(110, 60, 30))
        d.text((x1 - 100, y0 + 18), "kHz", font=f_t, fill=(110, 60, 30))
        self.esc_d = (x0 + 70, x1 - 70)
        for i, fr in enumerate((540, 600, 700, 800, 1000, 1200, 1400, 1600)):
            xx = self.esc_d[0] + (self.esc_d[1] - self.esc_d[0]) * i / 7
            s = str(fr // 10)
            d.text((xx - d.textlength(s, font=f_d) / 2, y0 + 86), s, font=f_d, fill=(60, 30, 18))
            d.line((xx, y0 + 170, xx, y1 - 24), fill=(80, 40, 20), width=5)
        for k in range(71):
            xx = self.esc_d[0] + (self.esc_d[1] - self.esc_d[0]) * k / 70
            d.line((xx, y0 + (196 if k % 5 else 182), xx, y1 - 36), fill=(120, 70, 36), width=2)
        d.line((x0 + 30, y1 - 80, x1 - 30, y1 - 80), fill=(120, 70, 36), width=2)
        # olho mágico (aro cromado) e os dois botões
        d.ellipse((390, 1110, 690, 1410), fill=(150, 140, 120), outline=CONTORNO, width=8)
        d.ellipse((422, 1142, 658, 1378), fill=(30, 30, 24), outline=CONTORNO, width=6)
        for bx in (150, 930):
            d.ellipse((bx - 130, 1130, bx + 130, 1390), fill=(52, 34, 22), outline=CONTORNO, width=8)
            for k in range(28):
                a = k * math.pi / 14
                d.line((bx + math.cos(a) * 92, 1260 + math.sin(a) * 92, bx + math.cos(a) * 124, 1260 + math.sin(a) * 124),
                       fill=(90, 62, 40), width=6)
        f_p = fonte("xb", 30)
        for bx, s in ((150, "VOLUME"), (930, "SINTONIA")):
            d.text((bx - d.textlength(s, font=f_p) / 2, 1404), s, font=f_p, fill=(220, 190, 130))
        # base da caixa, prateleira e a barra anil da parede
        d.rectangle((0, 1466, W, 1480), fill=CONTORNO)
        d.rectangle((0, 1480, W, 1540), fill=MADEIRA_ESC, outline=CONTORNO, width=6)
        d.rectangle((0, 1540, W, H), fill=ANIL)
        d.line((0, 1546, W, 1546), fill=ANIL_ESC, width=10)
        _tex(img, (0, 1540, W, H), 0.08, 103, 4, 2)
        # o bilhete do Seu Tonho colado no pano
        _texto_girado(img, (640, 250), ["NÃO LIGA!", "DÁ CHOQUE", "— Tonho"], 46, (40, 50, 120), 7,
                      fundo=(238, 222, 168), pad=20)
        luz = _luz([(540, 780, 760, 460, (1.0, 0.75, 0.38), 0.75, 1.5),
                    (-120, 1300, 900, 900, (1.0, 0.62, 0.3), 0.6, 1.3),
                    (1200, 300, 700, 1000, (0.35, 0.45, 0.7), 0.35, 1.4)], (0.17, 0.18, 0.27))
        base = _iluminar(img, luz)
        refl = Image.new("L", (W, H), 0)  # reflexo do vidro, por cima da luz
        ImageDraw.Draw(refl).polygon([(150, 600), (290, 600), (180, 960), (40, 960)], fill=46)
        base.paste((255, 250, 230), (0, 0), refl.filter(ImageFilter.GaussianBlur(10)))
        self.base_dial = base
        self.g_dial_g = _radial(520, 1.8, 260)
        self.g_olho_g = _radial(200, 1.6)
        self.f_1540 = fonte("black", 50)
        self.poeira_d = np.random.default_rng(102).uniform(0, 1, (18, 3))

    def plano_dial(self, t, lt, beat, estado):
        img = self.base_dial.copy()
        d = ImageDraw.Draw(img)
        fala = self._falando(beat, lt)
        estatica = beat.get("sfx") == "estatica" and lt < 1.2
        pulso = 0.55 + 0.1 * math.sin(t * 2.3)
        if fala:
            pulso += 0.3 * abs(math.sin(t * 13)) * abs(math.sin(t * 5.1))
        if estatica:
            pulso = 0.3 + 0.7 * (int(t * 24) % 2)
        _brilhar(img, self.g_dial_g, MEL, 540, 780, pulso * 0.5)
        x0, y0, x1, y1 = self.DIAL_G
        alvo = 0.905 if (lt > 0.8 or not estatica) else 0.905 - 0.5 * (1 - _ease(lt / 0.8))
        agx = self.esc_d[0] + (self.esc_d[1] - self.esc_d[0]) * (alvo + 0.003 * math.sin(t * 3.7))
        d.line((agx + 8, y0 + 12, agx + 8, y1 - 12), fill=(150, 104, 54), width=6)  # sombra da agulha
        d.line((agx, y0 + 12, agx, y1 - 12), fill=(210, 30, 24), width=10)
        d.text((agx - 140, y1 - 70), "1540", font=self.f_1540, fill=(170, 20, 20))
        for px, py, vel in self.poeira_d:  # poeira dançando na luz do dial
            x = x0 + 40 + ((px * 800 + t * (8 + vel * 16)) % 800)
            y = y0 - 40 + py * 420 + math.sin(t * (0.7 + vel) + px * 9) * 20
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 226, 160))
        # olho mágico: a fatia escura fecha quando o sinal fica forte
        ab = 0.75 - (0.6 * abs(math.sin(t * 9)) if fala else 0.12 * math.sin(t * 2))
        _brilhar(img, self.g_olho_g, OLHO_MAGICO, 540, 1260, 0.4 + (0.3 if fala else 0))
        d.ellipse((440, 1160, 640, 1360), fill=OLHO_MAGICO, outline=(40, 80, 30), width=4)
        d.pieslice((440, 1160, 640, 1360), -90 - 70 * ab, -90 + 70 * ab, fill=(18, 40, 14))
        d.ellipse((508, 1228, 572, 1292), fill=(28, 50, 20), outline=(14, 26, 10), width=3)
        # ponteiros dos botões (a sintonia gira sozinha na estática)
        a_s = -2.3 + alvo * 3.2 + math.sin(t * 0.7) * 0.02
        a_v = -0.9 + math.sin(t * 31) * 0.01 * (1 if fala else 0)
        for bx, a in ((930, a_s), (150, a_v)):
            d.ellipse((bx - 70, 1190, bx + 70, 1330), fill=(66, 44, 28), outline=CONTORNO, width=4)
            d.line((bx, 1260, bx + math.cos(a) * 64, 1260 + math.sin(a) * 64), fill=(226, 206, 160), width=9)
        if fala:  # pano do alto-falante vibrando com a voz
            gx0, gy0, gx1, gy1 = self.grade_d
            camada = Image.new("L", (gx1 - gx0, gy1 - gy0), 0)
            dc = ImageDraw.Draw(camada)
            cx, cy = (gx1 - gx0) / 2, 260
            for k in range(4):
                rr = ((t * 170 + k * 70) % 280) + 30
                dc.ellipse((cx - rr * 1.6, cy - rr, cx + rr * 1.6, cy + rr), outline=80, width=12)
            img.paste((70, 50, 24), (gx0, gy0), camada.filter(ImageFilter.GaussianBlur(4)))
        # fio caído da prateleira, balançando com o plugue solto
        ang = math.sin(t * 1.3) * 0.1
        px, py = 1010 + math.sin(ang) * 120, 1760 + math.cos(ang) * 30
        d.line([(1000, 1500), (1006, 1600), (px, py - 40)], fill=(14, 12, 10), width=13)
        d.line([(1000, 1500), (1006, 1600), (px, py - 40)], fill=(52, 46, 40), width=6)
        self._plugue(d, px, py - 40, -ang, 1.2)
        self._mariposa(d, 540 + math.sin(t * 1.9) * 360 + math.sin(t * 7.1) * 30, 720 + math.cos(t * 2.7) * 120, t, 1.8)
        f = self._pisca_chama(t)
        if f < 0.9:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int((0.9 - f) * 160)))
        return img

    # ------------------------------------------------ RELÓGIO (close do relógio e da folhinha)
    def _prep_relogio(self):
        img = Image.new("RGB", (W, H), CAL)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1400, W, H), fill=ANIL)
        d.line((0, 1400, W, 1400), fill=ANIL_ESC, width=10)
        _tex(img, (0, 0, W, 1400), 0.07, 111, 3, 3)
        _tex(img, (0, 1400, W, H), 0.08, 112, 4, 2)
        r = random.Random(113)
        for _ in range(6):  # rachaduras da cal
            x0, y0 = r.uniform(40, 1040), r.uniform(60, 1300)
            pts = [(x0, y0)]
            for _k in range(7):
                x0 += r.uniform(-34, 34)
                y0 += r.uniform(10, 44)
                pts.append((x0, y0))
            d.line(pts, fill=_tom(CAL, 0.7), width=3)
        mancha = Image.new("L", (W, H), 0)  # mancha de umidade descendo da telha
        ImageDraw.Draw(mancha).ellipse((760, -200, 1180, 380), fill=70)
        img.paste((150, 140, 110), (0, 0), mancha.filter(ImageFilter.GaussianBlur(40)))
        cx, cy, rr = 390, 600, 280
        self.rel_g = (cx, cy, rr)
        sombra = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sombra).ellipse((cx - rr + 30, cy - rr + 46, cx + rr + 70, cy + rr + 86), fill=130)
        img.paste((90, 80, 64), (0, 0), sombra.filter(ImageFilter.GaussianBlur(16)))
        _mostrador(d, cx, cy, rr, fonte("black", 74))
        # folhinha de 1987, maior, com o 22 circulado
        cal = _folhinha(1.05).rotate(4, resample=Image.BICUBIC, expand=True, fillcolor=CAL)
        sm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sm).rectangle((732, 470, 732 + cal.width, 470 + cal.height), fill=110)
        img.paste((90, 80, 64), (0, 0), sm.filter(ImageFilter.GaussianBlur(12)))
        img.paste(cal, (712, 440))
        d.ellipse((866, 428, 886, 448), fill=(60, 50, 40))
        # prateleira com a lata de café e a lamparina (a luz da cena)
        d.rectangle((0, 1330, 520, 1372), fill=MADEIRA, outline=CONTORNO, width=6)
        _tex(img, (0, 1330, 520, 1372), 0.15, 114, 8, 1)
        d.rectangle((70, 1160, 210, 1330), fill=(190, 58, 40), outline=CONTORNO, width=5)
        d.rectangle((70, 1200, 210, 1290), fill=(236, 214, 150))
        d.ellipse((64, 1146, 216, 1176), fill=(170, 170, 176), outline=CONTORNO, width=4)
        f_l = fonte("black", 40)
        d.text((140 - d.textlength("CAFÉ", font=f_l) / 2, 1222), "CAFÉ", font=f_l, fill=(110, 40, 26))
        d.polygon([(300, 1330), (380, 1330), (368, 1262), (312, 1262)], fill=(150, 150, 140), outline=CONTORNO)
        d.line((340, 1262, 340, 1244), fill=(40, 30, 20), width=6)
        self.chama_rel = (340, 1226)
        luz = _luz([(340, 1230, 940, 940, (1.0, 0.64, 0.3), 0.95, 1.2),
                    (1150, 260, 700, 1100, (0.35, 0.45, 0.7), 0.4, 1.4)], (0.15, 0.16, 0.25))
        self.base_relogio = _iluminar(img, luz)

    def plano_relogio(self, t, lt, beat, estado):
        img = self.base_relogio.copy()
        d = ImageDraw.Draw(img)
        cx, cy, rr = self.rel_g
        _ponteiros(d, cx, cy, rr, estado["relogio"], t)
        fc = self._pisca_chama(t, 1.0)
        d.arc((cx - rr + 22, cy - rr + 22, cx + rr - 22, cy + rr - 22), 205, 240, fill=(250, 238, 210), width=4)  # reflexo
        # lagartixa andando aos trancos pela parede
        p = int(t / 1.6) + _ease((t % 1.6) / 0.45)
        lx, ly = 760 + 200 * math.sin(p * 0.7), 1080 + 110 * math.sin(p * 1.2)
        ang = math.atan2(110 * 1.2 * math.cos(p * 1.2), 200 * 0.7 * math.cos(p * 0.7))
        _lagartixa(d, lx, ly, ang, t)
        fx, fy = self.chama_rel  # chama da lamparina na prateleira
        _brilhar(img, self.g_chama, (255, 170, 70), fx, fy, 0.55 * fc)
        alt = 34 * fc
        d.polygon([(fx - 10, fy + 16), (fx + 10, fy + 16), (fx + math.sin(t * 9) * 5, fy - alt)], fill=(255, 196, 80))
        d.polygon([(fx - 4, fy + 14), (fx + 4, fy + 14), (fx + math.sin(t * 9) * 3, fy - alt * 0.5)], fill=(255, 246, 200))
        self._mariposa(d, fx + math.sin(t * 3.1) * 110, fy - 90 + math.cos(t * 2.4) * 60, t, 1.2)
        if fc < 0.9:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int((0.9 - fc) * 170)))
        return img

    # ------------------------------------------------ CANECA (o chão da cozinha, visto de cima)
    def _prep_caneca(self):
        img = Image.new("RGB", (W, H), VERMELHAO)
        d = ImageDraw.Draw(img)
        vx, vy = 540, -900
        for k in range(-12, 13):
            xb = 540 + k * 150
            d.line((vx + (xb - vx) * (560 - vy) / (H - vy), 560, xb, H), fill=_tom(VERMELHAO, 0.8), width=4)
        for yy in (640, 760, 920, 1130, 1400, 1740):
            d.line((0, yy, W, yy), fill=_tom(VERMELHAO, 0.8), width=4)
        _tex(img, (0, 540, W, H), 0.11, 121, 2, 2)
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rectangle((0, 470, W, 660), fill=160)
        img.paste((40, 12, 8), (0, 0), sh.filter(ImageFilter.GaussianBlur(40)))
        # tampo da mesa com a toalha xadrez, visto de cima, e o babado
        d.rectangle((0, 0, W, 470), fill=(236, 226, 214))
        for xx in range(0, W, 72):
            d.rectangle((xx, 0, xx + 36, 470), fill=(206, 124, 112))
        for yy in range(0, 470, 72):
            d.rectangle((0, yy, W, yy + 36), fill=(206, 124, 112))
        for xx in range(0, W, 72):
            for yy in range(0, 470, 72):
                d.rectangle((xx, yy, xx + 36, yy + 36), fill=(176, 40, 40))
        _tex(img, (0, 0, W, 470), 0.07, 122, 3, 3)
        d.rectangle((0, 470, W, 510), fill=(176, 40, 40))
        for xx in range(0, W + 60, 60):
            d.chord((xx - 30, 486, xx + 30, 546), 0, 180, fill=(236, 226, 214), outline=CONTORNO, width=3)
        d.line((0, 470, W, 470), fill=CONTORNO, width=5)
        d.polygon([(80, 546), (160, 546), (150, 1260), (106, 1260)], fill=MADEIRA_ESC, outline=CONTORNO)  # pé da mesa
        # vassoura de palha encostada e um chinelo largado
        d.line((1010, 560, 880, 1240), fill=MADEIRA, width=16)
        d.line((1010, 560, 880, 1240), fill=CONTORNO, width=3)
        d.polygon([(860, 1200), (910, 1210), (930, 1420), (800, 1400)], fill=(200, 160, 80), outline=CONTORNO)
        for k in range(7):
            d.line((866 + k * 7, 1220, 810 + k * 18, 1398), fill=(150, 110, 50), width=3)
        # (chinelo fora das mãos do POV e acima da legenda, para ser lido como chinelo)
        d.ellipse((186, 1140, 276, 1310), fill=(60, 90, 140), outline=CONTORNO, width=5)
        d.ellipse((200, 1156, 262, 1294), outline=(84, 118, 170), width=4)
        d.line((214, 1196, 231, 1160), fill=(220, 220, 210), width=7)
        d.line((248, 1196, 231, 1160), fill=(220, 220, 210), width=7)
        # na mesa: a marca molhada da caneca, o prato com broa de milho e a lamparina
        d.ellipse((470, 330, 610, 400), outline=(150, 96, 76), width=6)
        d.ellipse((170, 230, 430, 380), fill=(226, 226, 220), outline=CONTORNO, width=5)
        d.ellipse((200, 250, 400, 360), outline=(180, 180, 176), width=3)
        d.chord((220, 210, 380, 350), 180, 360, fill=(226, 170, 60), outline=CONTORNO, width=4)
        d.rectangle((220, 280, 380, 320), fill=(226, 170, 60))
        d.line((220, 320, 380, 320), fill=CONTORNO, width=4)
        for k in range(6):
            d.ellipse((240 + k * 22, 236 + (k % 2) * 16, 248 + k * 22, 244 + (k % 2) * 16), fill=(180, 120, 40))
        d.polygon([(720, 420), (800, 420), (788, 330), (732, 330)], fill=(150, 150, 140), outline=CONTORNO)
        d.line((760, 330, 760, 306), fill=(40, 30, 20), width=6)
        self.chama_can = (760, 288)
        luz = _luz([(760, 300, 1300, 1300, (1.0, 0.64, 0.3), 1.1, 1.05)], (0.16, 0.17, 0.26))
        base = _iluminar(img, luz)
        # a sombra de quem segura a caneca, jogada no chão pela lamparina
        sm = Image.new("L", (W, H), 0)
        ds = ImageDraw.Draw(sm)
        ds.ellipse((300, 1180, 620, 1460), fill=120)
        ds.polygon([(140, H), (900, H), (760, 1420), (300, 1420)], fill=120)
        base.paste((20, 6, 4), (0, 0), sm.filter(ImageFilter.GaussianBlur(26)))
        self.base_caneca = base
        # a caneca de ágata (sprite que gira na queda) e os cacos
        c = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        dc = ImageDraw.Draw(c)
        dc.arc((110, 50, 160, 110), 270, 90, fill=CONTORNO + (255,), width=12)
        dc.arc((114, 54, 156, 106), 270, 90, fill=(230, 230, 222, 255), width=6)
        dc.rounded_rectangle((40, 40, 124, 140), radius=12, fill=(230, 230, 222, 255), outline=CONTORNO + (255,), width=5)
        dc.rectangle((44, 52, 120, 64), fill=(40, 60, 140, 255))
        dc.ellipse((40, 30, 124, 56), fill=(60, 34, 20, 255), outline=CONTORNO + (255,), width=4)
        self.spr_caneca = c
        rr = random.Random(124)
        self.cacos = [(rr.uniform(0, 2 * math.pi), rr.uniform(140, 330), rr.uniform(14, 30), rr.uniform(0, 6)) for _ in range(7)]

    def plano_caneca(self, t, lt, beat, estado):
        img = self.base_caneca.copy()
        d = ImageDraw.Draw(img)
        fx, fy = self.chama_can
        fc = self._pisca_chama(t, 0.5)
        _brilhar(img, self.g_chama, (255, 170, 70), fx, fy, 0.5 * fc)
        alt = 34 * fc
        d.polygon([(fx - 10, fy + 16), (fx + 10, fy + 16), (fx + math.sin(t * 9) * 5, fy - alt)], fill=(255, 196, 80))
        d.polygon([(fx - 4, fy + 14), (fx + 4, fy + 14), (fx + math.sin(t * 9) * 3, fy - alt * 0.5)], fill=(255, 246, 200))
        cx, cy = 540, 1080
        queda = 0.4
        caindo = bool(beat.get("caneca")) and lt < queda
        if not estado.get("caneca") or caindo:
            p = (lt / queda) if caindo else 0.0
            yy = 350 + (cy - 350) * p * p
            spr = self.spr_caneca.rotate(-p * 150, resample=Image.BICUBIC)
            esc = 1.3 + 0.4 * p
            spr = spr.resize((int(180 * esc), int(180 * esc)))
            img.paste(spr, (int(cx - spr.width / 2), int(yy - spr.height / 2)), spr)
            if not caindo:
                for k in range(2):
                    fase = (t * 0.6 + k / 2) % 1
                    d.line([(cx - 10 + k * 18 + math.sin(t * 3 + j + k) * 6, 300 - j * 12 - fase * 30) for j in range(5)],
                           fill=(220, 214, 200), width=3)
        else:
            dt = (lt - queda) if beat.get("caneca") else 9.0
            p2 = _ease(min(1.0, dt / 2.4))
            sai = _ease(min(1.0, dt / 0.25))
            rx = 90 + 240 * p2
            ry = rx * 0.42
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(58, 30, 18))
            d.ellipse((cx - rx * 0.86, cy - ry * 0.8, cx + rx * 0.8, cy + ry * 0.7), fill=(70, 38, 22))
            _brilhar(img, self.g_lampiao_peq, (255, 196, 110), cx + rx * 0.3, cy - ry * 0.35, 0.8 * fc)  # chama refletida
            for a, dist, tam, giro in self.cacos:
                x = cx + math.cos(a) * dist * sai
                y = cy + math.sin(a) * dist * 0.5 * sai
                g = giro + dt * 0.4 * (1 - p2)
                pts = [(x + math.cos(g + k * 2.1) * tam * (1 + 0.3 * (k % 2)), y + math.sin(g + k * 2.1) * tam * 0.7) for k in range(3)]
                d.polygon(pts, fill=(232, 232, 224), outline=CONTORNO)
                d.line((pts[0], pts[1]), fill=(40, 60, 140), width=4)
            # a alça inteira, ainda balançando no chão
            bal = math.sin(t * 7) * 0.5 * math.exp(-max(0.0, dt) * 0.9) + math.sin(t * 1.3) * 0.04
            hx, hy = cx + 230 * sai, cy + 110 * sai
            d.arc((hx - 34, hy - 30, hx + 34, hy + 30), 200 + bal * 50, 340 + bal * 50, fill=CONTORNO, width=14)
            d.arc((hx - 34, hy - 30, hx + 34, hy + 30), 200 + bal * 50, 340 + bal * 50, fill=(232, 232, 224), width=7)
            for k in range(3):  # o café ainda solta vapor
                fase = (t * 0.5 + k / 3) % 1
                d.line([(cx - 80 + k * 80 + math.sin(t * 2 + j + k) * 8, cy - 20 - j * 16 - fase * 60) for j in range(6)],
                       fill=(150, 120, 104), width=3)
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        recua = 70 * math.exp(-max(0.0, lt - queda) * 4) if beat.get("caneca") and lt > queda else 0.0
        maos_pov(img, t, "abertas", pele=PELE, manga=MANGA, tensao=tens + 0.6, y_base=1740 + recua)
        if fc < 0.9:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int((0.9 - fc) * 150)))
        return img

    # ------------------------------------------------ TERREIRO (a casa vista do quintal)
    def _prep_terreiro(self):
        ceu, self.estrelas_t = self._ceu(W, 1150, (860, 250), 71)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 1000), (200, 940), (420, 980), (650, 920), (880, 960), (W, 930), (W, 1150), (0, 1150)], fill=(14, 26, 34))
        for yy in range(1080, H):  # chão de terra batida
            f = (yy - 1080) / (H - 1080)
            d.line((0, yy, W, yy), fill=(int(62 + 34 * f), int(48 + 24 * f), int(38 + 16 * f)))
        _tex(img, (0, 1080, W, H), 0.16, 72, 3, 2)
        r = random.Random(74)
        for _ in range(40):
            x, y = r.uniform(0, W), r.uniform(1300, H)
            s = 4 + (y - 1300) / 620 * 10
            d.ellipse((x - s, y - s * 0.6, x + s, y + s * 0.6), fill=(120, 104, 88))
        # casa de taipa caiada, barra anil, telhado de telha colonial
        hx0, hx1, hy0, hy1 = 140, 860, 780, 1250
        d.rectangle((hx0, hy0, hx1, hy1), fill=CAL, outline=CONTORNO, width=7)
        _tex(img, (hx0, hy0, hx1, 1130), 0.08, 73, 3, 3)
        d.rectangle((hx0, 1130, hx1, hy1), fill=ANIL, outline=CONTORNO, width=5)
        for (bx, by) in ((660, 820), (180, 1060)):  # reboco caído mostrando o adobe
            d.polygon([(bx, by), (bx + 110, by - 10), (bx + 130, by + 50), (bx + 20, by + 64)], fill=(150, 96, 62), outline=(90, 60, 40))
            for k in range(3):
                d.line((bx + 10, by + 10 + k * 18, bx + 120, by + 4 + k * 18), fill=(110, 70, 46), width=3)
        d.polygon([(hx0 - 80, hy0 + 10), (hx1 + 80, hy0 + 10), (hx1 - 60, 560), (hx0 + 60, 560)], fill=(150, 70, 44), outline=CONTORNO)
        for row in range(6):
            y = 570 + row * 36
            f = (y - 560) / (hy0 + 10 - 560)
            xa, xb = hx0 + 60 - 140 * f, hx1 - 60 + 140 * f
            for xx in range(int(xa), int(xb) - 40, 44):
                d.arc((xx, y, xx + 44, y + 40), 0, 180, fill=(104, 44, 28), width=5)
        d.line((hx0 - 80, hy0 + 10, hx1 + 80, hy0 + 10), fill=CONTORNO, width=8)
        sb = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sb).rectangle((hx0, hy0 + 14, hx1, hy0 + 70), fill=150)
        img.paste((20, 14, 12), (0, 0), sb.filter(ImageFilter.GaussianBlur(10)))
        d.rectangle((300, 470, 360, 600), fill=CAL, outline=CONTORNO, width=6)  # chaminé do fogão a lenha
        d.rectangle((292, 462, 368, 486), fill=_tom(CAL, 0.8), outline=CONTORNO, width=5)
        self.chamine = (330, 456)
        # janela da cozinha acesa: lá dentro, o rádio
        jx0, jy0, jx1, jy1 = 220, 880, 400, 1060
        d.rectangle((jx0, jy0, jx1, jy1), fill=(236, 170, 80))
        d.polygon([(jx0, jy0), (jx0 + 50, jy0), (jx0 + 34, jy1), (jx0, jy1)], fill=(60, 90, 160))
        d.polygon([(jx1, jy0), (jx1 - 46, jy0), (jx1 - 30, jy1), (jx1, jy1)], fill=(60, 90, 160))
        for k in range(8):
            ox = jx0 + 10 if k % 2 == 0 else jx1 - 26
            d.ellipse((ox, jy0 + 14 + k * 20, ox + 12, jy0 + 26 + k * 20), fill=(220, 60, 60))
        d.rectangle((280, 1000, 360, 1040), fill=(70, 44, 26))
        d.chord((280, 960, 360, 1040), 180, 360, fill=(70, 44, 26))
        d.rectangle((jx0 - 14, jy0 - 14, jx1 + 14, jy1 + 14), outline=MADEIRA_ESC, width=16)
        for lado, xb in ((-1, jx0 - 22), (1, jx1 + 22)):
            d.polygon([(xb, jy0 - 14), (xb + lado * 70, jy0 + 6), (xb + lado * 70, jy1 - 6), (xb, jy1 + 14)], fill=(70, 110, 90), outline=CONTORNO)
        # porta fechada com tramela
        d.rectangle((500, 900, 630, 1250), fill=MADEIRA, outline=CONTORNO, width=6)
        for k in range(1, 4):
            d.line((500 + k * 32, 906, 500 + k * 32, 1246), fill=MADEIRA_ESC, width=3)
        d.rectangle((596, 1060, 640, 1076), fill=(60, 56, 54), outline=CONTORNO, width=3)
        # puxado da varanda à direita
        d.polygon([(860, 800), (W + 20, 870), (W + 20, 906), (860, 846)], fill=(150, 70, 44), outline=CONTORNO)
        for xe in (900, 1036):
            d.rectangle((xe, 850, xe + 22, 1262), fill=MADEIRA, outline=CONTORNO, width=4)
        d.rectangle((860, 1180, W, 1262), fill=ANIL, outline=CONTORNO, width=4)
        d.rectangle((860, 1180, W, 1192), fill=CAL)
        self.lamp_t = (968, 900)
        d.line((968, 870, 968, 888), fill=(20, 18, 16), width=3)
        # poço com sarilho (frente, direita)
        d.rectangle((720, 1200, 742, 1420), fill=MADEIRA_ESC, outline=CONTORNO, width=4)
        d.rectangle((958, 1200, 980, 1420), fill=MADEIRA_ESC, outline=CONTORNO, width=4)
        d.polygon([(700, 1206), (850, 1150), (1000, 1206)], fill=(110, 56, 36), outline=CONTORNO)
        d.rectangle((742, 1232, 958, 1258), fill=MADEIRA, outline=CONTORNO, width=4)
        d.rectangle((700, 1420, 1000, 1560), fill=(150, 140, 128), outline=CONTORNO, width=6)
        for k in range(3):
            yy = 1446 + k * 38
            d.line((700, yy, 1000, yy), fill=(110, 100, 92), width=3)
            for xx in range(720 + (k % 2) * 30, 1000, 60):
                d.line((xx, yy, xx, yy + 38), fill=(110, 100, 92), width=3)
        d.ellipse((700, 1394, 1000, 1450), fill=(24, 22, 22), outline=CONTORNO, width=6)
        # varal (frente, esquerda)
        d.rectangle((30, 1150, 46, 1600), fill=MADEIRA_ESC, outline=CONTORNO, width=3)
        d.rectangle((560, 1130, 576, 1520), fill=MADEIRA_ESC, outline=CONTORNO, width=3)
        self.varal = ((38, 1170), (568, 1150))
        for gx, gy, gr in ((40, 40, 160), (190, -20, 140), (-30, 220, 120), (320, 40, 90)):  # galhos da mangueira
            d.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=(8, 16, 14))
        fontes = [(310, 980, 560, 600, (1.0, 0.62, 0.3), 0.85, 1.3),
                  (860, 250, 1100, 1300, (0.45, 0.55, 0.8), 0.5, 1.0)]
        on = _iluminar(img, _luz(fontes + [(968, 930, 560, 760, (1.0, 0.72, 0.4), 0.85, 1.2)], (0.3, 0.33, 0.47)))
        off = _iluminar(img, _luz(fontes, (0.28, 0.31, 0.45)))
        m = self._ceu_cru(img, 760)
        on.paste(img, (0, 0), m)
        off.paste(img, (0, 0), m)
        self.base_terreiro = {True: on, False: off}
        self.fumaca = _radial(60, 1.3)
        self.vagalumes_t = np.random.default_rng(75).uniform(0, 1, (10, 4))

    def plano_terreiro(self, t, lt, beat, estado):
        acesa = estado.get("luz_varanda", True)
        if beat.get("luz_varanda") is False and lt < 0.5:
            acesa = int(lt * 14) % 2 == 0
        img = self.base_terreiro[acesa].copy()
        d = ImageDraw.Draw(img)
        self._estrelas(d, t, self.estrelas_t)
        cx, cy = self.chamine  # fumaça do fogão a lenha
        for k in range(6):
            fase = (t * 0.22 + k / 6) % 1
            s = 0.6 + fase * 1.6
            spr = self.fumaca.resize((int(120 * s), int(120 * s)))
            _brilhar(img, spr, (130, 136, 150), cx + fase * 160 + math.sin(t * 0.8 + k) * 14, cy - fase * 380, 0.55 * (1 - fase))
        pulso = 0.5 + (0.35 * abs(math.sin(t * 13)) if self._falando(beat, lt) else 0.12 * math.sin(t * 2))
        _brilhar(img, self.g_dial_peq, MEL, 320, 1020, pulso)  # o dial lá dentro, pela janela
        d.ellipse((314, 1024, 326, 1036), fill=OLHO_MAGICO)
        lx, ly = self.lamp_t
        if acesa:
            _brilhar(img, self.g_chama, (255, 200, 120), lx, ly, 0.5)
            d.ellipse((lx - 12, ly - 12, lx + 12, ly + 14), fill=(255, 236, 170), outline=(80, 60, 40), width=2)
            self._mariposa(d, lx + math.sin(t * 3.4) * 40, ly + math.cos(t * 2.7) * 30, t, 0.7)
        else:
            d.ellipse((lx - 12, ly - 12, lx + 12, ly + 14), fill=(60, 64, 70), outline=(30, 30, 30), width=2)
        a = math.sin(t * 1.1) * 0.08  # balde do poço balançando na corda
        bx, by = 850 + math.sin(a) * 120, 1258 + math.cos(a) * 110
        d.line((850, 1258, bx, by), fill=(200, 190, 160), width=4)
        d.polygon([(bx - 30, by), (bx + 30, by), (bx + 24, by + 54), (bx - 24, by + 54)], fill=(150, 156, 164), outline=CONTORNO)
        d.arc((bx - 30, by - 22, bx + 30, by + 20), 180, 360, fill=CONTORNO, width=3)
        (ax, ay), (bx2, by2) = self.varal  # roupa no varal, mexendo com o vento
        pts = [(ax + (bx2 - ax) * k / 10, ay + (by2 - ay) * k / 10 + math.sin(k / 10 * math.pi) * 40) for k in range(11)]
        d.line(pts, fill=(170, 170, 170), width=3)
        for k, (f, larg, alt, cor) in enumerate(((0.2, 120, 150, (150, 50, 40)), (0.5, 90, 110, (226, 222, 206)),
                                                 (0.78, 80, 210, (60, 80, 120)))):
            px, py = pts[int(f * 10)]
            vento = math.sin(t * 1.6 + k * 1.3) * 26 + math.sin(t * 4.1 + k) * 6
            d.polygon([(px - larg / 2, py), (px + larg / 2, py), (px + larg / 2 + vento, py + alt),
                       (px - larg / 2 + vento * 0.8, py + alt)], fill=_tom(cor, 0.55), outline=CONTORNO)
            if k == 0:  # camisa de flanela: xadrez
                for j in range(1, 4):
                    d.line((px - larg / 2 + vento * j / 4, py + alt * j / 4, px + larg / 2 + vento * j / 4, py + alt * j / 4),
                           fill=_tom(cor, 0.35), width=6)
            d.line((px - 12, py - 6, px - 12, py + 10), fill=(200, 180, 120), width=5)  # pregador
        self._vaga(img, t, self.vagalumes_t, 60, 960, 1300, 500)
        self._neblina(img, t, 1120, 3, (150, 166, 186), 46)
        return img

    # ------------------------------------------------ CURRAL (o gado preso, o paiol)
    def _prep_curral(self):
        ceu, self.estrelas_c = self._ceu(W, 1000, (230, 230), 81)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 900), (260, 860), (520, 890), (760, 850), (W, 880), (W, 1000), (0, 1000)], fill=(14, 26, 34))
        for yy in range(930, 1160):
            f = (yy - 930) / 230
            d.line((0, yy, W, yy), fill=(int(12 + 10 * f), int(28 + 16 * f), int(24 + 8 * f)))
        d.line((700, 952, W, 990), fill=(84, 62, 48), width=8)  # estrada lá longe
        d.rectangle((858, 944, 902, 966), outline=(150, 150, 140), width=3)  # a porteira, pequenininha
        # paiol à esquerda, porta entreaberta com o milho
        d.rectangle((0, 640, 320, 1120), fill=MADEIRA, outline=CONTORNO, width=6)
        for xx in range(20, 320, 38):
            d.line((xx, 650, xx, 1116), fill=MADEIRA_ESC, width=4)
        _tex(img, (0, 640, 320, 1120), 0.18, 82, 1, 10)
        d.polygon([(-40, 660), (380, 660), (270, 520), (40, 520)], fill=(96, 92, 86), outline=CONTORNO)
        for k in range(6):
            d.line((40 + k * 44, 522, -40 + k * 76, 658), fill=(70, 68, 64), width=4)
        d.rectangle((110, 820, 230, 1120), fill=(20, 14, 10), outline=CONTORNO, width=5)
        d.polygon([(230, 820), (290, 840), (290, 1110), (230, 1120)], fill=MADEIRA_ESC, outline=CONTORNO)
        for k in range(9):
            ex, ey = 124 + (k % 4) * 26, 1100 - (k // 4) * 20
            d.ellipse((ex, ey - 8, ex + 34, ey + 8), fill=(220, 170, 50), outline=(90, 60, 20))
        # chão de lama com poças que refletem a lua
        d.rectangle((0, 1160, W, H), fill=(58, 44, 34))
        _tex(img, (0, 1160, W, H), 0.2, 83, 3, 2)
        for px, py, pr in ((200, 1620, 120), (760, 1700, 160), (980, 1560, 70)):
            d.ellipse((px - pr, py - pr * 0.25, px + pr, py + pr * 0.25), fill=(96, 112, 140))
        # corpos do gado atrás da cerca (as cabeças vêm em desenhar)
        self.gado = [(250, 1070, (120, 76, 48), False), (560, 1046, (220, 214, 204), True), (870, 1080, (70, 62, 58), False)]
        for gx, gy, cor, malhada in self.gado:
            d.ellipse((gx - 210, gy + 50, gx + 210, gy + 330), fill=_tom(cor, 0.8), outline=CONTORNO, width=5)
            if malhada:
                for mx_, my_, mr in ((-90, 150, 50), (60, 230, 60), (120, 120, 36)):
                    d.ellipse((gx + mx_ - mr, gy + my_ - mr * 0.7, gx + mx_ + mr, gy + my_ + mr * 0.7), fill=(40, 34, 30))
        for x0 in (40, 500, 970):  # cerca do curral (na frente)
            d.rectangle((x0, 1060, x0 + 70, 1720), fill=MADEIRA_ESC, outline=CONTORNO, width=6)
        for yy in (1180, 1310, 1440):
            d.rectangle((0, yy, W, yy + 56), fill=MADEIRA, outline=CONTORNO, width=6)
            _tex(img, (0, yy, W, yy + 56), 0.2, 84 + yy, 14, 1)
        d.polygon([(560, 1580), (1000, 1580), (970, 1680), (590, 1680)], fill=MADEIRA_ESC, outline=CONTORNO)  # cocho
        d.rectangle((580, 1572, 980, 1594), fill=MADEIRA, outline=CONTORNO, width=4)
        f_s = fonte("black", 46)
        d.text((780 - d.textlength("SAL", font=f_s) / 2, 1606), "SAL", font=f_s, fill=(226, 222, 206))
        luz = _luz([(230, 230, 1300, 1500, (0.45, 0.55, 0.8), 0.6, 1.0),
                    (1300, 1100, 700, 800, (1.0, 0.62, 0.3), 0.45, 1.3)], (0.27, 0.3, 0.44))
        base = _iluminar(img, luz)
        base.paste(img, (0, 0), self._ceu_cru(img, 860))
        self.base_curral = base
        self.vagalumes_c = np.random.default_rng(85).uniform(0, 1, (8, 4))

    def plano_curral(self, t, lt, beat, estado):
        img = self.base_curral.copy()
        d = ImageDraw.Draw(img)
        self._estrelas(d, t, self.estrelas_c)
        ch = estado.get("chocalho", 0)
        if ch == 1:
            avan = min(1.0, lt / max(1.0, estado.get("dur_beat", 4))) if beat.get("chocalho") == 1 else 1.0
            self._lampiao_longe(img, d, 1040 - 150 * avan + math.sin(t * 2.4) * 5, 978 - 20 * avan, 0.9)
        elif ch == 2:
            self._lampiao_longe(img, d, 880 + math.sin(t * 0.9) * 2, 952, 1.0)
        self._neblina(img, t, 980, 3, (140, 156, 180), 50)
        for k, (gx, gy, cor, malhada) in enumerate(self.gado):
            vira = 0.0
            if ch:  # o gado vira a cabeça para a estrada, um depois do outro
                vira = (1.0 if k else -0.4) * (_ease((lt - 0.5 * k) / 0.8) if beat.get("chocalho") else 1.0)
            _cabeca_vaca(img, d, gx, gy + math.sin(t * 0.9 + k * 2) * 6, 1.0, _tom(cor, 0.6), t, k, vira, malhada)
        self._vaga(img, t, self.vagalumes_c, 300, 700, 900, 200)
        return img

    # ------------------------------------------------ ESTRADA (a estrada de terra até a porteira)
    def _prep_estrada(self):
        ceu, self.estrelas_e = self._ceu(W, 1020, (300, 300), 91)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 930), (240, 900), (480, 940), (760, 890), (W, 930), (W, 1010), (0, 1010)], fill=(14, 26, 34))
        for yy in range(1000, H):
            f = (yy - 1000) / (H - 1000)
            d.line((0, yy, W, yy), fill=(int(14 + 12 * f), int(30 + 22 * f), int(24 + 10 * f)))
        _tex(img, (0, 1000, W, H), 0.18, 92, 6, 2)
        r = random.Random(93)
        for _ in range(420):
            x, y = r.uniform(0, W), r.uniform(1010, H)
            hh = 4 + (y - 1000) / 920 * 34
            d.line((x, y, x + r.uniform(-5, 5), y - hh), fill=(30, 60, 40), width=2)
        d.polygon([(526, 1000), (554, 1000), (1060, H), (20, H)], fill=(96, 70, 52))
        _tex(img, (20, 1000, 1060, H), 0.15, 94, 2, 4)
        d.polygon([(537, 1000), (543, 1000), (610, H), (470, H)], fill=(52, 70, 44))  # capim do meio
        d.line((532, 1000, 220, H), fill=(76, 54, 40), width=12)
        d.line((548, 1000, 860, H), fill=(76, 54, 40), width=12)
        for k in range(16):  # pedregulho
            y = 1040 + k * k * 3.4
            x = 540 + r.uniform(-1, 1) * (y - 1000) * 0.5
            d.ellipse((x - 4 - k, y - 2 - k * 0.4, x + 4 + k, y + 2 + k * 0.4), fill=(130, 110, 90))
        for cx, cy, s in ((170, 1180, 0.8), (900, 1110, 0.45), (990, 1400, 1.2)):  # cupinzeiros
            d.polygon([(cx - 70 * s, cy), (cx - 40 * s, cy - 100 * s), (cx + 10 * s, cy - 130 * s), (cx + 60 * s, cy - 60 * s),
                       (cx + 80 * s, cy)], fill=(110, 76, 50), outline=CONTORNO)
            d.ellipse((cx - 80 * s, cy - 14 * s, cx + 80 * s, cy + 14 * s), fill=(90, 62, 42))
        for lado in (-1, 1):  # fileira de eucaliptos sumindo no horizonte
            for k in range(6):
                f = k / 5
                x = 540 + lado * (120 + 420 * (1 - f) ** 1.4)
                base = 1000 + 120 * (1 - f)
                alt = 160 + 360 * (1 - f)
                lg = 6 + 18 * (1 - f)
                d.rectangle((x - lg / 2, base - alt, x + lg / 2, base), fill=(14, 18, 20))
                for _ in range(4):
                    cx, cy = x + r.uniform(-40, 40) * (1.2 - f), base - alt + r.uniform(-30, 80) * (1.2 - f)
                    rr = 36 + 50 * (1 - f)
                    d.ellipse((cx - rr, cy - rr * 0.7, cx + rr, cy + rr * 0.7), fill=(10, 16, 16))
        d.rectangle((522, 984, 558, 1000), outline=(170, 166, 156), width=2)  # a porteira lá no fim
        d.line((516, 976, 564, 976), fill=(120, 90, 60), width=3)
        # árvore seca à esquerda, onde a coruja pousa
        d.polygon([(40, H), (130, H), (110, 700), (70, 700)], fill=(30, 28, 26), outline=CONTORNO)
        d.line((100, 760, 300, 700), fill=(30, 28, 26), width=18)
        d.line((90, 860, -20, 780), fill=(30, 28, 26), width=14)
        d.line((210, 730, 250, 640), fill=(30, 28, 26), width=8)
        luz = _luz([(300, 300, 1300, 1700, (0.45, 0.55, 0.8), 0.55, 1.0)], (0.3, 0.34, 0.48))
        base = _iluminar(img, luz)
        base.paste(img, (0, 0), self._ceu_cru(img, 990))
        self.base_estrada = base

    def plano_estrada(self, t, lt, beat, estado):
        img = self.base_estrada.copy()
        d = ImageDraw.Draw(img)
        self._estrelas(d, t, self.estrelas_e)
        if estado.get("chocalho", 0):
            self._lampiao_longe(img, d, 548 + math.sin(t * 2.4) * 3, 990, 0.85)
        self._neblina(img, t, 960, 3, (150, 166, 190), 56, 18)
        # mourões da cerca dos dois lados (correm para trás quando ele anda)
        off = t * 0.32 if beat.get("bob_hz", 0) >= 1.0 else 0.15 + math.sin(t * 0.4) * 0.02
        postes = sorted((((k + off) / 9) % 1) for k in range(9))
        for lado in (-1, 1):
            topo = []
            for f in postes:
                p = f ** 2.3
                y = 1000 + (H + 260 - 1000) * p
                x = 540 + lado * (40 + 700 * p)
                h_ = 12 + 330 * p
                lg = 3 + 30 * p
                d.rectangle((x - lg / 2, y - h_, x + lg / 2, y), fill=(52, 42, 36), outline=CONTORNO)
                topo.append((x, y, h_))
            for fio in (0.45, 0.8):
                d.line([(x, y - h_ * fio) for x, y, h_ in topo], fill=(110, 110, 112), width=2)
        # coruja no galho seco: vira a cabeça para a estrada e pisca
        ox, oy = 250, 690
        d.ellipse((ox - 44, oy - 20, ox + 44, oy + 90), fill=(96, 84, 70), outline=CONTORNO, width=4)
        vira = 14 * (1 if math.sin(t * 0.55) > 0 else -1)
        d.ellipse((ox - 46 + vira, oy - 76, ox + 46 + vira, oy + 6), fill=(110, 96, 80), outline=CONTORNO, width=4)
        d.polygon([(ox - 40 + vira, oy - 66), (ox - 30 + vira, oy - 96), (ox - 18 + vira, oy - 70)], fill=(96, 84, 70))
        d.polygon([(ox + 40 + vira, oy - 66), (ox + 30 + vira, oy - 96), (ox + 18 + vira, oy - 70)], fill=(96, 84, 70))
        d.ellipse((ox - 36 + vira, oy - 62, ox + 36 + vira, oy - 4), fill=(170, 150, 120))
        pisca = (t % 4.3) < 0.15
        for lado in (-1, 1):
            ex, ey = ox + lado * 17 + vira * 1.2, oy - 36
            if pisca:
                d.line((ex - 12, ey, ex + 12, ey), fill=CONTORNO, width=4)
            else:
                d.ellipse((ex - 13, ey - 13, ex + 13, ey + 13), fill=(240, 200, 60), outline=CONTORNO, width=3)
                d.ellipse((ex - 6 + vira * 0.3, ey - 6, ex + 6 + vira * 0.3, ey + 6), fill=CONTORNO)
        d.polygon([(ox - 6 + vira, oy - 20), (ox + 6 + vira, oy - 20), (ox + vira, oy - 6)], fill=(60, 50, 30))
        return img

    # ------------------------------------------------ ESTEIO (a mão agarrada no esteio da varanda)
    def _prep_esteio(self):
        ceu, self.estrelas_s = self._ceu(W, 1000, (900, 300), 61)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        img.paste(ceu, (0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 900), (260, 860), (560, 900), (820, 850), (W, 880), (W, 1000), (0, 1000)], fill=(14, 26, 34))
        for yy in range(950, 1460):
            f = (yy - 950) / 510
            d.line((0, yy, W, yy), fill=(int(12 + 14 * f), int(28 + 22 * f), int(24 + 10 * f)))
        _tex(img, (0, 950, W, 1460), 0.18, 62, 6, 2)
        d.polygon([(640, 1460), (800, 1460), (716, 992), (708, 992)], fill=(84, 62, 48))
        for lado in (-1, 1):
            d.line((712 + lado * 20, 996, 712 + lado * 360, 1300), fill=(80, 80, 82), width=2)
        d.rectangle((684, 968, 740, 996), outline=(196, 190, 178), width=3)  # a porteira a 200 m
        d.line((684, 996, 740, 970), fill=(196, 190, 178), width=3)
        d.rectangle((0, 1440, W, 1560), fill=ANIL, outline=CONTORNO, width=6)  # mureta anil e piso
        d.rectangle((0, 1440, W, 1458), fill=CAL)
        d.polygon([(0, 1560), (W, 1560), (W, H), (0, H)], fill=VERMELHAO)
        for k in range(-6, 7):
            d.line((540 + k * 100, 1560, 540 + k * 280, H), fill=_tom(VERMELHAO, 0.8), width=3)
        _tex(img, (0, 1440, W, H), 0.09, 63, 3, 2)
        d.rectangle((0, 0, W, 100), fill=(46, 30, 20))  # beiral
        d.rectangle((0, 90, W, 128), fill=MADEIRA_ESC, outline=CONTORNO, width=6)
        for xx in range(0, W + 60, 60):
            d.chord((xx - 30, 110, xx + 30, 170), 0, 180, fill=(150, 66, 40), outline=CONTORNO, width=3)
        # o esteio, de perto: veios, nós, a corda da rede e o "B·87" riscado a canivete
        d.rectangle((370, 0, 580, H), fill=MADEIRA, outline=CONTORNO, width=8)
        _tex(img, (374, 0, 576, H), 0.22, 64, 1, 14)
        for yy, rr in ((360, 18), (1240, 24), (1620, 14)):
            d.ellipse((440 - rr, yy - rr * 1.6, 440 + rr, yy + rr * 1.6), fill=MADEIRA_ESC, outline=CONTORNO, width=3)
        for k in range(4):
            d.line((372, 520 + k * 22, 578, 548 + k * 22), fill=(196, 182, 150), width=12)
            d.line((372, 520 + k * 22, 578, 548 + k * 22), fill=(150, 136, 110), width=3)
        d.text((410, 1320), "B·87", font=fonte("black", 44), fill=_tom(MADEIRA_ESC, 0.8))
        d.ellipse((546, 820, 560, 834), fill=(120, 70, 40))  # prego enferrujado
        fontes = [(900, 300, 1100, 1300, (0.45, 0.55, 0.8), 0.5, 1.0)]
        on = _iluminar(img, _luz(fontes + [(900, -100, 1000, 1300, (1.0, 0.72, 0.4), 0.9, 1.2)], (0.34, 0.38, 0.52)))
        off = _iluminar(img, _luz(fontes, (0.27, 0.3, 0.44)))
        m = self._ceu_cru(img, 960)
        mm = Image.new("L", (W, H), 255)
        ImageDraw.Draw(mm).rectangle((370, 0, 580, H), fill=0)
        ImageDraw.Draw(mm).rectangle((0, 0, W, 130), fill=0)
        m = Image.composite(m, Image.new("L", (W, H), 0), mm)
        on.paste(img, (0, 0), m)
        off.paste(img, (0, 0), m)
        self.base_esteio = {True: on, False: off}
        self.vagalumes_s = np.random.default_rng(65).uniform(0, 1, (10, 4))

    def plano_esteio(self, t, lt, beat, estado):
        acesa = estado.get("luz_varanda", True)
        img = self.base_esteio[acesa].copy()
        d = ImageDraw.Draw(img)
        self._estrelas(d, t, self.estrelas_s)
        self._neblina(img, t, 980, 4, (150, 170, 190), 56)
        ch = estado.get("chocalho", 0)
        if ch == 1:
            self._lampiao_longe(img, d, 716 + math.sin(t * 2.4) * 4, 958, 0.9)
        elif ch == 2:
            self._lampiao_longe(img, d, 700 + math.sin(t * 0.9) * 2, 990, 1.0)
        self._vaga(img, t, self.vagalumes_s, 0, W, 1040, 380)
        bal = math.sin(t * 0.8) * 20  # a rede amarrada no esteio, balançando
        cores = ((200, 60, 50), (240, 190, 60), (60, 120, 160), (230, 230, 220))
        for k in range(5):
            y0 = 530 + k * 18
            d.line([(372, 536), (220, y0 + 90 + bal * 0.3 + k * 6), (-20, y0 + 230 + bal + k * 10)], fill=_tom(cores[k % 4], 0.42), width=20)
        d.line([(372, 536), (220, 620 + bal * 0.3), (-20, 760 + bal)], fill=CONTORNO, width=3)
        for k in range(8):  # franja
            x = 330 - k * 46
            y = 536 + (372 - x) / 392 * (310 + bal) + 70
            d.line((x, y, x + math.sin(t * 1.3 + k) * 6, y + 50), fill=(150, 144, 126), width=4)
        if acesa:
            self._mariposa(d, 860 + math.sin(t * 3.1) * 120, 260 + math.cos(t * 2.3) * 90, t, 1.1)
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        _punho(img, 610, 1040, 1.0, (W + 220, H + 160), tensao=tens + 0.5, t=t)
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
