"""Cenário da série Sessão das 23h: o Cine Aurora (cinema de rua inventado), sala 7, sessão única das 23h,
só você na fileira G, assento 12. No meio do filme ("Maré de Vidro", 1983, inventado), a atriz para de atuar.

Espaços e planos (14; bobina e estreia são da Parte 3):
- saguão: saguao (geral: letreiro neon CINE AURORA, pipoqueira estourando, balcão, cartazes de filmes inventados,
  cordão de veludo, bilheteria fechada, relógio), quadro (detalhe da foto de cena emoldurada de "Maré de
  Vidro", 1983, filmado na própria sala 7: o lanterninha do filme, em preto e branco, com a lanterna de cena
  exposta na prateleira) e painel (painel de LED da programação:
  SALA 7 · 23:00 · MARÉ DE VIDRO (1983) · SESSÃO ÚNICA, com o letreiro correndo embaixo).
- corredor: corredor (corredor das salas em perspectiva, carpete com losangos, arandelas, porta da SALA 7 no
  fundo com as escotilhas piscando a luz do filme e a placa SILÊNCIO · SESSÃO EM ANDAMENTO).
- sala: sala (geral de trás: telão com a atriz, facho do projetor com poeira, cortinas, fileiras A a F vazias,
  luzes de degrau, saída verde lá na frente), tela (close do telão: o filme em preto e branco com risco e
  tremida; "atriz": "atua" | "olha" | "fala" | "grita" | "estufa"), fileira (POV da G12: as fileiras descendo
  até o telão, o balde de pipoca no colo, segurado pelas mãos), poltrona (vista de lado da G11, a poltrona do
  lado, com a plaqueta G 12 no braço; "g11": a poltrona abaixa sozinha; "lanterna": a lanterna acende nela),
  lanterninha (o corredor lateral com degraus e o lanterninha de uniforme e lanterna; "lanterninha": "longe" |
  "perto") e ingresso (as mãos do POV com o ingresso: FILEIRA G · ASSENTO 12).
- cabine: cabine (cabine de projeção: projetor 35 mm, bobinas girando, latas de filme, a janelinha do facho, o
  paletó do lanterninha na cadeira; "projetor_off": a lâmpada apaga e as bobinas param, mas a janelinha
  continua piscando a luz do filme).
- cabine (Parte 3): bobina (close da bobina girando ao contrário, a película subindo com quadros minúsculos
  da plateia e o contador de metros voltando até 1983) e estreia (o telão com a plateia da estreia de 1983 vista
  por trás, em preto e branco; uma moça levanta da G12 enquanto todos os outros ficam parados).
- saída: saida (canto da frente da sala: borda do telão piscando, porta corta-fogo, placa SAÍDA verde e luz
  verde no chão; "saida_pisca": a placa falha).

Outros campos de beat: "assentos": N (quantas poltronas da coluna 12 já abaixaram sozinhas, da fileira A em
diante: balançam, soltam poeira e ficam com a marca de alguém sentado), "sem_lanterna_filme": true (o vulto
de lanterna some do fundo do filme: ele saiu da tela).

Paleta própria: azul-petróleo das paredes acústicas (#0E2A36), mostarda do veludo das poltronas (#C8961E),
magenta do neon do letreiro (#FF3C9A), prata-azulada do filme preto e branco (#C4CCD8) e o verde da saída de
emergência (#30E06A). Diferente do roxo/laranja do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV do
O 1204, do azul-marinho do Último Ônibus, dos bordôs/musgo/café dos cenários de casa, do barro/ferrugem da
Balsa e do anil/cal/vermelhão do Sítio.

Tudo que é estático é desenhado e iluminado uma vez no __init__; desenhar() só cola as camadas e anima
(tremida e risco do filme, facho com poeira, pipoca, neon, bobinas, lanterna, placas piscando).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, brilho, fonte, personagem

PETROLEO = (14, 42, 54)
PETROLEO_ESC = (7, 22, 30)
PETROLEO_CL = (30, 74, 90)
MOSTARDA = (200, 150, 30)
MOSTARDA_ESC = (122, 86, 16)
MOSTARDA_CL = (236, 190, 72)
MAGENTA = (255, 60, 154)
MAGENTA_ESC = (120, 20, 72)
FILME = (196, 204, 216)
FILME_ESC = (34, 38, 46)
VERDE = (48, 224, 106)
CREME = (238, 226, 196)
LATAO = (198, 160, 78)
PIPOCA = (252, 238, 196)
CONTORNO = (8, 10, 14)
PELE = (170, 114, 82)
MANGA = (86, 62, 98)  # moletom ameixa
LUZ_FILME = (0.78, 0.84, 0.98)

TITULO_FILME = "MARÉ DE VIDRO"


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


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
    """Textura multiplicativa (veludo, carpete, parede acústica) numa região."""
    x0, y0, x1, y1 = (int(v) for v in caixa)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(img.width, x1), min(img.height, y1)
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
    if g <= 0.01:
        return
    img.paste(cor, (int(cx - mascara.width / 2), int(cy - mascara.height / 2)), _ganho(mascara, g))


def _texto_centro(d, cx, y, txt, fnt, cor, **kw):
    w = d.textlength(txt, font=fnt)
    d.text((cx - w / 2, y), txt, font=fnt, fill=cor, **kw)


def _hora(relogio):
    try:
        h, m = (int(v) for v in relogio.split(":"))
    except (ValueError, AttributeError):
        h, m = 23, 40
    return h, m


def _pisca(t, seed=0.0):
    """Tremida de luz de projetor (0,8 a 1,05), com quedas raras."""
    f = 0.93 + 0.05 * math.sin(t * 47 + seed) + 0.03 * math.sin(t * 13.3 + seed * 2)
    if (t * 3.1 + seed) % 5.3 < 0.06:
        f -= 0.18
    return f


def _escurecer(img, k):
    if k > 0.01:
        img.paste((0, 0, 0), (0, 0), Image.new("L", img.size, int(min(1.0, k) * 255)))


def _clarear(img, cor, k, mascara=None):
    if k > 0.01:
        m = Image.new("L", img.size, int(min(1.0, k) * 255))
        if mascara is not None:
            m = Image.composite(m, Image.new("L", img.size, 0), mascara)
        img.paste(cor, (0, 0), m)


def _encosto(d, cx, topo, s, cor=MOSTARDA, numero=None, f_num=None, luz=1.0, abaixada=False):
    """Encosto de poltrona visto de trás (veludo, gomos, borda de madeira e plaqueta com o número)."""
    w, h = 74 * s, 118 * s
    c = _tom(cor, luz)
    d.rounded_rectangle((cx - w, topo, cx + w, topo + h * 2), radius=int(36 * s), fill=_tom(MOSTARDA_ESC, luz),
                        outline=CONTORNO, width=max(2, int(5 * s)))
    d.rounded_rectangle((cx - w + 8 * s, topo + 6 * s, cx + w - 8 * s, topo + h * 1.1), radius=int(30 * s), fill=c)
    for k in (-1, 0, 1):  # gomos do veludo
        d.line((cx + k * 34 * s, topo + 22 * s, cx + k * 34 * s, topo + h * 1.0), fill=_tom(cor, luz * 0.72),
               width=max(1, int(4 * s)))
    d.line((cx - w + 14 * s, topo + 14 * s, cx + w - 14 * s, topo + 14 * s), fill=_tom(MOSTARDA_CL, luz), width=max(1, int(5 * s)))
    if numero and f_num is not None:
        d.rounded_rectangle((cx - 24 * s, topo + h * 1.18, cx + 24 * s, topo + h * 1.46), radius=int(5 * s),
                            fill=_tom(LATAO, luz), outline=CONTORNO, width=max(1, int(2 * s)))
        _texto_centro(d, cx, topo + h * 1.19, numero, f_num, _tom((40, 30, 10), 1.0))
    if abaixada:  # marca de alguém sentado: o encosto afunda no meio
        d.ellipse((cx - 40 * s, topo + 40 * s, cx + 40 * s, topo + 110 * s), fill=_tom(cor, luz * 0.55))


class Cenario:
    Y_LEGENDA = {"saguao": 1700, "quadro": 1770, "painel": 1560, "ingresso": 1560, "corredor": 1700,
                 "sala": 1700, "tela": 1660, "fileira": 1340, "poltrona": 1660, "lanterninha": 1700,
                 "cabine": 1700, "saida": 1700, "pensao": 1700, "programacao": 1500, "bobina": 1700, "estreia": 1700}
    PLANOS_DE_TEXTO = ("painel", "ingresso", "quadro", "programacao")  # LED, ingresso e plaqueta: close leve no automático
    LUGAR = {"saguao": "saguão", "quadro": "saguão", "painel": "saguão", "corredor": "corredor",
             "sala": "sala", "tela": "sala", "fileira": "sala", "poltrona": "sala", "lanterninha": "sala",
             "ingresso": "sala", "cabine": "cabine", "saida": "saída",
             "pensao": "dentro do filme", "programacao": "cabine", "bobina": "cabine",
             "estreia": "dentro do filme"}
    MAOS = {}  # as mãos do POV são desenhadas aqui (ingresso, balde de pipoca, braço da poltrona)
    MAOS_CORES = {"pele": PELE, "manga": MANGA}
    BALANCO = 0.35
    PLANO_FINAL = "poltrona"
    ESTADO_INICIAL = {"relogio": "23:40", "bpm": 90, "assentos": 0, "g11": False, "lanterna": False,
                      "projetor_off": False, "fora_do_filme": False}
    COR_FALA = {"atriz": FILME, "lanterninha": LATAO}
    POEIRA = 34
    COR_POEIRA = (214, 222, 240)
    GRAO = 8.5
    CURVATURA = 0.06

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.5, 0, 1) * 1.7).clip(0, 0.88) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_tela = _radial(520, 1.5, 380)
        self.g_neon = _radial(300, 1.7, 110)
        self.g_peq = _radial(60, 1.6)
        self.g_lanterna = _radial(260, 1.4)
        self.g_verde = _radial(320, 1.6, 200)
        self.g_janela = _radial(160, 1.5)
        self.f_num = fonte("black", 30)
        self.f_peq = fonte("xb", 22)
        self.f_plaq = fonte("black", 20)
        self.rng = random.Random(23)
        self._prep_filme()
        self._prep_saguao()
        self._prep_quadro()
        self._prep_painel()
        self._prep_corredor()
        self._prep_sala()
        self._prep_tela()
        self._prep_fileira()
        self._prep_poltrona()
        self._prep_lanterninha()
        self._prep_ingresso()
        self._prep_cabine()
        self._prep_saida()
        self._prep_pensao()
        self._prep_programacao()
        self._prep_bobina()
        self._prep_estreia()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        ar = np.convolve(rng.standard_normal(n), np.ones(40) / 40, "same").astype(np.float32) * 0.5
        projetor = (np.sin(2 * np.pi * 24 * tt) > 0.92).astype(np.float32) * 0.02  # matraca do projetor, 24 q/s
        trilha = (np.sin(2 * np.pi * 110 * tt) * 0.5 + np.sin(2 * np.pi * 164.8 * tt) * 0.3) * 0.02 * \
            (0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * tt))  # trilha abafada do filme
        hum = np.sin(2 * np.pi * 60 * tt) * 0.012
        return (ar + projetor + trilha + hum).astype(np.float32)

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        if "assentos" in beat:
            estado["assentos"] = int(beat["assentos"])
        if beat.get("g11"):
            estado["g11"] = True
        if "lanterna" in beat:
            estado["lanterna"] = bool(beat["lanterna"])
        if beat.get("projetor_off"):
            estado["projetor_off"] = True
        if beat.get("sem_lanterna_filme"):
            estado["fora_do_filme"] = True

    def _modo_atriz(self, beat):
        if beat.get("atriz"):
            return beat["atriz"]
        return "fala" if beat.get("voz") == "atriz" else "atua"

    # ================================================ O FILME (o que passa no telão)
    FW, FH = 540, 500

    def _prep_filme(self):
        """Cenário do filme (P&B azulado): quarto de pensão com janela de persiana e porta ao fundo."""
        fw, fh = self.FW, self.FH
        img = Image.new("RGB", (fw, fh), (118, 124, 136))
        d = ImageDraw.Draw(img)
        for yy in range(fh):
            k = yy / fh
            d.line((0, yy, fw, yy), fill=_mix((92, 98, 112), (150, 156, 168), k))
        # papel de parede listrado
        for xx in range(0, fw, 28):
            d.line((xx, 0, xx, fh * 0.72), fill=(108, 114, 128), width=6)
        d.rectangle((0, fh * 0.72, fw, fh), fill=(70, 74, 86))
        # janela com persiana (luz entrando em barras)
        d.rectangle((24, 50, 170, 300), fill=(210, 216, 226), outline=(30, 32, 40), width=6)
        for yy in range(58, 300, 16):
            d.line((28, yy, 166, yy), fill=(120, 126, 140), width=6)
        # porta aberta ao fundo, com o corredor escuro
        self.porta_filme = (380, 70, 480, 330)
        d.rectangle(self.porta_filme, fill=(28, 30, 38), outline=(60, 64, 74), width=6)
        d.rectangle((372, 62, 488, 72), fill=(60, 64, 74))
        # abajur e quadro
        d.polygon([(240, 120), (300, 120), (316, 170), (224, 170)], fill=(220, 222, 226), outline=(40, 42, 50))
        d.line((270, 170, 270, 250), fill=(40, 42, 50), width=5)
        d.rectangle((250, 250, 290, 262), fill=(40, 42, 50))
        self.filme_fundo = img.filter(ImageFilter.GaussianBlur(1.6))
        rr = np.random.default_rng(9)
        self.filme_graos = [Image.fromarray((rr.standard_normal((fh // 2, fw // 2)) * 14 + 128).clip(0, 255)
                                            .astype(np.uint8), "L").resize((fw, fh)) for _ in range(4)]

    def _quadro_filme(self, t, modo, fora_do_filme, falando):
        fw, fh = self.FW, self.FH
        img = self.filme_fundo.copy()
        d = ImageDraw.Draw(img)
        # o vulto do lanterninha no fundo do filme, com a lanterna apontada pra plateia
        if not fora_do_filme:
            x0, y0, x1, y1 = self.porta_filme
            cx = (x0 + x1) / 2 + math.sin(t * 0.6) * 4
            d.ellipse((cx - 14, y0 + 70, cx + 14, y0 + 100), fill=(12, 12, 16))
            d.rounded_rectangle((cx - 26, y0 + 98, cx + 26, y1), radius=12, fill=(12, 12, 16))
            d.rectangle((cx - 20, y0 + 62, cx + 20, y0 + 74), fill=(12, 12, 16))  # quepe
            lv = 0.6 + 0.4 * math.sin(t * 2.3)
            d.ellipse((cx + 16, y0 + 150, cx + 30, y0 + 164), fill=_mix((120, 120, 130), (250, 250, 255), lv))
        # a atriz (personagem do filme): busto em tons de prata
        olhar = {"atua": (-0.9, 0.2), "olha": (0.0, 0.0), "fala": (0.0, 0.1), "grita": (0.0, -0.2),
                 "estufa": (0.0, 0.0)}.get(modo, (0, 0))
        esc = {"atua": 0.95, "olha": 1.0, "fala": 1.05, "grita": 1.18, "estufa": 0.8}.get(modo, 1.0)
        cx = fw * (0.36 if modo in ("atua", "estufa") else 0.5) + math.sin(t * 0.5) * 3
        cy = fh * 0.42
        personagem(img, cx, cy, esc, t, pele=(206, 210, 218), cabelo=(30, 32, 40), roupa=(64, 68, 80),
                   falando=falando, olhar=olhar, expressao="medo", cabelo_longo=True, piscar=modo == "atua")
        if modo == "estufa":  # a mão dela espalmada na tela, por dentro
            hx, hy = fw * 0.74, fh * 0.5
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((hx - 70, hy - 20, hx + 70, hy + 150), radius=50, fill=(214, 218, 226), outline=(30, 32, 40), width=5)
            for k in range(4):
                fx = hx - 54 + k * 36
                topo = hy - (110, 140, 130, 96)[k]
                d.rounded_rectangle((fx - 16, topo, fx + 16, hy + 10), radius=16, fill=(214, 218, 226), outline=(30, 32, 40), width=4)
            d.line((hx - 70, hy + 60, hx - 120, hy - 10), fill=(30, 32, 40), width=40)
            d.line((hx - 70, hy + 60, hx - 120, hy - 10), fill=(214, 218, 226), width=30)
        # película: grão, riscos verticais e pontos de sujeira
        arr = np.asarray(img, np.float32)
        g = np.asarray(self.filme_graos[int(t * 24) % 4], np.float32)[..., None] - 128
        arr = arr + g * 0.5
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        d = ImageDraw.Draw(out)
        r = random.Random(int(t * 12))
        for _ in range(2):
            xx = r.uniform(0, fw)
            d.line((xx, 0, xx + r.uniform(-4, 4), fh), fill=(230, 232, 236), width=1)
        for _ in range(3):
            xx, yy = r.uniform(0, fw), r.uniform(0, fh)
            rr = r.uniform(1, 4)
            d.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(16, 16, 20))
        # vinheta de lente e tremida de brilho
        f = _pisca(t)
        out = Image.eval(out, lambda v, f=f: int(min(255, v * f)))
        return out

    # ================================================ SAGUÃO
    def _prep_saguao(self):
        img = Image.new("RGB", (W, H), PETROLEO)
        d = ImageDraw.Draw(img)
        # teto com sancas e spots
        d.rectangle((0, 0, W, 260), fill=PETROLEO_ESC)
        for xx in (180, 540, 900):
            d.ellipse((xx - 34, 220, xx + 34, 246), fill=(250, 236, 200), outline=CONTORNO, width=3)
        # piso xadrez em perspectiva (horizonte 1240)
        hz = 1240
        d.rectangle((0, hz, W, H), fill=CREME)
        for i in range(-12, 13):
            for j in range(10):
                y0 = hz + (H - hz) * ((j / 10) ** 1.6)
                y1 = hz + (H - hz) * (((j + 1) / 10) ** 1.6)
                def X(k, yy):
                    return 540 + (k * 90) * (0.35 + 1.4 * (yy - hz) / (H - hz))
                if (i + j) % 2:
                    d.polygon([(X(i, y0), y0), (X(i + 1, y0), y0), (X(i + 1, y1), y1), (X(i, y1), y1)], fill=PETROLEO_CL)
        _tex(img, (0, hz, W, H), 0.05, 31, 3, 3)
        _tex(img, (0, 260, W, hz), 0.07, 32, 3, 6)
        # painéis da parede (ripas verticais)
        for xx in range(0, W, 60):
            d.line((xx, 260, xx, hz), fill=PETROLEO_ESC, width=3)
        d.rectangle((0, hz - 30, W, hz), fill=MOSTARDA_ESC)
        # letreiro neon (o vidro e o contorno; o neon aceso é desenhado em desenhar)
        d.rounded_rectangle((150, 290, 930, 430), radius=24, fill=(20, 12, 26), outline=(60, 40, 70), width=6)
        # abertura do corredor das salas, no fundo
        d.rectangle((420, 620, 660, hz), fill=(4, 10, 14), outline=MOSTARDA_ESC, width=10)
        d.rounded_rectangle((440, 560, 640, 606), radius=8, fill=(24, 24, 30), outline=CONTORNO, width=3)
        _texto_centro(d, 540, 566, "SALAS 5 A 8  →", fonte("black", 30), CREME)
        # relógio de parede acima do corredor (ponteiros em desenhar)
        self.rel_saguao = (540, 490, 52)
        # balcão da bombonière (esquerda)
        d.rectangle((0, 1060, 440, 1420), fill=MAGENTA_ESC, outline=CONTORNO, width=8)
        for k in range(6):
            d.rectangle((0, 1100 + k * 50, 440, 1118 + k * 50), fill=_tom(MAGENTA_ESC, 1.35))
        d.rectangle((0, 1040, 460, 1070), fill=CREME, outline=CONTORNO, width=6)
        # cardápio
        d.rounded_rectangle((30, 300, 130, 980), radius=10, fill=(16, 16, 20), outline=CONTORNO, width=4)
        f = fonte("xb", 24)
        for k, s in enumerate(("PIPOCA", "P  14", "M  18", "G  22", "", "REFRI", "M  10", "G  13", "", "BALA",
                               "5,00")):
            d.text((44, 330 + k * 56), s, font=f, fill=MOSTARDA_CL if k in (0, 5, 9) else CREME)
        # pipoqueira (vidro, armação magenta)
        self.pipoqueira = (170, 640, 420, 1040)
        x0, y0, x1, y1 = self.pipoqueira
        d.rectangle((x0, y0, x1, y1), fill=(60, 40, 30), outline=MAGENTA_ESC, width=14)
        d.rectangle((x0 + 14, y0 + 60, x1 - 14, y1 - 14), fill=(120, 90, 50))
        d.rectangle((x0, y0, x1, y0 + 60), fill=MAGENTA, outline=CONTORNO, width=4)
        _texto_centro(d, (x0 + x1) / 2, y0 + 12, "PIPOCA", fonte("black", 34), CREME)
        r = random.Random(5)
        for _ in range(260):  # monte de pipoca
            px = r.uniform(x0 + 20, x1 - 20)
            py = y1 - 20 - abs(r.gauss(0, 1)) * 60 - (1 - abs(px - (x0 + x1) / 2) / 125) * 90
            rr = r.uniform(7, 12)
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=PIPOCA, outline=(190, 160, 110))
        d.line((295, y0 + 60, 295, y0 + 120), fill=(60, 60, 66), width=6)  # panela
        d.ellipse((250, y0 + 110, 340, y0 + 150), fill=(150, 150, 160), outline=CONTORNO, width=4)
        # cartazes iluminados (direita)
        self.cartazes = [(600, 640, 790, 960), (840, 640, 1030, 960)]
        self._cartaz(img, self.cartazes[0], TITULO_FILME, "1983", "pb")
        self._cartaz(img, self.cartazes[1], "O VERÃO", "DE TÂNIA", "cor")
        # foto de cena do filme (pequena, na parede entre os cartazes e o corredor), em preto e branco
        d.rectangle((690, 1000, 800, 1130), fill=LATAO, outline=CONTORNO, width=4)
        d.rectangle((702, 1012, 788, 1100), fill=(150, 156, 168))
        d.ellipse((728, 1026, 762, 1060), fill=(196, 200, 210))
        d.rectangle((722, 1060, 768, 1100), fill=(46, 50, 60))
        d.rectangle((712, 1104, 778, 1122), fill=(90, 70, 40))
        # bilheteria fechada (grade) à direita, no fundo
        d.rectangle((880, 1000, 1060, 1210), fill=(20, 26, 30), outline=CONTORNO, width=6)
        for xx in range(890, 1060, 16):
            d.line((xx, 1004, xx, 1206), fill=(90, 96, 100), width=4)
        d.rounded_rectangle((890, 1140, 1050, 1186), radius=6, fill=(230, 220, 200))
        _texto_centro(d, 970, 1148, "FECHADA", fonte("black", 30), (160, 20, 40))
        # pedestais do cordão de veludo
        self.pedestais = [(520, 1330), (760, 1330), (1000, 1330)]
        for px, py in self.pedestais:
            d.rectangle((px - 8, py - 170, px + 8, py), fill=LATAO, outline=CONTORNO, width=3)
            d.ellipse((px - 18, py - 188, px + 18, py - 160), fill=LATAO, outline=CONTORNO, width=3)
            d.ellipse((px - 44, py - 10, px + 44, py + 14), fill=_tom(LATAO, 0.7), outline=CONTORNO, width=3)
        luz = _luz([(540, 360, 760, 420, (1.0, 0.45, 0.75), 0.9, 1.5),
                    (295, 840, 420, 520, (1.0, 0.78, 0.45), 0.9, 1.4),
                    (815, 800, 380, 420, (0.9, 0.92, 1.0), 0.7, 1.5),
                    (540, 900, 260, 600, (0.4, 0.5, 0.6), 0.25, 1.2)], (0.34, 0.38, 0.46))
        self.base_saguao = _iluminar(img, luz)

    def _cartaz(self, img, caixa, l1, l2, estilo):
        x0, y0, x1, y1 = caixa
        d = ImageDraw.Draw(img)
        d.rectangle((x0 - 12, y0 - 12, x1 + 12, y1 + 12), fill=LATAO, outline=CONTORNO, width=5)
        w, h = x1 - x0, y1 - y0
        c = Image.new("RGB", (w, h), (30, 34, 44))
        dc = ImageDraw.Draw(c)
        if estilo == "pb":
            for yy in range(h):
                dc.line((0, yy, w, yy), fill=_mix((20, 22, 30), (150, 156, 170), yy / h))
            dc.ellipse((w * 0.22, h * 0.16, w * 0.78, h * 0.62), fill=(200, 204, 214), outline=(20, 22, 30), width=3)
            dc.chord((w * 0.18, h * 0.1, w * 0.82, h * 0.5), 180, 360, fill=(26, 28, 36))
            for lado in (-1, 1):
                ex = w / 2 + lado * w * 0.11
                dc.ellipse((ex - 9, h * 0.37 - 7, ex + 9, h * 0.37 + 7), fill=(20, 22, 30))
            dc.line((w * 0.42, h * 0.53, w * 0.58, h * 0.53), fill=(60, 30, 40), width=3)
            for k in range(7):  # mar de vidro: ondas embaixo
                yy = h * 0.66 + k * 12
                dc.line([(xx, yy + math.sin(xx / 14 + k) * 4) for xx in range(0, w, 6)], fill=(170, 180, 196), width=2)
        else:
            dc.rectangle((0, 0, w, h), fill=(240, 120, 60))
            dc.ellipse((w * 0.25, h * 0.1, w * 0.75, h * 0.45), fill=(255, 220, 90))
            dc.rectangle((0, h * 0.55, w, h), fill=(40, 150, 170))
            dc.polygon([(w * 0.2, h * 0.55), (w * 0.3, h * 0.35), (w * 0.4, h * 0.55)], fill=(30, 90, 60))
        f1, f2 = fonte("black", 26), fonte("xb", 20)
        _texto_centro(dc, w / 2, h - 86, l1, f1, (246, 240, 230), stroke_width=3, stroke_fill=(0, 0, 0))
        _texto_centro(dc, w / 2, h - 50, l2, f2, (246, 240, 230), stroke_width=3, stroke_fill=(0, 0, 0))
        img.paste(c, (x0, y0))

    def _relogio(self, d, cx, cy, r, relogio, t):
        d.ellipse((cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8), fill=LATAO, outline=CONTORNO, width=4)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=CREME, outline=CONTORNO, width=3)
        for k in range(12):
            a = math.radians(k * 30)
            d.line((cx + math.sin(a) * r * 0.78, cy - math.cos(a) * r * 0.78, cx + math.sin(a) * r * 0.92,
                    cy - math.cos(a) * r * 0.92), fill=CONTORNO, width=3)
        h, m = _hora(relogio)
        seg = int(t) % 60
        ah, am = math.radians((h % 12 + m / 60) * 30), math.radians((m + seg / 60) * 6)
        as_ = math.radians(seg * 6)
        d.line((cx, cy, cx + math.sin(ah) * r * 0.5, cy - math.cos(ah) * r * 0.5), fill=CONTORNO, width=6)
        d.line((cx, cy, cx + math.sin(am) * r * 0.8, cy - math.cos(am) * r * 0.8), fill=CONTORNO, width=4)
        d.line((cx, cy, cx + math.sin(as_) * r * 0.86, cy - math.cos(as_) * r * 0.86), fill=(200, 30, 60), width=2)

    def _neon(self, img, d, t, cx, cy, txt, tam, g=1.0):
        """Letreiro neon magenta com uma letra que falha."""
        f = fonte("black", tam)
        larg = d.textlength(txt, font=f)
        x = cx - larg / 2
        falha = 3 if (t * 1.7) % 4.6 < 0.35 and int(t * 20) % 2 else -1
        _brilhar(img, self.g_neon, MAGENTA, cx, cy + tam * 0.55, 0.75 * g * _pisca(t, 2))
        d = ImageDraw.Draw(img)
        for i, ch in enumerate(txt):
            cor = (90, 30, 60) if i == falha else (255, 214, 236)
            borda = (90, 20, 60) if i == falha else MAGENTA
            d.text((x, cy), ch, font=f, fill=cor, stroke_width=6, stroke_fill=borda)
            x += d.textlength(ch, font=f)

    def plano_saguao(self, t, lt, beat, estado):
        img = self.base_saguao.copy()
        d = ImageDraw.Draw(img)
        self._neon(img, d, t, 540, 312, "CINE AURORA", 84)
        d = ImageDraw.Draw(img)
        cx, cy, r = self.rel_saguao
        self._relogio(d, cx, cy, r, estado["relogio"], t)
        # pipoca estourando dentro da pipoqueira
        x0, y0, x1, y1 = self.pipoqueira
        _brilhar(img, self.g_peq, (255, 200, 120), 295, y0 + 150, 0.8)
        d = ImageDraw.Draw(img)
        for k in range(9):
            fase = (t * 1.3 + k * 0.37) % 1.0
            px = 295 + math.sin(k * 2.1) * 80 + math.sin(t + k) * 6
            py = y0 + 150 + fase * 180 - math.sin(fase * math.pi) * 120
            rr = 8 + (k % 3) * 2
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=PIPOCA, outline=(190, 160, 110))
        # cartazes: luz da caixa pulsando
        for k, (cx0, cy0, cx1, cy1) in enumerate(self.cartazes):
            g = 0.25 + 0.1 * math.sin(t * 3 + k)
            _brilhar(img, self.g_peq, (230, 236, 255), (cx0 + cx1) / 2, cy0 - 6, g)
        # o cordão de veludo balançando entre os pedestais
        d = ImageDraw.Draw(img)
        for (ax, ay), (bx, by) in zip(self.pedestais, self.pedestais[1:]):
            sag = 60 + math.sin(t * 1.4 + ax) * 8
            pts = [(ax + (bx - ax) * k / 12, ay - 160 + math.sin(k / 12 * math.pi) * sag) for k in range(13)]
            d.line(pts, fill=CONTORNO, width=16)
            d.line(pts, fill=MAGENTA_ESC, width=10)
        # luz do corredor pulsando (o filme lá dentro)
        _brilhar(img, self.g_peq, (180, 196, 230), 540, 1150, 0.35 * _pisca(t, 5))
        return img

    # ================================================ FOTO DE CENA DO FILME (o lanterninha é do filme)
    def _prep_quadro(self):
        img = Image.new("RGB", (W, H), PETROLEO)
        d = ImageDraw.Draw(img)
        for xx in range(0, W, 60):
            d.line((xx, 0, xx, H), fill=PETROLEO_ESC, width=4)
        _tex(img, (0, 0, W, H), 0.07, 41, 3, 8)
        d.rectangle((0, 1500, W, 1540), fill=MOSTARDA_ESC)
        d.rectangle((0, 1540, W, H), fill=(40, 30, 34))
        # moldura dourada
        x0, y0, x1, y1 = 190, 380, 890, 1180
        d.rectangle((x0 - 40, y0 - 40, x1 + 40, y1 + 40), fill=LATAO, outline=CONTORNO, width=8)
        d.rectangle((x0 - 22, y0 - 22, x1 + 22, y1 + 22), outline=_tom(LATAO, 0.65), width=8)
        foto = Image.new("RGB", (x1 - x0, y1 - y0), (130, 136, 148))
        df = ImageDraw.Draw(foto)
        fw, fh = foto.size
        for yy in range(fh):
            df.line((0, yy, fw, yy), fill=_mix((70, 76, 88), (170, 176, 188), yy / fh))
        # o telão da sala 7 atrás dele, com o facho do projetor (a cena foi filmada aqui)
        df.rectangle((60, 40, fw - 60, 200), fill=(206, 210, 220), outline=(30, 32, 40), width=4)
        for k in range(4):  # as mesmas poltronas da sala 7, em preto e branco
            for j in range(6):
                df.rounded_rectangle((j * 120 - 20, 520 + k * 70, j * 120 + 80, 600 + k * 70), radius=20,
                                     fill=(88, 92, 104), outline=(40, 42, 50), width=3)
        pb = dict(pele=(200, 204, 212), cabelo=(150, 152, 158), roupa=(44, 48, 58))
        personagem(foto, fw / 2, 300, 1.15, 0.5, falando=False, olhar=(0.0, 0.0), expressao="sorriso", piscar=False, **pb)
        df = ImageDraw.Draw(foto)
        cx = fw / 2
        df.rectangle((cx - 150, 120, cx + 150, 168), fill=(36, 40, 48), outline=(20, 22, 28), width=4)  # quepe
        df.chord((cx - 126, 80, cx + 126, 200), 180, 360, fill=(46, 50, 60), outline=(20, 22, 28), width=4)
        df.ellipse((cx - 18, 110, cx + 18, 146), fill=(200, 204, 212))
        for k in range(3):  # botões do uniforme
            df.ellipse((cx - 10, 520 + k * 60, cx + 10, 540 + k * 60), fill=(210, 214, 222))
        # a lanterna na mão dele
        df.rounded_rectangle((cx + 120, 560, cx + 240, 610), radius=12, fill=(140, 144, 152), outline=(20, 22, 28), width=4)
        df.ellipse((cx + 224, 552, cx + 262, 618), fill=(240, 242, 248), outline=(20, 22, 28), width=4)
        foto = foto.filter(ImageFilter.GaussianBlur(1.2))
        _tex(foto, (0, 0, fw, fh), 0.09, 42, 2, 2)
        img.paste(foto, (x0, y0))
        # plaqueta de latão (placa da série)
        d.rounded_rectangle((250, 1250, 830, 1430), radius=14, fill=LATAO, outline=CONTORNO, width=6)
        _texto_centro(d, 540, 1268, "MARÉ DE VIDRO · 1983", fonte("black", 46), (50, 34, 10))
        _texto_centro(d, 540, 1330, "FOTO DE CENA · FILMADO NA SALA 7", fonte("xb", 28), (60, 42, 14))
        _texto_centro(d, 540, 1370, "“O LANTERNINHA”", fonte("black", 38), (60, 42, 14))
        # prateleira com a lanterna de cena (objeto do filme, exposto) e a etiqueta do acervo
        d.rectangle((640, 1470, 1040, 1500), fill=(60, 40, 30), outline=CONTORNO, width=4)
        d.rounded_rectangle((700, 1400, 860, 1462), radius=14, fill=(110, 112, 118), outline=CONTORNO, width=5)
        d.ellipse((840, 1388, 900, 1474), fill=(70, 70, 76), outline=CONTORNO, width=5)
        self.lente_lanterna = (870, 1431)
        d.rounded_rectangle((920, 1420, 1030, 1466), radius=6, fill=CREME, outline=CONTORNO, width=3)  # etiqueta
        _texto_centro(d, 975, 1428, "OBJETO", fonte("black", 16), (60, 42, 14))
        _texto_centro(d, 975, 1446, "DE CENA", fonte("black", 16), (60, 42, 14))
        luz = _luz([(540, 300, 700, 700, (1.0, 0.85, 0.7), 0.85, 1.4),
                    (540, 1340, 500, 200, (1.0, 0.8, 0.5), 0.3, 1.2)], (0.32, 0.34, 0.42))
        self.base_quadro = _iluminar(img, luz)
        # reflexo no vidro: faixa diagonal (máscara pré-pronta)
        m = Image.new("L", (900, 900), 0)
        ImageDraw.Draw(m).polygon([(300, 0), (420, 0), (180, 900), (60, 900)], fill=70)
        self.reflexo = m.filter(ImageFilter.GaussianBlur(18))
        self.m_vidro = Image.new("L", (W, H), 0)
        ImageDraw.Draw(self.m_vidro).rectangle((x0, y0, x1, y1), fill=255)

    def plano_quadro(self, t, lt, beat, estado):
        img = self.base_quadro.copy()
        # reflexo magenta do neon passando no vidro
        camada = Image.new("L", (W, H), 0)
        x = int(-300 + ((t * 160) % 1400))
        camada.paste(self.reflexo, (x, 330))
        camada = Image.composite(camada, Image.new("L", (W, H), 0), self.m_vidro)
        img.paste(MAGENTA, (0, 0), camada)
        g = 0.25 + 0.2 * abs(math.sin(t * 1.1))
        _brilhar(img, self.g_neon, MAGENTA, 540, 80, g)
        # a lanterna na prateleira acende sozinha, fraquinha
        lx, ly = self.lente_lanterna
        k = 0.25 + 0.25 * (0.5 + 0.5 * math.sin(t * 2.6)) + (0.4 if beat.get("lanterna") else 0)
        _brilhar(img, self.g_peq, (255, 240, 200), lx, ly, k)
        return img

    # ================================================ PAINEL DE LED DA PROGRAMAÇÃO
    PAINEL = (60, 470, 1020, 1290)

    def _prep_painel(self):
        img = Image.new("RGB", (W, H), PETROLEO_ESC)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.08, 51, 4, 4)
        x0, y0, x1, y1 = self.PAINEL
        d.rounded_rectangle((x0 - 24, y0 - 24, x1 + 24, y1 + 24), radius=26, fill=(36, 38, 44), outline=CONTORNO, width=8)
        d.rectangle(self.PAINEL, fill=(6, 6, 8))
        # texto em LED: monta num quadro e aplica a grade de pontos
        led = Image.new("RGB", (x1 - x0, y1 - y0), (0, 0, 0))
        dl = ImageDraw.Draw(led)
        fh, fl = fonte("black", 46), fonte("black", 50)
        _texto_centro(dl, (x1 - x0) / 2, 26, "PROGRAMAÇÃO · HOJE", fh, (255, 236, 200))
        dl.line((30, 96, x1 - x0 - 30, 96), fill=(120, 110, 90), width=4)
        linhas = [("SALA 5", "21:10", "ENCERRADA", (120, 116, 110)),
                  ("SALA 6", "21:40", "ENCERRADA", (120, 116, 110)),
                  ("SALA 7", "23:00", TITULO_FILME + " (1983)", (255, 200, 120))]
        for k, (s, h, tit, cor) in enumerate(linhas):
            yy = 130 + k * 120
            dl.text((30, yy), s, font=fl, fill=cor)
            dl.text((230, yy), h, font=fl, fill=cor)
            dl.text((30, yy + 58), tit, font=fonte("xb", 40), fill=cor)
        dl.rounded_rectangle((30, 520, 560, 590), radius=10, outline=MAGENTA, width=5)
        dl.text((50, 530), "SESSÃO ÚNICA", font=fl, fill=MAGENTA)
        dl.text((600, 530), "LUGARES: 1", font=fl, fill=(255, 236, 200))
        dl.rounded_rectangle((30, 604, x1 - x0 - 30, 660), radius=8, fill=(90, 10, 20))
        _texto_centro(dl, (x1 - x0) / 2, 608, "PROIBIDO SAIR NO MEIO DA SESSÃO", fonte("black", 40), (255, 220, 220))
        self.led_estatico = led
        gw, gh = x1 - x0, y1 - y0
        yy, xx = np.mgrid[0:gh, 0:gw]
        self.grade_led = Image.fromarray(((((xx % 8) < 6) & ((yy % 8) < 6)) * 255).astype(np.uint8), "L")
        luz = _luz([(540, 880, 700, 700, (1.0, 0.85, 0.75), 0.35, 1.3)], (0.5, 0.55, 0.65))
        self.base_painel = _iluminar(img, luz)
        self.f_scroll = fonte("black", 52)

    def plano_painel(self, t, lt, beat, estado):
        img = self.base_painel.copy()
        x0, y0, x1, y1 = self.PAINEL
        led = self.led_estatico.copy()
        dl = ImageDraw.Draw(led)
        # letreiro correndo embaixo (placa da série)
        msg = "BOA SESSÃO  ·  CINE AURORA, DESDE 1961  ·  SALA 7: SESSÃO DAS 23H  ·  "
        larg = dl.textlength(msg, font=self.f_scroll)
        off = (t * 170) % larg
        for k in range(3):
            dl.text((-off + k * larg, 700), msg, font=self.f_scroll, fill=(255, 120, 80))
        # "AGORA" piscando na sala 7
        if int(t * 2) % 2 == 0:
            dl.rounded_rectangle((700, 360, 920, 420), radius=10, fill=MAGENTA)
            dl.text((724, 364), "AGORA", font=fonte("black", 46), fill=(20, 6, 14))
        led = Image.composite(led, Image.new("RGB", led.size, (14, 12, 12)), self.grade_led)
        img.paste(led, (x0, y0))
        # brilho do LED na moldura e no rosto da câmera
        _brilhar(img, self.g_tela, (255, 190, 150), 540, 880, 0.12 + 0.03 * math.sin(t * 5))
        return img

    # ================================================ CORREDOR DAS SALAS
    VP = (540, 860)

    def _prep_corredor(self):
        img = Image.new("RGB", (W, H), PETROLEO)
        d = ImageDraw.Draw(img)
        vx, vy = self.VP
        # parede do fundo (porta da sala 7)
        fx0, fy0, fx1, fy1 = 380, 560, 700, 1080
        self.fundo_corr = (fx0, fy0, fx1, fy1)
        d.rectangle((fx0, fy0, fx1, fy1), fill=PETROLEO_CL)
        # teto, chão e paredes em perspectiva
        d.polygon([(0, 0), (W, 0), (fx1, fy0), (fx0, fy0)], fill=PETROLEO_ESC)
        d.polygon([(0, H), (W, H), (fx1, fy1), (fx0, fy1)], fill=(16, 50, 64))
        d.polygon([(0, 0), (fx0, fy0), (fx0, fy1), (0, H)], fill=PETROLEO)
        d.polygon([(W, 0), (fx1, fy0), (fx1, fy1), (W, H)], fill=_tom(PETROLEO, 0.85))
        # losangos mostarda no carpete
        for j in range(1, 12):
            f0 = (j / 12) ** 1.8
            f1 = ((j + 0.5) / 12) ** 1.8
            ya, yb = fy1 + (H - fy1) * f0, fy1 + (H - fy1) * f1
            for i in (-2, -1, 0, 1, 2):
                xa = vx + i * (fx1 - fx0) / 4 * (1 + 3.0 * f0)
                xb = vx + i * (fx1 - fx0) / 4 * (1 + 3.0 * f1)
                ym = (ya + yb) / 2
                larg = 20 * (1 + 3 * f0)
                d.polygon([(xa, ya), ((xa + xb) / 2 + larg, ym), (xb, yb), ((xa + xb) / 2 - larg, ym)], fill=MOSTARDA_ESC)
        _tex(img, (0, fy1, W, H), 0.12, 61, 2, 2)
        # rodapé com fita de LED (acesa em desenhar)
        # portas laterais SALA 5 (esq.) e SALA 6 (dir.)
        def porta_lateral(lado, num):
            if lado < 0:
                pts = [(110, 640), (290, 690), (290, 1130), (110, 1300)]
            else:
                pts = [(W - 110, 640), (W - 290, 690), (W - 290, 1130), (W - 110, 1300)]
            d.polygon(pts, fill=(40, 30, 34), outline=CONTORNO)
            px = (pts[0][0] + pts[1][0]) / 2
            d.polygon([(pts[0][0], 560), (pts[1][0], 620), (pts[1][0], 660), (pts[0][0], 610)], fill=(20, 20, 24))
            ft = fonte("black", 34)
            d.text((px - 60, 572), f"SALA {num}", font=ft, fill=CREME)
            d.ellipse((px - 34, 820, px + 4, 860), fill=(30, 40, 48), outline=LATAO, width=4)
        porta_lateral(-1, 5)
        porta_lateral(1, 6)
        # cartazes nas paredes
        d.polygon([(10, 380), (90, 400), (90, 560), (10, 560)], fill=(140, 60, 80), outline=LATAO)
        d.polygon([(W - 10, 380), (W - 90, 400), (W - 90, 560), (W - 10, 560)], fill=(60, 110, 140), outline=LATAO)
        # porta dupla da sala 7, com escotilhas
        d.rectangle((fx0 + 30, fy0 + 110, fx1 - 30, fy1), fill=(52, 30, 36), outline=CONTORNO, width=6)
        d.line(((fx0 + fx1) / 2, fy0 + 110, (fx0 + fx1) / 2, fy1), fill=CONTORNO, width=6)
        self.escotilhas = [((fx0 + fx1) / 2 - 70, fy0 + 230), ((fx0 + fx1) / 2 + 70, fy0 + 230)]
        for ex, ey in self.escotilhas:
            d.ellipse((ex - 38, ey - 38, ex + 38, ey + 38), fill=(10, 12, 18), outline=LATAO, width=6)
        for k in (-1, 1):
            d.rectangle(((fx0 + fx1) / 2 + k * 24 - 6, fy0 + 330, (fx0 + fx1) / 2 + k * 24 + 6, fy0 + 420), fill=LATAO)
        d.rounded_rectangle((fx0 + 40, fy0 + 20, fx1 - 40, fy0 + 90), radius=8, fill=(20, 20, 24), outline=CONTORNO, width=3)
        _texto_centro(d, (fx0 + fx1) / 2, fy0 + 26, "SALA 7", fonte("black", 50), CREME)
        # arandelas
        self.arandelas = [(60, 470), (W - 60, 470), (240, 560), (W - 240, 560)]
        for ax, ay in self.arandelas:
            d.chord((ax - 30, ay - 20, ax + 30, ay + 40), 0, 180, fill=LATAO, outline=CONTORNO, width=3)
        luz = _luz([(540, 600, 260, 200, (1.0, 0.4, 0.6), 0.5, 1.4)] +
                   [(ax, ay + 60, 220, 300, (1.0, 0.82, 0.55), 0.55, 1.5) for ax, ay in self.arandelas] +
                   [(540, 1080, 300, 400, (0.7, 0.8, 1.0), 0.3, 1.3)], (0.28, 0.32, 0.4))
        self.base_corredor = _iluminar(img, luz)

    def plano_corredor(self, t, lt, beat, estado):
        img = self.base_corredor.copy()
        d = ImageDraw.Draw(img)
        fx0, fy0, fx1, fy1 = self.fundo_corr
        # placa SILÊNCIO · SESSÃO EM ANDAMENTO, acesa em vermelho-magenta
        a = 1.0 if int(t * 1.4) % 3 else 0.6
        d.rounded_rectangle((fx0 - 20, fy0 - 100, fx1 + 20, fy0 - 10), radius=10, fill=(30, 6, 18), outline=CONTORNO, width=4)
        cor = _tom((255, 90, 150), a)
        _texto_centro(d, (fx0 + fx1) / 2, fy0 - 96, "SILÊNCIO", fonte("black", 42), cor)
        _texto_centro(d, (fx0 + fx1) / 2, fy0 - 50, "SESSÃO EM ANDAMENTO", fonte("xb", 28), cor)
        _brilhar(img, self.g_peq, MAGENTA, (fx0 + fx1) / 2, fy0 - 55, 0.6 * a)
        # escotilhas piscando a luz do filme
        f = _pisca(t, 1.0)
        d = ImageDraw.Draw(img)
        for ex, ey in self.escotilhas:
            d.ellipse((ex - 30, ey - 30, ex + 30, ey + 30), fill=_tom((190, 200, 230), f * 0.9))
            _brilhar(img, self.g_peq, (190, 200, 230), ex, ey, 0.45 * f)
        # luz do filme escapando por baixo da porta
        d = ImageDraw.Draw(img)
        d.polygon([(fx0 + 30, fy1), (fx1 - 30, fy1), (fx1 + 40, fy1 + 50), (fx0 - 40, fy1 + 50)],
                  fill=_tom((110, 120, 150), f))
        # arandelas com a chama elétrica tremendo; uma falha
        for k, (ax, ay) in enumerate(self.arandelas):
            g = 0.55 + 0.08 * math.sin(t * 9 + k)
            if k == 2 and (t % 3.3) < 0.25:
                g = 0.1
            _brilhar(img, self.g_peq, (255, 214, 150), ax, ay + 10, g)
        # fita de LED no rodapé, correndo para a sala 7
        d = ImageDraw.Draw(img)
        for lado in (-1, 1):
            for k in range(14):
                fr = ((k / 14) + t * 0.12) % 1.0
                yy = fy1 + (H - fy1) * fr ** 1.6
                xx = 540 + lado * ((fx1 - fx0) / 2 + (540 - (fx1 - fx0) / 2) * fr ** 1.6)
                rr = 3 + 8 * fr
                d.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(255, 200, 120))
        # um copo caído rolando devagar no carpete
        cx = 700 + math.sin(t * 0.8) * 20
        d.ellipse((cx - 50, 1560, cx + 50, 1600), fill=(200, 40, 100), outline=CONTORNO, width=4)
        d.polygon([(cx - 48, 1580), (cx + 90, 1556), (cx + 96, 1600), (cx - 46, 1600)], fill=(230, 220, 210), outline=CONTORNO)
        return img

    # ================================================ SALA (geral)
    TELA_SALA = (100, 420, 980, 840)
    FILEIRAS = [(900, 0.40), (980, 0.50), (1075, 0.61), (1190, 0.74), (1330, 0.90), (1500, 1.08)]  # A a F

    def _x_assento(self, n, s):
        """Posição x do assento n (1 a 14) numa fileira de escala s; corredor à direita."""
        return 540 + (n - 12) * 132 * s

    def _prep_sala(self):
        img = Image.new("RGB", (W, H), PETROLEO_ESC)
        d = ImageDraw.Draw(img)
        # paredes com painéis acústicos em perspectiva
        for k in range(8):
            xa = k * 60
            d.polygon([(xa, 300 + k * 40), (xa + 54, 300 + k * 40 + 6), (xa + 54, 1300 - k * 10), (xa, 1300 - k * 10)],
                      fill=_tom(PETROLEO, 0.9 + 0.08 * (k % 2)))
            xb = W - xa
            d.polygon([(xb, 300 + k * 40), (xb - 54, 300 + k * 40 + 6), (xb - 54, 1300 - k * 10), (xb, 1300 - k * 10)],
                      fill=_tom(PETROLEO, 0.85 + 0.08 * (k % 2)))
        # boca de cena: cortinas e moldura do telão
        x0, y0, x1, y1 = self.TELA_SALA
        d.rectangle((x0 - 70, y0 - 60, x1 + 70, y1 + 50), fill=(6, 8, 10))
        for lado, xc in ((-1, x0 - 40), (1, x1 + 40)):
            for k in range(6):
                xx = xc + lado * k * 22
                d.rectangle((xx - 14, y0 - 90, xx + 14, y1 + 120), fill=_tom(MAGENTA_ESC, 0.7 + 0.15 * (k % 2)))
        d.rectangle((x0 - 120, y0 - 110, x1 + 120, y0 - 60), fill=MAGENTA_ESC, outline=MOSTARDA_ESC, width=6)
        # palco e chão
        d.rectangle((0, y1 + 120, W, H), fill=(10, 26, 34))
        _tex(img, (0, 0, W, H), 0.06, 71, 3, 3)
        # placa SAÍDA lá na frente, à direita
        d.rounded_rectangle((x1 + 4, y1 + 140, x1 + 80, y1 + 180), radius=5, fill=(10, 60, 30))
        # degraus do corredor da direita
        for k, (fy, s) in enumerate(self.FILEIRAS):
            xa = min(W - 2, self._x_assento(16.6, s))
            d.rectangle((xa, fy + 140 * s, W, fy + 160 * s), fill=(20, 40, 48))
        # fileiras de poltronas (A a F) vistas de trás
        letras = "ABCDEF"
        self.base_fileiras = []
        for i, (fy, s) in enumerate(self.FILEIRAS):
            for n in range(4, 17):
                if n == 12:
                    continue  # a coluna 12 é desenhada em desenhar (balança e abaixa)
                cx = self._x_assento(n, s)
                _encosto(d, cx, fy, s, luz=0.6 + 0.08 * i)
            d.text((max(8, self._x_assento(3.3, s)), fy + 40 * s), letras[i], font=fonte("black", int(40 * s)), fill=MOSTARDA_CL)
        luz = _luz([(540, 620, 700, 520, LUZ_FILME, 0.75, 1.3),
                    (540, 1200, 900, 800, LUZ_FILME, 0.35, 1.2),
                    (x1 + 40, y1 + 160, 200, 150, (0.3, 1.0, 0.5), 0.4, 1.4)], (0.3, 0.34, 0.42))
        self.base_sala = _iluminar(img, luz)
        # facho do projetor: do alto (cabine atrás de você) até o telão
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(500, -40), (580, -40), (x1, y0 + 20), (x0, y0 + 20)], fill=60)
        self.m_facho = m.filter(ImageFilter.GaussianBlur(26))
        self.poeira_facho = [(random.Random(k).uniform(0, 1), random.Random(k + 99).uniform(0, 1)) for k in range(60)]

    def _poeira_no_facho(self, d, t, topo, base, x_topo, x_base, n=40, cor=(220, 226, 245)):
        for k, (u, v) in enumerate(self.poeira_facho[:n]):
            fr = (v + t * 0.03 * (1 + u)) % 1.0
            yy = topo + (base - topo) * fr
            larg = x_topo[1] - x_topo[0] + (x_base[1] - x_base[0] - (x_topo[1] - x_topo[0])) * fr
            x0 = x_topo[0] + (x_base[0] - x_topo[0]) * fr
            xx = x0 + larg * ((u + math.sin(t * 0.4 + k) * 0.03) % 1.0)
            r = 1.5 + 2 * u
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=cor)

    def _coluna12(self, img, d, t, lt, beat, estado, fileiras, x_de):
        """Assentos 12 de cada fileira: os que já abaixaram ficam com a marca, o último balança e solta poeira."""
        n = estado.get("assentos", 0)
        letras = "ABCDEF"
        for i, (fy, s) in enumerate(fileiras):
            cx = x_de(12, s)
            abaixada = i < n
            balanca = 0.0
            if abaixada and i == n - 1 and "assentos" in beat:
                atraso = i * 0.0
                balanca = math.exp(-max(0.0, lt - atraso) * 3) * math.sin(lt * 22) * 10 * s
            _encosto(d, cx + balanca, fy + abs(balanca) * 0.5, s, luz=0.68 + 0.08 * i,
                     numero=f"{letras[i]}12" if s > 0.55 else None, f_num=fonte("black", max(10, int(26 * s))),
                     abaixada=abaixada)
            if abaixada and i == n - 1 and "assentos" in beat and lt < 2.5:
                for k in range(10):  # poeira do veludo subindo
                    fr = min(1.0, lt / 2.5)
                    px = cx + math.sin(k * 1.7) * 60 * s * (0.4 + fr)
                    py = fy - 20 * s - fr * 120 * s - k * 6 * s
                    r = (4 + k % 3 * 2) * s * (1 - fr * 0.5)
                    d.ellipse((px - r, py - r, px + r, py + r), fill=(200, 190, 160))

    def plano_sala(self, t, lt, beat, estado):
        img = self.base_sala.copy()
        x0, y0, x1, y1 = self.TELA_SALA
        modo = self._modo_atriz(beat)
        q = self._quadro_filme(t, modo, estado.get("fora_do_filme"), beat.get("voz") == "atriz")
        q = q.resize((x1 - x0, y1 - y0), Image.BILINEAR)
        img.paste(q, (x0, y0))
        f = _pisca(t)
        _brilhar(img, self.g_tela, (190, 200, 230), 540, 640, 0.22 * f)
        # facho com poeira
        img.paste((214, 222, 245), (0, 0), _ganho(self.m_facho, 0.9 + 0.2 * math.sin(t * 7)))
        d = ImageDraw.Draw(img)
        self._poeira_no_facho(d, t, 0, y0, (500, 580), (x0, x1))
        # luzes de degrau
        for k, (fy, s) in enumerate(self.FILEIRAS):
            xa = self._x_assento(16.7, s)
            if xa > W - 20:
                continue
            g = 0.6 + 0.3 * math.sin(t * 2 + k)
            d.ellipse((xa + 10, fy + 136 * s, xa + 10 + 16 * s, fy + 152 * s), fill=_tom((255, 190, 90), g))
        # coluna 12
        self._coluna12(img, d, t, lt, beat, estado, self.FILEIRAS, self._x_assento)
        # placa SAÍDA verde lá na frente
        g = 1.0 if not beat.get("saida_pisca") or int(t * 8) % 2 else 0.2
        d.text((x1 + 10, y1 + 144), "SAÍDA", font=fonte("black", 24), fill=_tom(VERDE, g))
        _brilhar(img, self.g_peq, VERDE, x1 + 42, y1 + 160, 0.5 * g)
        return img

    # ================================================ TELA (close do telão)
    TELA_CLOSE = (40, 250, 1040, 1250)

    def _prep_tela(self):
        img = Image.new("RGB", (W, H), (4, 6, 8))
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.TELA_CLOSE
        # cortinas nas bordas
        for lado in (-1, 1):
            for k in range(5):
                xx = (x0 - 10 - k * 14) if lado < 0 else (x1 + 10 + k * 14)
                d.rectangle((xx - 12, 0, xx + 12, 1400), fill=_tom(MAGENTA_ESC, 0.55 + 0.15 * (k % 2)))
        # topo das poltronas da fileira A, recortadas contra a luz do telão
        for n in range(-1, 9):
            cx = n * 140 + 40
            d.rounded_rectangle((cx - 62, 1430, cx + 62, 1700), radius=40, fill=(30, 24, 10), outline=CONTORNO, width=5)
            d.line((cx - 50, 1440, cx + 50, 1440), fill=_tom(MOSTARDA, 0.8), width=6)
        d.rectangle((0, 1640, W, H), fill=(6, 8, 10))
        luz = _luz([(540, 1300, 900, 300, LUZ_FILME, 0.6, 1.3)], (0.4, 0.42, 0.5))
        self.base_tela = _iluminar(img, luz)
        # máscara do "estufar": sombra e brilho de tecido empurrado
        self.m_estufa = _radial(340, 1.3, 300)

    def plano_tela(self, t, lt, beat, estado):
        img = self.base_tela.copy()
        x0, y0, x1, y1 = self.TELA_CLOSE
        modo = self._modo_atriz(beat)
        q = self._quadro_filme(t, modo, estado.get("fora_do_filme"), beat.get("voz") == "atriz")
        q = q.resize((x1 - x0, y1 - y0), Image.BILINEAR)
        if modo == "estufa":  # o pano estufa pra fora: deforma o centro do quadro
            k = _ease(lt / 1.2) * (0.9 + 0.1 * math.sin(t * 5))
            arr = np.asarray(q)
            hh, ww = arr.shape[:2]
            yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
            cx, cy = ww * 0.72, hh * 0.5
            dx, dy = xx - cx, yy - cy
            r = np.sqrt(dx ** 2 + dy ** 2) / (ww * 0.42)
            fator = 1 - 0.35 * k * np.clip(1 - r, 0, 1) ** 2
            sx = np.clip(cx + dx * fator, 0, ww - 1).astype(np.int32)
            sy = np.clip(cy + dy * fator, 0, hh - 1).astype(np.int32)
            q = Image.fromarray(arr[sy, sx])
            sombra = Image.new("L", q.size, 0)
            sombra.paste(_ganho(self.m_estufa, 0.7 * k), (int(cx - 340 + 60), int(cy - 300 + 70)))
            q.paste((10, 12, 16), (0, 0), sombra)
            luzm = Image.new("L", q.size, 0)
            luzm.paste(_ganho(self.m_estufa, 0.55 * k), (int(cx - 340 - 40), int(cy - 300 - 50)))
            q.paste((245, 248, 255), (0, 0), luzm)
            dq = ImageDraw.Draw(q)
            for a in range(10):  # rugas do pano em volta da mão
                ang = a * math.pi / 5 + 0.2
                r0, r1 = 180, 330 + 40 * math.sin(a)
                dq.line((cx + math.cos(ang) * r0, cy + math.sin(ang) * r0, cx + math.cos(ang) * r1,
                         cy + math.sin(ang) * r1), fill=(70, 74, 84), width=3)
        img.paste(q, (x0, y0))
        # contorno preto da máscara do telão e furinhos do pano perfurado
        d = ImageDraw.Draw(img)
        d.rectangle((x0, y0, x1, y1), outline=(2, 2, 4), width=10)
        f = _pisca(t, 3.0)
        _brilhar(img, self.g_tela, (200, 210, 240), 540, 1320, 0.28 * f)
        # cabeça das poltronas balançando de leve com a luz
        if modo in ("grita", "estufa"):
            _escurecer(img, 0.0)
        return img

    # ================================================ FILEIRA (POV da G12)
    FIL_POV = [(820, 0.38), (900, 0.48), (1000, 0.6), (1120, 0.76), (1260, 0.96), (1440, 1.22)]  # A a F

    def _x_pov(self, n, s):
        return 540 + (n - 12) * 150 * s

    def _prep_fileira(self):
        img = Image.new("RGB", (W, H), PETROLEO_ESC)
        d = ImageDraw.Draw(img)
        self.tela_fil = (-60, 280, 1140, 720)
        x0, y0, x1, y1 = self.tela_fil
        d.rectangle((0, 230, W, y1 + 40), fill=(4, 6, 8))
        d.rectangle((0, y1 + 40, W, H), fill=(10, 24, 32))
        _tex(img, (0, 0, W, H), 0.06, 81, 3, 3)
        for i, (fy, s) in enumerate(self.FIL_POV):
            for n in range(5, 20):
                if n == 12:
                    continue
                _encosto(d, self._x_pov(n, s), fy, s, luz=0.62 + 0.07 * i)
        # corredor com luzes de degrau à direita
        for i, (fy, s) in enumerate(self.FIL_POV):
            xa = min(W - 2, self._x_pov(16.6, s))
            d.rectangle((xa, fy + 150 * s, W, fy + 170 * s), fill=(24, 44, 52))
        luz = _luz([(540, 500, 800, 400, LUZ_FILME, 0.8, 1.3),
                    (540, 1100, 900, 700, LUZ_FILME, 0.35, 1.2)], (0.3, 0.33, 0.42))
        self.base_fileira = _iluminar(img, luz)
        # balde de pipoca (pré-desenhado)
        b = Image.new("RGBA", (560, 520), (0, 0, 0, 0))
        db = ImageDraw.Draw(b)
        db.polygon([(40, 140), (520, 140), (460, 520), (100, 520)], fill=CREME, outline=CONTORNO)
        for k in range(5):
            xa = 40 + k * 112
            db.polygon([(xa + 20, 140), (xa + 72, 140), (xa + 70 - k * 6 + 30, 520), (xa + 28 - k * 6 + 30, 520)],
                       fill=MAGENTA)
        db.line([(40, 140), (100, 520), (460, 520), (520, 140)], fill=CONTORNO, width=8)
        db.rounded_rectangle((30, 120, 530, 160), radius=14, fill=CREME, outline=CONTORNO, width=6)
        r = random.Random(3)
        for _ in range(120):
            px, py = r.uniform(60, 500), r.uniform(40, 140)
            if abs(px - 280) / 240 + (140 - py) / 120 > 1.15:
                continue
            rr = r.uniform(14, 22)
            db.ellipse((px - rr, py - rr, px + rr, py + rr), fill=PIPOCA, outline=(180, 150, 100), width=2)
        self.balde = b

    def plano_fileira(self, t, lt, beat, estado):
        img = self.base_fileira.copy()
        x0, y0, x1, y1 = self.tela_fil
        modo = self._modo_atriz(beat)
        q = self._quadro_filme(t, modo, estado.get("fora_do_filme"), beat.get("voz") == "atriz")
        q = q.resize((x1 - x0, int((x1 - x0) * self.FH / self.FW)), Image.BILINEAR)
        top = (q.height - (y1 - y0)) // 2
        img.paste(q.crop((0, top, q.width, top + (y1 - y0))), (x0, y0))
        f = _pisca(t, 7)
        _brilhar(img, self.g_tela, (190, 200, 235), 540, 760, 0.25 * f)
        d = ImageDraw.Draw(img)
        self._coluna12(img, d, t, lt, beat, estado, self.FIL_POV, self._x_pov)
        for i, (fy, s) in enumerate(self.FIL_POV):
            xa = self._x_pov(16.8, s)
            g = 0.55 + 0.3 * math.sin(t * 2.2 + i)
            d.ellipse((xa + 8, fy + 148 * s, xa + 8 + 18 * s, fy + 166 * s), fill=_tom((255, 190, 90), g))
        # silhueta das suas pernas e o balde no colo, segurado pelas mãos
        tensao = max(0.0, (estado.get("bpm", 100) - 100) / 50)
        tr = math.sin(t * 29) * 3 * tensao
        d.polygon([(150, H), (330, 1500), (750, 1500), (930, H)], fill=(30, 34, 46))
        bx, by = 260 + tr, 1340 + math.sin(t * 1.2) * 6
        img.paste(self.balde, (int(bx), int(by)), self.balde)
        d = ImageDraw.Draw(img)
        # pipoca que pula do balde quando ele treme
        if tensao > 0.3:
            for k in range(3):
                fase = (t * 1.6 + k * 0.33) % 1.0
                px = bx + 200 + k * 70
                py = by + 60 - math.sin(fase * math.pi) * 80
                d.ellipse((px - 12, py - 12, px + 12, py + 12), fill=PIPOCA, outline=(180, 150, 100), width=2)
        for lado in (-1, 1):
            hx = bx + 280 + lado * 290 + tr
            hy = by + 300
            d.rounded_rectangle((hx - 110, hy + 120, hx + 110, H + 40), radius=50, fill=MANGA, outline=CONTORNO, width=8)
            d.rounded_rectangle((hx - 90, hy - 40, hx + 90, hy + 160), radius=60, fill=PELE, outline=CONTORNO, width=8)
            for k in range(4):  # dedos agarrando o balde
                fy = hy - 30 + k * 40
                fx = hx - lado * 80
                d.rounded_rectangle((min(fx, fx - lado * 70), fy, max(fx, fx - lado * 70), fy + 36), radius=18,
                                    fill=PELE, outline=CONTORNO, width=6)
        # copo no porta-copos à direita, com o canudo balançando
        d.rounded_rectangle((900, 1180, 1040, 1420), radius=12, fill=MAGENTA, outline=CONTORNO, width=6)
        d.ellipse((900, 1160, 1040, 1200), fill=CREME, outline=CONTORNO, width=5)
        cang = math.sin(t * 1.5) * 4
        d.line((970, 1180, 990 + cang, 1060), fill=CONTORNO, width=14)
        d.line((970, 1180, 990 + cang, 1060), fill=(255, 255, 255), width=8)
        return img

    # ================================================ POLTRONA (de lado: a G11)
    def _prep_poltrona(self):
        img = Image.new("RGB", (W, H), PETROLEO_ESC)
        d = ImageDraw.Draw(img)
        # fileira da frente (F) desfocada lá no fundo e o telão no alto à esquerda
        d.rectangle((0, 0, 360, 420), fill=(150, 160, 186))
        for k in range(6):
            cx = 420 + k * 150
            d.rounded_rectangle((cx - 60, 640, cx + 60, 900), radius=30, fill=_tom(MOSTARDA, 0.45), outline=CONTORNO, width=4)
        _tex(img, (0, 0, W, H), 0.06, 91, 3, 3)
        # encosto da G11 de lado (alto, à esquerda do quadro)
        d.rounded_rectangle((90, 430, 330, 1420), radius=70, fill=MOSTARDA_ESC, outline=CONTORNO, width=8)
        d.rounded_rectangle((120, 450, 320, 1380), radius=60, fill=MOSTARDA, outline=CONTORNO, width=5)
        for k in range(4):
            d.line((150, 560 + k * 200, 300, 560 + k * 200), fill=_tom(MOSTARDA, 0.72), width=6)
        _tex(img, (120, 450, 320, 1380), 0.12, 92, 2, 6)
        # chão e pé de ferro da poltrona
        d.rectangle((0, 1640, W, H), fill=(12, 26, 34))
        d.polygon([(330, 1300), (380, 1300), (420, 1660), (300, 1660)], fill=(40, 40, 46), outline=CONTORNO)
        # braço entre G11 e G12 (primeiro plano, embaixo), com a plaqueta G 12 e o porta-copos
        d.rounded_rectangle((300, 1380, 1120, 1560), radius=40, fill=(60, 40, 26), outline=CONTORNO, width=8)
        d.rounded_rectangle((300, 1380, 1120, 1430), radius=20, fill=(96, 66, 42))
        d.ellipse((380, 1396, 520, 1450), fill=(20, 16, 14), outline=LATAO, width=6)  # porta-copos
        d.rounded_rectangle((640, 1460, 820, 1530), radius=8, fill=LATAO, outline=CONTORNO, width=5)
        _texto_centro(d, 730, 1466, "G 12", fonte("black", 48), (50, 34, 10))
        d.rounded_rectangle((150, 1120, 290, 1180), radius=6, fill=LATAO, outline=CONTORNO, width=4)
        _texto_centro(d, 220, 1124, "G 11", fonte("black", 40), (50, 34, 10))
        luz = _luz([(180, 200, 600, 700, LUZ_FILME, 0.7, 1.3),
                    (540, 1200, 700, 700, LUZ_FILME, 0.25, 1.2)], (0.3, 0.32, 0.42))
        self.base_poltrona = _iluminar(img, luz)

    def plano_poltrona(self, t, lt, beat, estado):
        img = self.base_poltrona.copy()
        d = ImageDraw.Draw(img)
        # o assento da G11: levantado (em pé) ou abaixando sozinho
        abaixa = 0.0
        if estado.get("g11"):
            abaixa = _ease(lt / 0.7) if beat.get("g11") else 1.0
        px, py = 330, 1300  # dobradiça
        ang = math.radians(90 - 90 * abaixa)  # 90 = em pé, 0 = abaixado (aponta pra direita)
        comp, esp = 330, 90
        dx, dy = math.cos(ang), -math.sin(ang)
        nx, ny = -dy, dx
        pts = [(px, py), (px + dx * comp, py + dy * comp), (px + dx * comp + nx * esp, py + dy * comp + ny * esp),
               (px + nx * esp, py + ny * esp)]
        d.polygon(pts, fill=MOSTARDA_ESC, outline=CONTORNO)
        d.line(pts + [pts[0]], fill=CONTORNO, width=8)
        if abaixa > 0.95:  # o veludo afundado: alguém sentado
            d.ellipse((px + 70, py - 30, px + 270, py + 40), fill=_tom(MOSTARDA_ESC, 0.6))
            d.line((px + 40, py - 6, px + 300, py - 6), fill=_tom(MOSTARDA_CL, 0.9), width=4)
        if beat.get("g11") and 0.5 < lt < 2.5:
            fr = (lt - 0.5) / 2
            for k in range(12):
                pxx = px + 80 + k * 20 + math.sin(k * 3 + t) * 10
                pyy = py - 30 - fr * 160 - (k % 4) * 14
                r = 5 * (1 - fr * 0.6)
                d.ellipse((pxx - r, pyy - r, pxx + r, pyy + r), fill=(200, 190, 160))
        # telão tremendo no alto (o filme continua passando)
        q = self._quadro_filme(t, self._modo_atriz(beat), estado.get("fora_do_filme"), beat.get("voz") == "atriz")
        q = q.resize((720, 667), Image.BILINEAR).crop((300, 120, 660, 540))
        img.paste(Image.blend(q, Image.new("RGB", q.size, (60, 66, 84)), 0.35), (0, 0))
        f = _pisca(t, 4)
        _brilhar(img, self.g_tela, (190, 200, 235), 180, 220, 0.3 * f)
        # sua mão no braço da poltrona (POV), apertando com a tensão
        tensao = max(0.0, (estado.get("bpm", 100) - 100) / 50)
        tr = math.sin(t * 31) * 3 * tensao
        hx, hy = 880 + tr, 1330
        d = ImageDraw.Draw(img)
        d.polygon([(hx + 40, hy + 30), (W + 60, hy - 100), (W + 60, hy + 180), (hx + 60, hy + 170)], fill=MANGA, outline=CONTORNO)
        d.rounded_rectangle((hx - 120, hy - 10, hx + 80, hy + 140), radius=60, fill=PELE, outline=CONTORNO, width=8)
        for k in range(4):
            fx = hx - 110 + k * 46
            d.rounded_rectangle((fx - 20, hy + 60, fx + 20, hy + 150 + (k % 2) * 10), radius=20, fill=PELE, outline=CONTORNO, width=6)
        d.ellipse((hx - 60, hy + 10, hx + 30, hy + 60), fill=_tom(PELE, 1.12))
        # a lanterna acende na G11, apontada pra sua cara
        if estado.get("lanterna"):
            k = _ease(lt / 0.25) if beat.get("lanterna") else 1.0
            lx, ly = 250, 860
            d.polygon([(lx - 70, ly - 10), (lx - 140, ly + 120), (lx - 40, ly + 150), (lx + 10, ly + 40)], fill=(14, 30, 40),
                      outline=CONTORNO)  # manga do uniforme
            for b_ in range(3):
                d.ellipse((lx - 100 + b_ * 20, ly + 40 + b_ * 30, lx - 86 + b_ * 20, ly + 54 + b_ * 30), fill=LATAO)
            d.rounded_rectangle((lx - 30, ly - 40, lx + 90, ly + 10), radius=10, fill=(110, 110, 116), outline=CONTORNO, width=4)
            _brilhar(img, self.g_lanterna, (255, 244, 214), lx + 110, ly - 16, 1.0 * k)
            _clarear(img, (255, 248, 230), 0.18 * k)
        return img

    # ================================================ LANTERNINHA (corredor lateral da sala)
    def _prep_lanterninha(self):
        img = Image.new("RGB", (W, H), PETROLEO_ESC)
        d = ImageDraw.Draw(img)
        # parede acústica à direita, degraus descendo para a esquerda
        for k in range(10):
            d.rectangle((560 + k * 56, 0, 610 + k * 56, 1500), fill=_tom(PETROLEO, 0.85 + 0.12 * (k % 2)))
        self.degraus = []
        for k in range(9):
            yy = 1900 - k * 110
            larg = 560 - k * 30
            x0 = 40 + k * 22
            d.polygon([(x0, yy), (x0 + larg, yy), (x0 + larg, yy - 40), (x0, yy - 40)], fill=(18, 48, 60), outline=CONTORNO)
            d.rectangle((x0, yy - 110, x0 + larg, yy - 40), fill=(10, 30, 40))
            self.degraus.append((x0, yy, larg))
        # ponta das poltronas à esquerda
        for k in range(6):
            yy = 1500 - k * 150
            d.rounded_rectangle((-80, yy - 200 + k * 10, 60 - k * 8, yy), radius=30, fill=_tom(MOSTARDA, 0.5), outline=CONTORNO, width=4)
        # placa SAÍDA pequena lá no fundo e o corrimão
        d.line((600, 300, 600, 1500), fill=LATAO, width=10)
        d.rounded_rectangle((760, 200, 960, 260), radius=6, fill=(10, 50, 24), outline=CONTORNO, width=3)
        _texto_centro(d, 860, 206, "SAÍDA", fonte("black", 40), VERDE)
        luz = _luz([(0, 400, 700, 900, LUZ_FILME, 0.7, 1.2), (860, 230, 300, 200, (0.3, 1.0, 0.5), 0.4, 1.4)],
                   (0.26, 0.3, 0.38))
        self.base_lanterninha = _iluminar(img, luz)

    def _lanterninha(self, img, cx, cy, esc, t, falando, sorriso=True):
        # saiu do filme: tudo nele é preto e branco (cinza-prata), sem nenhuma cor
        personagem(img, cx, cy, esc, t, pele=(184, 188, 198), cabelo=(150, 152, 158), roupa=(40, 44, 54),
                   falando=falando, olhar=(0.25, 0.1), expressao="sorriso" if sorriso else "medo")
        d = ImageDraw.Draw(img)
        s = esc
        d.rectangle((cx - 140 * s, cy - 150 * s, cx + 140 * s, cy - 104 * s), fill=(34, 38, 46), outline=CONTORNO, width=max(3, int(6 * s)))
        d.chord((cx - 120 * s, cy - 220 * s, cx + 120 * s, cy - 90 * s), 180, 360, fill=(46, 50, 60), outline=CONTORNO, width=max(3, int(6 * s)))
        d.ellipse((cx - 18 * s, cy - 186 * s, cx + 18 * s, cy - 150 * s), fill=FILME)
        for k in range(3):
            d.ellipse((cx - 10 * s, cy + 270 * s + k * 70 * s, cx + 10 * s, cy + 290 * s + k * 70 * s), fill=FILME)
        d.rounded_rectangle((cx + 120 * s, cy + 210 * s, cx + 240 * s, cy + 250 * s), radius=int(10 * s), fill=(70, 70, 80))
        d.rounded_rectangle((cx + 150 * s, cy + 220 * s, cx + 270 * s, cy + 280 * s), radius=int(14 * s), fill=(184, 188, 198), outline=CONTORNO, width=max(2, int(5 * s)))
        d.rounded_rectangle((cx + 120 * s, cy + 400 * s, cx + 260 * s, cy + 590 * s), radius=int(20 * s), fill=(70, 74, 84), outline=CONTORNO, width=max(2, int(4 * s)))
        _texto_centro(d, cx + 190 * s, cy + 420 * s, "CINE", fonte("black", max(10, int(26 * s))), FILME)
        _texto_centro(d, cx + 190 * s, cy + 452 * s, "AURORA", fonte("black", max(10, int(26 * s))), FILME)
        return (cx + 270 * s, cy + 250 * s)

    def plano_lanterninha(self, t, lt, beat, estado):
        img = self.base_lanterninha.copy()
        d = ImageDraw.Draw(img)
        for k, (x0, yy, larg) in enumerate(self.degraus):
            g = 0.5 + 0.35 * math.sin(t * 2.5 - k * 0.6)
            d.rounded_rectangle((x0 + 20, yy - 12, x0 + larg - 20, yy - 4), radius=4, fill=_tom((255, 190, 90), g))
        pos = beat.get("lanterninha", "perto")
        f = _pisca(t, 6)
        _brilhar(img, self.g_tela, (190, 200, 235), 0, 500, 0.2 * f)
        if pos == "longe":
            cx, cy, esc = 330 + math.sin(t * 0.8) * 6, 760, 0.62
        else:
            avanca = _ease(lt / 1.5)
            cx, cy, esc = 400 + math.sin(t * 0.8) * 6, 760 - 40 * avanca, 1.0 + 0.12 * avanca
        lx, ly = self._lanterninha(img, cx, cy, esc, t, beat.get("voz") == "lanterninha")
        # facho da lanterna varrendo os degraus até a câmera
        varre = math.sin(t * 0.9) * 0.25
        camada = Image.new("L", (W, H), 0)
        alvo_x = 600 + varre * 600
        ImageDraw.Draw(camada).polygon([(lx, ly - 10), (lx, ly + 40), (alvo_x + 360, H), (alvo_x - 260, H)], fill=70)
        img.paste((255, 240, 200), (0, 0), camada.filter(ImageFilter.GaussianBlur(20)))
        _brilhar(img, self.g_peq, (255, 244, 214), lx, ly + 10, 0.95)
        return img

    # ================================================ INGRESSO (mãos do POV)
    def _prep_ingresso(self):
        fundo = self.base_fileira.filter(ImageFilter.GaussianBlur(14))
        self.fundo_ingresso = Image.blend(fundo, Image.new("RGB", (W, H), (4, 6, 10)), 0.35)
        tw, th = 860, 500
        tk = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        d = ImageDraw.Draw(tk)
        d.rounded_rectangle((0, 0, tw, th), radius=18, fill=(246, 238, 220, 255), outline=(40, 30, 30, 255), width=5)
        d.rounded_rectangle((0, 0, tw, 96), radius=18, fill=MAGENTA + (255,))
        d.rectangle((0, 60, tw, 96), fill=MAGENTA + (255,))
        d.text((30, 18), "CINE AURORA", font=fonte("black", 56), fill=(255, 240, 248, 255))
        d.text((tw - 240, 30), "SALA 7", font=fonte("black", 46), fill=(255, 240, 248, 255))
        for k in range(14):  # picote do canhoto
            d.ellipse((646, 110 + k * 24, 656, 120 + k * 24), fill=(170, 160, 150, 255))
        d.text((30, 112), TITULO_FILME + " (1983)", font=fonte("black", 40), fill=(40, 30, 40, 255))
        d.text((30, 166), "SESSÃO 23:00 · SESSÃO ÚNICA", font=fonte("xb", 30), fill=(90, 70, 80, 255))
        d.rounded_rectangle((26, 220, 620, 330), radius=12, fill=(250, 230, 160, 255), outline=(120, 90, 20, 255), width=4)
        d.text((44, 226), "FILEIRA", font=fonte("xb", 28), fill=(90, 70, 20, 255))
        d.text((44, 252), "G", font=fonte("black", 70), fill=(30, 20, 10, 255))
        d.text((250, 226), "ASSENTO", font=fonte("xb", 28), fill=(90, 70, 20, 255))
        d.text((250, 252), "12", font=fonte("black", 70), fill=(30, 20, 10, 255))
        d.text((30, 350), "23/12  ·  INTEIRA  ·  Nº 000001", font=fonte("xb", 28), fill=(90, 70, 80, 255))
        d.text((30, 390), "NÃO É PERMITIDO TROCAR DE LUGAR", font=fonte("black", 26), fill=MAGENTA_ESC + (255,))
        r = random.Random(12)
        x = 680
        while x < 830:  # código de barras no canhoto
            w = r.choice((3, 5, 8))
            d.rectangle((x, 130, x + w, 330), fill=(30, 24, 24, 255))
            x += w + r.choice((3, 5))
        d.text((690, 350), "G-12", font=fonte("black", 44), fill=(30, 20, 10, 255))
        self.ticket = tk

    def plano_ingresso(self, t, lt, beat, estado):
        img = self.fundo_ingresso.copy()
        tensao = max(0.0, (estado.get("bpm", 100) - 100) / 50)
        ang = 2.5 * math.sin(t * 1.2) + 1.0 * math.sin(t * 7.7) * (0.3 + tensao)
        tk = self.ticket.copy()
        f = _pisca(t, 8)  # a luz do telão tremendo no papel
        tk_rgb = Image.eval(tk.convert("RGB"), lambda v, f=f: int(min(255, v * (0.72 + 0.25 * f))))
        tk_rgb.putalpha(tk.split()[3])
        rot = tk_rgb.rotate(ang, expand=True, resample=Image.BICUBIC)
        cx, cy = 540, 820
        sombra = _ganho(rot.split()[3], 0.5)
        img.paste((0, 0, 0), (int(cx - rot.width / 2 + 16), int(cy - rot.height / 2 + 26)), sombra)
        img.paste(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)), rot)
        _brilhar(img, self.g_tela, (200, 210, 240), 540, 300, 0.2 * f)
        if beat.get("ocupado") and lt > 0.5:
            # carimbo vermelho por cima do assento: o lugar já está ocupado
            k = _ease((lt - 0.5) / 0.25)
            car = Image.new("RGBA", (620, 150), (0, 0, 0, 0))
            dc = ImageDraw.Draw(car)
            dc.rounded_rectangle((0, 0, 619, 149), radius=14, outline=(214, 30, 52, 255), width=10)
            dc.text((310, 75), "OCUPADO", font=fonte("black", 96), fill=(214, 30, 52, 255), anchor="mm")
            car = car.rotate(-8, expand=True, resample=Image.BICUBIC)
            car.putalpha(car.split()[3].point(lambda v: int(v * k)))
            img.paste(car, (int(cx - car.width / 2 + 40), int(cy - car.height / 2 + 20)), car)
        d = ImageDraw.Draw(img)
        tr = math.sin(t * 31) * 3 * tensao
        for lado in (-1, 1):
            bx = cx + lado * 400 + tr
            by = cy + 300 + math.sin(t * 1.4 + lado) * 6
            d.rounded_rectangle((bx - 150, by + 160, bx + 150, H + 40), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.rounded_rectangle((bx - 150, by + 160, bx + 150, by + 210), radius=20, fill=_tom(MANGA, 0.7))
            d.rounded_rectangle((bx - 110, by - 20, bx + 110, by + 220), radius=70, fill=PELE, outline=CONTORNO, width=8)
            d.ellipse((bx - 60, by + 130, bx + 60, by + 190), fill=_tom(PELE, 0.78))
            px0, py0 = bx - lado * 40, by + 40
            px1, py1 = bx - lado * 70, by - 60 + math.sin(t * 1.7 + lado) * 4
            d.line((px0, py0, px1, py1), fill=CONTORNO, width=74)
            d.ellipse((px1 - 37, py1 - 37, px1 + 37, py1 + 37), fill=CONTORNO)
            d.line((px0, py0, px1, py1), fill=PELE, width=58)
            d.ellipse((px1 - 29, py1 - 29, px1 + 29, py1 + 29), fill=PELE)
            d.ellipse((px1 - 16, py1 - 24, px1 + 16, py1 + 4), fill=_tom(PELE, 1.12))
        return img

    # ================================================ CABINE DE PROJEÇÃO
    def _prep_cabine(self):
        img = Image.new("RGB", (W, H), (26, 40, 46))
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.1, 101, 4, 4)
        # chão de cimento e rodapé
        d.rectangle((0, 1500, W, H), fill=(40, 44, 46))
        _tex(img, (0, 1500, W, H), 0.12, 102, 2, 2)
        # janelinha do facho (à direita) com o vidro
        self.janela = (820, 560, 1010, 760)
        x0, y0, x1, y1 = self.janela
        d.rectangle((x0 - 20, y0 - 20, x1 + 20, y1 + 20), fill=(60, 60, 64), outline=CONTORNO, width=6)
        d.rectangle(self.janela, fill=(10, 12, 18))
        # placas
        d.rounded_rectangle((60, 120, 520, 260), radius=10, fill=(200, 30, 50), outline=CONTORNO, width=5)
        _texto_centro(d, 290, 130, "CABINE DE PROJEÇÃO", fonte("black", 40), CREME)
        _texto_centro(d, 290, 190, "PROIBIDO ENTRAR", fonte("black", 46), CREME)
        d.rectangle((600, 160, 800, 420), fill=(236, 230, 210), outline=CONTORNO, width=4)  # folha da programação
        f = fonte("xb", 22)
        for k, s in enumerate(("SALA 7", "23:00", TITULO_FILME, "ROLO 1/3 ✓", "ROLO 2/3 ✓", "ROLO 3/3", "ESTREIA: 1983")):
            d.text((614, 174 + k * 34), s, font=f, fill=(40, 30, 30) if k < 6 else (30, 40, 120))
        # projetor 35 mm (corpo, lâmpada, lente apontando pra janelinha)
        d.rectangle((220, 1060, 520, 1500), fill=(50, 70, 76), outline=CONTORNO, width=8)  # pedestal
        d.rounded_rectangle((160, 720, 640, 1080), radius=26, fill=(70, 96, 104), outline=CONTORNO, width=8)  # corpo
        d.rounded_rectangle((260, 560, 600, 740), radius=20, fill=(60, 84, 92), outline=CONTORNO, width=8)  # lâmpada
        for k in range(6):
            d.rectangle((290 + k * 50, 590, 310 + k * 50, 700), fill=(24, 30, 34))
        self.grelha = (290, 590, 590, 700)
        d.rectangle((640, 840, 800, 920), fill=(40, 40, 44), outline=CONTORNO, width=6)  # lente
        d.ellipse((780, 830, 830, 930), fill=(30, 34, 40), outline=CONTORNO, width=6)
        self.lente = (810, 880)
        # bobinas: superior e inferior (raios em desenhar)
        self.bobinas = [(300, 420, 190), (420, 1240, 150)]
        # latas de filme empilhadas e a cadeira com o paletó do lanterninha
        for k in range(4):
            yy = 1460 - k * 46
            d.ellipse((640, yy - 20, 860, yy + 30), fill=(150, 150, 156), outline=CONTORNO, width=4)
        d.rounded_rectangle((650, 1300, 850, 1330), radius=5, fill=(236, 230, 210))
        d.text((664, 1300), TITULO_FILME, font=fonte("black", 22), fill=(40, 30, 30))
        d.rectangle((880, 1100, 1060, 1140), fill=(60, 40, 30), outline=CONTORNO, width=4)  # assento da cadeira
        d.rectangle((1030, 860, 1060, 1500), fill=(60, 40, 30), outline=CONTORNO, width=4)
        d.rectangle((890, 1140, 910, 1500), fill=(60, 40, 30))
        d.polygon([(900, 880), (1060, 870), (1070, 1160), (930, 1170)], fill=(16, 40, 52), outline=CONTORNO)  # paletó
        for k in range(3):
            d.ellipse((960, 940 + k * 60, 976, 956 + k * 60), fill=LATAO)
        d.ellipse((860, 1060, 920, 1100), fill=(230, 226, 214), outline=CONTORNO, width=3)  # caneca no chão
        luz = _luz([(420, 640, 500, 400, (1.0, 0.8, 0.55), 0.5, 1.4),
                    (920, 660, 400, 400, LUZ_FILME, 0.4, 1.3)], (0.34, 0.38, 0.44))
        self.base_cabine = _iluminar(img, luz)

    def plano_cabine(self, t, lt, beat, estado):
        img = self.base_cabine.copy()
        d = ImageDraw.Draw(img)
        off = estado.get("projetor_off")
        # bobinas: giram com o projetor ligado; desligado, param
        vel = 0.0 if off else 1.0
        for k, (cx, cy, r) in enumerate(self.bobinas):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(120, 124, 130), outline=CONTORNO, width=6)
            d.ellipse((cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86), fill=(36, 30, 28))  # filme enrolado
            a0 = t * 2.4 * vel * (1 if k == 0 else 1.3)
            for j in range(3):
                a = a0 + j * 2 * math.pi / 3
                d.pieslice((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), math.degrees(a), math.degrees(a) + 40,
                           fill=(120, 124, 130))
            d.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=(180, 180, 186), outline=CONTORNO, width=4)
        # a película passando da bobina de cima para o projetor e para a de baixo
        trem = 0 if off else math.sin(t * 40) * 2
        d.line((300 + 180, 420, 560, 760 + trem), fill=(30, 26, 24), width=8)
        d.line((520, 1080, 420 + 145, 1240 + trem), fill=(30, 26, 24), width=8)
        # lâmpada: grelha acesa (laranja) ou apagada
        x0, y0, x1, y1 = self.grelha
        g = 0.0 if off else 0.85 + 0.1 * math.sin(t * 17)
        if g > 0:
            _brilhar(img, self.g_janela, (255, 170, 80), (x0 + x1) / 2, (y0 + y1) / 2, g * 0.7)
            d = ImageDraw.Draw(img)
            for k in range(6):
                d.rectangle((292 + k * 50, 600, 308 + k * 50, 690), fill=_tom((255, 170, 80), g))
        # o facho saindo da lente pela janelinha (só com o projetor ligado)
        jx0, jy0, jx1, jy1 = self.janela
        if not off:
            camada = Image.new("L", (W, H), 0)
            lx, ly = self.lente
            ImageDraw.Draw(camada).polygon([(lx, ly - 20), (lx, ly + 20), (jx1, jy1 - 20), (jx1, jy0 + 20)], fill=110)
            img.paste((240, 236, 220), (0, 0), camada.filter(ImageFilter.GaussianBlur(10)))
            d = ImageDraw.Draw(img)
            self._poeira_no_facho(d, t, jy0 + 40, jy1 - 40, (lx, lx + 4), (jx1 - 10, jx1), n=14)
        # a janelinha pisca a luz do filme, ligado ou não (desligado: a luz vem da sala, ao contrário)
        f = _pisca(t, 9)
        d = ImageDraw.Draw(img)
        d.rectangle(self.janela, fill=_tom((170, 180, 210), f * (0.9 if off else 0.6)))
        _brilhar(img, self.g_janela, (190, 200, 235), (jx0 + jx1) / 2, (jy0 + jy1) / 2, (0.85 if off else 0.5) * f)
        if off:  # reflexo do filme no teto da cabine, tremendo
            camada = Image.new("L", (W, H), 0)
            ImageDraw.Draw(camada).polygon([(jx0, jy0), (jx0, jy1), (200, 40), (700, 0)], fill=int(70 * f))
            img.paste((190, 200, 235), (0, 0), camada.filter(ImageFilter.GaussianBlur(24)))
        # ventilador de parede girando
        d = ImageDraw.Draw(img)
        vx, vy = 960, 330
        d.ellipse((vx - 70, vy - 70, vx + 70, vy + 70), outline=(90, 96, 100), width=6)
        for j in range(3):
            a = t * (9 if not off else 3) + j * 2.094
            d.line((vx, vy, vx + math.cos(a) * 60, vy + math.sin(a) * 60), fill=(150, 156, 160), width=16)
        return img

    # ================================================ SAÍDA DE EMERGÊNCIA
    def _prep_saida(self):
        img = Image.new("RGB", (W, H), PETROLEO_ESC)
        d = ImageDraw.Draw(img)
        # borda do telão à esquerda (o filme é colado em desenhar), cortina
        self.tela_saida = (-200, 160, 300, 900)
        for k in range(7):
            xx = 320 + k * 24
            d.rectangle((xx - 14, 100, xx + 14, 1500), fill=_tom(MAGENTA_ESC, 0.5 + 0.15 * (k % 2)))
        # parede acústica
        for k in range(8):
            d.rectangle((500 + k * 72, 0, 560 + k * 72, 1560), fill=_tom(PETROLEO, 0.8 + 0.12 * (k % 2)))
        # porta corta-fogo
        self.porta = (540, 620, 960, 1560)
        x0, y0, x1, y1 = self.porta
        d.rectangle((x0 - 24, y0 - 24, x1 + 24, y1), fill=(50, 54, 58), outline=CONTORNO, width=6)
        d.rectangle(self.porta, fill=(70, 80, 86), outline=CONTORNO, width=6)
        _tex(img, self.porta, 0.06, 111, 3, 6)
        d.rounded_rectangle((x0 + 30, 1040, x1 - 30, 1100), radius=20, fill=(190, 196, 200), outline=CONTORNO, width=6)  # barra
        d.rectangle((x0 + 30, 1100, x0 + 60, 1130), fill=(120, 126, 130))
        d.rectangle((x1 - 60, 1100, x1 - 30, 1130), fill=(120, 126, 130))
        d.rounded_rectangle((x0 + 90, 760, x1 - 90, 840), radius=8, fill=(236, 230, 210), outline=CONTORNO, width=4)
        _texto_centro(d, (x0 + x1) / 2, 770, "EMPURRE A BARRA", fonte("black", 36), (150, 20, 30))
        # corrente com cadeado (prenúncio: a saída é presa por fora?) — só um elo pendurado
        # chão e faixa de rota de fuga
        d.rectangle((0, 1560, W, H), fill=(10, 24, 32))
        d.polygon([(560, 1600), (940, 1600), (1000, 1760), (500, 1760)], fill=(20, 70, 40))
        _texto_centro(d, 750, 1640, "← ROTA DE FUGA", fonte("black", 40), (150, 255, 180))
        # extintor
        d.rounded_rectangle((1000, 1200, 1060, 1420), radius=24, fill=(200, 30, 40), outline=CONTORNO, width=5)
        d.rectangle((1012, 1160, 1048, 1204), fill=(40, 40, 44))
        d.rectangle((990, 1060, 1070, 1140), fill=(200, 30, 40), outline=CONTORNO, width=4)
        luz = _luz([(0, 520, 600, 800, LUZ_FILME, 0.7, 1.3), (750, 520, 500, 600, (0.3, 1.0, 0.5), 0.35, 1.4)],
                   (0.26, 0.3, 0.36))
        self.base_saida = _iluminar(img, luz)

    def plano_saida(self, t, lt, beat, estado):
        img = self.base_saida.copy()
        x0, y0, x1, y1 = self.tela_saida
        modo = self._modo_atriz(beat)
        q = self._quadro_filme(t, modo, estado.get("fora_do_filme"), beat.get("voz") == "atriz")
        q = q.resize((x1 - x0, y1 - y0), Image.BILINEAR)
        img.paste(q.crop((-x0, 0, q.width, q.height)), (0, y0))
        f = _pisca(t, 10)
        _brilhar(img, self.g_tela, (190, 200, 235), 160, 600, 0.25 * f)
        # placa SAÍDA (caixa de luz verde) com o bonequinho correndo
        g = 1.0
        if beat.get("saida_pisca"):
            g = 1.0 if (t * 5) % 1.0 < 0.55 else 0.12
        d = ImageDraw.Draw(img)
        sx0, sy0, sx1, sy1 = 600, 430, 900, 560
        d.rectangle((sx0, sy0, sx1, sy1), fill=_tom((20, 120, 60), 0.4 + 0.6 * g), outline=CONTORNO, width=6)
        d.text((sx0 + 120, sy0 + 26), "SAÍDA", font=fonte("black", 64), fill=_tom((230, 255, 236), 0.3 + 0.7 * g))
        cx, cy = sx0 + 60, sy0 + 64
        cor = _tom((230, 255, 236), 0.3 + 0.7 * g)
        d.ellipse((cx - 10, cy - 40, cx + 10, cy - 20), fill=cor)
        d.line((cx, cy - 18, cx - 6, cy + 14), fill=cor, width=9)
        d.line((cx - 6, cy + 14, cx - 26, cy + 40), fill=cor, width=8)
        d.line((cx - 6, cy + 14, cx + 18, cy + 36), fill=cor, width=8)
        d.line((cx - 2, cy - 8, cx + 24, cy), fill=cor, width=7)
        d.line((cx - 2, cy - 8, cx - 28, cy - 2), fill=cor, width=7)
        _brilhar(img, self.g_verde, VERDE, 750, 560, 0.55 * g)
        _brilhar(img, self.g_verde, VERDE, 750, 1640, 0.3 * g)
        # cortina balançando de leve (o ar-condicionado)
        d = ImageDraw.Draw(img)
        for k in range(3):
            xx = 330 + k * 48 + math.sin(t * 1.3 + k) * 8
            d.line((xx, 100, xx + math.sin(t * 1.1 + k) * 14, 1500), fill=_tom(MAGENTA_ESC, 0.35), width=6)
        return img


    # ================================================ PENSÃO (Parte 2: o quarto de dentro do filme, em preto e branco)
    def _prep_pensao(self):
        img = Image.new("RGB", (W, H), (120, 120, 120))
        d = ImageDraw.Draw(img)
        # papel de parede listrado, rodapé, tábuas do piso
        for xx in range(0, W, 70):
            d.rectangle((xx, 0, xx + 34, 1250), fill=(150, 150, 150))
        for k in range(18):
            for xx in range(0, W, 70):
                d.ellipse((xx + 8, 60 + k * 66, xx + 24, 76 + k * 66), fill=(104, 104, 104))
        d.rectangle((0, 1180, W, 1250), fill=(70, 70, 70))
        d.rectangle((0, 1250, W, H), fill=(58, 58, 58))
        for k in range(0, W, 120):
            d.line((k, 1250, k - 160 + k * 0.5, H), fill=(36, 36, 36), width=5)
        # janela com persiana (a luz da rua entra em listras)
        d.rectangle((560, 260, 960, 800), fill=(18, 18, 18), outline=(20, 20, 20), width=14)
        d.rectangle((580, 280, 940, 780), fill=(200, 200, 200))
        for k in range(14):
            d.rectangle((580, 290 + k * 36, 940, 308 + k * 36), fill=(40, 40, 40))
        # cama de ferro com colcha amarrotada
        d.rectangle((40, 1010, 560, 1360), fill=(96, 96, 96), outline=(14, 14, 14), width=6)
        for k in range(6):
            d.line((60 + k * 90, 840, 60 + k * 90, 1360), fill=(20, 20, 20), width=10)
        d.line((40, 850, 560, 850), fill=(20, 20, 20), width=12)
        d.polygon([(60, 1040), (540, 1020), (560, 1250), (40, 1260)], fill=(176, 176, 176), outline=(14, 14, 14))
        d.ellipse((110, 1000, 360, 1090), fill=(214, 214, 214), outline=(14, 14, 14), width=5)  # travesseiro
        for k in range(5):
            d.line((70 + k * 40, 1110 + k * 18, 520 - k * 30, 1130 + k * 22), fill=(130, 130, 130), width=5)
        # criado-mudo com abajur e copo
        d.rectangle((620, 1150, 820, 1380), fill=(84, 84, 84), outline=(14, 14, 14), width=5)
        d.rectangle((690, 1050, 750, 1150), fill=(150, 150, 150), outline=(14, 14, 14), width=4)
        d.polygon([(640, 1050), (800, 1050), (770, 940), (670, 940)], fill=(200, 200, 200), outline=(14, 14, 14), width=4)
        # a porta por onde você veio (esquerda): entreaberta, uma fresta de cor de cinema (única cor do quadro)
        d.rectangle((-20, 300, 140, 1280), fill=(30, 30, 30), outline=(10, 10, 10), width=8)
        d.polygon([(0, 300), (110, 330), (110, 1250), (0, 1280)], fill=(255, 60, 154))
        # luz geral baixa
        luz = _luz([(760, 120, 700, 520, (0.6, 0.6, 0.6), 1, 1.0)], (0.55, 0.55, 0.55))
        base = _iluminar(img, luz)
        cinza = base.convert("L")
        cor = Image.merge("RGB", (cinza, cinza, cinza))
        # só a fresta da porta mantém a cor
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(0, 300), (110, 330), (110, 1250), (0, 1280)], fill=255)
        cor.paste(base, (0, 0), m)
        self.base_pensao = cor
        self.g_lamp_p = _radial(380, 1.4, 340)

    def plano_pensao(self, t, lt, beat, estado):
        img = self.base_pensao.copy()
        d = ImageDraw.Draw(img)
        # lâmpada pendurada balançando (cone de luz)
        bx = 760 + math.sin(t * 1.6) * 90
        d.line((760, 0, bx, 360), fill=(20, 20, 20), width=6)
        d.ellipse((bx - 36, 350, bx + 36, 420), fill=(250, 250, 250), outline=(20, 20, 20), width=5)
        _brilhar(img, self.g_lamp_p, (235, 235, 235), bx, 400, 0.65 + 0.15 * math.sin(t * 7.3))
        # o Lanterninha: vulto de quepe cinza-prata na porta de trás, lanterna varrendo o quarto
        ang = math.sin(t * 0.9) * 0.5 + 0.2
        lx, ly = 930, 1000
        ex = lx - math.cos(ang + 0.2) * 1100
        ey = ly - math.sin(ang + 0.2) * 1100 + 100
        feixe = Image.new("L", (W, H), 0)
        ImageDraw.Draw(feixe).polygon([(lx, ly), (ex - 80, ey - 240), (ex + 120, ey + 330)], fill=110)
        img.paste((240, 240, 240), (0, 0), feixe.filter(ImageFilter.GaussianBlur(26)))
        d = ImageDraw.Draw(img)
        d.ellipse((lx - 70, 640, lx + 70, 790), fill=(168, 168, 172), outline=(14, 14, 14), width=6)
        d.rectangle((lx - 84, 620, lx + 84, 680), fill=(120, 120, 124), outline=(14, 14, 14), width=5)  # quepe
        d.rectangle((lx - 110, 680, lx + 110, 700), fill=(90, 90, 94), outline=(14, 14, 14), width=4)
        d.rounded_rectangle((lx - 130, 790, lx + 130, 1300), radius=50, fill=(140, 140, 144), outline=(14, 14, 14), width=6)
        d.ellipse((lx - 34, 726, lx - 14, 742), fill=(20, 20, 20))
        d.ellipse((lx + 14, 726, lx + 34, 742), fill=(20, 20, 20))
        d.arc((lx - 30, 740, lx + 30, 780), 20, 160, fill=(20, 20, 20), width=5)  # sorriso calmo
        d.ellipse((lx - 150, 960, lx - 90, 1030), fill=(236, 236, 236), outline=(14, 14, 14), width=5)  # lanterna
        # você: as mãos de pé, sem cor? não: ainda têm cor, e a luz do filme cinza passa por cima
        tr = math.sin(t * 29) * 2.5
        for lado in (-1, 1):
            hx = 540 + lado * 250 + tr
            hy = 1640 + math.sin(t * 2 + lado) * 8
            d.rounded_rectangle((hx - 120, hy, hx + 120, H + 40), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.ellipse((hx - 80, hy - 60, hx + 80, hy + 70), fill=PELE, outline=CONTORNO, width=8)
        # grão e estalo de filme antigo
        rng = np.random.default_rng(int(t * 24))
        for _ in range(22):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
            d.line((x, y, x + int(rng.integers(-3, 4)), y + int(rng.integers(20, 90))), fill=(230, 230, 230), width=2)
        if (t * 24) % 24 < 1:
            d.line((int(W * 0.7), 0, int(W * 0.7), H), fill=(210, 210, 210), width=3)
        return img

    # ================================================ PROGRAMAÇÃO (Parte 2: a folha da cabine, ROLO 3/3)
    def _prep_programacao(self):
        fundo = self.base_cabine.filter(ImageFilter.GaussianBlur(16)) if hasattr(self, "base_cabine") else Image.new("RGB", (W, H), (20, 30, 34))
        self.fundo_prog = Image.blend(fundo, Image.new("RGB", (W, H), (4, 6, 10)), 0.5)
        pw, ph = 820, 1020
        papel = Image.new("RGB", (pw, ph), (232, 226, 206))
        dp = ImageDraw.Draw(papel)
        f_t, f_m, f_p = fonte("black", 50), fonte("xb", 32), fonte("xb", 26)
        dp.text((40, 30), "CINE AURORA · CABINE", font=f_t, fill=(40, 30, 30))
        dp.text((40, 96), "PROGRAMAÇÃO · SALA 7", font=f_m, fill=(90, 70, 70))
        dp.line((40, 150, pw - 40, 150), fill=(60, 50, 50), width=4)
        linhas = [("19:00", "SESSÃO COMUM · 2 ROLOS"), ("21:10", "SESSÃO COMUM · 2 ROLOS"),
                  ("23:00", "MARÉ DE VIDRO (1983)"), ("", "SESSÃO ÚNICA · NÃO EXIBIR"),
                  ("", "ROLO 1/3  ✓"), ("", "ROLO 2/3  ✓")]
        y = 180
        for hora, txt in linhas:
            dp.text((40, y), hora, font=f_m, fill=(40, 30, 30))
            dp.text((200 if hora else 40, y), txt, font=f_p if hora else f_m, fill=(60, 50, 50))
            y += 70
        # carbono amassado e furos de pasta
        for k in range(3):
            dp.ellipse((pw - 60, 120 + k * 380, pw - 30, 150 + k * 380), fill=(120, 120, 120))
        for k in range(7):
            dp.line((0, 180 + k * 140, pw, 190 + k * 140), fill=(214, 208, 188), width=3)
        self.papel_prog = papel
        self.rolo3_y = y + 40

    def plano_programacao(self, t, lt, beat, estado):
        img = self.fundo_prog.copy()
        pw, ph = self.papel_prog.size
        ang = 1.2 * math.sin(t * 0.9) + math.sin(t * 29) * 0.4
        papel = self.papel_prog.copy()
        dp = ImageDraw.Draw(papel)
        # a caneta antiga escrevendo ROLO 3/3 à mão, traço a traço (surge com o tempo do beat)
        k = _ease(lt / 1.4)
        txt = "ROLO 3/3"
        n = int(len(txt) * k)
        if n:
            dp.text((40, self.rolo3_y), txt[:n], font=fonte("black", 110), fill=(26, 60, 160))
            dp.line((40, self.rolo3_y + 124, 40 + 520 * k, self.rolo3_y + 128), fill=(26, 60, 160), width=8)
        rot = papel.rotate(ang, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0))
        m = Image.new("L", papel.size, 255).rotate(ang, expand=True, resample=Image.BICUBIC)
        cx, cy = 540, 860
        img.paste((0, 0, 0), (int(cx - rot.width / 2 + 18), int(cy - rot.height / 2 + 30)), m.filter(ImageFilter.GaussianBlur(14)))
        img.paste(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)), m)
        _brilhar(img, self.g_tela, (200, 210, 240), 540, 160, 0.25 * _pisca(t, 3))
        d = ImageDraw.Draw(img)
        # sem mão: a caneta se mexe sozinha (ponta azul, sem ninguém)
        if n < len(txt):
            px = cx - pw / 2 + 40 + 520 * k
            py = cy - ph / 2 + self.rolo3_y + 60
            d.line((px + 40, py - 170, px, py), fill=(30, 30, 30), width=18)
            d.polygon([(px - 6, py + 14), (px + 6, py + 14), (px, py - 6)], fill=(26, 60, 160))
        # as mãos do POV segurando as bordas de baixo
        tr = math.sin(t * 31) * 2.5
        for lado in (-1, 1):
            hx = cx + lado * 330 + tr
            d.rounded_rectangle((hx - 110, 1500, hx + 110, H + 40), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.ellipse((hx - 75, 1400, hx + 75, 1530), fill=PELE, outline=CONTORNO, width=8)
        return img

    # ================================================ BOBINA (Parte 3: a bobina correndo ao contrário)
    def _prep_bobina(self):
        img = Image.new("RGB", (W, H), (10, 16, 20))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 260), fill=(18, 26, 30))
        d.rectangle((0, 1500, W, H), fill=(22, 28, 30))
        d.rounded_rectangle((90, 1480, 990, 1620), radius=16, fill=(30, 34, 36), outline=CONTORNO, width=6)  # mesa
        luz = _luz([(540, 700, 620, 700, (1.0, 0.66, 0.34), 0.9, 1.3), (540, 40, 600, 300, LUZ_FILME, 0.4, 1.4)],
                   (0.18, 0.2, 0.24))
        self.base_bobina = _iluminar(img, luz)
        self.f_metros = fonte("black", 120)

    def plano_bobina(self, t, lt, beat, estado):
        img = self.base_bobina.copy()
        d = ImageDraw.Draw(img)
        cx, cy, r = 540, 760, 430
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(116, 120, 128), outline=CONTORNO, width=8)
        d.ellipse((cx - r * 0.88, cy - r * 0.88, cx + r * 0.88, cy + r * 0.88), fill=(38, 30, 28))
        a0 = -t * 5.0  # ao contrário
        for j in range(6):
            a = a0 + j * math.pi / 3
            d.pieslice((cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74), math.degrees(a),
                       math.degrees(a) + 30, fill=(116, 120, 128), outline=CONTORNO, width=3)
        d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), fill=(190, 192, 198), outline=CONTORNO, width=6)
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=CONTORNO)
        # a película subindo (volta pro rolo), cada quadro com a plateia minúscula
        fase = (t * 340) % 220
        d.rectangle((820, 0, 1000, 330), fill=(30, 26, 24))
        for k in range(-1, 3):
            y = 340 - k * 220 - fase + 220
            d.rectangle((832, y, 988, y + 190), fill=(40, 44, 54), outline=(8, 8, 8), width=4)
            for fx in range(3):
                for fy in range(3):
                    d.ellipse((850 + fx * 46, y + 40 + fy * 40, 876 + fx * 46, y + 62 + fy * 40), fill=(150, 156, 170))
            for fy in range(0, 190, 38):
                d.rectangle((818, y + fy + 6, 828, y + fy + 20), fill=(220, 220, 220))
        d = ImageDraw.Draw(img)
        d.line((cx + 270, cy - 330, 910, 330), fill=(30, 26, 24), width=10)
        # contador de metros e ano voltando
        metros = max(120, int(2400 - lt * 520))
        ano = 1983 + max(0, int(40 - (t * 20)))
        _texto_centro(d, 540, 1230, f"{metros:04d} m", self.f_metros, (255, 190, 110))
        _texto_centro(d, 540, 1380, "◀◀ RETROCEDER" + (" · 1983" if beat.get("ano") else ""), fonte("black", 54), (255, 170, 90))
        _brilhar(img, self.g_janela, (255, 170, 80), 540, 760, 0.35 + 0.1 * math.sin(t * 17))
        # a mão fantasma: só o carretel girando; as mãos do POV agarram a mesa
        tr = math.sin(t * 31) * 2.5
        for lado in (-1, 1):
            hx = 540 + lado * 340 + tr
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((hx - 110, 1580, hx + 110, H + 40), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.ellipse((hx - 75, 1500, hx + 75, 1630), fill=PELE, outline=CONTORNO, width=8)
        return img

    # ================================================ ESTREIA (Parte 3: a plateia de 1983 no telão)
    def _prep_estreia(self):
        img = Image.new("RGB", (W, H), (8, 12, 16))
        d = ImageDraw.Draw(img)
        d.rectangle((60, 220, 1020, 1520), fill=(40, 44, 54), outline=(200, 206, 216), width=10)
        self.base_estreia = img
        self.f_est = fonte("black", 60)

    def plano_estreia(self, t, lt, beat, estado):
        img = self.base_estreia.copy()
        # a plateia de 1983: fileiras de cabeças e ombros vistos por trás, em prata
        q = Image.new("RGB", (960, 1300), (96, 102, 116))
        dq = ImageDraw.Draw(q)
        for yy in range(1300):
            dq.line((0, yy, 960, yy), fill=_mix((60, 64, 76), (130, 136, 150), yy / 1300))
        levanta = _ease(min(1.0, lt / 3.2)) if beat.get("levanta") else 0.0
        rng = random.Random(7)
        for fila in range(6):
            y = 420 + fila * 150
            esc = 0.75 + fila * 0.12
            for k in range(7):
                x = 80 + k * 130 + (fila % 2) * 50
                g = fila == 5 and k == 3
                alt = levanta * 190 if g else 0
                tom = rng.randint(24, 46)
                if g:
                    dq.rounded_rectangle((x - 62 * esc, y + 40 - alt, x + 62 * esc, y + 190), radius=30, fill=(120, 124, 136), outline=(8, 8, 10), width=5)
                dq.ellipse((x - 40 * esc, y - alt - 20, x + 40 * esc, y + 60 * esc - alt), fill=(tom, tom, tom + 4) if not g else (20, 20, 26), outline=(8, 8, 10), width=4)
                if g:
                    dq.rounded_rectangle((x - 46 * esc, y + 10 - alt, x + 46 * esc, y + 150 * esc), radius=26, fill=(20, 20, 26))
                    dq.rectangle((x - 30, y + 190, x + 30, y + 220), fill=(210, 214, 222), outline=(8, 8, 10), width=3)
                    _texto_centro(dq, x, y + 192, "G12", fonte("black", 24), (20, 20, 24))
                dq.rounded_rectangle((x - 66 * esc, y + 60 * esc, x + 66 * esc, y + 200), radius=24, fill=(tom + 14, tom + 14, tom + 20), outline=(8, 8, 10), width=4) if not g else None
        dq.text((60, 40), "ESTREIA · 23/12/1983 · SALA 7", font=self.f_est, fill=(220, 224, 232))
        # grão, risco e tremida de filme
        rr = np.random.default_rng(int(t * 24))
        arr = np.asarray(q, np.float32)
        arr += rr.standard_normal((1300 // 4, 960 // 4)).repeat(4, 0).repeat(4, 1)[:1300, :960, None] * 14
        q = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        dq = ImageDraw.Draw(q)
        if (t * 24) % 24 < 1:
            dq.line((int(960 * 0.3), 0, int(960 * 0.3), 1300), fill=(220, 220, 220), width=3)
        img.paste(q, (60 + int(math.sin(t * 40) * 2), 220 + int(math.sin(t * 33) * 3)))
        d = ImageDraw.Draw(img)
        # o facho e a sombra de quem assiste (você, de costas, minúsculo na beira) e a moça em foco
        _brilhar(img, self.g_tela, (200, 210, 240), 540, 800, 0.35 * _pisca(t, 5))
        d = ImageDraw.Draw(img)
        d.rectangle((60, 220, 1020, 1520), outline=(200, 206, 216), width=10)
        _texto_centro(d, 540, 1580, "ELA LEVANTOU" if levanta > 0.6 else "TODO MUNDO SENTADO", fonte("black", 50), (210, 214, 224))
        return img

    # ------------------------------------------------ desenhar
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
