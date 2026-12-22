"""Cenário da série Grupo da Família: sala de uma casa pequena às 3h, porta da frente com olho mágico,
o grupo da família no app "Conversa" e o sofá atrás de você.

Paleta própria: bordô-noite (#1C0D12) nas paredes, branco-azulado da luz da rua (#CFE3FF) entrando pela
persiana e por baixo da porta, verde-limão do app (#9BE564) e o vermelho do horário impossível (04:00).
A coisa nunca aparece de frente na sala: só pelo olho mágico, e no sofá só o assento afundando.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, BRANCO, CINZA, brilho, gradiente_vertical, fonte
from fabrica.cenas.quarto import _colar, _ease, _mix, _painel, _piso, _rgba, _tom, _veios

BORDO = (28, 13, 18)
PAREDE = (62, 32, 40)
CONTORNO = (12, 6, 8)
RUA = (207, 227, 255)
LIMAO = (155, 229, 100)
TELA = (190, 220, 255)
PELE = (176, 120, 88)
MANGA = (74, 44, 54)
PORTA = (96, 58, 52)
LATAO = (170, 146, 98)
VERM = (255, 72, 84)
SOFA = (88, 40, 50)
JAQUETA = (78, 62, 48)
# conversa de ontem no grupo (só cenário: dá vida ao app e sobe quando as mensagens novas chegam)
HISTORICO = [{"de": "tia", "texto": "Bom dia, família! Abençoado domingo", "hora": "08:02"},
             {"de": "vo", "texto": "Amém", "hora": "08:10"},
             {"de": "mae", "texto": "Filho, chegou bem em casa?", "hora": "22:41"},
             {"de": "eu", "texto": "cheguei sim, mãe", "hora": "22:50"}]
NOMES = {"mae": ("Mãe", (255, 140, 180)), "pai": ("Pai", (120, 180, 255)), "vo": ("Vó", (255, 214, 102)),
         "tia": ("Tia Cida", (130, 220, 150)), "lia": ("Lia", (200, 150, 255))}
AVATARES = ["mae", "pai", "vo", "tia", "lia"]


def _rosto(d, cx, cy, r, pele, cabelo, bigode=False, oculos=False, coque=False, sorriso=1.0):
    """Rosto simples com expressão (foto da família)."""
    if coque:
        d.ellipse((cx - r * 0.45, cy - r * 1.55, cx + r * 0.45, cy - r * 0.7), fill=cabelo, outline=CONTORNO, width=3)
    d.ellipse((cx - r * 1.05, cy - r * 1.1, cx + r * 1.05, cy + r * 0.4), fill=cabelo, outline=CONTORNO, width=3)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=pele, outline=CONTORNO, width=3)
    d.chord((cx - r, cy - r * 1.05, cx + r, cy - r * 0.1), 180, 360, fill=cabelo)
    for lado in (-1, 1):
        d.arc((cx + lado * r * 0.42 - r * 0.2, cy - r * 0.2, cx + lado * r * 0.42 + r * 0.2, cy + r * 0.12), 200, 340,
              fill=CONTORNO, width=3)
    d.ellipse((cx - r * 0.75, cy + r * 0.1, cx - r * 0.45, cy + r * 0.35), fill=_mix(pele, (255, 120, 120), 0.35))
    d.ellipse((cx + r * 0.45, cy + r * 0.1, cx + r * 0.75, cy + r * 0.35), fill=_mix(pele, (255, 120, 120), 0.35))
    if bigode:
        d.chord((cx - r * 0.45, cy + r * 0.12, cx + r * 0.45, cy + r * 0.5), 180, 360, fill=cabelo)
    d.arc((cx - r * 0.4, cy + r * 0.05, cx + r * 0.4, cy + r * 0.62 * sorriso), 20, 160, fill=CONTORNO, width=4)
    if oculos:
        for lado in (-1, 1):
            d.ellipse((cx + lado * r * 0.42 - r * 0.28, cy - r * 0.3, cx + lado * r * 0.42 + r * 0.28, cy + r * 0.2),
                      outline=(40, 30, 30), width=3)


def _foto_familia(w, h):
    """Porta-retrato com a família sorrindo (placa: FAMÍLIA · NATAL 2019)."""
    spr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    d.rectangle((0, 0, w - 1, h - 1), fill=(120, 86, 60), outline=CONTORNO, width=6)
    d.rectangle((14, 14, w - 15, h - 15), fill=(210, 200, 180))
    ix0, iy0, ix1, iy1 = 26, 26, w - 27, h - 60
    foto = gradiente_vertical(ix1 - ix0, iy1 - iy0, (120, 150, 140), (70, 90, 80))
    fd = ImageDraw.Draw(foto)
    fw, fh = foto.size
    fd.polygon([(0, fh), (fw * 0.2, fh * 0.55), (fw * 0.45, fh), ], fill=(50, 90, 60))  # pinheirinho de natal
    for k in range(6):
        fd.ellipse((fw * 0.12 + k * 9, fh * 0.6 + (k % 3) * 18, fw * 0.12 + k * 9 + 8, fh * 0.6 + (k % 3) * 18 + 8),
                   fill=(255, 210, 90))
    r = fh * 0.15
    gente = [(0.2, 0.5, (196, 140, 104), (70, 50, 40), dict(coque=True, oculos=True)),  # vó
             (0.42, 0.38, (184, 128, 94), (40, 26, 22), dict(bigode=True)),  # pai
             (0.62, 0.42, (196, 140, 104), (90, 40, 40), dict()),  # mãe
             (0.82, 0.5, (170, 116, 84), (30, 22, 20), dict()),  # você
             ]
    for (px, py, pele, cab, kw) in gente:
        cx, cy = fw * px, fh * py
        fd.rounded_rectangle((cx - r * 1.3, cy + r * 0.9, cx + r * 1.3, fh + 20), radius=int(r), fill=_tom(cab, 1.6),
                             outline=CONTORNO, width=3)
        _rosto(fd, cx, cy, r, pele, cab, **kw)
    spr.paste(foto, (ix0, iy0))
    d.rectangle((ix0, iy0, ix1, iy1), outline=(90, 70, 50), width=3)
    f = fonte("xb", max(16, int(h * 0.075)))
    txt = "FAMÍLIA · NATAL 2019"
    tw = d.textlength(txt, font=f)
    d.text(((w - tw) / 2, h - 52), txt, font=f, fill=(90, 60, 50))
    return spr


class Cenario:
    Y_LEGENDA = {"sala": 1230, "porta": 1590, "olho": 1590, "sofa": 1580, "celular": 300}
    BALANCO = 0.45
    PLANO_FINAL = "sofa"
    MAOS = {}  # mãos POV desenhadas no próprio cenário quando seguram o celular (sala e celular)
    MAOS_CORES = {"pele": (150, 100, 76), "manga": (60, 36, 44)}
    COR_POEIRA = (210, 225, 255)
    GRAO = 6.5
    ESTADO_INICIAL = {"chat": [], "relogio": "03:00", "bpm": 90, "visto": 0, "gancho_vazio": False}

    def __init__(self):
        self._plano_atual, self._plano_ant = None, None
        self.brilho_rua = brilho(420, RUA, 0.5)
        self.brilho_tela = brilho(500, TELA, 0.22)
        self.brilho_vermelho = brilho(30, (255, 60, 60), 0.9)
        self.brilho_lampada = brilho(260, (255, 240, 200), 0.7)
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        self.vinheta = _rgba((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255, (0, 0, 0))
        del y, x, dist
        self.foto = _foto_familia(260, 230)
        self._farol = self._faixa_farol()
        self.base_sala = self._base_sala()
        self.base_porta = self._base_porta()
        self._montar_olho()
        self.base_sofa = self._base_sofa()
        self._montar_celular()

    # ------------------------------------------------ som ambiente
    def ambiente(self, n, tt, rng):
        ruido = rng.standard_normal(n).astype(np.float32)
        marrom = np.cumsum(ruido)
        marrom = marrom - np.convolve(marrom, np.ones(6000) / 6000, "same")
        marrom /= (np.abs(marrom).max() + 1e-6)
        ventilador = (0.5 + 0.5 * np.sin(2 * np.pi * 3.2 * tt)) * np.sin(2 * np.pi * 95 * tt) * 0.03
        relogio = np.zeros(n, dtype=np.float32)
        for k in range(int(tt[-1])):  # tique do relógio de parede
            i = int(k * 44100)
            m = min(n - i, 900)
            if m > 0:
                relogio[i:i + m] = np.sin(np.arange(m) * 0.9) * np.exp(-np.arange(m) / 120) * 0.05
        return marrom * 0.1 + ventilador + relogio

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        self._plano_ant, self._plano_atual = self._plano_atual, beat.get("plano")
        tela = beat.get("tela") or {}
        if "de" in tela:
            msg = dict(tela, hora=tela.get("hora", estado.get("relogio", "03:00")), _id=id(tela))
            estado["chat"] = (estado.get("chat", []) + [msg])[-6:]
        if "visto" in tela:
            estado["visto"] = tela["visto"]
            estado["visto_id"] = estado["chat"][-1]["_id"] if estado.get("chat") else None
        if beat.get("gancho_vazio"):
            estado["gancho_vazio"] = True

    # ------------------------------------------------ comuns
    def _pisca(self, t, lt, beat, estado):
        """Intensidade da lâmpada da área de fora (vaza por baixo da porta): instável com a tensão."""
        instavel = max(0.0, (estado.get("bpm", 90) - 110) / 40)
        p = 0.9 + 0.08 * math.sin(t * 7) * math.sin(t * 2.3)
        ciclo = t % 5.3
        if ciclo < 0.08 or 0.16 < ciclo < 0.22:
            p *= 0.5
        if instavel and (t * 11) % 1 < 0.2 * instavel:
            p *= 0.75
        if beat.get("sfx") == "susto" and lt < 0.6:
            p *= 0.3 + 0.7 * (lt / 0.6)
        return max(0.0, min(1.0, p))

    def _faixa_farol(self):
        m = Image.new("L", (460, H), 0)
        ImageDraw.Draw(m).polygon([(160, 0), (300, 0), (280, H), (110, H)], fill=60)
        m = m.filter(ImageFilter.GaussianBlur(36))
        spr = Image.new("RGBA", m.size, RUA + (0,))
        spr.putalpha(m)
        return spr

    def _farol_passando(self, img, t, periodo=9.1, fase=0.0, y=0):
        p = ((t + fase) % periodo) / 2.2
        if p < 1:
            _colar(img, self._farol, (int(-460 + p * (W + 460)), y), math.sin(p * math.pi))

    def _poeira(self, d, caixa, t, n, seed, cor=(200, 215, 245)):
        x0, y0, x1, y1 = caixa
        rng = np.random.default_rng(seed)
        for _ in range(n):
            px, py, v, f, r = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(4, 18), rng.uniform(0, 6.3), rng.uniform(1.5, 3.5)
            x = x0 + (px * (x1 - x0) + t * v + math.sin(t * 0.7 + f) * 12) % (x1 - x0)
            y = y0 + (py * (y1 - y0) - t * v * 0.5 + math.cos(t * 0.5 + f) * 10) % (y1 - y0)
            br = 0.5 + 0.5 * math.sin(t * 1.7 + f * 3)
            d.ellipse((x - r, y - r, x + r, y + r), fill=_mix((60, 40, 50), cor, 0.3 + 0.6 * br))

    def _ventilador(self, d, cx, cy, raio, t, achatado=0.22, cor=(50, 30, 36)):
        """Ventilador de teto girando devagar (pás em perspectiva)."""
        a0 = t * 2.4
        for k in range(3):
            a = a0 + k * 2 * math.pi / 3
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for (r, w) in ((30, 18), (raio, 34), (raio + 10, 0), (raio, -34), (30, -18)):
                px = cx + ca * r - sa * w * 0.6
                py = cy + (sa * r + ca * w * 0.6) * achatado
                pts.append((px, py))
            d.polygon(pts, fill=_tom(cor, 1.0 + 0.4 * max(0, ca)), outline=CONTORNO)
        d.ellipse((cx - 34, cy - 16, cx + 34, cy + 16), fill=(70, 46, 50), outline=CONTORNO, width=4)

    # ================================================================== SALA (plano aberto)
    def _mao_celular(self):
        """Mão direita do POV segurando o celular com o grupo aberto (mensagem das 04:00 em vermelho)."""
        spr = Image.new("RGBA", (460, 700), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        pele, pe_esc, pe_cla = _mix(PELE, (150, 170, 240), 0.2), _tom(PELE, 0.72), _tom(PELE, 1.12)
        d.rounded_rectangle((150, 520, 420, 760), radius=60, fill=MANGA, outline=CONTORNO, width=8)
        d.rounded_rectangle((150, 520, 420, 566), radius=20, fill=_tom(MANGA, 0.7), outline=CONTORNO, width=6)
        d.rounded_rectangle((140, 330, 400, 560), radius=90, fill=pele, outline=CONTORNO, width=8)
        d.rounded_rectangle((100, 20, 360, 520), radius=40, fill=(10, 10, 14), outline=(70, 72, 86), width=5)
        tela = Image.new("RGBA", (232, 472), (22, 18, 24, 255))
        dt = ImageDraw.Draw(tela)
        dt.rectangle((0, 0, 232, 70), fill=(40, 30, 36))
        dt.ellipse((12, 22, 44, 54), fill=LIMAO)
        dt.text((54, 24), "Família", font=fonte("xb", 22), fill=BRANCO)
        dt.rectangle((0, 70, 232, 96), fill=(52, 40, 30))
        dt.rounded_rectangle((12, 120, 150, 160), radius=12, fill=(60, 46, 56))
        dt.rounded_rectangle((70, 180, 220, 220), radius=12, fill=(44, 92, 52))
        dt.rounded_rectangle((20, 250, 220, 330), radius=14, fill=(110, 40, 46))
        dt.text((32, 262), "não deixa ele", font=fonte("xb", 22), fill=BRANCO)
        dt.text((32, 290), "entrar", font=fonte("xb", 22), fill=BRANCO)
        dt.text((160, 300), "04:00", font=fonte("xb", 16), fill=VERM)
        m = Image.new("L", tela.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, 231, 471), radius=30, fill=255)
        spr.paste(tela, (114, 34), m)
        d.line((150, 40, 340, 470), fill=(120, 126, 170), width=6)
        for k in range(3):
            fy = 300 + k * 66
            d.rounded_rectangle((70, fy, 140, fy + 58), radius=28, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((80, fy + 12, 104, fy + 40), radius=10, fill=pe_cla)
        d.line((380, 520, 352, 390), fill=CONTORNO, width=74)
        d.ellipse((316, 352, 388, 424), fill=CONTORNO)
        d.line((380, 520, 352, 390), fill=pele, width=58)
        d.ellipse((324, 360, 380, 416), fill=pele)
        d.ellipse((334, 366, 360, 394), fill=pe_cla)
        d.ellipse((200, 470, 330, 540), fill=pe_esc)
        return spr.rotate(12, resample=Image.BICUBIC, expand=True)

    def _porta_chaves(self, vazio):
        """Porta-chaves de madeira em forma de casinha: MÃE, PAI, EU. A chave reserva fica no PAI."""
        spr = Image.new("RGBA", (150, 210), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.polygon([(4, 50), (75, 2), (146, 50), (146, 120), (4, 120)], fill=(132, 92, 60), outline=CONTORNO)
        d.line([(4, 50), (75, 2), (146, 50), (146, 120), (4, 120), (4, 50)], fill=CONTORNO, width=5)
        d.rectangle((60, 24, 90, 46), fill=(90, 60, 40))
        f = fonte("xb", 19)
        for i, nome in enumerate(("MÃE", "PAI", "EU")):
            x = 28 + i * 47
            tw = d.textlength(nome, font=f)
            d.text((x - tw / 2, 62), nome, font=f, fill=(250, 236, 210))
            d.arc((x - 7, 92, x + 7, 112), 0, 180, fill=(200, 190, 170), width=4)
            if nome == "PAI" and not vazio:
                d.ellipse((x - 10, 108, x + 10, 128), outline=(210, 200, 170), width=4)
                d.rounded_rectangle((x - 9, 126, x + 9, 150), radius=6, fill=(214, 180, 90), outline=CONTORNO, width=3)
                d.rectangle((x - 4, 150, x + 4, 196), fill=(214, 180, 90))
                for k in range(3):
                    d.rectangle((x + 4, 166 + k * 10, x + 10, 172 + k * 10), fill=(214, 180, 90))
                d.rounded_rectangle((x + 8, 120, x + 26, 146), radius=6, fill=(220, 70, 80), outline=CONTORNO, width=2)
        return spr

    def _base_sala(self):
        rng = np.random.default_rng(5)
        img = gradiente_vertical(W, H, (40, 20, 28), (26, 12, 18)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 250), fill=(22, 10, 15))
        d.rectangle((0, 250, W, 272), fill=(70, 40, 48))
        d.line((0, 272, W, 272), fill=CONTORNO, width=5)
        d.rectangle((0, 272, W, 1300), fill=PAREDE)
        for x in range(0, W, 9):  # textura de massa corrida
            d.line((x, 272, x + rng.integers(-3, 4), 1300), fill=_tom(PAREDE, 0.97 + 0.06 * rng.random()), width=4)
        d.rectangle((0, 1300, W, 1336), fill=(48, 26, 32))
        d.line((0, 1300, W, 1300), fill=CONTORNO, width=5)
        _piso(d, (0, 1336, W, H), (540, 700), (54, 40, 44), rng, passo=170)
        d.line((0, 1336, W, 1336), fill=CONTORNO, width=6)
        # janela com persiana (esquerda)
        d.rectangle((30, 380, 330, 1000), fill=(30, 22, 30), outline=CONTORNO, width=10)
        for k in range(26):
            y = 396 + k * 23
            d.rectangle((44, y, 316, y + 16), fill=(120, 110, 118))
            d.line((44, y + 16, 316, y + 16), fill=(70, 60, 70), width=3)
            if 6 < k < 14:  # luz da rua passando entre as lâminas
                d.line((44, y + 19, 316, y + 19), fill=(200, 220, 255), width=3)
        d.line((180, 390, 180, 990), fill=(200, 200, 200), width=2)
        d.rectangle((20, 996, 340, 1020), fill=(90, 60, 66), outline=CONTORNO, width=5)
        # vaso de planta no chão
        d.polygon([(40, 1260), (150, 1260), (136, 1380), (54, 1380)], fill=(140, 76, 56), outline=CONTORNO)
        for k in range(7):
            a = -2.6 + k * 0.42
            d.ellipse((95 + math.cos(a) * 90 - 28, 1230 + math.sin(a) * 140 - 14, 95 + math.cos(a) * 90 + 28,
                       1230 + math.sin(a) * 140 + 14), fill=(54, 100, 70), outline=CONTORNO, width=3)
        # rack com TV desligada
        d.rectangle((210, 1060, 560, 1140), fill=(70, 46, 40), outline=CONTORNO, width=6)
        d.rectangle((220, 1140, 240, 1300), fill=(56, 36, 32))
        d.rectangle((530, 1140, 550, 1300), fill=(56, 36, 32))
        d.line((385, 1066, 385, 1136), fill=CONTORNO, width=4)
        d.rectangle((228, 830, 542, 1040), fill=(8, 8, 12), outline=(40, 40, 46), width=8)
        d.polygon([(250, 850), (330, 850), (260, 1020), (250, 1020)], fill=(20, 22, 30))  # reflexo
        d.rectangle((370, 1040, 400, 1060), fill=(30, 30, 36))
        self.led_tv = (520, 1030)
        # foto da família acima da TV (placa)
        img.alpha_composite(self.foto.resize((240, 212)).rotate(-2, resample=Image.BICUBIC, expand=True), (262, 560))
        # relógio de parede
        d.ellipse((600, 340, 730, 470), fill=(220, 210, 200), outline=CONTORNO, width=7)
        for k in range(12):
            a = k / 12 * 2 * math.pi
            d.line((665 + math.cos(a) * 50, 405 + math.sin(a) * 50, 665 + math.cos(a) * 58, 405 + math.sin(a) * 58),
                   fill=(60, 40, 40), width=4)
        # porta da frente (direita) com batente
        d.rectangle((660, 520, 1060, 1300), fill=(50, 26, 30), outline=CONTORNO, width=8)
        x0, y0, x1, y1 = 684, 544, 1036, 1294
        d.rectangle((x0, y0, x1, y1), fill=PORTA)
        _veios(d, (x0, y0, x1, y1), PORTA, rng, n=22)
        _painel(d, (720, 600, 1000, 880), PORTA, rng, b=14)
        _painel(d, (720, 930, 1000, 1250), PORTA, rng, b=14)
        d.rectangle((x0, y0, x1, y1), outline=CONTORNO, width=8)
        d.ellipse((848, 700, 872, 724), fill=LATAO, outline=CONTORNO, width=4)  # olho mágico
        d.rounded_rectangle((990, 960, 1016, 1080), radius=10, fill=LATAO, outline=CONTORNO, width=4)
        d.line((1003, 990, 948, 996), fill=CONTORNO, width=20)
        d.line((1003, 990, 948, 996), fill=(190, 166, 118), width=10)
        d.line((960, 760, 1010, 790), fill=(170, 170, 176), width=4)  # corrente
        # bilhete da vó colado na porta (placa)
        bil = Image.new("RGBA", (190, 150), (236, 226, 170, 255))
        db = ImageDraw.Draw(bil)
        db.rectangle((0, 0, 189, 149), outline=(150, 140, 100), width=3)
        fb = fonte("black", 24)
        for i, l in enumerate(("DEPOIS DAS 3H", "NÃO ABRE", "PRA NINGUÉM")):
            db.text((12, 12 + i * 34), l, font=fb, fill=(150, 30, 40) if i == 1 else (40, 40, 80))
        db.text((110, 114), "- Vó", font=fonte("xb", 22), fill=(40, 40, 80))
        db.rectangle((70, -4, 120, 12), fill=(220, 220, 200, 180))
        img.alpha_composite(bil.rotate(4, resample=Image.BICUBIC, expand=True), (762, 744))
        # luz da rua pela persiana projetada no chão e na parede (camada translúcida)
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        for k in range(8):
            ya = 1360 + k * 50
            dl.polygon([(40 + k * 18, ya), (380 + k * 40, ya), (400 + k * 42, ya + 22), (50 + k * 18, ya + 22)], fill=RUA + (30,))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(4)))
        img.alpha_composite(brilho(300, RUA, 0.25), (180 - 300, 690 - 300))
        # sombra no teto e no alto da parede
        ys = np.arange(H, dtype=np.float32)[:, None]
        img.alpha_composite(_rgba(np.clip((620 - ys) / 400, 0, 1) * 120 * np.ones((1, W)), (6, 2, 4)))
        # leque de luz que vem por baixo da porta
        hh = 420
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        borda = np.clip((170 + 260 * v - np.abs(xx - 860)) / (16 + 70 * v), 0, 1)
        self.leque_sala = _rgba(150 * np.exp(-v * 2.8) * borda, RUA)
        del yy, xx, v, borda, ys
        # braço do sofá em primeiro plano (o POV está sentado)
        d = ImageDraw.Draw(img)
        braco = [(-20, 1600), (180, 1560), (300, 1600), (320, 1700), (300, H), (-20, H)]
        d.polygon(braco, fill=SOFA)
        d.line(braco[:5], fill=CONTORNO, width=8)
        d.line([(0, 1606), (180, 1572), (290, 1606)], fill=_tom(SOFA, 1.4), width=5)
        for k in range(4):
            d.line((40 + k * 60, 1650, 30 + k * 60, H), fill=_tom(SOFA, 0.8), width=4)
        img.alpha_composite(brilho(520, TELA, 0.2), (W - 760, H - 640))
        return img.convert("RGB")

    def plano_sala(self, t, lt, beat, estado):
        img = self.base_sala.copy()
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.leque_sala, (0, 1298), 0.35 + 0.65 * p)
        d = ImageDraw.Draw(img)
        d.rectangle((684, 1290, 1036, 1300), fill=_mix((30, 30, 40), RUA, p))
        if beat.get("sombra"):
            for cx in (800, 920):
                d.rounded_rectangle((cx - 40, 1289, cx + 40, 1301), radius=4, fill=(20, 12, 16))
        bate = beat.get("sfx") == "porta"
        if bate and lt < 1.2:
            tremor = math.sin(lt * 70) * 6 * math.exp(-((lt * 3.2) % 1) * 3)
            if abs(tremor) > 0.5:
                reg = img.crop((680, 540, 1040, 1298))
                img.paste(reg, (680 + int(tremor), 540))
        porta_chaves = self._pc_vazio if estado.get("gancho_vazio") else self._pc_cheio
        img.paste(porta_chaves, (560, 640), porta_chaves)
        d = ImageDraw.Draw(img)
        # ventilador de teto girando
        d.line((540, 0, 540, 150), fill=(40, 24, 28), width=10)
        self._ventilador(d, 540, 170, 330, t)
        # ponteiros do relógio
        seg = int(t) % 60
        a = seg / 60 * 2 * math.pi - math.pi / 2
        d.line((665, 405, 665 + math.cos(-math.pi / 2 + 0.05) * 40, 405 - 40), fill=(30, 20, 20), width=6)
        d.line((665, 405, 665 + 30, 405 + 4), fill=(30, 20, 20), width=7)
        d.line((665, 405, 665 + math.cos(a) * 52, 405 + math.sin(a) * 52), fill=(200, 40, 50), width=3)
        d.ellipse((659, 399, 671, 411), fill=CONTORNO)
        # LED da TV em espera
        led = 0.5 + 0.5 * math.sin(t * 2.0)
        lx, ly = self.led_tv
        d.ellipse((lx - 4, ly - 4, lx + 4, ly + 4), fill=_mix((60, 10, 10), (255, 60, 60), led))
        _colar(img, self.brilho_vermelho, (lx - 30, ly - 30), led)
        self._farol_passando(img, t, 9.1, 3.0, y=-200)
        d = ImageDraw.Draw(img)
        self._poeira(d, (0, 900, 500, 1500), t, 18, 7)
        dy = int(math.sin(t * 1.4) * 6 + math.sin(t * 17) * max(0.0, (estado.get("bpm", 90) - 110) / 40) * 3)
        _colar(img, self.brilho_tela, (W - 760, H - 620), 0.75 + 0.1 * math.sin(t * 3))
        mc = self.mao_cel
        img.paste(mc, (W - mc.width + 60, H - mc.height + 150 + dy), mc)
        return img

    # ================================================================== PORTA (close da porta da frente)
    def _base_porta(self):
        rng = np.random.default_rng(13)
        img = Image.new("RGBA", (W, H), PAREDE + (255,))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 110, 1720), fill=(50, 26, 30))
        d.rectangle((970, 0, W, 1720), fill=(50, 26, 30))
        d.line((110, 0, 110, 1720), fill=CONTORNO, width=8)
        d.line((970, 0, 970, 1720), fill=CONTORNO, width=8)
        x0, x1 = 120, 960
        d.rectangle((x0, 0, x1, 1716), fill=PORTA)
        _veios(d, (x0, 0, x1, 1716), PORTA, rng, n=46, amp=8)
        _painel(d, (200, -60, 880, 470), PORTA, rng, b=26)
        _painel(d, (200, 1180, 880, 1760), PORTA, rng, b=26)
        d.rectangle((x0, -10, x1, 1716), outline=CONTORNO, width=10)
        # olho mágico
        d.ellipse((478, 560, 602, 684), fill=LATAO, outline=CONTORNO, width=8)
        d.ellipse((500, 582, 580, 662), fill=(150, 126, 84))
        d.ellipse((516, 598, 564, 646), fill=(14, 12, 16), outline=CONTORNO, width=4)
        d.arc((488, 570, 592, 674), 200, 290, fill=(230, 210, 160), width=6)
        # bilhete da vó (placa principal da porta)
        bil = Image.new("RGBA", (520, 330), (238, 228, 172, 255))
        db = ImageDraw.Draw(bil)
        for k in range(1, 7):
            db.line((0, k * 46, 520, k * 46), fill=(200, 200, 220), width=2)
        db.line((50, 0, 50, 330), fill=(230, 150, 150), width=3)
        db.rectangle((0, 0, 519, 329), outline=(160, 150, 100), width=4)
        fb = fonte("black", 58)
        db.text((70, 24), "DEPOIS DAS 3H", font=fb, fill=(40, 44, 100))
        db.text((70, 96), "NÃO ABRE", font=fonte("black", 76), fill=(170, 30, 40))
        db.text((70, 184), "PRA NINGUÉM.", font=fb, fill=(40, 44, 100))
        db.text((330, 262), "- Vó, 1998", font=fonte("xb", 34), fill=(40, 44, 100))
        db.line((70, 178, 380, 172), fill=(170, 30, 40), width=5)
        fita = Image.new("RGBA", (130, 40), (230, 230, 210, 170))
        bil.alpha_composite(fita, (195, 0))
        img.alpha_composite(bil.rotate(-3, resample=Image.BICUBIC, expand=True), (270, 760))
        # fechadura e maçaneta
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((760, 1120, 860, 1500), radius=30, fill=LATAO, outline=CONTORNO, width=8)
        d.line((774, 1150, 774, 1470), fill=(220, 200, 150), width=5)
        d.line((810, 1260, 640, 1276), fill=CONTORNO, width=46)
        d.line((810, 1260, 640, 1276), fill=(190, 164, 116), width=30)
        d.line((800, 1250, 650, 1262), fill=(236, 216, 168), width=6)
        d.ellipse((774, 1224, 846, 1296), fill=(180, 156, 110), outline=CONTORNO, width=7)
        self.cilindro = (810, 1400)
        # trinco da corrente no batente
        d.rounded_rectangle((900, 640, 990, 700), radius=10, fill=(170, 170, 178), outline=CONTORNO, width=5)
        d.rounded_rectangle((690, 560, 760, 610), radius=10, fill=(170, 170, 178), outline=CONTORNO, width=5)
        # piso embaixo da porta
        d.rectangle((0, 1720, W, H), fill=(40, 28, 32))
        _piso(d, (0, 1740, W, H), (540, 1500), (52, 38, 42), rng, passo=200)
        d.line((0, 1740, W, 1740), fill=CONTORNO, width=6)
        # luz da tela do celular vindo de baixo e sombra no alto
        img.alpha_composite(brilho(700, TELA, 0.14), (W - 900, H - 900))
        ys = np.arange(H, dtype=np.float32)[:, None]
        img.alpha_composite(_rgba(np.clip((540 - ys) / 540, 0, 1) * 120 * np.ones((1, W)), (6, 2, 4)))
        hh = H - 1740
        yy, xx = np.mgrid[0:hh, 0:W].astype(np.float32)
        v = yy / hh
        borda = np.clip((420 + 200 * v - np.abs(xx - 540)) / (20 + 80 * v), 0, 1)
        self.leque_porta = _rgba(190 * np.exp(-v * 2.6) * borda, RUA)
        del yy, xx, v, borda, ys
        return img.convert("RGB")

    def _corrente(self, d, t, lt, bate):
        """Corrente pendurada entre o trinco e a porta, balançando."""
        x0, y0, x1, y1 = 725, 600, 945, 680
        bal = 10 * math.sin(t * 1.6) + (26 * math.exp(-lt * 1.5) * math.sin(lt * 11) if bate else 0)
        for k in range(13):
            f = k / 12
            x = x0 + (x1 - x0) * f
            y = y0 + (y1 - y0) * f + math.sin(f * math.pi) * (120 + bal)
            if k % 2:
                d.ellipse((x - 14, y - 8, x + 14, y + 8), outline=CONTORNO, width=9)
                d.ellipse((x - 14, y - 8, x + 14, y + 8), outline=(196, 196, 206), width=5)
            else:
                d.ellipse((x - 7, y - 13, x + 7, y + 13), outline=CONTORNO, width=9)
                d.ellipse((x - 7, y - 13, x + 7, y + 13), outline=(170, 170, 182), width=5)

    def plano_porta(self, t, lt, beat, estado):
        img = self.base_porta.copy()
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.leque_porta, (0, 1740), 0.35 + 0.65 * p)
        d = ImageDraw.Draw(img)
        d.rectangle((120, 1716, 960, 1740), fill=_mix((30, 30, 40), RUA, p))
        d.rectangle((120, 1724, 960, 1732), fill=_mix((40, 40, 50), (240, 248, 255), p))
        if beat.get("sombra"):
            for lado in (-1, 1):
                cx = 540 + lado * 120 + math.sin(t * 1.2 + lado) * 3
                d.rounded_rectangle((cx - 80, 1714, cx + 80, 1742), radius=10, fill=(18, 10, 14))
        bate = beat.get("sfx") == "porta"
        if bate and lt < 1.2:
            tremor = math.sin(lt * 70) * 8 * math.exp(-((lt * 3.2) % 1) * 3)
            if abs(tremor) > 0.5:
                reg = img.crop((116, 0, 964, 1716))
                img.paste(reg, (116 + int(tremor), 0))
                d = ImageDraw.Draw(img)
                rng = np.random.default_rng(int(lt * 3.2))
                for _ in range(16):
                    x = rng.uniform(130, 950)
                    y = ((lt * 3.2) % 1) * rng.uniform(100, 400)
                    d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(150, 120, 120))
        d = ImageDraw.Draw(img)
        self._corrente(d, t, lt, bate)
        # olho mágico: brilho da rua, escurece quando alguém está na frente
        olho = 0.25 if beat.get("figura") else 0.8 + 0.2 * math.sin(t * 3)
        d.ellipse((524, 606, 556, 638), fill=_mix((10, 10, 14), RUA, olho * p))
        # cilindro da fechadura: uma chave entrando e girando por fora
        cx, cy = self.cilindro
        d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(150, 126, 84), outline=CONTORNO, width=6)
        ang = 0.0
        if beat.get("chave"):
            ang = 1.4 * _ease((lt - 0.6) / 2.2) + 0.08 * math.sin(lt * 26) * (0.6 < lt < 2.8)
        ca, sa = math.cos(ang - math.pi / 2), math.sin(ang - math.pi / 2)
        d.line((cx - ca * 22, cy - sa * 22, cx + ca * 22, cy + sa * 22), fill=(20, 14, 14), width=12)
        if beat.get("chave") and lt < 0.6 and int(lt * 20) % 2:
            for k in range(6):  # tracinhos do clique da chave entrando
                a = k / 6 * 2 * math.pi
                d.line((cx + math.cos(a) * 50, cy + math.sin(a) * 50, cx + math.cos(a) * 78, cy + math.sin(a) * 78),
                       fill=(255, 240, 210), width=6)
        self._poeira(d, (120, 1300, 960, 1740), t, 22, 9)
        return img

    # ================================================================== OLHO MÁGICO (lente olho de peixe)
    def _montar_olho(self):
        n = 940
        self.olho_n = n
        rng = np.random.default_rng(17)
        fora = gradiente_vertical(n, n, (24, 30, 40), (40, 44, 52)).convert("RGBA")
        d = ImageDraw.Draw(fora)
        d.rectangle((0, 0, n, 560), fill=(70, 76, 84))  # muro da área
        for yb in range(0, 560, 46):
            off = 0 if (yb // 46) % 2 else 46
            for xb in range(-off, n, 92):
                d.rectangle((xb, yb, xb + 90, yb + 44), outline=(56, 60, 68), width=3)
        d.rectangle((560, 120, 900, 560), fill=(30, 32, 40), outline=CONTORNO, width=6)  # portão
        for xb in range(580, 900, 34):
            d.line((xb, 130, xb, 556), fill=(60, 64, 74), width=10)
        d.rectangle((0, 560, n, n), fill=(58, 60, 62))
        for k in range(8):
            y = 560 + (k ** 1.5) * 16
            d.line((0, y, n, y), fill=(46, 48, 52), width=3)
        for xb in range(-1200, 2200, 200):
            d.line((470 + (xb - 470) * 0.15, 560, xb, n), fill=(46, 48, 52), width=3)
        d.polygon([(70, 560), (170, 560), (156, 680), (84, 680)], fill=(120, 70, 50), outline=CONTORNO)  # vaso
        for k in range(6):
            a = -2.8 + k * 0.5
            d.ellipse((120 + math.cos(a) * 70 - 26, 520 + math.sin(a) * 110 - 12, 120 + math.cos(a) * 70 + 26,
                       520 + math.sin(a) * 110 + 12), fill=(50, 84, 60))
        d.rectangle((440, 30, 500, 70), fill=(200, 200, 190), outline=CONTORNO, width=4)  # luminária
        fora.alpha_composite(self.brilho_lampada.resize((700, 700)), (470 - 350, 50 - 350))
        _ = rng
        self.olho_fora = fora
        # homem de costas, com a jaqueta do pai, mexendo no celular
        self.homem_costas = self._homem(False)
        self.homem_frente = self._homem(True)
        # mapa do olho de peixe (precalculado): raio normalizado -> raio na imagem plana
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        cx = cy = n / 2
        dx, dy = (xx - cx) / (n / 2), (yy - cy) / (n / 2)
        r = np.sqrt(dx * dx + dy * dy)
        rf = np.tan(np.clip(r, 0, 0.999) * 0.95) / math.tan(0.95)
        k = np.where(r > 1e-6, rf / np.maximum(r, 1e-6), 1.0) * 0.82
        self.mapa_x = np.clip(cx + dx * k * n / 2, 0, n - 1).astype(np.int32)
        self.mapa_y = np.clip(cy + dy * k * n / 2, 0, n - 1).astype(np.int32)
        aro = np.clip((r - 0.86) / 0.14, 0, 1)
        self.olho_aro = _rgba(aro ** 1.5 * 255, (0, 0, 0))
        mascara = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mascara).ellipse((2, 2, n - 3, n - 3), fill=255)
        self.olho_mascara = mascara
        brilho_lente = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(brilho_lente).arc((60, 60, n - 60, n - 60), 200, 250, fill=(255, 255, 255, 70), width=18)
        self.olho_reflexo = brilho_lente.filter(ImageFilter.GaussianBlur(6))
        del yy, xx, dx, dy, r, rf, k, aro
        self.base_olho = gradiente_vertical(W, H, (8, 4, 6), (14, 6, 10))
        db = ImageDraw.Draw(self.base_olho)
        _veios(db, (0, 0, W, H), (24, 12, 14), np.random.default_rng(2), n=30, amp=10)

    def _homem(self, frente):
        spr = Image.new("RGBA", (360, 640), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        jaq, jaq_esc = JAQUETA, _tom(JAQUETA, 0.7)
        d.rounded_rectangle((40, 200, 320, 640), radius=70, fill=jaq, outline=CONTORNO, width=8)  # tronco
        d.rectangle((150, 200, 210, 240), fill=jaq_esc)  # gola
        d.line((180, 240, 180, 640), fill=jaq_esc, width=6)
        for x in (60, 300):
            d.line((x, 300, x + (10 if x < 180 else -10), 620), fill=jaq_esc, width=5)
        d.rounded_rectangle((30, 230, 100, 560), radius=34, fill=jaq_esc, outline=CONTORNO, width=6)  # braços
        d.rounded_rectangle((260, 230, 330, 560), radius=34, fill=jaq_esc, outline=CONTORNO, width=6)
        if frente:
            # rosto na sombra: bigode do pai, olhos pálidos, sorriso que não mexe
            d.ellipse((105, 40, 255, 220), fill=(54, 40, 36), outline=CONTORNO, width=7)
            d.chord((105, 30, 255, 140), 180, 360, fill=(26, 18, 16))
            for x in (148, 212):
                d.ellipse((x - 13, 116, x + 13, 132), fill=(226, 230, 220))
                d.ellipse((x - 4, 119, x + 4, 129), fill=(10, 8, 8))
            d.chord((140, 150, 220, 186), 180, 360, fill=(22, 16, 14))
            d.arc((136, 150, 224, 206), 20, 160, fill=(200, 190, 180), width=4)
            d.rectangle((160, 210, 200, 240), fill=(46, 34, 30))
        else:
            d.ellipse((105, 40, 255, 220), fill=(26, 18, 16), outline=CONTORNO, width=7)  # nuca
            d.rectangle((160, 200, 200, 236), fill=(60, 44, 38))
            d.ellipse((96, 120, 124, 160), fill=(60, 44, 38), outline=CONTORNO, width=4)  # orelha
            d.ellipse((236, 120, 264, 160), fill=(60, 44, 38), outline=CONTORNO, width=4)
            d.rectangle((100, 400, 260, 450), fill=_tom(JAQUETA, 1.2), outline=CONTORNO, width=4)  # remendo nas costas
        return spr

    def plano_olho(self, t, lt, beat, estado):
        n = self.olho_n
        fora = self.olho_fora.copy()
        d = ImageDraw.Draw(fora)
        p = self._pisca(t, lt, beat, estado)
        # mariposas em volta da luminária
        for k in range(5):
            a = t * (2.2 + k * 0.4) + k * 1.3
            mx, my = 470 + math.cos(a) * (60 + k * 18), 70 + math.sin(a * 1.3) * (30 + k * 8)
            asa = 6 + 4 * abs(math.sin(t * 30 + k))
            d.ellipse((mx - asa, my - 4, mx + asa, my + 4), fill=(210, 200, 180))
        if beat.get("figura", True):
            frente = bool(beat.get("vira")) and lt > 0.5
            spr = self.homem_frente if frente else self.homem_costas
            resp = math.sin(t * 1.6) * 4
            x, y = 290, 300 + int(resp)
            if beat.get("vira") and lt < 0.9:  # vira devagar: estica e volta (giro)
                esc = abs(math.cos(lt / 0.9 * math.pi))
                spr = spr.resize((max(8, int(360 * max(0.12, esc))), 640))
                x = 290 + (360 - spr.width) // 2
            fora.alpha_composite(spr, (x, y))
            if not frente and not beat.get("vira"):  # tela do celular acesa na frente dele (brilho pelo lado)
                g = 0.6 + 0.4 * math.sin(t * 5)
                fora.alpha_composite(brilho(140, TELA, 0.5 * g).resize((280, 280)), (x + 40, y + 160))
                d = ImageDraw.Draw(fora)
                d.rectangle((x + 30, y + 250, x + 60, y + 300), fill=_mix((40, 60, 90), TELA, g))
        if p < 0.98:
            fora.alpha_composite(Image.new("RGBA", fora.size, (0, 0, 0, int((1 - p) * 180))))
        arr = np.asarray(fora.convert("RGB"))
        lente = Image.fromarray(arr[self.mapa_y, self.mapa_x])
        lente = lente.convert("RGBA")
        lente.alpha_composite(self.olho_aro)
        lente.alpha_composite(self.olho_reflexo)
        img = self.base_olho.copy()
        ox, oy = W // 2 - n // 2 + int(math.sin(t * 1.1) * 6), 430 + int(math.sin(t * 0.9) * 6)
        img.paste(lente.convert("RGB"), (ox, oy), self.olho_mascara)
        d = ImageDraw.Draw(img)
        d.ellipse((ox - 4, oy - 4, ox + n + 4, oy + n + 4), outline=(60, 40, 30), width=14)
        return img

    # ================================================================== SOFÁ (atrás de você)
    def _base_sofa(self):
        rng = np.random.default_rng(23)
        img = gradiente_vertical(W, H, (34, 16, 22), (18, 8, 12)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 180), fill=(20, 9, 13))
        d.rectangle((0, 180, W, 200), fill=(62, 34, 42))
        d.rectangle((0, 200, W, 1180), fill=_tom(PAREDE, 0.85))
        for x in range(0, W, 9):
            d.line((x, 200, x + rng.integers(-3, 4), 1180), fill=_tom(PAREDE, 0.82 + 0.06 * rng.random()), width=4)
        img.alpha_composite(self.foto.resize((360, 318)), (360, 330))  # porta-retrato grande (placa)
        d = ImageDraw.Draw(img)
        # quadrinho de crochê "LAR DOCE LAR"
        d.rectangle((90, 420, 270, 560), fill=(230, 220, 200), outline=(120, 86, 60), width=8)
        f = fonte("black", 28)
        for i, l in enumerate(("LAR", "DOCE", "LAR")):
            tw = d.textlength(l, font=f)
            d.text((180 - tw / 2, 432 + i * 38), l, font=f, fill=(150, 40, 60))
        # luminária de chão apagada
        d.line((900, 560, 900, 1200), fill=(30, 20, 24), width=10)
        d.polygon([(840, 560), (960, 560), (930, 470), (870, 470)], fill=(110, 90, 80), outline=CONTORNO)
        # sofá
        enc = [(30, 820), (1050, 820), (1060, 1180), (20, 1180)]
        d.rounded_rectangle((20, 800, 1060, 1200), radius=60, fill=_tom(SOFA, 0.9), outline=CONTORNO, width=10)
        for x in (360, 720):
            d.line((x, 830, x, 1180), fill=_tom(SOFA, 0.65), width=8)
        _ = enc
        d.rounded_rectangle((-40, 1020, 140, 1640), radius=60, fill=SOFA, outline=CONTORNO, width=10)  # braços
        d.rounded_rectangle((940, 1020, 1120, 1640), radius=60, fill=SOFA, outline=CONTORNO, width=10)
        d.rectangle((130, 1500, 950, 1680), fill=_tom(SOFA, 0.7), outline=CONTORNO, width=8)  # base
        for x in (200, 880):
            d.rectangle((x, 1680, x + 30, 1740), fill=(40, 24, 20))
        d.rectangle((0, 1740, W, H), fill=(36, 24, 28))
        _piso(d, (0, 1760, W, H), (540, 1400), (48, 34, 38), rng, passo=200)
        # manta xadrez no braço esquerdo
        manta = [(-10, 1000), (160, 980), (190, 1300), (120, 1420), (-10, 1400)]
        d.polygon(manta, fill=(120, 60, 50))
        for k in range(5):
            d.line((0, 1040 + k * 80, 180, 1020 + k * 80), fill=(150, 90, 60), width=8)
            d.line((20 + k * 36, 990, 10 + k * 36, 1410), fill=(90, 40, 36), width=6)
        d.line(manta + [manta[0]], fill=CONTORNO, width=6)
        # luz da rua em listras na parede (persiana)
        luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(luz)
        for k in range(9):
            y = 260 + k * 46
            dl.polygon([(600, y), (1080, y - 70), (1080, y - 48), (600, y + 20)], fill=RUA + (26,))
        img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(5)))
        ys = np.arange(H, dtype=np.float32)[:, None]
        img.alpha_composite(_rgba(np.clip((ys - 1300) / 620, 0, 1) * 120 * np.ones((1, W)), (4, 2, 4)))
        img.alpha_composite(_rgba(np.clip((520 - ys) / 520, 0, 1) * 110 * np.ones((1, W)), (4, 2, 4)))
        del ys
        img.alpha_composite(brilho(600, TELA, 0.12), (W // 2 - 600, H - 700))
        return img.convert("RGB")

    def plano_sofa(self, t, lt, beat, estado):
        img = self.base_sofa.copy()
        d = ImageDraw.Draw(img)
        # sombra do ventilador girando na parede
        for k in range(3):
            a = t * 2.4 + k * 2 * math.pi / 3
            cx, cy = 540 + math.cos(a) * 300, 260 + math.sin(a) * 70
            d.line((540, 230, cx, cy), fill=_tom(PAREDE, 0.6), width=40)
        # almofadas do assento; a do meio afunda (alguém sentando)
        afunda = _ease((lt - 0.4) / 1.6) if beat.get("afunda") else (1.0 if beat.get("afundado") else 0.0)
        for i, (x0, x1) in enumerate(((130, 370), (370, 710), (710, 950))):
            prof = 60 * afunda if i == 1 else 0
            topo = [(x0, 1300), ((x0 + x1) / 2, 1290 + prof), (x1, 1300)]
            d.rounded_rectangle((x0, 1300, x1, 1520), radius=30, fill=SOFA, outline=CONTORNO, width=8)
            if prof:
                d.polygon([(x0 + 10, 1302), ((x0 + x1) / 2, 1290 + prof * 1.6), (x1 - 10, 1302)], fill=_tom(SOFA, 0.55))
                for k in range(4):  # rugas do tecido puxando pro centro
                    xa = x0 + 30 + k * (x1 - x0 - 60) / 3
                    d.line((xa, 1310, (x0 + x1) / 2 + (xa - (x0 + x1) / 2) * 0.3, 1300 + prof * 1.4), fill=_tom(SOFA, 0.45), width=5)
            d.line(topo, fill=_tom(SOFA, 1.35), width=5)
        # encosto: almofada do meio afundando também
        if afunda > 0.05:
            d.chord((420, 1000 + 60 * (1 - afunda), 660, 1240), 180, 360, fill=_tom(SOFA, 0.78))
            d.arc((420, 1000 + 60 * (1 - afunda), 660, 1240), 200, 340, fill=_tom(SOFA, 0.6), width=6)
        # tracinhos do rangido
        if beat.get("afunda") and 0.4 < lt < 1.6:
            k = (lt * 6) % 1
            for lado in (-1, 1):
                x = 540 + lado * (200 + 40 * k)
                d.line((x, 1250, x + lado * 30, 1220), fill=(230, 210, 200), width=6)
                d.line((x + lado * 10, 1290, x + lado * 46, 1280), fill=(230, 210, 200), width=6)
        self._farol_passando(img, t, 7.9, 1.5, y=-500)
        d = ImageDraw.Draw(img)
        self._poeira(d, (100, 700, 980, 1500), t, 26, 3)
        return img

    # ================================================================== CELULAR (grupo "Família" no app "Conversa")
    def _montar_celular(self):
        self.mao_cel = self._mao_celular()
        self._pc_cheio = self._porta_chaves(False)
        self._pc_vazio = self._porta_chaves(True)
        self.cel_x, self.cel_y = 122, 412
        cw, ch = 836, 1560
        spr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(spr)
        d.rounded_rectangle((0, 0, cw - 1, ch + 80), radius=78, fill=(8, 8, 11), outline=(80, 70, 80), width=5)
        d.rounded_rectangle((-2, 260, 4, 380), radius=3, fill=(60, 62, 74))
        d.rounded_rectangle((cw - 5, 300, cw + 2, 400), radius=3, fill=(60, 62, 74))
        sx, sy = 18, 18
        d.rounded_rectangle((sx, sy, cw - 18, ch + 60), radius=62, fill=(20, 14, 18))
        rng = np.random.default_rng(6)
        cor_d = (32, 22, 28)
        for gy in range(sy + 300, ch, 110):  # fundo do chat com desenhinhos (casinhas e corações)
            for gx in range(sx + 30, cw - 40, 110):
                x, y = gx + rng.uniform(-14, 14), gy + rng.uniform(-14, 14)
                if rng.random() < 0.5:
                    d.polygon([(x, y + 10), (x + 12, y), (x + 24, y + 10), (x + 24, y + 24), (x, y + 24)], outline=cor_d)
                else:
                    d.arc((x, y, x + 12, y + 12), 150, 360, fill=cor_d, width=3)
                    d.arc((x + 10, y, x + 22, y + 12), 180, 30, fill=cor_d, width=3)
                    d.line((x + 1, y + 8, x + 11, y + 20, x + 21, y + 8), fill=cor_d, width=3)
        # cabeçalho
        d.rounded_rectangle((sx, sy, cw - 18, sy + 214), radius=62, fill=(40, 26, 32))
        d.rectangle((sx, sy + 80, cw - 18, sy + 214), fill=(40, 26, 32))
        d.ellipse((sx + 386, sy + 18, sx + 414, sy + 46), fill=(4, 4, 6))
        for k in range(4):
            h = 8 + k * 6
            d.rectangle((sx + 610 + k * 12, sy + 48 - h, sx + 618 + k * 12, sy + 48), fill=BRANCO if k < 3 else (90, 90, 100))
        d.rounded_rectangle((sx + 722, sy + 26, sx + 770, sy + 48), radius=5, outline=BRANCO, width=3)
        d.rectangle((sx + 771, sy + 32, sx + 775, sy + 42), fill=BRANCO)
        d.rectangle((sx + 726, sy + 30, sx + 744, sy + 44), fill=BRANCO)
        d.line((sx + 52, sy + 116, sx + 34, sy + 136, sx + 52, sy + 156), fill=BRANCO, width=6, joint="curve")
        ax, ay = sx + 120, sy + 136  # avatar do grupo: casinha
        d.ellipse((ax - 48, ay - 48, ax + 48, ay + 48), fill=LIMAO)
        d.polygon([(ax - 26, ay - 2), (ax, ay - 26), (ax + 26, ay - 2), (ax + 20, ay - 2), (ax + 20, ay + 24),
                   (ax - 20, ay + 24), (ax - 20, ay - 2)], fill=(30, 60, 30))
        d.rectangle((ax - 6, ay + 8, ax + 6, ay + 24), fill=LIMAO)
        d.text((sx + 186, sy + 88), "Família", font=fonte("black", 46), fill=BRANCO)
        for k in range(3):
            d.ellipse((sx + 752, sy + 118 + k * 14, sx + 762, sy + 128 + k * 14), fill=BRANCO)
        d.arc((sx + 676, sy + 112, sx + 724, sy + 160), 100, 260, fill=BRANCO, width=10)
        # mensagem fixada da vó (placa do app)
        fy = sy + 214
        d.rectangle((sx, fy, cw - 18, fy + 84), fill=(54, 38, 34))
        d.line((sx, fy + 84, cw - 18, fy + 84), fill=(80, 56, 46), width=3)
        d.ellipse((sx + 34, fy + 24, sx + 58, fy + 48), fill=(255, 90, 90), outline=CONTORNO, width=3)  # alfinete
        d.line((sx + 46, fy + 48, sx + 40, fy + 66), fill=(200, 200, 200), width=4)
        d.text((sx + 80, fy + 10), "Fixada · Vó", font=fonte("xb", 24), fill=(255, 214, 102))
        d.text((sx + 80, fy + 40), "Depois das 3h, ninguém responde aqui.", font=fonte("xb", 30), fill=BRANCO)
        self.cel_fixada = (sx, fy, cw - 18, fy + 84)
        iy = sy + 1290
        self.cel_input = iy
        d.rectangle((sx, iy - 26, cw - 18, ch + 60), fill=(26, 18, 22))
        d.rounded_rectangle((sx + 24, iy, sx + 660, iy + 92), radius=46, fill=(48, 36, 42))
        d.ellipse((sx + 48, iy + 24, sx + 92, iy + 68), outline=CINZA, width=4)
        d.ellipse((sx + 60, iy + 38, sx + 66, iy + 44), fill=CINZA)
        d.ellipse((sx + 74, iy + 38, sx + 80, iy + 44), fill=CINZA)
        d.arc((sx + 58, iy + 40, sx + 82, iy + 60), 20, 160, fill=CINZA, width=3)
        d.line((sx + 560, iy + 30, sx + 580, iy + 62), fill=CINZA, width=5)
        d.rounded_rectangle((sx + 598, iy + 32, sx + 638, iy + 62), radius=6, outline=CINZA, width=4)
        self.cel = spr
        self.cel_topo = spr.crop((0, 0, cw, sy + 300))
        self.cel_base = spr.crop((0, iy - 26, cw, ch))
        m = Image.new("L", (360, 1700), 0)
        ImageDraw.Draw(m).polygon([(120, 0), (240, 0), (240, 1700), (120, 1700)], fill=20)
        m = m.filter(ImageFilter.GaussianBlur(30)).rotate(-24, expand=False)
        self.reflexo = Image.new("RGBA", m.size, (255, 255, 255, 0))
        self.reflexo.putalpha(m)
        fundo = self.plano_sala(0.0, 5.0, {}, {"relogio": "03:00", "bpm": 90}).filter(ImageFilter.GaussianBlur(16))
        self.fundo_celular = Image.blend(fundo, Image.new("RGB", fundo.size, (6, 2, 4)), 0.45)
        self.halo_tela = brilho(560, TELA, 0.22).resize((1300, 1700))
        self.glow_porta_desf = brilho(200, RUA, 0.5).resize((520, 120))

    def _maos_celular(self, d, ox, oy, t, fundo):
        pele = _mix(PELE, (150, 170, 240), 0.22)
        cla = _tom(pele, 1.12)
        if fundo:
            d.polygon([(-20 + ox, H + 40), (-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=MANGA)
            d.line([(-20 + ox, 1660 + oy), (170 + ox, 1720 + oy), (250 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((60 + ox, 1560 + oy, 200 + ox, 1830 + oy), fill=_tom(pele, 0.85), outline=CONTORNO, width=8)
            d.polygon([(W + 20 + ox, H + 40), (W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=MANGA)
            d.line([(W + 20 + ox, 1640 + oy), (900 + ox, 1700 + oy), (830 + ox, H + 40)], fill=CONTORNO, width=8)
            d.ellipse((870 + ox, 1480 + oy, 1060 + ox, 1800 + oy), fill=pele, outline=CONTORNO, width=8)
            return
        d.line((100 + ox, 1800 + oy, 150 + ox, 1660 + oy), fill=CONTORNO, width=70)
        d.ellipse((115 + ox, 1625 + oy, 185 + ox, 1695 + oy), fill=CONTORNO)
        d.line((100 + ox, 1800 + oy, 150 + ox, 1660 + oy), fill=pele, width=54)
        d.ellipse((123 + ox, 1633 + oy, 177 + ox, 1687 + oy), fill=pele)
        d.ellipse((134 + ox, 1640 + oy, 160 + ox, 1668 + oy), fill=cla)
        for k in range(3):
            fy = 1420 + k * 74 + oy + math.sin(t * 1.5 + k) * 2
            d.rounded_rectangle((922 + ox, fy, 1000 + ox, fy + 64), radius=30, fill=pele, outline=CONTORNO, width=7)
            d.rounded_rectangle((930 + ox, fy + 14, 954 + ox, fy + 44), radius=10, fill=cla)

    def _avatar(self, d, cx, cy, r, quem):
        nome, cor = NOMES[quem]
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cor, outline=(20, 14, 18), width=3)
        f = fonte("black", int(r * 1.1))
        ini = nome[0]
        tw = d.textlength(ini, font=f)
        d.text((cx - tw / 2, cy - r * 0.72), ini, font=f, fill=(30, 20, 24))

    def plano_celular(self, t, lt, beat, estado):
        img = self.fundo_celular.copy()
        p = self._pisca(t, lt, beat, estado)
        _colar(img, self.glow_porta_desf, (560, 1160), 0.5 + 0.5 * p)
        vem_de_fora = self._plano_ant != "celular"
        subida = _ease(lt / 0.3) if vem_de_fora else 1.0
        ox = 0
        if beat.get("sfx") == "vibra" and lt < 1.0 and (lt % 0.35) < 0.22:
            ox = int(math.sin(lt * 110) * 7)
        oy = int((1 - subida) * 520 + math.sin(t * 1.3) * 5)
        _colar(img, self.halo_tela, (W // 2 - 650 + ox, 330 + oy), 0.9)
        d = ImageDraw.Draw(img)
        self._maos_celular(d, ox, oy, t, True)
        px, py = self.cel_x + ox, self.cel_y + oy
        img.paste(self.cel, (px, py), self.cel)
        d = ImageDraw.Draw(img)
        sx, sy = px + 18, py + 18
        x0, x1 = sx, sx + 800
        tela = beat.get("tela") or {}
        sozinho = bool(tela.get("sozinho"))
        de_eu = tela.get("de") == "eu"
        de_outro = "de" in tela and not de_eu
        T_DIG = 0.8
        # mensagem do meu número que eu não mandei: chega sozinha (sem eu digitar); só "sozinho" digita no meu teclado
        T_ENV = (0.2 + len(tela.get("texto", "")) / 26 + 0.25) if sozinho else 0.12
        f, f_h, f_n = fonte("xb", 40), fonte("xb", 24), fonte("xb", 26)
        blocos = [("selo", "ONTEM")] + [(m, self._quebrar(d, m["texto"].split(), f, 540), False, 1.0) for m in HISTORICO]
        blocos.append(("selo", "HOJE"))
        for m in estado.get("chat", []):
            ultimo = m.get("_id") == id(beat.get("tela"))
            if ultimo and de_outro and lt < T_DIG:
                continue
            if ultimo and de_eu and lt < T_ENV:
                continue
            entra = _ease((lt - (T_DIG if de_outro else T_ENV)) / 0.2) if ultimo else 1.0
            linhas = self._quebrar(d, m["texto"].split(), f, 540) if "texto" in m else [["áudio"]]
            blocos.append((m, linhas, ultimo, entra))
        y = sy + self.cel_input - 18 - 30
        if de_outro and lt < T_DIG:  # três pontinhos (ou "gravando áudio")
            y -= 84
            d.rounded_rectangle((x0 + 36, y, x0 + 176, y + 84), radius=34, fill=(60, 46, 54))
            for k in range(3):
                pulo = max(0.0, math.sin(t * 9 - k * 0.8)) * 10
                d.ellipse((x0 + 66 + k * 30 - 9, y + 42 - pulo - 9, x0 + 66 + k * 30 + 9, y + 42 - pulo + 9),
                          fill=_mix((110, 110, 130), (220, 220, 235), pulo / 10))
            y -= 22
        f_selo = fonte("xb", 26)
        visto = estado.get("visto", 0)
        for bloco in reversed(blocos):
            if bloco[0] == "selo":
                y -= 64
                if y < sy + 290:
                    break
                ws = d.textlength(bloco[1], font=f_selo)
                d.rounded_rectangle((x0 + 400 - ws / 2 - 26, y, x0 + 400 + ws / 2 + 26, y + 42), radius=20, fill=(44, 32, 38))
                d.text((x0 + 400 - ws / 2, y + 6), bloco[1], font=f_selo, fill=CINZA)
                y -= 22
                continue
            m, linhas, ultimo, entra = bloco
            eu = m["de"] == "eu"
            fantasma = eu and m.get("hora") == "04:00"
            audio = "audio" in m
            nome = None if eu else NOMES.get(m["de"], ("?", BRANCO))
            alt = (130 if audio else max(1, len(linhas)) * 52 + 74) + (40 if nome else 0)
            extra = 60 if (visto and m.get("_id") == estado.get("visto_id")) else 0
            y -= alt + extra
            if y < sy + 290:
                break
            dy = (1 - entra) * 40
            if audio:
                larg = 560
            else:
                larg = max([d.textlength(" ".join(l), font=f) for l in linhas] + [170]) + 64
            if eu:
                bx1 = x1 - 36
                bx0, cor = bx1 - larg, (40, 92, 46)
                if fantasma:
                    cor = (110, 34, 42)
            else:
                bx0 = x0 + 96
                bx1, cor = bx0 + larg, (60, 46, 54)
                self._avatar(d, x0 + 54, y + dy + 40, 30, m["de"])
            yb = y + dy
            d.rounded_rectangle((bx0, yb, bx1, yb + alt - 16), radius=30, fill=cor)
            if fantasma:
                d.rounded_rectangle((bx0, yb, bx1, yb + alt - 16), radius=30, outline=VERM, width=4)
            yy = yb + 16
            if nome:
                d.text((bx0 + 30, yy), nome[0], font=f_n, fill=nome[1])
                yy += 40
            if audio:  # balão de áudio: play, onda e bolinha andando
                tocando = ultimo and beat.get("tipo") == "fala"
                prog = min(1.0, max(0.0, (lt - T_DIG) / max(1.0, estado.get("dur_beat", 3) - T_DIG))) if tocando else 1.0
                cxp, cyp = bx0 + 60, yy + 36
                d.ellipse((cxp - 30, cyp - 30, cxp + 30, cyp + 30), fill=(230, 230, 236))
                if tocando and prog < 1:
                    d.rectangle((cxp - 12, cyp - 14, cxp - 4, cyp + 14), fill=(60, 46, 54))
                    d.rectangle((cxp + 4, cyp - 14, cxp + 12, cyp + 14), fill=(60, 46, 54))
                else:
                    d.polygon([(cxp - 9, cyp - 15), (cxp + 15, cyp), (cxp - 9, cyp + 15)], fill=(60, 46, 54))
                for k in range(34):
                    xk = bx0 + 110 + k * 12
                    hk = 6 + 26 * abs(math.sin(k * 1.7) * math.cos(k * 0.6))
                    if tocando and k / 34 < prog:
                        hk *= 0.8 + 0.4 * abs(math.sin(t * 14 + k))
                    cor_k = LIMAO if k / 34 < prog else (150, 140, 150)
                    d.line((xk, cyp - hk / 2, xk, cyp + hk / 2), fill=cor_k, width=6)
                d.ellipse((bx0 + 110 + prog * 400 - 12, cyp - 12, bx0 + 110 + prog * 400 + 12, cyp + 12), fill=LIMAO)
                d.text((bx0 + 110, cyp + 30), m["audio"], font=f_h, fill=(200, 190, 200))
            else:
                for l in linhas:
                    d.text((bx0 + 30, yy), " ".join(l), font=f, fill=BRANCO)
                    yy += 52
            hora = m.get("hora", "03:00")
            wh = d.textlength(hora, font=f_h)
            cor_h = VERM if fantasma and int(t * 2.5) % 2 == 0 else ((255, 170, 170) if fantasma else (190, 180, 196))
            if eu:
                d.text((bx1 - 30 - wh - 44, yb + alt - 50), hora, font=f_h, fill=cor_h)
                for k in (0, 12):
                    xv, yv = bx1 - 64 + k, yb + alt - 36
                    d.line((xv, yv, xv + 7, yv + 8, xv + 20, yv - 8), fill=(80, 180, 255), width=4)
            else:
                d.text((bx1 - 26 - wh, yb + alt - 50), hora, font=f_h, fill=cor_h)
            if extra:  # "Visualizada por" com os avatares entrando um a um
                vy = yb + alt - 4
                n_vis = visto
                if tela.get("visto"):
                    n_vis = min(visto, int(max(0.0, lt - 0.3) / 0.3))
                d.text((bx1 - 470, vy + 10), "Visualizada por", font=f_h, fill=CINZA)
                for k in range(n_vis):
                    self._avatar(d, bx1 - 250 + k * 46, vy + 26, 20, AVATARES[k])
            y -= 22
        img.paste(self.cel_topo, (px, py), self.cel_topo)
        img.paste(self.cel_base, (px, py + self.cel_input - 8), self.cel_base)
        d = ImageDraw.Draw(img)
        d.text((sx + 40, sy + 14), estado.get("relogio", "03:00"), font=fonte("xb", 34), fill=BRANCO)
        if de_outro and lt < T_DIG and tela.get("audio"):
            status = "Mãe está gravando áudio" + "." * (int(t * 3) % 4)
            cor_s = LIMAO
        elif de_outro and lt < T_DIG:
            status = NOMES[tela["de"]][0] + " está digitando" + "." * (int(t * 3) % 4)
            cor_s = LIMAO
        else:
            status = "Mãe, Pai, Vó, Tia Cida, Lia, você"
            cor_s = (190, 180, 196)
        d.text((sx + 186, sy + 148), status, font=fonte("xb", 28), fill=cor_s)
        if tela.get("fixada"):  # a mensagem fixada acende
            fx0, fy0, fx1, fy1 = self.cel_fixada
            k = 0.5 + 0.5 * math.sin(lt * 6)
            d.rectangle((px + fx0 + 2, py + fy0 + 2, px + fx1 - 2, py + fy1), outline=_mix((120, 90, 40), (255, 214, 102), k), width=6)
        iy = sy + self.cel_input
        f_in = fonte("xb", 36)
        if de_eu and 0.2 <= lt < T_ENV:
            txt = tela["texto"][: int((lt - 0.2) * 26)]
            while txt and d.textlength(txt, font=f_in) > 430:
                txt = txt[1:]
            d.text((sx + 112, iy + 24), txt, font=f_in, fill=(255, 150, 150) if sozinho else BRANCO)
            cx_cursor = sx + 116 + d.textlength(txt, font=f_in)
            enviar = True
        else:
            d.text((sx + 112, iy + 24), "Mensagem", font=f_in, fill=(130, 118, 126))
            cx_cursor = sx + 110
            enviar = False
        if int(t * 2.2) % 2 == 0:
            d.line((cx_cursor, iy + 22, cx_cursor, iy + 70), fill=LIMAO, width=4)
        bx, by = sx + 684, iy + 46
        d.ellipse((bx - 46, by - 46, bx + 46, by + 46), fill=LIMAO)
        if enviar:
            d.polygon([(bx - 20, by - 22), (bx + 26, by), (bx - 20, by + 22), (bx - 12, by)], fill=(20, 40, 20))
        else:
            d.rounded_rectangle((bx - 11, by - 26, bx + 11, by + 8), radius=11, fill=(20, 40, 20))
            d.arc((bx - 20, by - 12, bx + 20, by + 18), 0, 180, fill=(20, 40, 20), width=4)
            d.line((bx, by + 18, bx, by + 28), fill=(20, 40, 20), width=4)
        if sozinho and de_eu and lt < T_ENV:  # teclado digitando sozinho: teclas acendendo sem dedo nenhum
            ky = iy - 196
            d.rectangle((sx, ky, sx + 800, ky + 160), fill=(30, 22, 26))
            for r in range(3):
                for c in range(10 - r):
                    kx = sx + 24 + r * 38 + c * 76
                    aceso = (int(lt * 26) * 7 + c * 3 + r * 5) % 11 == 0
                    d.rounded_rectangle((kx, ky + 10 + r * 50, kx + 66, ky + 52 + r * 50), radius=8,
                                        fill=(230, 120, 120) if aceso else (64, 52, 58))
        rx = int(((t * 70) % 1500) - 500)
        caixa = (sx, sy, sx + 800, min(H, sy + 1540))
        reg = img.crop(caixa)
        reg.paste(self.reflexo, (rx, -60), self.reflexo)
        img.paste(reg, caixa[:2])
        d = ImageDraw.Draw(img)
        if not (sozinho and lt < T_ENV):
            self._maos_celular(d, ox, oy, t, False)
        else:  # polegares afastados da tela: não sou eu digitando
            self._maos_celular(d, ox - 40, oy + 60, t, False)
        return img

    @staticmethod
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

    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
