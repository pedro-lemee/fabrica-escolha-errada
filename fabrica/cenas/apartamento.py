"""Cenário da série Regras do Apartamento: primeira noite num apartamento alugado (o 81), sala vazia com caixas
de mudança, colchão no chão, lâmpada nua pendurada no fio, o armário embutido de veneziana e o bilhete de regras
do antigo morador (a tela da série).

Planos: bilhete (o bilhete nas mãos do POV, com a regra da vez circulada em tinta vermelha), sala (plano aberto:
lâmpada balançando, caixas, janela sem cortina, armário embutido no fundo), armario (close na veneziana, a porta
abrindo um palmo por vez; "dedos": true mostra quatro dedos segurando a porta por dentro), porta (porta da frente
por dentro: olho mágico, corrente, chave; "destranca": true gira a chave sozinha) e celular (tela de bloqueio com
a mensagem da Mãe ou a chamada "Mãe chamando").

Paleta própria: verde-musgo das paredes recém-pintadas (#1E2A20), papelão kraft das caixas (#A8784A), creme do papel
pautado (#EFE2C0), vermelho-ferrugem da caneta que circula as regras (#B83A28) e o branco-esverdeado da lâmpada nua
(#E6EBAA). Quando a lâmpada apaga (beat com "apagada": true), só sobra o círculo da lanterna do celular
("lanterna": true). Tudo o que é estático é pintado uma vez no __init__; desenhar() só cola as camadas e anima.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte

MUSGO = (30, 42, 32)
PAREDE = (52, 70, 54)
PAREDE_CL = (62, 82, 64)
TETO = (22, 30, 24)
CONTORNO = (8, 12, 9)
KRAFT = (168, 120, 74)
KRAFT_ESC = (124, 86, 52)
PAPEL = (239, 226, 192)
PAUTA = (150, 176, 200)
TINTA_VELHA = (52, 58, 84)
TINTA_NOVA = (34, 72, 190)
FERRUGEM = (184, 58, 40)
LAMPADA = (230, 235, 170)
LANTERNA = (255, 248, 226)
PISO = (112, 106, 92)
PELE = (180, 126, 94)
MANGA = (70, 64, 92)
VENEZIANA = (196, 186, 156)
PORTA_FRENTE = (58, 84, 70)
CIDADE = (150, 170, 196)

REGRAS = [
    ("1.", ["DEPOIS DAS 2H, NÃO SAIA", "DO APARTAMENTO."]),
    ("2.", ["NUNCA ABRA O ARMÁRIO", "EMBUTIDO."]),
    ("3.", ["SE CHAMAREM SEU NOME", "ÀS 2H, NÃO RESPONDA."]),
    ("4.", ["SE A LUZ APAGAR,", "NÃO ACENDA NADA."]),
    ("5.", ["SE OUVIR SUA PRÓPRIA VOZ,"]),
]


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
        img.paste(spr, pos, spr)
    elif k > 0.03:
        img.paste(spr, pos, spr.getchannel("A").point(_LUTS[int(round(k * 20))]))


def _mascara_breu(raio, borda, opaco):
    """Máscara L (2W x 2H): escuro em volta, buraco redondo e macio no centro (o círculo da lanterna)."""
    y, x = np.mgrid[0:2 * H, 0:2 * W].astype(np.float32)
    d = np.sqrt((x - W) ** 2 + ((y - H) * 1.08) ** 2)
    a = np.clip((d - raio) / borda, 0, 1) ** 1.4 * opaco
    del x, y, d
    return Image.fromarray(a.astype(np.uint8), "L")


def _veios(d, caixa, base, rng, n=12, vertical=True):
    x0, y0, x1, y1 = caixa
    for _ in range(n):
        cor = _tom(base, 0.86 if rng.random() < 0.7 else 1.1)
        fase, per, a = rng.uniform(0, 6.3), rng.uniform(80, 240), rng.uniform(1.5, 5)
        if vertical:
            c = rng.uniform(x0 + 4, x1 - 4)
            pts = [(c + a * math.sin(v / per + fase), v) for v in np.arange(y0 + 4, y1 - 3, 12.0)]
        else:
            c = rng.uniform(y0 + 4, y1 - 4)
            pts = [(v, c + a * math.sin(v / per + fase)) for v in np.arange(x0 + 4, x1 - 3, 12.0)]
        if len(pts) > 2:
            d.line(pts, fill=cor, width=int(rng.integers(2, 4)))


def _texto_centro(d, cx, y, txt, fnt, cor):
    w = d.textlength(txt, font=fnt)
    d.text((cx - w / 2, y), txt, font=fnt, fill=cor)


# ------------------------------------------------------------------ cenário
class Cenario:
    Y_LEGENDA = {"bilhete": 1640, "sala": 1560, "armario": 1640, "porta": 1640, "celular": 300}
    BALANCO = 0.45
    PLANO_FINAL = "armario"
    MAOS = {}  # as mãos do POV são desenhadas no próprio cenário (seguram o bilhete e o celular)
    MAOS_CORES = {"pele": (150, 104, 80), "manga": (60, 54, 80)}
    COR_POEIRA = (236, 240, 200)
    GRAO = 6.5
    ESTADO_INICIAL = {"relogio": "01:58", "bpm": 90, "apagada": False, "lanterna": False,
                      "fresta": 0.06, "fresta_ini": 0.06, "fresta_alvo": 0.06, "dedos": False, "destrancada": False}

    def __init__(self):
        self._plano_atual, self._plano_ant = None, None
        self.glow_lampada = brilho(560, LAMPADA, 0.42)
        self.glow_lampada_p = brilho(70, LAMPADA, 0.95)
        self.glow_lanterna = brilho(420, LANTERNA, 0.30)
        self.glow_tela = brilho(380, (190, 210, 255), 0.30)
        self.glow_vermelho = brilho(26, (255, 70, 60), 0.9)
        self.glow_corredor = brilho(300, (255, 214, 150), 0.6).resize((1100, 220))
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        self.vinheta = _rgba((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255, (0, 0, 0))
        del y, x, dist
        self.breu_lanterna = _mascara_breu(280, 190, 236)  # lâmpada apagada, lanterna acesa
        self.breu_total = Image.new("L", (W, H), 200)  # lâmpada apagada, sem lanterna
        xs = np.arange(80, dtype=np.float32)
        self.sombra_fio = _rgba(np.tile(np.exp(-((xs - 40) / 14) ** 2)[None, :] * 80, (H, 1)), (8, 10, 8))
        self.papel = self._papel()
        self._papel_rot = {}
        self.base_sala = self._base_sala()
        self.base_armario = self._base_armario()
        self.base_porta = self._base_porta()
        self.chave = self._chave()
        self.base_bilhete = self._base_bilhete()
        self._montar_celular()

    # ------------------------------------------------ som ambiente: apartamento vazio (eco, trânsito longe, cano)
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        marrom = np.cumsum(ruido)
        marrom = marrom - np.convolve(marrom, np.ones(5000) / 5000, "same")
        marrom /= (np.abs(marrom).max() + 1e-6)
        zumbido = np.sin(2 * np.pi * 120 * tt) * 0.018 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.21 * tt))  # lâmpada nua
        cano = np.zeros(n, dtype=np.float32)
        for k in range(int(tt[-1] // 11)):  # cano batendo dentro da parede, longe
            i = int((6 + k * 11 + rng.uniform(0, 4)) * 44100)
            for j in range(2):
                ii = i + j * 9000
                m = min(n - ii, 8000)
                if m > 0:
                    cano[ii:ii + m] += np.sin(2 * np.pi * 70 * np.arange(m) / 44100) * np.exp(-np.arange(m) / 1500) * 0.06
        return marrom * 0.12 + zumbido + cano

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        self._plano_ant, self._plano_atual = self._plano_atual, beat.get("plano")
        if beat.get("apagada"):
            estado["apagada"] = True
        if beat.get("lanterna"):
            estado["lanterna"] = True
        estado["fresta_ini"] = estado.get("fresta_alvo", estado.get("fresta", 0.06))
        estado["fresta_alvo"] = beat.get("fresta", estado["fresta_ini"])
        if beat.get("dedos"):
            estado["dedos"] = True
        if beat.get("destranca"):
            estado["destrancada"] = True

    def _fresta(self, lt, estado):
        a, b = estado.get("fresta_ini", 0.06), estado.get("fresta_alvo", 0.06)
        k = _ease((lt - 0.3) / 1.8)
        tranco = 0.012 * math.sin(lt * 26) * (0.3 < lt < 2.1) * (b > a)
        return a + (b - a) * k + tranco

    def _lampada_k(self, t, lt, beat, estado):
        """Intensidade da lâmpada nua: zumbido, falhas raras; no beat que apaga, pisca e morre."""
        if beat.get("apagada"):
            if lt < 0.9:
                return 0.9 * (1 if (lt * 14) % 2 > 0.7 else 0.25) * (1 - lt / 0.9)
            return 0.0
        if estado.get("apagada"):
            return 0.0
        p = 0.93 + 0.05 * math.sin(t * 11) * math.sin(t * 2.7)
        if (t % 7.3) < 0.08:
            p *= 0.5
        if beat.get("sfx") == "susto" and lt < 0.5:
            p *= 0.3 + 0.7 * lt / 0.5
        return p

    def _escurecer(self, img, t, estado, cx, cy, k_lamp):
        """Sem a lâmpada: tudo escuro, só o círculo da lanterna (se acesa) em volta de (cx, cy)."""
        if k_lamp > 0.97:
            return
        apag = 1.0 - k_lamp
        if estado.get("lanterna"):
            wob_x = math.sin(t * 1.9) * 26 + math.sin(t * 7.3) * 6
            wob_y = math.sin(t * 1.4 + 1) * 20 + math.sin(t * 6.1) * 5
            x0, y0 = int(W - cx - wob_x), int(H - cy - wob_y)
            m = self.breu_lanterna.crop((x0, y0, x0 + W, y0 + H))
            if apag < 0.97:
                m = m.point(_LUTS[int(round(apag * 20))])
            img.paste((4, 6, 5), (0, 0, W, H), m)
            _colar(img, self.glow_lanterna, (int(cx + wob_x - 420), int(cy + wob_y - 420)), 0.6 * apag)
        else:
            img.paste((4, 6, 5), (0, 0, W, H), self.breu_total.point(_LUTS[int(round(apag * 20))]))

    def _poeira(self, d, caixa, t, n, seed, cor=(220, 226, 190), k=1.0):
        if k < 0.1:
            return
        x0, y0, x1, y1 = caixa
        rng = np.random.default_rng(seed)
        for _ in range(n):
            px, py, v, f, r = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(4, 18), rng.uniform(0, 6.3), rng.uniform(1.5, 3.8)
            x = x0 + (px * (x1 - x0) + t * v + math.sin(t * 0.7 + f) * 12) % (x1 - x0)
            y = y0 + (py * (y1 - y0) - t * v * 0.5 + math.cos(t * 0.5 + f) * 10) % (y1 - y0)
            br = (0.5 + 0.5 * math.sin(t * 1.7 + f * 3)) * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=_mix((60, 64, 56), cor, 0.3 + 0.6 * br))

    # ================================================================== BILHETE (tela da série)
    def _papel(self):
        """Folha de caderno pautada, escrita à mão em caixa alta, com a parte de baixo rasgada (regra 5)."""
        pw, ph = 860, 1120
        spr = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        rng = np.random.default_rng(81)
        # contorno rasgado embaixo
        borda = [(0, 0), (pw, 0), (pw, 1010)]
        x = pw
        while x > 0:
            x -= rng.uniform(18, 46)
            borda.append((max(0, x), 1010 + rng.uniform(-26, 34) + (60 if 260 < x < 560 else 0)))
        borda.append((0, 1030))
        d.polygon(borda, fill=PAPEL)
        # dobras do papel (foi dobrado em quatro)
        d.line((pw // 2, 0, pw // 2 + 6, 1040), fill=_tom(PAPEL, 0.9), width=4)
        d.line((0, 520, pw, 512), fill=_tom(PAPEL, 0.9), width=4)
        d.line((pw // 2 + 4, 0, pw // 2 + 10, 1040), fill=_tom(PAPEL, 1.04), width=2)
        # pauta azul e margem vermelha
        for y in range(150, 1040, 62):
            d.line((0, y, pw, y), fill=PAUTA, width=2)
        d.line((96, 0, 96, 1060), fill=(214, 120, 120), width=3)
        # furos de espiral arrancados
        for y in range(40, 1000, 70):
            d.ellipse((22, y, 44, y + 22), fill=(40, 44, 40))
        # manchas de umidade e dedo
        m = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        dm = ImageDraw.Draw(m)
        for _ in range(6):
            cx, cy, r = rng.uniform(100, pw), rng.uniform(80, 1000), rng.uniform(30, 90)
            dm.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=(150, 120, 70, 26))
        spr.alpha_composite(m.filter(ImageFilter.GaussianBlur(8)))
        d = ImageDraw.Draw(spr)
        # data no canto (tinta velha) e nome (tinta nova, azul brilhante)
        d.text((600, 36), "MAR / 2019", font=fonte("xb", 34), fill=TINTA_VELHA)
        d.text((128, 60), "RAFA,", font=fonte("anton", 96), fill=TINTA_NOVA)
        d.line((128, 176, 372, 170), fill=TINTA_NOVA, width=5)
        d.text((128, 214), "BEM-VINDO AO 81. LEIA ANTES DAS 2H:", font=fonte("xb", 32), fill=TINTA_VELHA)
        self.pos_regras = {"nome": (110, 50, 400, 190), "data": (586, 24, 840, 82)}
        f = fonte("xb", 42)
        y = 290
        for i, (num, linhas) in enumerate(REGRAS):
            y0 = y
            d.text((128 + rng.uniform(-3, 3), y), num, font=fonte("black", 46), fill=TINTA_VELHA)
            for j, l in enumerate(linhas):
                d.text((190 + rng.uniform(-4, 4), y + rng.uniform(-2, 2)), l, font=f, fill=TINTA_VELHA)
                y += 62
            self.pos_regras[i + 1] = (112, y0 - 12, 820, y - 6)
            y += 14
        # a regra 5 é cortada pelo rasgo (o resto ficou com quem arrancou)
        d.text((560, 930), "...", font=fonte("black", 46), fill=TINTA_VELHA)
        self.pos_regras[5] = (112, self.pos_regras[5][1], 820, 1000)
        # sombra de dobra e textura
        self.papel_w, self.papel_h = pw, ph
        return spr

    def _papel_girado(self, ang):
        a = round(ang, 1)
        if a not in self._papel_rot:
            if len(self._papel_rot) > 120:
                self._papel_rot.clear()
            self._papel_rot[a] = self.papel.rotate(a, resample=Image.BICUBIC, expand=True, center=None)
        return self._papel_rot[a]

    def _base_bilhete(self):
        """Fundo do bilhete: piso de cerâmica perto da porta, com a faixa de luz do corredor embaixo dela."""
        rng = np.random.default_rng(5)
        img = gradiente_vertical(W, H, (40, 44, 38), (26, 30, 26)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # pé da porta lá no alto e a fresta
        d.rectangle((0, 0, W, 130), fill=_tom(PORTA_FRENTE, 0.7))
        _veios(d, (0, 0, W, 130), _tom(PORTA_FRENTE, 0.7), rng, n=8, vertical=False)
        d.line((0, 130, W, 130), fill=CONTORNO, width=6)
        d.rectangle((0, 136, W, 150), fill=(255, 210, 150))
        # piso de cerâmica em perspectiva
        vx, vy = 540, -400
        for k, yb in enumerate(range(150, H + 200, 150)):
            d.line((0, yb + k * k * 6, W, yb + k * k * 6), fill=(30, 32, 28), width=4)
        for xb in range(-2600, 3700, 260):
            d.line((vx + (xb - vx) * 0.25, 150, xb, H), fill=(30, 32, 28), width=4)
        for _ in range(9):
            cx, cy = rng.uniform(0, W), rng.uniform(300, H)
            d.ellipse((cx - 40, cy - 12, cx + 40, cy + 12), fill=(48, 52, 46))
        img.alpha_composite(self.glow_corredor, (W // 2 - 550, 40))
        return img.convert("RGB")

    def _maos_bilhete(self, d, ox, oy):
        pele, cla = PELE, _tom(PELE, 1.12)
        for lado in (-1, 1):
            cx = W / 2 + lado * 380 + ox
            cy = 1320 + oy
            d.rounded_rectangle((cx - 150, cy + 200, cx + 150, max(H + 80, cy + 320)), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.rounded_rectangle((cx - 150, cy + 200, cx + 150, cy + 240), radius=20, fill=_tom(MANGA, 0.7))
            d.rounded_rectangle((cx - 120, cy - 10, cx + 120, cy + 240), radius=80, fill=pele, outline=CONTORNO, width=8)
            # polegar deitado por cima da borda do papel, apontando para dentro
            bx, by = cx - lado * 60, cy + 40
            tx, ty = cx - lado * 170, cy - 30
            d.line((bx, by, tx, ty), fill=CONTORNO, width=70)
            d.ellipse((tx - 35, ty - 35, tx + 35, ty + 35), fill=CONTORNO)
            d.line((bx, by, tx, ty), fill=pele, width=54)
            d.ellipse((tx - 27, ty - 27, tx + 27, ty + 27), fill=pele)
            d.ellipse((tx - 20 + lado * 4, ty - 18, tx + 8 + lado * 4, ty + 6), fill=cla)  # unha
            d.line((bx - lado * 50, by - 20, bx - lado * 50 + 14, by + 4), fill=_tom(pele, 0.78), width=4)  # dobra

    def plano_bilhete(self, t, lt, beat, estado):
        img = self.base_bilhete.copy()
        k_lamp = self._lampada_k(t, lt, beat, estado)
        tensao = max(0.0, (estado.get("bpm", 90) - 100) / 50)
        # papel tremendo nas mãos (mais com a tensão); entra subindo quando vem de outro plano
        sobe = _ease(lt / 0.35) if self._plano_ant != "bilhete" else 1.0
        ang = -2.0 + math.sin(t * 1.3) * 0.8 + math.sin(t * 23) * 0.35 * tensao
        ox = int(math.sin(t * 1.1) * 8 + math.sin(t * 29) * 3 * tensao)
        oy = int((1 - sobe) * 500 + math.sin(t * 1.6) * 7)
        pap = self._papel_girado(ang)
        px, py = (W - pap.width) // 2 + ox, 250 + oy
        # sombra do papel no chão
        som = Image.new("L", pap.size, 0)
        som.paste(pap.getchannel("A").point(lambda v: v * 0.5), (0, 0))
        img.paste((10, 12, 10), (px + 26, py + 34), som)
        img.paste(pap, (px, py), pap)
        d = ImageDraw.Draw(img)
        # sombra da lâmpada balançando passa pelo papel (só com a lâmpada acesa)
        bil = beat.get("bilhete") or {}
        alvo = bil.get("destaque")
        if alvo is not None and alvo in self.pos_regras:
            x0, y0, x1, y1 = self.pos_regras[alvo]
            # coordenadas no papel girado (aprox.: o giro é pequeno)
            dx, dy = (pap.width - self.papel_w) / 2, (pap.height - self.papel_h) / 2
            ccx, ccy = px + dx + (x0 + x1) / 2, py + dy + (y0 + y1) / 2
            rx, ry = (x1 - x0) / 2 + 26, (y1 - y0) / 2 + 22
            prog = _ease((lt - 0.25) / 0.9)
            if prog > 0:  # caneta vermelha circulando a regra (traço que se fecha)
                pts = []
                for i in range(int(48 * prog) + 1):
                    a = -2.6 + i / 48 * 2 * math.pi * 1.06
                    rr = 1 + 0.03 * math.sin(i * 1.7)
                    pts.append((ccx + math.cos(a) * rx * rr, ccy + math.sin(a) * ry * rr - math.sin(math.radians(ang)) * math.cos(a) * rx))
                if len(pts) > 1:
                    d.line(pts, fill=FERRUGEM, width=9, joint="curve")
            if alvo == 5:  # a borda rasgada pisca com a luz
                d.line((px + dx + 120, py + dy + 1000, px + dx + 820, py + dy + 1000), fill=_mix(FERRUGEM, (255, 120, 90), 0.5 + 0.5 * math.sin(t * 6)), width=4)
            if alvo == "nome":  # tinta nova ainda brilhando
                k = 0.5 + 0.5 * math.sin(t * 4)
                d.line((px + dx + 140, py + dy + 120, px + dx + 360, py + dy + 112), fill=_mix(TINTA_NOVA, (160, 200, 255), k), width=4)
        # mãos segurando
        self._maos_bilhete(d, ox, oy)
        self._poeira(d, (60, 200, W - 60, 1400), t, 20, 4, k=0.4 + 0.6 * k_lamp)
        # sombra do fio da lâmpada que balança, cruzando o papel
        if k_lamp > 0.2:
            sx = int(540 + math.sin(t * 1.25) * 420)
            _colar(img, self.sombra_fio, (sx - 40, 0), 0.8 * k_lamp)
        self._escurecer(img, t, estado, W // 2 + ox, 760 + oy + (alvo_y(self, alvo) if alvo else 0), k_lamp)
        return img

    # ================================================================== SALA (plano aberto)
    def _base_sala(self):
        rng = np.random.default_rng(12)
        img = gradiente_vertical(W, H, PAREDE, MUSGO).convert("RGBA")
        d = ImageDraw.Draw(img)
        # teto com mancha de massa nova e sanca
        d.rectangle((0, 0, W, 250), fill=TETO)
        d.rectangle((0, 250, W, 272), fill=_tom(PAREDE, 1.2))
        d.line((0, 272, W, 272), fill=CONTORNO, width=5)
        d.ellipse((380, 120, 700, 210), fill=_tom(TETO, 1.25))
        d.ellipse((520, 40, 560, 60), fill=(60, 66, 58), outline=CONTORNO, width=3)  # canopla da lâmpada
        # parede: rolo de tinta nova, marca retangular de quadro antigo, prego
        for x in range(0, W, 110):
            d.rectangle((x, 272, x + 54, 1240), fill=PAREDE_CL if (x // 110) % 2 else PAREDE)
        d.rectangle((430, 420, 610, 660), fill=_tom(PAREDE, 1.18), outline=_tom(PAREDE, 1.3), width=3)
        d.ellipse((514, 396, 526, 408), fill=(150, 150, 140), outline=CONTORNO, width=2)
        # rodapé e piso de cerâmica
        d.rectangle((0, 1240, W, 1272), fill=(90, 96, 84))
        d.line((0, 1240, W, 1240), fill=CONTORNO, width=4)
        d.rectangle((0, 1272, W, H), fill=PISO)
        vx = 540
        for k in range(12):
            y = 1272 + (k ** 1.8) * 9
            d.line((0, y, W, y), fill=_tom(PISO, 0.7), width=3)
        for xb in range(-3000, 4200, 240):
            d.line((vx + (xb - vx) * 0.2, 1272, xb, H), fill=_tom(PISO, 0.7), width=3)
        d.line((0, 1272, W, 1272), fill=CONTORNO, width=5)
        # janela sem cortina (cidade lá fora), à esquerda
        jx0, jy0, jx1, jy1 = 60, 400, 400, 960
        ceu = gradiente_vertical(jx1 - jx0, jy1 - jy0, (18, 24, 40), (52, 52, 70)).convert("RGBA")
        dc = ImageDraw.Draw(ceu)
        x = -10
        self.jan_luzes = []
        while x < jx1 - jx0:
            w = rng.uniform(50, 100)
            topo = rng.uniform(220, 420)
            dc.rectangle((x, topo, x + w, jy1 - jy0), fill=(26, 32, 44))
            for yy in np.arange(topo + 14, jy1 - jy0 - 8, 28):
                for xx in np.arange(x + 8, x + w - 10, 20):
                    r = rng.random()
                    if r < 0.16:
                        dc.rectangle((xx, yy, xx + 9, yy + 13), fill=(255, 214, 140))
                    elif r < 0.2:
                        self.jan_luzes.append((jx0 + xx, jy0 + yy))
            x += w + rng.uniform(4, 12)
        img.alpha_composite(ceu, (jx0, jy0))
        d = ImageDraw.Draw(img)
        d.rectangle((jx0 - 16, jy0 - 16, jx1 + 16, jy1 + 16), outline=(170, 172, 160), width=16)
        d.rectangle((jx0 - 20, jy0 - 20, jx1 + 20, jy1 + 20), outline=CONTORNO, width=5)
        d.line(((jx0 + jx1) / 2, jy0, (jx0 + jx1) / 2, jy1), fill=(170, 172, 160), width=12)
        d.rectangle((jx0 - 34, jy1 + 14, jx1 + 34, jy1 + 40), fill=(186, 186, 172), outline=CONTORNO, width=4)
        self.antena = (jx0 + 260, jy0 + 210)
        # luar da janela no piso
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(luz).polygon([(70, 1290), (420, 1290), (600, 1560), (150, 1560)], fill=CIDADE + (34,))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(8)))
        d = ImageDraw.Draw(img)
        # armário embutido no fundo, à direita (a veneziana é desenhada por quadro: a porta abre)
        self.arm_sala = (640, 330, 1040, 1240)
        d.rectangle((622, 312, 1058, 1244), fill=(150, 142, 118), outline=CONTORNO, width=8)
        # caixas de mudança empilhadas (placa: RAFA · QUARTO / FRÁGIL)
        caixas = [(110, 1080, 380, 1330, "RAFA · QUARTO"), (360, 1150, 600, 1360, "COZINHA"),
                  (170, 880, 400, 1090, "FRÁGIL")]
        for (x0, y0, x1, y1, rot) in caixas:
            d.rectangle((x0, y0, x1, y1), fill=KRAFT, outline=CONTORNO, width=6)
            d.polygon([(x0, y0), (x1, y0), (x1 - 24, y0 - 34), (x0 + 24, y0 - 34)], fill=_tom(KRAFT, 1.12), outline=CONTORNO)
            d.line((x0, y0, x1, y0), fill=CONTORNO, width=5)
            d.rectangle(((x0 + x1) / 2 - 22, y0 - 30, (x0 + x1) / 2 + 22, y1), fill=(200, 170, 110))  # fita
            f = fonte("anton", 38 if len(rot) > 8 else 46)
            wt = d.textlength(rot, font=f)
            d.text(((x0 + x1) / 2 - wt / 2, (y0 + y1) / 2 - 10), rot, font=f, fill=(30, 26, 24))
            if rot == "FRÁGIL":
                d.polygon([(x0 + 30, y0 + 40), (x0 + 60, y0 + 40), (x0 + 52, y0 + 76), (x0 + 38, y0 + 76)], outline=FERRUGEM, width=4)
        # rádio-relógio em cima da caixa COZINHA (a hora é desenhada por quadro)
        d.rounded_rectangle((420, 1080, 560, 1146), radius=12, fill=(24, 24, 26), outline=CONTORNO, width=5)
        self.pos_relogio = (434, 1090)
        # colchão no chão, em primeiro plano (o POV está sentado nele)
        col = [(0, 1600), (180, 1530), (900, 1520), (1080, 1580), (1080, H), (0, H)]
        d.polygon(col, fill=(170, 168, 188))
        d.line(col[:4], fill=CONTORNO, width=6)
        for pts in (((40, 1660), (300, 1610), (560, 1640)), ((500, 1600), (780, 1580), (1060, 1660)),
                    ((80, 1800), (420, 1740), (760, 1790))):
            d.line(pts, fill=(130, 128, 150), width=10)
        d.rectangle((640, 1560, 940, 1640), fill=(210, 206, 220), outline=CONTORNO, width=5)  # travesseiro
        # luz da lâmpada no piso (camada fixa; acompanha o brilho por quadro)
        hh = H - 1272
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        self.poca_luz = _rgba(np.exp(-(((xx - 540) / 520) ** 2 + ((yy - 120) / 260) ** 2)) * 70, LAMPADA)
        del yy, xx
        return img.convert("RGB")

    def _veneziana(self, img, caixa, fresta, t, k_lamp, dedos=False, close=False):
        """Duas portas de veneziana; a da direita abre para a frente (fresta 0..1), mostrando o breu de dentro."""
        x0, y0, x1, y1 = caixa
        d = ImageDraw.Draw(img)
        xm = (x0 + x1) / 2
        luzk = 0.35 + 0.65 * max(k_lamp, 0.0)
        cor = _mix((40, 40, 34), VENEZIANA, luzk)
        esc = _tom(cor, 0.62)
        # interior escuro (aparece onde a porta saiu)
        d.rectangle((xm, y0, x1, y1), fill=(6, 7, 6))
        largura = x1 - xm
        abre = max(0.0, min(0.95, fresta))
        xl = xm + abre * largura * 0.9
        cresce = abre * (y1 - y0) * 0.035
        if abre > 0.04:  # cabides balançando lá dentro
            for k in range(3):
                hx = xm + 30 + k * largura * 0.22 + math.sin(t * 0.9 + k) * 4
                if hx < xl - 10:
                    d.line((hx, y0 + 60, hx, y0 + 90), fill=(40, 42, 38), width=3)
                    d.line((hx - 40, y0 + 120, hx, y0 + 90, hx + 40, y0 + 120), fill=(40, 42, 38), width=3)
        # porta esquerda (fixa)
        self._folha(d, (x0, y0, xm, y1), cor, esc, close, t)
        # porta direita (abrindo para a frente)
        pts = [(xl, y0 - cresce), (x1, y0), (x1, y1), (xl, y1 + cresce)]
        d.polygon(pts, fill=cor, outline=CONTORNO)
        n = 26 if close else 16
        for i in range(2):
            ya, yb = y0 + (y1 - y0) * (0.05 + i * 0.5), y0 + (y1 - y0) * (0.47 + i * 0.5)
            for j in range(n):
                f = (j + 0.5) / n
                y = ya + (yb - ya) * f
                ys = y - cresce * (1 - 2 * (y - y0) / (y1 - y0)) * 0.9
                d.line((xl + 14, ys, x1 - 14, y), fill=esc, width=6 if close else 4)
                d.line((xl + 14, ys - (5 if close else 3), x1 - 14, y - (5 if close else 3)), fill=_tom(cor, 1.12), width=2)
        d.line(pts + [pts[0]], fill=CONTORNO, width=8 if close else 5)
        # maçanetinha da porta direita
        d.ellipse((xl + 18, (y0 + y1) / 2 - 14, xl + 46, (y0 + y1) / 2 + 14), fill=(120, 110, 90), outline=CONTORNO, width=3)
        # quatro dedos compridos saindo do breu e dobrando por cima da borda da porta, por dentro
        if dedos and abre > 0.08:
            e = 1.0 if close else 0.38
            cy = (y0 + y1) / 2 - 140 * e
            pele_d, unha = (132, 140, 124), (92, 88, 62)
            for k in range(4):
                fy = cy + k * 62 * e + math.sin(t * 5 + k) * 2 * e
                esp = (44, 48, 46, 38)[k] * e
                dentro = min((190, 230, 215, 160)[k] * e, xl - xm - 6)  # o resto do dedo some lá dentro
                ponta = (78, 92, 86, 66)[k] * e  # só a ponta dobra por cima da porta
                curva = 10 * e  # a ponta desce um pouco: dedo dobrado na quina
                # sombra da ponta na veneziana
                d.rounded_rectangle((xl + 4 * e, fy + curva + 10 * e, xl + ponta + 12 * e, fy + curva + esp + 14 * e),
                                    radius=int(esp / 2), fill=(14, 15, 12))
                # parte de dentro: o dedo some no escuro aos poucos (fatias de 3 px, sem degrau)
                for i in range(0, int(dentro), 3):
                    xa = xl - dentro + i
                    f = (i / dentro) ** 1.6
                    d.line((xa, fy + 3 * e, xa, fy + esp - 3 * e), fill=_mix((8, 9, 8), _tom(pele_d, 0.85), f), width=3)
                    d.point((xa, fy + 2 * e), fill=_mix((8, 9, 8), CONTORNO, f))
                xn = xl - dentro * 0.45  # nó do meio, quase no escuro
                d.arc((xn - 7 * e, fy + 8 * e, xn + 7 * e, fy + esp - 8 * e), 120, 240, fill=_mix((8, 9, 8), _tom(pele_d, 0.5), 0.45),
                      width=max(1, int(3 * e)))
                # ponta dobrada por cima da quina
                d.rounded_rectangle((xl - 14 * e, fy + curva, xl + ponta, fy + curva + esp), radius=int(esp / 2),
                                    fill=pele_d, outline=CONTORNO, width=max(2, int(5 * e)))
                d.line((xl - 4 * e, fy + 4 * e, xl - 4 * e, fy + esp + curva - 2 * e), fill=_tom(pele_d, 0.55),
                       width=max(1, int(4 * e)))  # nó dobrado na quina
                d.rounded_rectangle((xl + ponta - 30 * e, fy + curva + 8 * e, xl + ponta - 4 * e, fy + curva + esp - 8 * e),
                                    radius=int(8 * e), fill=unha, outline=_tom(pele_d, 0.5), width=max(1, int(3 * e)))
                xk = xl + ponta * 0.35
                d.arc((xk - 8 * e, fy + curva + 9 * e, xk + 8 * e, fy + curva + esp - 9 * e), 120, 240,
                      fill=_tom(pele_d, 0.6), width=max(1, int(3 * e)))
        return xl

    def _folha(self, d, caixa, cor, esc, close, t):
        x0, y0, x1, y1 = caixa
        d.rectangle(caixa, fill=cor, outline=CONTORNO, width=8 if close else 5)
        n = 26 if close else 16
        for i in range(2):
            ya, yb = y0 + (y1 - y0) * (0.05 + i * 0.5), y0 + (y1 - y0) * (0.47 + i * 0.5)
            d.rectangle((x0 + 14, ya - 6, x1 - 14, yb + 6), outline=_tom(cor, 0.8), width=4)
            for j in range(n):
                y = ya + (yb - ya) * (j + 0.5) / n
                # algo respira lá dentro: as frestas da veneziana escurecem em onda
                k = 0.5 + 0.5 * math.sin(t * 2.2 - j * 0.35 - i * 2)
                d.line((x0 + 18, y, x1 - 18, y), fill=_mix(esc, (10, 10, 9), 0.35 * k), width=6 if close else 4)
                d.line((x0 + 18, y - (5 if close else 3), x1 - 18, y - (5 if close else 3)), fill=_tom(cor, 1.12), width=2)
        d.ellipse((x1 - 46, (y0 + y1) / 2 - 14, x1 - 18, (y0 + y1) / 2 + 14), fill=(120, 110, 90), outline=CONTORNO, width=3)

    def _fita(self, d, x, y, esc, t):
        """Fita crepe em X com "NÃO ABRIR" de pincel atômico, meio arrancada (placa da série)."""
        c = (214, 200, 150)
        w = 70 * esc
        d.polygon([(x - 180 * esc, y - 120 * esc), (x - 180 * esc + w, y - 120 * esc), (x + 180 * esc, y + 120 * esc),
                   (x + 180 * esc - w, y + 120 * esc)], fill=c, outline=_tom(c, 0.7))
        ponta = math.sin(t * 2.4) * 8 * esc  # ponta solta tremendo com o ar que sai do armário
        d.polygon([(x + 180 * esc, y - 120 * esc), (x + 180 * esc - w, y - 120 * esc), (x + 20 * esc, y - 10 * esc),
                   (x + 10 * esc + ponta, y + 30 * esc + ponta), (x + 40 * esc, y + 0)], fill=c, outline=_tom(c, 0.7))
        f = fonte("anton", int(60 * esc))
        _texto_centro(d, x - 30 * esc, y - 50 * esc, "NÃO ABRIR", f, (24, 22, 20))

    def plano_sala(self, t, lt, beat, estado):
        img = self.base_sala.copy()
        k_lamp = self._lampada_k(t, lt, beat, estado)
        d = ImageDraw.Draw(img)
        # luzes acesas da cidade piscando (TVs) e antena
        for i, (x, y) in enumerate(self.jan_luzes):
            k = 0.5 + 0.5 * math.sin(t * (5 + i % 4) + i)
            d.rectangle((x, y, x + 9, y + 13), fill=_mix((50, 60, 110), (170, 200, 255), k))
        if (t % 1.8) < 0.8:
            ax, ay = self.antena
            d.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(255, 70, 60))
            img.paste(self.glow_vermelho, (ax - 26, ay - 26), self.glow_vermelho)
        # armário com a porta na fresta atual + fita
        fr = self._fresta(lt, estado)
        self._veneziana(img, self.arm_sala, fr, t, k_lamp, estado.get("dedos"))
        d = ImageDraw.Draw(img)
        self._fita(d, 740, 700, 0.42, t)
        # rádio-relógio com a hora do estado
        hora = estado.get("relogio", "01:58")
        if int(t * 2) % 2:
            hora = hora.replace(":", " ")
        rx, ry = self.pos_relogio
        d.text((rx, ry), hora, font=fonte("black", 40), fill=(255, 70, 60))
        # poça de luz e lâmpada nua balançando no fio
        _colar(img, self.poca_luz, (0, 1272), k_lamp)
        ang = math.sin(t * 1.25) * 0.16 + (0.1 * math.exp(-lt * 2) * math.sin(lt * 9) if beat.get("apagada") else 0)
        comp = 300
        bx, by = 540 + math.sin(ang) * comp, 60 + math.cos(ang) * comp
        d = ImageDraw.Draw(img)
        d.line((540, 60, bx, by), fill=(20, 22, 20), width=5)
        d.rectangle((bx - 14, by - 6, bx + 14, by + 22), fill=(80, 80, 74), outline=CONTORNO, width=3)
        filamento = _mix((60, 50, 40), LAMPADA, k_lamp)
        d.ellipse((bx - 34, by + 18, bx + 34, by + 96), fill=_mix((70, 70, 64), (250, 250, 220), k_lamp), outline=CONTORNO, width=4)
        d.line((bx - 10, by + 50, bx, by + 40, bx + 10, by + 50), fill=filamento, width=3)
        if k_lamp > 0.05:
            _colar(img, self.glow_lampada, (int(bx - 560), int(by + 57 - 560)), k_lamp)
            _colar(img, self.glow_lampada_p, (int(bx - 70), int(by + 57 - 70)), k_lamp)
        elif beat.get("apagada") or estado.get("apagada"):  # filamento esfriando
            k = max(0.0, 1 - lt / 3) if beat.get("apagada") else 0.0
            d.line((bx - 10, by + 50, bx, by + 40, bx + 10, by + 50), fill=_mix((60, 40, 30), (255, 120, 60), k), width=4)
        d = ImageDraw.Draw(img)
        self._poeira(d, (240, 300, 840, 1200), t, 26, 9, k=k_lamp)
        # mão com o celular (lanterna) embaixo à direita
        lanterna = estado.get("lanterna")
        alvo_x = 860 if fr > 0.2 else 700
        self._escurecer(img, t, estado, alvo_x, 820, k_lamp)
        self._mao_lanterna(img, t, estado, lanterna and k_lamp < 0.97)
        return img

    def _mao_lanterna(self, img, t, estado, acesa):
        d = ImageDraw.Draw(img)
        tensao = max(0.0, (estado.get("bpm", 90) - 100) / 50)
        ox = int(math.sin(t * 1.3) * 6 + math.sin(t * 27) * 3 * tensao)
        oy = int(math.sin(t * 1.7) * 6)
        x, y = 760 + ox, 1560 + oy
        d.rounded_rectangle((x + 40, y + 260, x + 360, H + 100), radius=60, fill=MANGA, outline=CONTORNO, width=8)
        d.rounded_rectangle((x + 20, y + 80, x + 260, y + 330), radius=80, fill=PELE, outline=CONTORNO, width=8)
        # celular visto de costas, lente da lanterna
        d.rounded_rectangle((x - 10, y - 60, x + 230, y + 260), radius=34, fill=(30, 32, 36), outline=(80, 84, 90), width=5)
        d.rounded_rectangle((x + 20, y - 34, x + 110, y + 70), radius=20, fill=(20, 22, 24), outline=(70, 72, 80), width=3)
        for (cx, cy) in ((x + 50, y - 4), (x + 50, y + 42)):
            d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(10, 10, 12), outline=(90, 92, 100), width=3)
        lx, ly = x + 88, y - 6
        d.ellipse((lx - 9, ly - 9, lx + 9, ly + 9), fill=LANTERNA if acesa else (60, 60, 50))
        if acesa:
            _colar(img, self.glow_lampada_p, (lx - 70, ly - 70), 0.9)
        for k in range(3):  # dedos na lateral
            fy = y + 10 + k * 62
            d.rounded_rectangle((x - 40, fy, x + 30, fy + 54), radius=26, fill=PELE, outline=CONTORNO, width=7)

    # ================================================================== ARMÁRIO (close)
    def _base_armario(self):
        rng = np.random.default_rng(22)
        img = gradiente_vertical(W, H, PAREDE, MUSGO).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(-40, W, 110):
            d.rectangle((x, 0, x + 54, H), fill=PAREDE_CL)
        # batente grosso
        d.rectangle((30, 90, 1050, 1860), fill=(150, 142, 118), outline=CONTORNO, width=10)
        _veios(d, (34, 94, 1046, 120), (150, 142, 118), rng, n=3, vertical=False)
        d.rectangle((70, 130, 1010, 1820), fill=(6, 7, 6))
        # rodapé e piso
        d.rectangle((0, 1860, W, H), fill=PISO)
        d.line((0, 1860, W, 1860), fill=CONTORNO, width=6)
        # risco de unha na parede ao lado (placa: contagem de noites, cinco riscos)
        for k in range(5):
            d.line((14 + k * 3, 980 + k * 16, 22 + k * 3, 1040 + k * 16), fill=_tom(PAREDE, 0.6), width=3)
        hh = 600
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        self.glow_teto_arm = _rgba(np.exp(-(((xx - 540) / 600) ** 2) - (yy / 380) ** 2) * 90, LAMPADA)
        del yy, xx
        return img.convert("RGB")

    def plano_armario(self, t, lt, beat, estado):
        img = self.base_armario.copy()
        k_lamp = self._lampada_k(t, lt, beat, estado)
        fr = self._fresta(lt, estado)
        # porta treme quando batem por dentro
        bate = beat.get("sfx") == "porta" and lt < 1.0
        dx = int(math.sin(lt * 70) * 6 * math.exp(-((lt * 3.6) % 1) * 3)) if bate else 0
        xl = self._veneziana(img, (70 + dx, 130, 1010 + dx, 1820), fr, t, k_lamp, estado.get("dedos"), close=True)
        d = ImageDraw.Draw(img)
        self._fita(d, 300, 760, 1.0, t)
        # ar saindo da fresta: fiapos de pó sendo puxados para dentro
        if fr > 0.1:
            for k in range(8):
                f = ((t * 0.6 + k / 8) % 1.0)
                y = 300 + k * 170 + math.sin(t * 2 + k) * 20
                x = xl + 120 * (1 - f)
                d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(120, 124, 110))
        _colar(img, self.glow_teto_arm, (0, 0), 0.8 * k_lamp)
        self._poeira(d, (80, 200, 1000, 1700), t, 22, 17, k=k_lamp)
        self._escurecer(img, t, estado, int(xl) - 60, 900, k_lamp)
        return img

    # ================================================================== PORTA (porta da frente, por dentro)
    def _chave(self):
        spr = Image.new("RGBA", (120, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.ellipse((10, 0, 110, 100), fill=(196, 176, 120), outline=CONTORNO, width=6)
        d.ellipse((44, 30, 76, 62), fill=(0, 0, 0, 0), outline=CONTORNO, width=4)
        d.rectangle((48, 96, 72, 220), fill=(176, 156, 104), outline=CONTORNO, width=4)
        # chaveiro de plástico com etiqueta "81"
        return spr

    def _base_porta(self):
        rng = np.random.default_rng(33)
        img = gradiente_vertical(W, H, PAREDE, MUSGO).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(0, W, 110):
            d.rectangle((x, 0, x + 54, H), fill=PAREDE_CL)
        d.rectangle((140, 120, 940, 1700), fill=(150, 142, 118), outline=CONTORNO, width=10)
        x0, y0, x1, y1 = 176, 156, 904, 1690
        d.rectangle((x0, y0, x1, y1), fill=PORTA_FRENTE)
        _veios(d, (x0, y0, x1, y1), PORTA_FRENTE, rng, n=40)
        for (a, b, c, e) in ((230, 230, 850, 760), (230, 840, 850, 1620)):  # almofadas
            d.rectangle((a, b, c, e), outline=_tom(PORTA_FRENTE, 0.7), width=10)
            d.line((a + 6, b + 6, c - 6, b + 6), fill=_tom(PORTA_FRENTE, 1.25), width=4)
        d.rectangle((x0, y0, x1, y1), outline=CONTORNO, width=8)
        # olho mágico
        d.ellipse((510, 420, 570, 480), fill=(176, 156, 104), outline=CONTORNO, width=6)
        d.ellipse((526, 436, 554, 464), fill=(20, 20, 18))
        # adesivo do condomínio (placa)
        d.rounded_rectangle((300, 560, 780, 720), radius=14, fill=(230, 226, 210), outline=CONTORNO, width=5)
        _texto_centro(d, 540, 578, "SILÊNCIO APÓS AS 22H", fonte("anton", 50), (40, 40, 36))
        _texto_centro(d, 540, 652, "ADMINISTRAÇÃO · BLOCO B", fonte("xb", 28), (90, 88, 80))
        # placa de número na parte de dentro (sobrou do antigo morador)
        d.rounded_rectangle((470, 280, 610, 360), radius=10, fill=(176, 156, 104), outline=CONTORNO, width=5)
        _texto_centro(d, 540, 284, "81", fonte("anton", 64), (40, 34, 24))
        # fechadura e trava
        d.rounded_rectangle((760, 860, 850, 1180), radius=18, fill=(176, 156, 104), outline=CONTORNO, width=6)
        d.line((805, 940, 690, 950), fill=CONTORNO, width=34)
        d.line((805, 940, 690, 950), fill=(196, 176, 120), width=20)
        d.ellipse((780, 915, 830, 965), fill=(186, 166, 112), outline=CONTORNO, width=5)
        self.pos_chave = (805, 1080)
        # corrente: suporte no batente e trilho na porta
        d.rectangle((870, 760, 930, 800), fill=(176, 156, 104), outline=CONTORNO, width=4)
        d.rectangle((640, 760, 760, 790), fill=(176, 156, 104), outline=CONTORNO, width=4)
        # piso
        d.rectangle((0, 1700, W, H), fill=PISO)
        d.line((0, 1700, W, 1700), fill=CONTORNO, width=6)
        for xb in range(-1400, 2600, 240):
            d.line((540 + (xb - 540) * 0.3, 1700, xb, H), fill=_tom(PISO, 0.7), width=3)
        # tapete "capacho" virado para dentro
        d.polygon([(330, 1740), (750, 1740), (820, 1860), (260, 1860)], fill=(80, 60, 50), outline=CONTORNO)
        hh = H - 1700
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        meia = 380 + 260 * v
        self.leque_porta = _rgba(170 * np.exp(-v * 2.8) * np.clip((meia - np.abs(xx - 540)) / (20 + 80 * v), 0, 1), (255, 214, 150))
        del yy, xx, v, meia
        return img.convert("RGB")

    def plano_porta(self, t, lt, beat, estado):
        img = self.base_porta.copy()
        k_lamp = self._lampada_k(t, lt, beat, estado)
        # luz de sensor do corredor: acende, fica, apaga sozinha
        sensor = 1.0 if (t % 9.0) < 6.5 else 0.15
        if beat.get("destranca"):
            sensor = 1.0
        d = ImageDraw.Draw(img)
        # corrente balançando
        ang = math.sin(t * 1.6) * 0.25 + (0.6 * math.exp(-lt * 2) * math.sin(lt * 10) if beat.get("destranca") else 0)
        cx, cy = 900, 790
        for k in range(9):
            a = ang + 0.0
            px = cx - 30 - k * 24 + math.sin(a) * k * 4
            py = cy + 10 + math.sin(k / 8 * math.pi) * 90 + math.cos(a) * 4
            d.ellipse((px - 14, py - 9, px + 14, py + 9), outline=(196, 176, 120), width=5)
        # chave girando sozinha
        rot = 0.0
        if estado.get("destrancada"):
            rot = 90 * _ease((lt - 0.4) / 0.8) if beat.get("destranca") else 90
        ch = self.chave.rotate(-rot, resample=Image.BICUBIC, expand=True)
        kx, ky = self.pos_chave
        img.paste(ch, (kx - ch.width // 2, ky - ch.height // 2 + 40), ch)
        d = ImageDraw.Draw(img)
        if beat.get("destranca") and 1.1 < lt < 1.5:  # clack da trava
            for i in range(6):
                a = i / 6 * 2 * math.pi
                d.line((kx + math.cos(a) * 90, ky + math.sin(a) * 90, kx + math.cos(a) * 130, ky + math.sin(a) * 130), fill=(255, 236, 200), width=6)
        # sombra de pés passando na fresta (só quando o sensor acende)
        if sensor > 0.9 and beat.get("sombra"):
            for lado in (-1, 1):
                sx = 540 + lado * 90 + math.sin(t * 1.3 + lado) * 4
                d.rounded_rectangle((sx - 50, 1688, sx + 50, 1704), radius=6, fill=(30, 22, 16))
        self._poeira(d, (200, 1500, 880, 1880), t, 16, 21, cor=(255, 220, 170), k=sensor)
        self._escurecer(img, t, estado, 760, 1020, max(k_lamp, 0.0))
        d = ImageDraw.Draw(img)  # a luz do corredor vaza por baixo da porta mesmo no escuro
        d.rectangle((176, 1690, 904, 1704), fill=_mix((40, 30, 20), (255, 220, 160), sensor))
        _colar(img, self.leque_porta, (0, 1700), sensor)
        _colar(img, self.glow_corredor, (W // 2 - 550, 1600), 0.6 * sensor)
        if sensor > 0.9 and beat.get("sombra"):
            for lado in (-1, 1):
                sx = 540 + lado * 90 + math.sin(t * 1.3 + lado) * 4
                d.rounded_rectangle((sx - 50, 1688, sx + 50, 1704), radius=6, fill=(30, 22, 16))
        return img

    # ================================================================== CELULAR (tela de bloqueio / chamada)
    def _montar_celular(self):
        cw, ch = 760, 1500
        spr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=74, fill=(8, 8, 10), outline=(80, 82, 90), width=5)
        tela = gradiente_vertical(cw - 36, ch - 36, (24, 44, 40), (14, 20, 30)).convert("RGBA")
        dt = ImageDraw.Draw(tela)
        # papel de parede: foto de praia com mãe e filho de costas (silhuetas, sem rosto)
        dt.rectangle((0, 900, cw, ch), fill=(30, 50, 60))
        dt.ellipse((420, 700, 640, 920), fill=(240, 180, 110))
        dt.rectangle((0, 960, cw, ch), fill=(24, 40, 54))
        for (x, h, r) in ((230, 330, 54), (380, 280, 46)):
            dt.ellipse((x - r, 1220 - h - r * 2, x + r, 1220 - h), fill=(10, 14, 18))
            dt.rounded_rectangle((x - r * 1.4, 1220 - h, x + r * 1.4, 1500), radius=40, fill=(10, 14, 18))
        m = Image.new("L", tela.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, tela.width - 1, tela.height - 1), radius=58, fill=255)
        spr.paste(tela, (18, 18), m)
        d.ellipse((cw // 2 - 14, 40, cw // 2 + 14, 68), fill=(2, 2, 3))
        self.cel = spr
        esc = spr.copy()
        sombra = Image.new("RGBA", (cw - 36, ch - 36), (6, 10, 12, 205))
        ms = Image.new("L", sombra.size, 0)
        ImageDraw.Draw(ms).rounded_rectangle((0, 0, sombra.width - 1, sombra.height - 1), radius=58, fill=205)
        sombra.putalpha(ms)
        esc.alpha_composite(sombra, (18, 18))
        self.cel_chamada = esc
        self.cel_pos = (160, 360)
        fundo = self.plano_sala(0.0, 5.0, {}, dict(self.ESTADO_INICIAL, apagada=True, lanterna=False))
        self.fundo_celular = Image.blend(fundo.filter(ImageFilter.GaussianBlur(16)), Image.new("RGB", (W, H), (4, 6, 5)), 0.5)

    def plano_celular(self, t, lt, beat, estado):
        img = self.fundo_celular.copy()
        tela = beat.get("tela") or {}
        vibra = beat.get("sfx") == "vibra" and lt < 1.2 and (lt % 0.35) < 0.22
        ox = int(math.sin(lt * 110) * 8) if vibra else 0
        sobe = _ease(lt / 0.3) if self._plano_ant != "celular" else 1.0
        oy = int((1 - sobe) * 600 + math.sin(t * 1.3) * 6)
        px, py = self.cel_pos[0] + ox, self.cel_pos[1] + oy
        _colar(img, self.glow_tela, (px + 380 - 380, py + 600 - 380), 0.9)
        d = ImageDraw.Draw(img)
        # palmas atrás do aparelho
        for (a, b) in ((60, 1500), (900, 1440)):
            d.ellipse((a + ox, b + oy, a + 200 + ox, b + 360 + oy), fill=_tom(PELE, 0.85), outline=CONTORNO, width=8)
        cel = self.cel_chamada if tela.get("chamada") else self.cel
        img.paste(cel, (px, py), cel)
        d = ImageDraw.Draw(img)
        cx = px + 380
        hora = estado.get("relogio", "02:00")
        d.text((px + 70, py + 40), hora, font=fonte("xb", 30), fill=BRANCO)
        chamada = tela.get("chamada")
        if chamada:  # tela de chamada recebendo
            _texto_centro(d, cx, py + 220, "chamada de voz", fonte("xb", 34), CINZA)
            _texto_centro(d, cx, py + 270, chamada, fonte("black", 96), BRANCO)
            pulso = (t * 1.2) % 1.0
            for k in range(3):
                r = 110 + ((pulso + k / 3) % 1.0) * 150
                a = 1 - ((pulso + k / 3) % 1.0)
                d.ellipse((cx - r, py + 620 - r, cx + r, py + 620 + r), outline=_mix((20, 30, 30), (240, 200, 210), a), width=5)
            d.ellipse((cx - 110, py + 510, cx + 110, py + 730), fill=(214, 128, 160), outline=CONTORNO, width=5)
            _texto_centro(d, cx, py + 560, "M", fonte("black", 110), BRANCO)
            for (bx, cor, txt) in ((cx - 200, (232, 64, 72), "Recusar"), (cx + 200, (60, 200, 110), "Atender")):
                by = py + 1240 + (math.sin(t * 8) * 10 if txt == "Atender" else 0)
                d.ellipse((bx - 76, by - 76, bx + 76, by + 76), fill=cor, outline=CONTORNO, width=4)
                d.arc((bx - 36, by - 30, bx + 36, by + 30), 200 if txt == "Recusar" else 20, 340 if txt == "Recusar" else 160, fill=BRANCO, width=14)
                _texto_centro(d, bx, by + 92, txt, fonte("xb", 32), BRANCO)
            if (t * 2) % 1 < 0.5:
                _texto_centro(d, cx, py + 1060, "deslize para atender", fonte("xb", 30), CINZA)
        else:  # tela de bloqueio + notificação
            _texto_centro(d, cx, py + 150, hora, fonte("black", 170), BRANCO)
            _texto_centro(d, cx, py + 350, "terça-feira, 22 de dezembro", fonte("xb", 32), (210, 220, 220))
            if tela.get("texto"):
                entra = _ease((lt - 0.25) / 0.3)
                if entra > 0:
                    ny = py + 470 + (1 - entra) * -60
                    linhas = self._quebrar(d, tela["texto"].split(), fonte("xb", 38), 560)
                    alt = 120 + len(linhas) * 50
                    d.rounded_rectangle((px + 50, ny, px + 710, ny + alt), radius=36, fill=(236, 238, 236), outline=CONTORNO, width=3)
                    d.ellipse((px + 76, ny + 24, px + 136, ny + 84), fill=(214, 128, 160))
                    _texto_centro(d, px + 106, ny + 30, "M", fonte("black", 40), BRANCO)
                    d.text((px + 156, ny + 28), "Mãe", font=fonte("black", 40), fill=(20, 20, 24))
                    d.text((px + 560, ny + 36), "agora", font=fonte("xb", 28), fill=(110, 110, 120))
                    yy = ny + 92
                    for l in linhas:
                        d.text((px + 80, yy), " ".join(l), font=fonte("xb", 38), fill=(30, 30, 36))
                        yy += 50
            d.rounded_rectangle((cx - 90, py + 1430, cx + 90, py + 1440), radius=5, fill=(220, 220, 220))
        # polegares por cima
        for (a, b) in ((110, 1500), (900, 1420)):
            d.line((a + ox, b + 220 + oy, a + 50 + ox, b + oy), fill=CONTORNO, width=74)
            d.line((a + ox, b + 220 + oy, a + 50 + ox, b + oy), fill=PELE, width=58)
            d.ellipse((a + 50 - 29 + ox, b - 29 + oy, a + 50 + 29 + ox, b + 29 + oy), fill=PELE)
        return img

    @staticmethod
    def _quebrar(d, palavras, fnt, largura):
        linhas, atual = [], []
        for p in palavras:
            if atual and d.textlength(" ".join(atual + [p]), font=fnt) > largura:
                linhas.append(atual)
                atual = [p]
            else:
                atual.append(p)
        if atual:
            linhas.append(atual)
        return linhas

    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img


def alvo_y(cen, alvo):
    """Deslocamento vertical do círculo da lanterna até a regra em foco no bilhete."""
    if alvo is None or alvo not in cen.pos_regras:
        return 0
    y0, y1 = cen.pos_regras[alvo][1], cen.pos_regras[alvo][3]
    return int((y0 + y1) / 2 - 510)
