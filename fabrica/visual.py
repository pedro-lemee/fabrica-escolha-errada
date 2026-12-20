"""Peças visuais comuns a todas as séries: fontes, cores da marca, HUD, legenda e cartão de voto."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 30

# Identidade fixa do canal (não muda entre séries)
PRETO = (14, 15, 20)
BRANCO = (245, 245, 245)
AMBAR = (255, 182, 39)
TEAL = (46, 196, 182)
VERMELHO = (232, 72, 85)
CINZA = (190, 192, 204)


def _fonte(candidatos, tamanho):
    for c in candidatos:
        if os.path.exists(c):
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default(tamanho)


_PASTA_FONTES = os.path.join(os.path.dirname(__file__), "..", "fontes")
INTER_BLACK = [os.path.join(_PASTA_FONTES, "InterDisplay-Black.otf"),
               "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"]
INTER_XB = [os.path.join(_PASTA_FONTES, "Inter-ExtraBold.otf"),
            "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"]
ANTON = [os.path.join(_PASTA_FONTES, "Anton-Regular.ttf"),
         "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"]

_cache = {}


def fonte(nome, tam):
    chave = (nome, tam)
    if chave not in _cache:
        _cache[chave] = _fonte({"black": INTER_BLACK, "xb": INTER_XB, "anton": ANTON}[nome], tam)
    return _cache[chave]


def brilho(raio, cor, intensidade=1.0):
    """Sprite RGBA de brilho radial (postes, LED, telas)."""
    tam = raio * 2
    y, x = np.mgrid[0:tam, 0:tam]
    d = np.sqrt((x - raio) ** 2 + (y - raio) ** 2) / raio
    a = np.clip(1 - d, 0, 1) ** 2.2 * 255 * intensidade
    img = np.zeros((tam, tam, 4), dtype=np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = cor
    img[..., 3] = a.astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def gradiente_vertical(w, h, topo, base):
    t = np.linspace(0, 1, h)[:, None]
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(3):
        arr[..., i] = topo[i] + (base[i] - topo[i]) * t
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def pilula(d, caixa, cor, raio=None):
    x0, y0, x1, y1 = caixa
    d.rounded_rectangle(caixa, radius=raio or (y1 - y0) // 2, fill=cor)


def hud(img, serie, parte, relogio, bpm, t):
    """Selos do topo: nome da série + PARTE N à esquerda; relógio e batimentos à direita."""
    d = ImageDraw.Draw(img)
    f_serie = fonte("xb", 30)
    f_parte = fonte("anton", 44)
    # série
    d.text((48, 70), serie.upper(), font=f_serie, fill=CINZA)
    txt = f"PARTE {parte}"
    wp = d.textlength(txt, font=f_parte)
    pilula(d, (44, 112, 44 + wp + 40, 176), AMBAR, raio=14)
    d.text((64, 116), txt, font=f_parte, fill=PRETO)
    # relógio
    f_rel = fonte("black", 46)
    wr = d.textlength(relogio, font=f_rel)
    x1 = W - 44
    pilula(d, (x1 - wr - 70, 64, x1, 126), (20, 34, 40), raio=14)
    d.ellipse((x1 - wr - 54, 86, x1 - wr - 36, 104), fill=TEAL if int(t * 2) % 2 == 0 else (20, 80, 74))
    d.text((x1 - wr - 24, 66), relogio, font=f_rel, fill=TEAL)
    # batimentos: coração pulsando no ritmo do bpm
    fase = (t * bpm / 60.0) % 1.0
    pulso = 1.0 + 0.25 * math.exp(-fase * 9)
    f_bpm = fonte("black", 40)
    rot = f"{int(bpm)} bpm"
    wb = d.textlength(rot, font=f_bpm)
    cx, cy = x1 - wb - 46, 168
    r = 15 * pulso
    cor = VERMELHO if bpm >= 120 else (240, 120, 120)
    d.ellipse((cx - r * 1.05, cy - r * 0.9, cx, cy + r * 0.2), fill=cor)
    d.ellipse((cx, cy - r * 0.9, cx + r * 1.05, cy + r * 0.2), fill=cor)
    d.polygon([(cx - r * 1.02, cy - r * 0.2), (cx + r * 1.02, cy - r * 0.2), (cx, cy + r * 1.15)], fill=cor)
    d.text((x1 - wb, 146), rot, font=f_bpm, fill=cor)


def _quebrar(d, palavras, fnt, largura):
    linhas, atual = [], []
    for p in palavras:
        teste = " ".join(atual + [p])
        if atual and d.textlength(teste, font=fnt) > largura:
            linhas.append(atual)
            atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(atual)
    return linhas


def legenda(img, texto, destaque, y_centro, lt, cor_base=BRANCO, tam=68):
    """Legenda com palavras-chave em âmbar e entrada com leve 'pop'."""
    d = ImageDraw.Draw(img)
    fnt = fonte("black", tam)
    palavras = texto.split()
    linhas = _quebrar(d, palavras, fnt, 900)
    if len(linhas) > 3:
        fnt = fonte("black", int(tam * 0.82))
        linhas = _quebrar(d, palavras, fnt, 920)
    alt = fnt.size * 1.18
    total = alt * len(linhas)
    y = y_centro - total / 2 + (1 - min(1, lt / 0.12)) * 18  # pop de entrada
    marcas = {w.strip(".,!?…").lower() for w in destaque}
    for linha in linhas:
        larg = d.textlength(" ".join(linha), font=fnt)
        x = (W - larg) / 2
        for p in linha:
            cor = AMBAR if p.strip(".,!?…").lower() in marcas else cor_base
            d.text((x, y), p, font=fnt, fill=cor, stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textlength(p + " ", font=fnt)
        y += alt


def cartao_voto(img, escolha, lt, parte_seguinte):
    """Tela final: pergunta, duas opções de uma palavra com o risco embaixo e barra de tempo."""
    sombra = Image.new("RGBA", img.size, (8, 9, 14, 215))
    img.paste(sombra, (0, 0), sombra)
    d = ImageDraw.Draw(img)
    entra = min(1.0, lt / 0.35)
    f_q = fonte("anton", 112)
    q = escolha["pergunta"]
    wq = d.textlength(q, font=f_q)
    d.text(((W - wq) / 2, 470 - (1 - entra) * 40), q, font=f_q, fill=BRANCO)
    f_c = fonte("black", 44)
    c = "COMENTA UMA PALAVRA ↓"
    wc = d.textlength(c, font=f_c)
    d.text(((W - wc) / 2, 620), c, font=f_c, fill=AMBAR)
    f_w = fonte("anton", 120)
    f_r = fonte("xb", 42)
    for i, (k, cor) in enumerate((("a", AMBAR), ("b", TEAL))):
        op = escolha[k]
        y0 = 740 + i * 330
        atraso = max(0.0, min(1.0, (lt - 0.15 * (i + 1)) / 0.3))
        dx = (1 - atraso) * (300 if i == 0 else -300)
        d.rounded_rectangle((100 + dx, y0, W - 100 + dx, y0 + 270), radius=36, outline=cor, width=10, fill=(20, 22, 30))
        ww = d.textlength(op["palavra"], font=f_w)
        d.text(((W - ww) / 2 + dx, y0 + 18), op["palavra"], font=f_w, fill=cor)
        wr = d.textlength(op["risco"], font=f_r)
        d.text(((W - wr) / 2 + dx, y0 + 186), op["risco"], font=f_r, fill=CINZA)
    # barra de tempo
    total = escolha.get("segundos", 9)
    resto = max(0.0, 1 - lt / total)
    d.rounded_rectangle((120, 1430, W - 120, 1462), radius=16, fill=(40, 42, 52))
    cor_b = AMBAR if resto > 0.3 else VERMELHO
    d.rounded_rectangle((120, 1430, 120 + (W - 240) * resto, 1462), radius=16, fill=cor_b)
    f_f = fonte("xb", 46)
    rod = f"A mais votada decide a PARTE {parte_seguinte}"
    wf = d.textlength(rod, font=f_f)
    d.text(((W - wf) / 2, 1500), rod, font=f_f, fill=BRANCO)


def tela_celular(img, caixa, app, titulo, corpo, lt, digitar=True):
    """Celular com cabeçalho do app e notificação que aparece digitando."""
    x0, y0, x1, y1 = caixa
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0 - 14, y0 - 14, x1 + 14, y1 + 14), radius=70, fill=(10, 10, 12), outline=(60, 62, 70), width=4)
    d.rounded_rectangle(caixa, radius=58, fill=(22, 26, 34))
    d.rounded_rectangle((x0 + (x1 - x0) / 2 - 70, y0 + 18, x0 + (x1 - x0) / 2 + 70, y0 + 46), radius=14, fill=(8, 8, 10))
    f_app = fonte("xb", 38)
    d.text((x0 + 48, y0 + 90), app, font=f_app, fill=BRANCO)
    d.text((x0 + 48, y0 + 140), "agora", font=fonte("xb", 28), fill=CINZA)
    # cartão de notificação
    cy0 = y0 + 230
    aparece = min(1.0, lt / 0.25)
    d.rounded_rectangle((x0 + 32, cy0 + (1 - aparece) * 60, x1 - 32, cy0 + 470), radius=34, fill=(36, 42, 54))
    f_t = fonte("black", 46)
    d.text((x0 + 70, cy0 + 40), titulo, font=f_t, fill=AMBAR)
    f_b = fonte("xb", 44)
    n = len(corpo) if not digitar else int(min(len(corpo), max(0.0, lt - 0.3) * 38))
    linhas = _quebrar(d, corpo[:n].split(), f_b, (x1 - x0) - 150)
    yy = cy0 + 120
    for ln in linhas[:6]:
        d.text((x0 + 70, yy), " ".join(ln), font=f_b, fill=BRANCO)
        yy += 60


def maos_segurando(d, cx, cy, escala=1.0, pele=(176, 120, 86)):
    """Duas mãos chapadas segurando algo pela base (celular ou nada)."""
    s = escala
    contorno = (17, 17, 17)
    for lado in (-1, 1):
        x = cx + lado * 250 * s
        d.rounded_rectangle((x - 95 * s, cy - 40 * s, x + 95 * s, cy + 260 * s), radius=int(70 * s), fill=pele, outline=contorno, width=int(8 * s))
        for k in range(3):
            fy = cy - 30 * s + k * 52 * s
            fx0 = x - lado * 95 * s
            d.rounded_rectangle((min(fx0, fx0 - lado * 70 * s), fy, max(fx0, fx0 - lado * 70 * s), fy + 46 * s), radius=int(22 * s), fill=pele, outline=contorno, width=int(7 * s))
