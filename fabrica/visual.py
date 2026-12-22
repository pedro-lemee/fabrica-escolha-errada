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


def hud(img, serie, parte, relogio, bpm, t, medidor=None):
    """Selos do topo: nome da série + PARTE N à esquerda; relógio (ou medidor da série) e batimentos à direita.
    medidor: (texto, perigo, parado). Borda teal; vermelha e piscando quando trava ou entra no perigo."""
    d = ImageDraw.Draw(img)
    f_serie = fonte("xb", 30)
    f_parte = fonte("anton", 44)
    # série
    d.text((48, 70), serie.upper(), font=f_serie, fill=CINZA)
    txt = f"PARTE {parte}"
    wp = d.textlength(txt, font=f_parte)
    pilula(d, (44, 112, 44 + wp + 40, 176), AMBAR, raio=14)
    d.text((64, 116), txt, font=f_parte, fill=PRETO)
    x1 = W - 44
    if medidor:
        texto, perigo, parado = medidor
        f_m = fonte("black", 40)
        wm = d.textlength(texto, font=f_m)
        alerta = perigo or parado
        cor_m = VERMELHO if alerta else TEAL
        piscando = alerta and int(t * 3) % 2 == 0
        d.rounded_rectangle((x1 - wm - 44, 62, x1, 128), radius=16, fill=(40, 14, 18) if alerta else (20, 34, 40),
                            outline=cor_m if not piscando else BRANCO, width=5)
        d.text((x1 - wm - 22, 70), texto, font=f_m, fill=cor_m)
    else:
        # relógio
        f_rel = fonte("black", 46)
        wr = d.textlength(relogio, font=f_rel)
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


ROSA = (255, 128, 178)  # fala de personagem (o narrador fica em branco)


def legenda(img, texto, destaque, y_centro, lt, cor_base=BRANCO, tam=68, prog=None, etiqueta=None):
    """Legenda com palavras-chave em âmbar. Com prog (0..1 da fala), as palavras entram no ritmo da voz,
    cada uma com um pequeno salto; as que ainda não foram ditas ficam apagadas."""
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
    if etiqueta:  # pílula com o nome de quem fala, na cor do personagem (entende quem assiste sem som)
        f_e = fonte("xb", 32)
        we = d.textlength(etiqueta, font=f_e)
        ye = y - 66
        d.rounded_rectangle(((W - we) / 2 - 22, ye, (W + we) / 2 + 22, ye + 50), radius=25, fill=cor_base,
                            outline=(0, 0, 0), width=4)
        d.text(((W - we) / 2, ye + 6), etiqueta, font=f_e, fill=PRETO)
    # peso de cada palavra pelo número de letras: a palavra k começa em inicio[k] (fração da fala)
    pesos = [len(p) + 2 for p in palavras]
    acum = np.cumsum([0] + pesos) / sum(pesos)
    k = 0
    for linha in linhas:
        larg = d.textlength(" ".join(linha), font=fnt)
        x = (W - larg) / 2
        for p in linha:
            cor = AMBAR if p.strip(".,!?…").lower() in marcas else cor_base
            wp = d.textlength(p, font=fnt)
            if prog is None:
                d.text((x, y), p, font=fnt, fill=cor, stroke_width=9, stroke_fill=(0, 0, 0))
            else:
                desde = (prog - acum[k]) / max(1e-3, acum[k + 1] - acum[k])  # <0: ainda não dita
                if desde < 0:
                    apagada = tuple(int(c * 0.42) for c in cor)
                    d.text((x, y), p, font=fnt, fill=apagada, stroke_width=9, stroke_fill=(0, 0, 0))
                else:
                    salto = max(0.0, 1 - desde * 2.5) if desde < 0.4 else 0.0
                    if salto > 0.05:
                        f2 = fonte("black", int(fnt.size * (1 + 0.10 * salto)))
                        w2 = d.textlength(p, font=f2)
                        d.text((x - (w2 - wp) / 2, y - (f2.size - fnt.size) * 0.7), p, font=f2, fill=cor,
                               stroke_width=10, stroke_fill=(0, 0, 0))
                    else:
                        d.text((x, y), p, font=fnt, fill=cor, stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textlength(p + " ", font=fnt)
            k += 1
        y += alt


# ------------------------------------------------------------------ acabamento de câmera
class Acabamento:
    """Passo final de cada quadro: lente levemente olho-de-peixe (POV), poeira no ar, grão de filme
    animado e aberração cromática nos sustos. Pré-calcula tudo que é pesado."""

    def __init__(self, curvatura=0.07, grao=7.0, poeira=28, seed=5):
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        nx, ny = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
        r2 = (nx * 0.56) ** 2 + ny ** 2 * 1.0  # a imagem é alta: curva mais no eixo vertical
        fator = 1 - curvatura * r2  # amostra mais perto do centro nas bordas = barril
        fator /= (1 - curvatura * 1.31)  # compensa para as bordas continuarem preenchidas
        sx = np.clip(W / 2 + nx * fator * W / 2, 0, W - 1).astype(np.int32)
        sy = np.clip(H / 2 + ny * fator * H / 2, 0, H - 1).astype(np.int32)
        self.idx = (sy * W + sx).ravel()
        rng = np.random.default_rng(seed)
        self.graos = [(rng.standard_normal((H // 2, W // 2)) * grao).astype(np.int16) for _ in range(6)]
        self.particulas = rng.uniform(0, 1, (poeira, 5))  # x, y, tamanho, velocidade, fase

    def aplicar(self, img, t, susto=0.0, cor_poeira=(255, 236, 200)):
        if len(self.particulas):
            camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(camada)
            for px, py, tam, vel, fase in self.particulas:
                x = (px * W + math.sin(t * 0.4 + fase * 9) * 40 + t * (6 + vel * 14)) % W
                y = (py * H - t * (10 + vel * 22) + math.cos(t * 0.3 + fase * 7) * 30) % H
                r = 1.5 + tam * 3.5
                a = int(40 + 70 * (0.5 + 0.5 * math.sin(t * (1 + vel) + fase * 20)))
                d.ellipse((x - r, y - r, x + r, y + r), fill=cor_poeira + (a,))
            img = img.copy()
            img.paste(camada, (0, 0), camada.filter(ImageFilter.GaussianBlur(1.2)))
        arr = np.asarray(img.convert("RGB"))
        arr = arr.reshape(-1, 3)[self.idx].reshape(H, W, 3)
        g = self.graos[int(t * 24) % len(self.graos)]
        g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)[:, :, None]
        out = np.clip(arr.astype(np.int16) + g, 0, 255).astype(np.uint8)
        if susto > 0.02:  # separa vermelho e azul por alguns pixels no impacto
            k = int(4 + 14 * susto)
            out[:, k:, 0] = out[:, :-k, 0]
            out[:, :-k, 2] = out[:, k:, 2]
        return Image.fromarray(out, "RGB")


# ------------------------------------------------------------------ personagens e mãos
def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def maos_pov(img, t, pose="abertas", pele=(176, 120, 86), manga=(46, 52, 70), tensao=0.0, y_base=None, bob=0.0):
    """Mãos do POV na parte de baixo da tela, com manga, sombra, unhas e tremor que cresce com a tensão.
    pose: 'abertas' (mãos erguidas, palmas para a frente) ou 'baixas' (só o começo das mãos, discretas)."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    contorno = (16, 12, 14, 255)
    esc = _tom(pele, 0.78) + (255,)
    cl = _tom(pele, 1.12) + (255,)
    pe = tuple(pele) + (255,)
    y0 = (y_base if y_base is not None else (1610 if pose == "abertas" else 1790))
    for lado in (-1, 1):
        tremor = math.sin(t * 31 + lado) * 3 * tensao + math.sin(t * 1.3 + lado) * 6
        cx = W / 2 + lado * 300 + tremor
        cy = y0 + math.sin(t * 1.1 + lado * 2) * 8 + tremor * 0.5 + bob
        # manga
        d.rounded_rectangle((cx - 150, cy + 210, cx + 150, cy + 520), radius=60, fill=tuple(manga) + (255,),
                            outline=contorno, width=8)
        d.rounded_rectangle((cx - 150, cy + 210, cx + 150, cy + 250), radius=20, fill=_tom(manga, 0.7) + (255,))
        # palma
        d.rounded_rectangle((cx - 118, cy - 20, cx + 118, cy + 240), radius=80, fill=pe, outline=contorno, width=8)
        d.rounded_rectangle((cx + lado * 20 - 70, cy + 40, cx + lado * 20 + 70, cy + 200), radius=60, fill=cl)
        # dedos (indicador ao mínimo), do lado de dentro para fora
        for k in range(4):
            fx = cx - lado * 78 + lado * k * 52
            comp = (150, 172, 160, 122)[k]
            topo = cy - comp + math.sin(t * 2 + k + lado) * 3
            d.rounded_rectangle((fx - 25, topo, fx + 25, cy + 40), radius=25, fill=pe, outline=contorno, width=7)
            d.rounded_rectangle((fx - 14, topo + 8, fx + 14, topo + 40), radius=12, fill=cl)  # unha
            d.line((fx - 14, topo + comp * 0.45, fx + 10, topo + comp * 0.45), fill=esc, width=4)  # dobra
        # polegar preso à lateral de dentro da palma, apontando para cima e para o centro
        x0p, y0p = cx - lado * 100, cy + 170
        x1p, y1p = cx - lado * 175, cy + 30 + math.sin(t * 1.7 + lado) * 4
        d.line((x0p, y0p, x1p, y1p), fill=contorno, width=72)
        d.ellipse((x1p - 36, y1p - 36, x1p + 36, y1p + 36), fill=contorno)
        d.line((x0p, y0p, x1p, y1p), fill=pe, width=56)
        d.ellipse((x1p - 28, y1p - 28, x1p + 28, y1p + 28), fill=pe)
        d.ellipse((x1p - 14 - lado * 4, y1p - 20, x1p + 14 - lado * 4, y1p + 6), fill=cl)  # unha
        d.ellipse((cx - 60, cy + 150, cx + 60, cy + 210), fill=esc)  # sombra no punho
    img.paste(camada, (0, 0), camada)


def personagem(img, cx, cy, esc, t, pele=(214, 160, 120), cabelo=(40, 28, 24), roupa=(120, 60, 140),
               falando=False, olhar=(0.0, 0.0), expressao="medo", cabelo_longo=False, piscar=True, sombra_rosto=0.0):
    """Busto chapado com rosto expressivo: olhos que piscam e seguem um ponto, sobrancelhas de medo ou
    raiva, boca que mexe quando fala. (cx, cy) é o centro do rosto; esc=1 dá um rosto de ~260 px."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    s = esc
    cont = (14, 10, 12, 255)
    lw = max(3, int(8 * s))
    pe, pe_esc = tuple(pele) + (255,), _tom(pele, 0.8) + (255,)
    cab = tuple(cabelo) + (255,)
    ro, ro_esc = tuple(roupa) + (255,), _tom(roupa, 0.75) + (255,)
    resp = math.sin(t * 2.2) * 4 * s
    if cabelo_longo:  # atrás de tudo: só aparece dos lados do pescoço, caindo nos ombros
        d.rounded_rectangle((cx - 150 * s, cy - 120 * s, cx + 150 * s, cy + 260 * s), radius=int(110 * s), fill=cab,
                            outline=cont, width=lw)
    # ombros e tronco
    d.rounded_rectangle((cx - 230 * s, cy + 150 * s + resp, cx + 230 * s, cy + 620 * s), radius=int(120 * s),
                        fill=ro, outline=cont, width=lw)
    d.polygon([(cx - 60 * s, cy + 150 * s + resp), (cx + 60 * s, cy + 150 * s + resp), (cx, cy + 250 * s)], fill=ro_esc)
    d.rectangle((cx - 45 * s, cy + 90 * s, cx + 45 * s, cy + 170 * s + resp), fill=pe_esc, outline=cont, width=lw)
    # cabeça
    d.ellipse((cx - 125 * s, cy - 150 * s, cx + 125 * s, cy + 140 * s), fill=pe, outline=cont, width=lw)
    d.ellipse((cx - 128 * s, cy - 10 * s, cx - 100 * s, cy + 40 * s), fill=pe, outline=cont, width=lw)  # orelha
    d.ellipse((cx + 100 * s, cy - 10 * s, cx + 128 * s, cy + 40 * s), fill=pe, outline=cont, width=lw)
    # franja / topo do cabelo
    d.chord((cx - 132 * s, cy - 165 * s, cx + 132 * s, cy + 40 * s), 180, 360, fill=cab, outline=cont, width=lw)
    d.polygon([(cx - 120 * s, cy - 60 * s), (cx - 40 * s, cy - 62 * s), (cx - 110 * s, cy - 10 * s)], fill=cab)
    # olhos
    pisca = piscar and (t % 3.7) < 0.12
    ox, oy = olhar
    for lado in (-1, 1):
        ex, ey = cx + lado * 52 * s, cy + 5 * s
        if pisca:
            d.line((ex - 30 * s, ey, ex + 30 * s, ey), fill=cont, width=lw)
        else:
            d.ellipse((ex - 32 * s, ey - 30 * s, ex + 32 * s, ey + 30 * s), fill=(250, 250, 245, 255), outline=cont, width=lw)
            px, py = ex + ox * 12 * s, ey + oy * 10 * s
            r = (9 if expressao == "medo" else 13) * s  # pupila pequena no medo
            d.ellipse((px - r, py - r, px + r, py + r), fill=cont)
        # sobrancelha
        # ponta de dentro (perto do nariz) alta = medo; baixa = raiva
        if expressao == "raiva":
            d.line((ex - 34 * s * lado, ey - 36 * s, ex + 30 * s * lado, ey - 54 * s), fill=cab, width=int(12 * s))
        else:
            d.line((ex - 34 * s * lado, ey - 60 * s, ex + 30 * s * lado, ey - 42 * s), fill=cab, width=int(12 * s))
    # nariz
    d.line((cx, cy + 30 * s, cx - 10 * s, cy + 62 * s, cx + 4 * s, cy + 64 * s), fill=_tom(pele, 0.6) + (255,), width=max(2, int(5 * s)))
    # boca
    abre = (0.5 + 0.5 * abs(math.sin(t * 13))) * (0.3 + 0.7 * abs(math.sin(t * 5.3))) if falando else 0.0
    my = cy + 98 * s
    if abre > 0.08:
        d.ellipse((cx - 34 * s, my - 10 * s, cx + 34 * s, my + (10 + 34 * abre) * s), fill=(70, 20, 30, 255), outline=cont, width=lw)
    elif expressao == "sorriso":
        d.arc((cx - 46 * s, my - 34 * s, cx + 46 * s, my + 16 * s), 20, 160, fill=cont, width=lw)
    else:
        d.arc((cx - 34 * s, my - 2 * s, cx + 34 * s, my + 30 * s), 200, 340, fill=cont, width=lw)
    if sombra_rosto > 0:  # rosto na penumbra (luz por trás)
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).ellipse((cx - 125 * s, cy - 150 * s, cx + 125 * s, cy + 140 * s), fill=int(200 * sombra_rosto))
        escuro = Image.new("RGBA", img.size, (6, 6, 12, 255))
        camada.paste(escuro, (0, 0), Image.composite(m, Image.new("L", img.size, 0), camada.split()[3]))
    img.paste(camada, (0, 0), camada)


def cartela_fim(img, lt, t=0.0):
    """Tela final da última parte de uma série (sem voto): FIM e a chamada para a próxima história."""
    sombra = Image.new("RGBA", img.size, (8, 9, 14, 215))
    img.paste(sombra, (0, 0), sombra)
    g = brilho(420, AMBAR, 0.25).resize((1000, 600))
    img.paste(g, (40, 560), g)
    d = ImageDraw.Draw(img)
    entra = min(1.0, lt / 0.5)
    f_fim = fonte("anton", 260)
    wf = d.textlength("FIM", font=f_fim)
    d.text(((W - wf) / 2, 640 - (1 - entra) * 60), "FIM", font=f_fim, fill=BRANCO)
    f_l = fonte("black", 54)
    for k, (txt, cor) in enumerate((("NOVA HISTÓRIA AMANHÃ, 19H", AMBAR), ("Você decide como ela começa.", BRANCO))):
        a = max(0.0, min(1.0, (lt - 0.4 - 0.3 * k) / 0.4))
        if a <= 0:
            continue
        w = d.textlength(txt, font=f_l)
        d.text(((W - w) / 2, 1000 + k * 90), txt, font=f_l, fill=cor)


def cartao_voto(img, escolha, lt, parte_seguinte, t=0.0, bpm=120):
    """Tela final: pergunta, duas opções de uma palavra com o risco embaixo, barra e contagem regressiva.
    As caixas pulsam no ritmo do coração e ganham brilho."""
    sombra = Image.new("RGBA", img.size, (8, 9, 14, 200))
    img.paste(sombra, (0, 0), sombra)
    fase = (t * bpm / 60.0) % 1.0
    pulso = math.exp(-fase * 7)
    for i, cor in enumerate((AMBAR, TEAL)):
        g = brilho(380, cor, 0.22 + 0.18 * pulso)
        g = g.resize((1000, 420))
        img.paste(g, (40, 740 + i * 330 - 75), g)
    d = ImageDraw.Draw(img)
    entra = min(1.0, lt / 0.35)
    f_q = fonte("anton", 112)
    q = escolha["pergunta"]
    wq = d.textlength(q, font=f_q)
    d.text(((W - wq) / 2, 470 - (1 - entra) * 40), q, font=f_q, fill=BRANCO)
    f_c = fonte("black", 44)
    c = "ESCREVE SUA ESCOLHA ↓"
    wc = d.textlength(c, font=f_c)
    d.text(((W - wc) / 2, 620), c, font=f_c, fill=AMBAR)
    f_w = fonte("anton", 120)
    f_r = fonte("xb", 42)
    for i, (k, cor) in enumerate((("a", AMBAR), ("b", TEAL))):
        op = escolha[k]
        y0 = 740 + i * 330
        atraso = max(0.0, min(1.0, (lt - 0.15 * (i + 1)) / 0.3))
        dx = (1 - atraso) * (300 if i == 0 else -300)
        inf = pulso * 8
        d.rounded_rectangle((100 + dx - inf, y0 - inf, W - 100 + dx + inf, y0 + 270 + inf), radius=36, outline=cor,
                            width=10, fill=(20, 22, 30))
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
    seg = max(0, math.ceil(total - lt))
    f_n = fonte("anton", 150)
    sn = str(seg)
    wn = d.textlength(sn, font=f_n)
    d.text(((W - wn) / 2, 1600), sn, font=f_n, fill=cor_b, stroke_width=6, stroke_fill=(0, 0, 0))
    f_f = fonte("xb", 46)
    rod = "Amanhã: o que a maioria escolheu"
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


# ------------------------------------------------------------------ recap (Parte 2 em diante)
def recap_voto(img, recap, lt, parte_anterior, t=0.0):
    """Cartão da parte anterior escurecido; aos ~1,4 s a opção que a maioria escolheu acende, com o placar real."""
    esc = recap["escolha"]
    cartao_voto(img, {**esc, "segundos": 9}, 3.0, parte_anterior + 1, t=t, bpm=90)
    vence = recap.get("vencedora", "a")
    placar = recap.get("placar", {})
    escuro = Image.new("RGBA", img.size, (0, 0, 0, 120))
    img.paste(escuro, (0, 0), escuro)
    d = ImageDraw.Draw(img)
    f_s = fonte("black", 46)
    selo = f"ONTEM, NA PARTE {parte_anterior}"
    ws = d.textlength(selo, font=f_s)
    pilula(d, ((W - ws) / 2 - 30, 330, (W + ws) / 2 + 30, 400), (30, 32, 42), raio=20)
    d.text(((W - ws) / 2, 338), selo, font=f_s, fill=CINZA)
    acende = max(0.0, min(1.0, (lt - 1.2) / 0.35))
    if acende > 0:
        i = 0 if vence == "a" else 1
        cor = AMBAR if i == 0 else TEAL
        y0 = 740 + i * 330
        g = brilho(420, cor, 0.55 * acende).resize((1080, 520))
        img.paste(g, (0, y0 - 125), g)
        d = ImageDraw.Draw(img)
        pulo = 1 + 0.06 * math.exp(-max(0.0, lt - 1.2) * 5)
        d.rounded_rectangle((100 - 10 * pulo, y0 - 10 * pulo, W - 100 + 10 * pulo, y0 + 270 + 10 * pulo), radius=40,
                            outline=cor, width=14)
        f_w = fonte("anton", int(120 * pulo))
        palavra = esc[vence]["palavra"]
        ww = d.textlength(palavra, font=f_w)
        d.text(((W - ww) / 2, y0 + 18), palavra, font=f_w, fill=cor)
        f_m = fonte("black", 58)
        m = "A MAIORIA ESCOLHEU"
        wm = d.textlength(m, font=f_m)
        pilula(d, ((W - wm) / 2 - 34, 1420, (W + wm) / 2 + 34, 1510), cor, raio=24)
        d.text(((W - wm) / 2, 1432), m, font=f_m, fill=PRETO)
        if placar:
            f_p = fonte("anton", 110)
            p = f"{placar.get('a', 0)} × {placar.get('b', 0)}"
            wp = d.textlength(p, font=f_p)
            d.text(((W - wp) / 2, 1540), p, font=f_p, fill=BRANCO, stroke_width=6, stroke_fill=(0, 0, 0))


def cartela_parte(img, parte, lt):
    """Cartela de 1 s: PARTE N em âmbar sobre preto, com um soco de zoom."""
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=PRETO)
    esc = 1 + 0.12 * math.exp(-lt * 7)
    f = fonte("anton", int(190 * esc))
    txt = f"PARTE {parte}"
    wt = d.textlength(txt, font=f)
    alt = f.size * 1.25
    pilula(d, ((W - wt) / 2 - 50, H / 2 - alt / 2, (W + wt) / 2 + 50, H / 2 + alt / 2), AMBAR, raio=34)
    d.text(((W - wt) / 2, H / 2 - alt / 2 + f.size * 0.08), txt, font=f, fill=PRETO)


def silhuetas(img, t, lt, n=3, luz=1.0, seed=0):
    """Personagens pretos com o contorno levemente mais claro, andando devagar. Aparecem mesmo no escuro."""
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    contorno = (70, 78, 92)
    for k in range(int(n)):
        base_x = rng.uniform(0.15, 0.85) * W
        esc = rng.uniform(0.7, 1.15)
        vel = rng.uniform(-30, 30)
        x = base_x + vel * lt + math.sin(t * 1.4 + k) * 10
        y = 980 + (esc - 0.9) * 260 + abs(math.sin(t * 2.4 + k)) * 8
        s = esc
        d.rounded_rectangle((x - 95 * s, y + 40 * s, x + 95 * s, y + 560 * s), radius=int(80 * s), fill=(4, 4, 7),
                            outline=contorno, width=4)
        d.ellipse((x - 62 * s, y - 100 * s, x + 62 * s, y + 40 * s), fill=(4, 4, 7), outline=contorno, width=4)
        if (t * 0.7 + k) % 4 < 3.7:  # dois pontinhos de reflexo nos olhos, piscando de vez em quando
            for lado in (-1, 1):
                d.ellipse((x + lado * 22 * s - 5, y - 40 * s - 5, x + lado * 22 * s + 5, y - 40 * s + 5), fill=(150, 160, 170))
