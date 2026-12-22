"""Cenário da série Balsa da Madrugada: primeira travessia de balsa num rio largo, 4h50, neblina fechando.

Planos: conves (o convés de passageiros visto do corredor do meio: doze pessoas de costas nos bancos,
a rampa da proa, o mastro com o holofote, a cabine com o contador vermelho e o marinheiro contando com a
lanterna), cabine (a tela da série: o painel "PASSAGEIROS A BORDO", a placa de lotação, a caixa do aviso
automático da catraca, que lê a contagem em voz alta, e a prancheta do marinheiro), banco (o seu banco, com o 13º sentado nele, encharcado; "close": true
aproxima no colete velho; "vazio" deixa só a poça), rio (olhando pela borda: a água barrenta correndo, a
luz da outra margem sumindo na neblina) e bilhete (mãos do POV segurando o bilhete da catraca: PASSAGEIRO Nº 13).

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


class Cenario:
    PLANOS_DE_TEXTO = ("cabine",)  # painel da catraca: close leve para o texto não cortar
    Y_LEGENDA = {"conves": 1640, "cabine": 1660, "banco": 1680, "rio": 1600, "bilhete": 1690}
    BALANCO = 0.55  # a balsa balança
    BOB_HZ = 0.35
    PLANO_FINAL = "conves"
    ESTADO_INICIAL = {"relogio": "04:50", "bpm": 92, "contador": 12, "vazio": False}
    MAOS = {"rio": "baixas"}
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
        if "contador" in beat:
            estado["contador"] = beat["contador"]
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

    # ------------------------------------------------
    def desenhar(self, plano, t, lt, beat, estado):
        self.grossa = self._grossa(beat)
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
