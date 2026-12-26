"""Cenário da série Rodoviária: rodoviária de cidade média às 2h, quase vazia. Saguão de granilite com o painel
de partidas, a fileira de guichês (só o Guichê 7 aceso), a lanchonete fechando, o banheiro, o guarda-volumes,
o portão de vidro das plataformas, o corredor das plataformas 1 a 8 e, no fim dele, a plataforma 9, que não deveria
existir: acesa por lâmpada de sódio laranja de 1994 (a rodoviária de hoje é toda LED branco), com a fumaça do diesel
rente ao chão e um ônibus parado ao longe, de motor ligado.

Planos (16, em 8 espaços; fresta e jornal são da Parte 3):
- saguao: plano geral do saguão (painel lá no fundo, bancos de fibra verdes, guichês à esquerda, lanchonete à
  direita, pombo andando no granilite). Mostra a lanchonete e o guichê fechados quando o estado manda.
- painel: close do painel de partidas de LED (tela da série). A linha "02:10 NENHUM 09" pisca em magenta.
- relogio: o relógio de estação de duas faces, pendurado no teto (ponteiros pela hora do beat).
- portao: as duas folhas de vidro do acesso às plataformas ("SÓ COM PASSAGEM"); pelo vidro, o corredor escuro.
  "motor": true acende faróis e luz de sódio lá no fundo, o vidro treme e o copo de café no chão tomba.
- guiche: a Dona Nilza atrás do vidro do Guichê 7 (furo de falar, impressora matricial, luminária). Campos:
  "impressora": true (a passagem sai pela fenda), "fechado": true (persiana de ferro baixada, placa FECHADO).
- passagem: POV, as duas mãos segurando a passagem (tela da série). "verso": true mostra o carimbo TRANSFERIDA e
  "titular anterior: Nilza"; "data": true circula a data 23/12/1994. O polegar cobre o nome do passageiro.
- lanchonete: balcão com estufa, máquina de café soltando vapor, cadeiras viradas nas mesas e a Kátia baixando a
  porta de enrolar ("porta": true fecha durante o beat; depois fica fechada no saguão).
- guardavolumes: parede de armários numerados; "armario": true abre o nº 9 (mala de couro e etiqueta balançando);
  "etiqueta": true aproxima a etiqueta escrita à mão.
- banheiro: espelho comprido, pias, torneira pingando, luz piscando; "fila": true mostra no espelho, atrás de você,
  uma fila de vultos de mala na mão.
- plataformas: o corredor das plataformas 1 a 8 em perspectiva; "nove": true acende a placa 9 no fim, na luz de sódio.
- plataforma9: o portão da plataforma 9 aberto, luz de sódio laranja, fumaça de diesel, placa enferrujada e o ônibus parado ao longe, de
  porta aberta e letreiro NENHUM (nunca anda).
- fresta: a porta de ferro da lanchonete fechada vista de frente, com uma fresta de luz; pela fresta o olho da Kátia
  e a mão dela empurrando a página dobrada do jornal pra fora.
- jornal: a página de 1994 (POV, ela tremendo na luz): manchete "ÔNIBUS SOME NA SERRA COM 40 A BORDO" e foto da fila
  da plataforma 9, com a Nilza jovem e um vulto sem rosto no fim da fila (você).
- ombro: por cima do seu ombro, olhando o corredor até a luz laranja do fundo; "nilza": true põe a Dona Nilza ao seu lado.

Paleta própria: pastilha salmão das colunas (#D98466), chumbo-azulado do granilite (#3A3F47), verde-bandeira dos
bancos de fibra (#1E8C4E), branco-frio do LED (#E8F0FF) com o "NENHUM" em magenta (#FF3D9A) e o laranja de sódio da
plataforma 9 (#E8923A), com fumaça de diesel cinza-quente (#8A8078). Diferente do roxo/laranja do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV do
O 1204, dos bordôs de Grupo, Câmera e Wi-Fi, do barro/ferrugem da Balsa e do anil/cal do Sítio.
Tudo que é estático é desenhado e iluminado uma vez no __init__; desenhar() só cola as camadas e anima o resto.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, brilho, fonte, personagem

SALMAO = (217, 132, 102)
SALMAO_ESC = (150, 84, 66)
CHUMBO = (58, 63, 71)
CHUMBO_ESC = (32, 35, 42)
BANDEIRA = (30, 140, 78)
BANDEIRA_ESC = (16, 84, 48)
LED = (232, 240, 255)
MAGENTA = (255, 61, 154)
FUMACA = (138, 128, 120)
SODIO = (232, 146, 58)
FLUOR = (222, 234, 242)
TETO = (22, 24, 32)
PAPEL = (238, 230, 206)
TINTA = (58, 52, 132)  # fita roxa da impressora matricial
CONTORNO = (12, 10, 14)
PELE = (150, 100, 72)
MANGA = (52, 70, 104)  # jaqueta jeans
NILZA_PELE = (200, 146, 116)
NILZA_CABELO = (128, 50, 38)  # acaju de tintura, permanente dos anos 90
NILZA_ROUPA = (36, 48, 92)
KATIA_PELE = (120, 80, 58)
KATIA_CABELO = (28, 20, 18)
KATIA_ROUPA = (196, 64, 52)
METAL = (126, 136, 140)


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
    if img.mode == "RGBA":
        a = img.split()[3]
        rgb = _iluminar(img.convert("RGB"), luz).convert("RGBA")
        rgb.putalpha(a)
        return rgb
    arr = np.asarray(img.convert("RGB"), np.float32) * luz
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _tex(img, caixa, forca, seed, sx=1, sy=1):
    """Textura multiplicativa (granilite, concreto, metal) numa região; sx/sy esticam o ruído."""
    x0, y0, x1, y1 = (int(v) for v in caixa)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    w, h = x1 - x0, y1 - y0
    if w < 2 or h < 2:
        return
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((max(1, h // sy), max(1, w // sx))).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((w, h), Image.BILINEAR))
    n = n + rng.standard_normal((h, w)).astype(np.float32) * 0.35
    reg = img.crop((x0, y0, x1, y1))
    a = reg.split()[3] if reg.mode == "RGBA" else None
    arr = np.asarray(reg.convert("RGB"), np.float32) * (1 + forca * n)[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    if a is not None:
        out = out.convert("RGBA")
        out.putalpha(a)
    img.paste(out, (x0, y0))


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


def _hora(relogio):
    try:
        h, m = (int(v) for v in relogio.split(":"))
    except (ValueError, AttributeError):
        h, m = 2, 0
    return h, m


def _pastilhas(img, caixa, seed, cor=SALMAO, lado=26):
    """Parede de pastilhas: grade de quadradinhos com variação de tom e rejunte escuro."""
    x0, y0, x1, y1 = (int(v) for v in caixa)
    d = ImageDraw.Draw(img)
    d.rectangle(caixa, fill=_tom(cor, 0.55))
    rr = random.Random(seed)
    for yy in range(y0, y1, lado):
        for xx in range(x0, x1, lado):
            f = rr.uniform(0.84, 1.08)
            if rr.random() < 0.03:
                f = 0.6  # pastilha que caiu
            d.rectangle((xx + 2, yy + 2, min(x1, xx + lado - 2), min(y1, yy + lado - 2)), fill=_tom(cor, f))


def _placa(d, caixa, linhas, cor_fundo, cor_txt, tam, seta=None, borda=CONTORNO):
    x0, y0, x1, y1 = caixa
    d.rounded_rectangle(caixa, radius=10, fill=cor_fundo, outline=borda, width=5)
    f = fonte("black", tam)
    alt = tam * 1.12 * len(linhas)
    yy = (y0 + y1) / 2 - alt / 2
    for s in linhas:
        w = d.textlength(s, font=f)
        d.text(((x0 + x1) / 2 - w / 2, yy), s, font=f, fill=cor_txt)
        yy += tam * 1.12


def _granilite(img, caixa, seed, cor=CHUMBO, n=900):
    x0, y0, x1, y1 = caixa
    d = ImageDraw.Draw(img)
    rr = random.Random(seed)
    for _ in range(n):
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
        r = rr.uniform(1.5, 4.5) * (0.4 + 0.8 * (y - y0) / max(1, y1 - y0))
        d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=rr.choice((_tom(cor, 1.5), _tom(cor, 0.6), (190, 186, 178))))


def _pombo(d, x, y, t, s=1.0, vira=1):
    """Pombo andando: corpo cinza, pescoço que vai e volta, pezinhos."""
    pesc = math.sin(t * 7) * 10 * s
    d.ellipse((x - 40 * s, y - 26 * s, x + 34 * s, y + 20 * s), fill=(120, 124, 136), outline=CONTORNO, width=3)
    d.polygon([(x - vira * 40 * s, y - 6 * s), (x - vira * 70 * s, y - 16 * s), (x - vira * 66 * s, y + 4 * s)],
              fill=(90, 94, 106), outline=CONTORNO)
    hx, hy = x + vira * (36 * s + pesc), y - 34 * s
    d.ellipse((hx - 15 * s, hy - 15 * s, hx + 15 * s, hy + 15 * s), fill=(110, 116, 132), outline=CONTORNO, width=3)
    d.ellipse((hx - 12 * s, hy + 6 * s, hx + 10 * s, hy + 22 * s), fill=(80, 140, 120))  # pescoço furta-cor
    d.polygon([(hx + vira * 14 * s, hy - 2 * s), (hx + vira * 26 * s, hy + 3 * s), (hx + vira * 13 * s, hy + 6 * s)], fill=(60, 50, 50))
    d.ellipse((hx + vira * 3 * s - 3, hy - 6 * s - 3, hx + vira * 3 * s + 3, hy - 6 * s + 3), fill=(230, 120, 40))
    for k in (-1, 1):
        passo = math.sin(t * 7 + k) * 6 * s
        d.line((x + k * 10 * s, y + 18 * s, x + k * 10 * s + passo, y + 34 * s), fill=(200, 90, 90), width=4)


class Cenario:
    Y_LEGENDA = {"saguao": 1690, "painel": 1720, "relogio": 1700, "portao": 1430, "guiche": 1720,
                 "passagem": 330, "lanchonete": 1720, "guardavolumes": 1720, "banheiro": 1730,
                 "plataformas": 1700, "plataforma9": 1690, "ombro": 1720, "porta_onibus": 1720, "porta_rua": 1720, "fresta": 1720, "jornal": 330}
    PLANOS_DE_TEXTO = ("painel", "passagem", "relogio", "jornal")
    LUGAR = {"saguao": "saguao", "painel": "saguao", "relogio": "saguao", "portao": "plataformas",
             "guiche": "guiches", "passagem": "guiches", "lanchonete": "lanchonete",
             "guardavolumes": "guarda-volumes", "banheiro": "banheiro", "plataformas": "plataformas",
             "ombro": "plataformas", "plataforma9": "plataforma 9", "porta_onibus": "dentro do ônibus",
             "porta_rua": "porta da rua", "fresta": "lanchonete", "jornal": "lanchonete"}
    BALANCO = 0.4
    PLANO_FINAL = "plataforma9"
    ESTADO_INICIAL = {"relogio": "02:01", "bpm": 92, "porta": False, "fechado": False, "armario": False,
                      "nove": False}
    COR_FALA = {"nilza": (255, 150, 200), "katia": (255, 196, 120)}
    POEIRA = 22
    COR_POEIRA = (230, 226, 255)
    GRAO = 7.0

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_tubo = _radial(260, 1.6, 90)
        self.g_led = _radial(420, 1.8, 120)
        self.g_mag = _radial(200, 1.6, 50)
        self.g_farol = _radial(120, 1.5)
        self.g_farol_g = _radial(300, 1.8, 160)
        self.g_peq = _radial(40, 1.4)
        self.f_led = fonte("black", 58)
        self.f_led_peq = fonte("black", 40)
        self.f_mat = fonte("xb", 36)
        self.f_mat_g = fonte("black", 46)
        self._prep_saguao()
        self._prep_painel()
        self._prep_relogio()
        self._prep_guiche()
        self._prep_passagem()
        self._prep_lanchonete()
        self._prep_guardavolumes()
        self._prep_banheiro()
        self._prep_plataformas()
        self._prep_portao()
        self._prep_plataforma9()
        self._prep_ombro()
        self._prep_porta_onibus()
        self._prep_porta_rua()
        self._prep_fresta()
        self._prep_jornal()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        hum = (np.sin(2 * np.pi * 120 * tt) * 0.018 + np.sin(2 * np.pi * 240 * tt) * 0.006) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * tt))
        ruido = np.convolve(rng.standard_normal(n), np.ones(400) / 400, "same").astype(np.float32) * 1.3
        diesel = (np.sin(2 * np.pi * 34 * tt) * 0.05 + np.sin(2 * np.pi * 68 * tt) * 0.025) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * tt))
        pinga = np.zeros(n, np.float32)
        for k in np.arange(1.3, n / 44100, 2.7):
            i = int(k * 44100)
            m = min(n - i, 2200)
            if m > 0:
                pinga[i:i + m] += np.sin(2 * np.pi * 1400 * tt[:m] * (1 - tt[:m] * 6)) * np.exp(-tt[:m] / 0.02) * 0.05
        return hum + ruido + diesel + pinga

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        for k in ("porta", "fechado", "armario", "nove"):
            if beat.get(k):
                estado[k] = True

    def _tubo_pisca(self, t, seed=0.0):
        """Fluorescente velha: quase sempre acesa, com engasgos rápidos."""
        f = math.sin(t * 1.7 + seed) * math.sin(t * 3.3 + seed * 2)
        if f > 0.92:
            return 0.35 + 0.4 * (int(t * 30) % 2)
        return 1.0

    # ================================================ SAGUÃO (plano geral)
    def _prep_saguao(self):
        img = Image.new("RGB", (W, H), TETO)
        d = ImageDraw.Draw(img)
        vx, vy = 540, 760  # ponto de fuga
        # teto com forro e calhas de fluorescente
        d.polygon([(0, 0), (W, 0), (860, 420), (220, 420)], fill=(30, 32, 40))
        for k in range(6):
            f = k / 6
            ya = 40 + f * 330
            xa = 120 + f * 140
            d.rectangle((xa, ya, W - xa, ya + 16 - k * 2), fill=(200, 210, 220))
        # parede do fundo (pastilha) com o painel
        _pastilhas(img, (220, 420, 860, 1000), 3, SALMAO, 16)
        d.rectangle((300, 470, 780, 700), fill=(8, 8, 12), outline=CONTORNO, width=6)
        f = fonte("black", 20)
        linhas = [("01:40", "SERRA ALTA", "04"), ("02:10", "NENHUM", "09"), ("05:15", "VALE VERDE", "02"),
                  ("05:40", "PORTO SOL", "06"), ("06:00", "SAO TADEU", "01")]
        for i, (h_, dst, p) in enumerate(linhas):
            yy = 500 + i * 38
            if i == 1:
                continue
            d.text((318, yy), h_, font=f, fill=LED)
            d.text((420, yy), dst, font=f, fill=LED)
            d.text((730, yy), p, font=f, fill=LED)
        self.mini_painel = (318, 538)
        # portal das plataformas no fundo
        d.rectangle((440, 760, 640, 1000), fill=(10, 10, 16), outline=CONTORNO, width=5)
        _placa(d, (420, 716, 660, 756), ["PLATAFORMAS 1 A 8 ↑"], (30, 60, 110), (255, 255, 255), 20)
        # parede esquerda: guichês em perspectiva
        d.polygon([(0, 0), (220, 420), (220, 1000), (0, 1300)], fill=(46, 48, 58))
        _pastilhas(img, (0, 900, 220, 1300), 5, SALMAO_ESC, 14)
        for k in range(4):
            x0 = 10 + k * 52
            x1 = x0 + 40
            ya = 560 + k * 26 - (3 - k) * 40
            d.polygon([(x0, ya + 40), (x1, ya + 60), (x1, ya + 260), (x0, ya + 300)], fill=(20, 22, 30), outline=CONTORNO)
        self.guiche_saguao = [(10 + 2 * 52, 560 + 2 * 26 - 40), (50 + 2 * 52, 0)]
        _placa(d, (14, 470, 200, 520), ["GUICHÊS"], (30, 60, 110), (255, 255, 255), 24)
        # parede direita: lanchonete
        d.polygon([(W, 0), (860, 420), (860, 1000), (W, 1300)], fill=(46, 48, 58))
        d.polygon([(880, 560), (1060, 480), (1060, 1180), (880, 1030)], fill=(60, 40, 30), outline=CONTORNO)
        self.lanch_poly = [(880, 560), (1060, 480), (1060, 1180), (880, 1030)]
        d.polygon([(880, 900), (1060, 960), (1060, 1180), (880, 1030)], fill=(170, 160, 150), outline=CONTORNO)
        _placa(d, (880, 420, 1070, 470), ["LANCHES · CAFÉ"], (196, 64, 52), (255, 240, 220), 22)
        # piso de granilite em perspectiva
        d.polygon([(0, 1300), (220, 1000), (860, 1000), (W, 1300), (W, H), (0, H)], fill=CHUMBO)
        _granilite(img, (0, 1000, W, H), 7, CHUMBO, 1500)
        for k in range(-6, 7):
            d.line((vx + k * 60, 1000, vx + k * 300, H), fill=_tom(CHUMBO, 0.75), width=3)
        for yy in (1040, 1100, 1190, 1320, 1500, 1760):
            d.line((0, yy, W, yy), fill=_tom(CHUMBO, 0.75), width=3)
        # colunas de pastilha
        for cx_, larg, y0, y1 in ((250, 50, 420, 1030), (830, 50, 420, 1030), (90, 110, 0, 1500), (990, 110, 0, 1500)):
            _pastilhas(img, (cx_ - larg / 2, y0, cx_ + larg / 2, y1), int(cx_), SALMAO, 18)
            d.rectangle((cx_ - larg / 2, y0, cx_ + larg / 2, y1), outline=CONTORNO, width=4)
        # fileiras de bancos de fibra verdes
        for fila, (yb, esc) in enumerate(((1080, 0.45), (1220, 0.7), (1430, 1.0))):
            n = 6 if fila < 2 else 5
            larg = 90 * esc
            x_ini = vx - n * larg / 2
            for k in range(n):
                bx = x_ini + k * larg
                d.rounded_rectangle((bx + 4, yb - 80 * esc, bx + larg - 4, yb), radius=int(18 * esc), fill=BANDEIRA,
                                    outline=CONTORNO, width=max(2, int(5 * esc)))
                d.rounded_rectangle((bx + 4, yb - 6 * esc, bx + larg - 4, yb + 26 * esc), radius=int(10 * esc),
                                    fill=BANDEIRA_ESC, outline=CONTORNO, width=max(2, int(4 * esc)))
                d.ellipse((bx + larg * 0.3, yb - 70 * esc, bx + larg * 0.55, yb - 52 * esc), fill=_tom(BANDEIRA, 1.3))
            d.rectangle((x_ini, yb + 26 * esc, x_ini + n * larg, yb + 40 * esc), fill=METAL, outline=CONTORNO)
            for k in (0, n):
                d.line((x_ini + k * larg, yb + 40 * esc, x_ini + k * larg, yb + 120 * esc), fill=METAL, width=int(10 * esc))
        # mochila esquecida e lixeira
        d.rounded_rectangle((770, 1340, 850, 1440), radius=18, fill=(90, 60, 60), outline=CONTORNO, width=4)
        d.rectangle((140, 1360, 220, 1500), fill=(70, 74, 80), outline=CONTORNO, width=5)
        _placa(d, (130, 1300, 230, 1350), ["LIXO"], (240, 200, 60), (20, 20, 20), 24)
        luz = _luz([(540, 300, 700, 500, (0.95, 1.0, 1.05), 0.9, 1.1),
                    (540, 580, 300, 200, (0.9, 0.95, 1.1), 0.5, 1.4),
                    (540, 1400, 700, 500, (0.7, 0.75, 0.85), 0.5, 1.2)], (0.28, 0.28, 0.36))
        self.base_saguao = _iluminar(img, luz)
        # persiana da lanchonete (aparece fechada no saguão depois do beat "porta")
        lan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lan)
        dl.polygon(self.lanch_poly, fill=(110, 116, 122, 255), outline=CONTORNO + (255,))
        for k in range(1, 18):
            f_ = k / 18
            dl.line((880, 560 + f_ * 470, 1060, 480 + f_ * 700), fill=(70, 74, 80, 255), width=3)
        self.persiana_lanch = _iluminar(lan, luz)

    def plano_saguao(self, t, lt, beat, estado):
        img = self.base_saguao.copy()
        d = ImageDraw.Draw(img)
        x, y = self.mini_painel
        f = fonte("black", 20)
        cor = MAGENTA if int(t * 2.5) % 2 == 0 else _tom(MAGENTA, 0.35)
        for txt, dx in (("02:10", 0), ("NENHUM", 102), ("09", 412)):
            d.text((x + dx, y), txt, font=f, fill=cor)
        _brilhar(img, self.g_mag, MAGENTA, 540, y + 12, 0.25 if cor == MAGENTA else 0.08)
        if estado.get("porta"):
            img.paste(self.persiana_lanch, (0, 0), self.persiana_lanch)
        else:
            _brilhar(img, self.g_peq, (255, 220, 160), 970, 700, 0.6)
        if not estado.get("fechado"):
            _brilhar(img, self.g_peq, (255, 236, 200), 140, 640, 0.8)
        # pombo atravessando o granilite
        px = 200 + ((t * 40) % 760)
        _pombo(d, px, 1560 + math.sin(t * 7) * 2, t, 0.9, 1)
        # sacola plástica rolando
        sx = 1100 - ((t * 70) % 1300)
        sy = 1250 + abs(math.sin(t * 3)) * -30
        d.polygon([(sx, sy), (sx + 50, sy - 20 + math.sin(t * 5) * 10), (sx + 70, sy + 20), (sx + 20, sy + 30)],
                  fill=(220, 220, 230), outline=(150, 150, 160))
        # tubo que engasga
        if self._tubo_pisca(t) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 70))
        return img

    # ================================================ PAINEL (tela da série)
    PAINEL = (50, 380, 1030, 1420)
    LINHAS = [("01:40", "SERRA ALTA", "04", "PARTIU"), ("02:10", "NENHUM", "09", "EMBARQUE"),
              ("05:15", "VALE VERDE", "02", "CONFIRMADO"), ("05:40", "PORTO SOL", "06", "CONFIRMADO"),
              ("06:00", "SÃO TADEU", "01", "CONFIRMADO"), ("06:30", "SERRA ALTA", "04", "CONFIRMADO")]

    def _prep_painel(self):
        img = Image.new("RGB", (W, H), (0, 0, 0))
        _pastilhas(img, (0, 0, W, H), 31, SALMAO, 30)
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.PAINEL
        d.rectangle((x0 - 24, y0 - 24, x1 + 24, y1 + 24), fill=(40, 42, 48), outline=CONTORNO, width=8)
        d.rectangle((x0, y0, x1, y1), fill=(6, 6, 10))
        for xx in (x0 + 120, x1 - 120):  # hastes do teto
            d.rectangle((xx - 10, 0, xx + 10, y0 - 24), fill=METAL, outline=CONTORNO, width=3)
        # cabeçalho
        d.rectangle((x0, y0, x1, y0 + 110), fill=(20, 40, 90))
        f = fonte("black", 64)
        d.text((x0 + 30, y0 + 20), "PARTIDAS", font=f, fill=(255, 255, 255))
        fh = fonte("xb", 28)
        for txt, xx in (("HORA", x0 + 30), ("DESTINO", x0 + 220), ("PLAT.", x1 - 140)):
            d.text((xx, y0 + 120), txt, font=fh, fill=(150, 170, 220))
        self.y_linhas = [y0 + 170 + i * 128 for i in range(len(self.LINHAS))]
        for i, (h_, dst, p, sit) in enumerate(self.LINHAS):
            yy = self.y_linhas[i]
            if i != 1:
                d.text((x0 + 30, yy), h_, font=self.f_led, fill=LED)
                d.text((x0 + 220, yy), dst, font=self.f_led, fill=LED)
                d.text((x1 - 140, yy), p, font=self.f_led, fill=LED)
                d.text((x0 + 220, yy + 66), sit, font=self.f_led_peq, fill=_tom(LED, 0.55))
            d.line((x0 + 20, yy + 118, x1 - 20, yy + 118), fill=(30, 30, 40), width=2)
        # placa embaixo
        _placa(d, (190, 1490, 890, 1580), ["ÚLTIMA VENDA NOS GUICHÊS: 1h50"], (30, 60, 110), (255, 255, 255), 40)
        # grade de LED (pontinhos) por cima do painel
        grade = Image.new("L", (W, H), 0)
        dg = ImageDraw.Draw(grade)
        for xx in range(x0, x1, 6):
            dg.line((xx, y0 + 110, xx, y1), fill=120, width=2)
        for yy in range(y0 + 110, y1, 6):
            dg.line((x0, yy, x1, yy), fill=120, width=2)
        self.grade_painel = grade
        luz = _luz([(540, 900, 700, 800, (0.9, 0.95, 1.1), 0.6, 1.2)], (0.55, 0.55, 0.62))
        self.base_painel = _iluminar(img, luz)

    def plano_painel(self, t, lt, beat, estado):
        img = self.base_painel.copy()
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.PAINEL
        yy = self.y_linhas[1]
        aceso = int(t * 2.2) % 2 == 0
        cor = MAGENTA if aceso else _tom(MAGENTA, 0.3)
        _brilhar(img, self.g_led, MAGENTA, 540, yy + 60, 0.35 if aceso else 0.1)
        d = ImageDraw.Draw(img)
        d.text((x0 + 30, yy), "02:10", font=self.f_led, fill=cor)
        d.text((x0 + 220, yy), "NENHUM", font=self.f_led, fill=cor)
        d.text((x1 - 140, yy), "09", font=self.f_led, fill=cor)
        sit = "EMBARQUE IMEDIATO" if int(t * 0.8) % 2 == 0 else "EMBARQUE"
        d.text((x0 + 220, yy + 66), sit, font=self.f_led_peq, fill=cor)
        # letreiro corrido na última faixa
        f = self.f_led_peq
        msg = "   ATENÇÃO: NÃO DEIXE SUA BAGAGEM SEM VIGILÂNCIA   ·   BOA VIAGEM   ·"
        larg = d.textlength(msg, font=f)
        off = (t * 160) % larg
        faixa = Image.new("RGB", (x1 - x0 - 40, 60), (6, 6, 10))
        df = ImageDraw.Draw(faixa)
        df.text((-off, 6), msg + msg, font=f, fill=(140, 200, 255))
        img.paste(faixa, (x0 + 20, y1 - 80))
        # um segmento morto piscando
        if int(t * 7) % 5 == 0:
            d.rectangle((x0 + 600, self.y_linhas[3] + 10, x0 + 640, self.y_linhas[3] + 50), fill=(6, 6, 10))
        img.paste((0, 0, 0), (0, 0), self.grade_painel)
        if self._tubo_pisca(t, 2.0) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 50))
        return img

    # ================================================ RELÓGIO DE ESTAÇÃO
    def _prep_relogio(self):
        img = Image.new("RGB", (W, H), TETO)
        d = ImageDraw.Draw(img)
        # forro de placas e viga
        for yy in range(0, 900, 120):
            d.line((0, yy, W, yy), fill=(40, 42, 52), width=4)
        for xx in range(0, W, 180):
            d.line((xx, 0, xx, 900), fill=(40, 42, 52), width=4)
        d.rectangle((0, 900, W, 1000), fill=(60, 62, 70), outline=CONTORNO, width=5)
        _pastilhas(img, (0, 1000, W, H), 41, SALMAO, 30)
        # tubo de luz e placa pendurada
        d.rectangle((60, 180, 400, 210), fill=(230, 240, 245), outline=CONTORNO, width=3)
        d.line((540, 0, 540, 470), fill=METAL, width=16)
        d.rectangle((500, 450, 580, 490), fill=METAL, outline=CONTORNO, width=4)
        self.rel = (540, 840, 300)
        cx, cy, r = self.rel
        d.ellipse((cx - r - 30, cy - r - 30, cx + r + 30, cy + r + 30), fill=(30, 32, 38), outline=CONTORNO, width=8)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(240, 238, 230), outline=(80, 80, 90), width=6)
        for k in range(60):
            a = math.radians(k * 6)
            r0 = r * (0.82 if k % 5 == 0 else 0.9)
            d.line((cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r * 0.96, cy - math.cos(a) * r * 0.96),
                   fill=(20, 20, 24), width=10 if k % 5 == 0 else 3)
        f = fonte("black", 54)
        for n in range(1, 13):
            a = math.radians(n * 30)
            s = str(n)
            wv = d.textlength(s, font=f)
            d.text((cx + math.sin(a) * r * 0.66 - wv / 2, cy - math.cos(a) * r * 0.66 - 34), s, font=f, fill=(20, 20, 24))
        fm = fonte("xb", 26)
        d.text((cx - d.textlength("RODOVIÁRIA", font=fm) / 2, cy + r * 0.32), "RODOVIÁRIA", font=fm, fill=(120, 40, 60))
        _placa(d, (230, 1260, 850, 1360), ["EMBARQUE ↑   DESEMBARQUE ↓"], (30, 60, 110), (255, 255, 255), 40)
        _placa(d, (330, 1400, 750, 1480), ["HORÁRIO DE BRASÍLIA"], (240, 236, 220), (30, 30, 40), 34)
        luz = _luz([(230, 200, 500, 400, (0.95, 1.0, 1.05), 0.6, 1.2), (540, 840, 420, 420, (1.0, 1.0, 1.0), 0.5, 1.3)],
                   (0.42, 0.42, 0.5))
        self.base_relogio = _iluminar(img, luz)

    def plano_relogio(self, t, lt, beat, estado):
        img = self.base_relogio.copy()
        d = ImageDraw.Draw(img)
        cx, cy, r = self.rel
        h, m = _hora(estado["relogio"])
        seg = int(lt * 1) % 60
        ah = math.radians((h % 12 + m / 60) * 30)
        am = math.radians(m * 6 + (6 * _ease(lt / 0.3) if beat.get("pulo") else 0))
        as_ = math.radians(seg * 6 + math.sin(t * 40) * 1.5)
        d.line((cx, cy, cx + math.sin(ah) * r * 0.5, cy - math.cos(ah) * r * 0.5), fill=(20, 20, 24), width=22)
        d.line((cx, cy, cx + math.sin(am) * r * 0.8, cy - math.cos(am) * r * 0.8), fill=(20, 20, 24), width=14)
        d.line((cx - math.sin(as_) * r * 0.18, cy + math.cos(as_) * r * 0.18, cx + math.sin(as_) * r * 0.88,
                cy - math.cos(as_) * r * 0.88), fill=MAGENTA, width=5)
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=MAGENTA)
        # mariposa no tubo e reflexo no vidro
        mx, my = 230 + math.sin(t * 2.8) * 150, 230 + math.cos(t * 3.4) * 40
        asa = abs(math.sin(t * 38)) * 14 + 3
        d.polygon([(mx, my), (mx - 20, my - asa), (mx - 22, my + 5)], fill=(120, 110, 100))
        d.polygon([(mx, my), (mx + 20, my - asa), (mx + 22, my + 5)], fill=(120, 110, 100))
        ref = Image.new("L", (W, H), 0)
        ImageDraw.Draw(ref).polygon([(cx - 200 + math.sin(t) * 20, cy - 260), (cx - 120 + math.sin(t) * 20, cy - 280),
                                     (cx + 80, cy + 200), (cx, cy + 230)], fill=40)
        img.paste((255, 255, 255), (0, 0), ref.filter(ImageFilter.GaussianBlur(8)))
        return img

    # ================================================ PORTÃO DAS PLATAFORMAS (o motor que liga lá no fundo)
    def _prep_portao(self):
        # pelo vidro: o corredor das plataformas, escuro e desfocado
        fundo = self.base_plataformas.crop((140, 300, 940, 1700)).resize((W, H)).filter(ImageFilter.GaussianBlur(6))
        self.fundo_portao = fundo.point(lambda v: int(v * 0.6))
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        df = ImageDraw.Draw(fr)
        # parede de pastilha em volta do vão e granilite embaixo
        _pastilhas(fr, (0, 0, W, 250), 121, SALMAO, 28)
        _pastilhas(fr, (0, 250, 70, 1600), 122, SALMAO, 28)
        _pastilhas(fr, (1010, 250, W, 1600), 123, SALMAO, 28)
        df.rectangle((0, 1600, W, H), fill=CHUMBO + (255,))
        _granilite(fr, (0, 1600, W, H), 124, CHUMBO, 400)
        df.line((0, 1600, W, 1600), fill=CONTORNO + (255,), width=6)
        # placa do acesso
        df.rounded_rectangle((200, 40, 880, 200), radius=12, fill=(30, 60, 110, 255), outline=CONTORNO + (255,), width=6)
        f = fonte("black", 56)
        for i, s in enumerate(("ACESSO ÀS", "PLATAFORMAS 1 A 8")):
            df.text((540 - df.textlength(s, font=f) / 2, 52 + i * 70), s, font=f, fill=(255, 255, 255, 255))
        self.portao_folhas = []
        for k, (x0, x1) in enumerate(((70, 540), (540, 1010))):
            folha = Image.new("RGBA", (x1 - x0, 1350), (0, 0, 0, 0))
            dd = ImageDraw.Draw(folha)
            dd.rectangle((0, 0, x1 - x0 - 1, 1349), fill=(170, 200, 220, 34), outline=(150, 156, 160, 255), width=26)
            dd.polygon([(60, 26), (150, 26), (40, 1320), (26, 1320), (26, 600)], fill=(255, 255, 255, 34))
            # barra antipânico e adesivo
            dd.rectangle((40, 760, x1 - x0 - 40, 800), fill=(186, 190, 194, 255), outline=CONTORNO + (255,), width=5)
            dd.ellipse((60 if k else x1 - x0 - 230, 360, 230 if k else x1 - x0 - 60, 530), fill=(240, 200, 60, 255),
                       outline=CONTORNO + (255,), width=5)
            ax = 145 if k else x1 - x0 - 145
            fa = fonte("black", 26)
            for j, s in enumerate(("SÓ COM", "PASSAGEM")):
                dd.text((ax - dd.textlength(s, font=fa) / 2, 410 + j * 32), s, font=fa, fill=(20, 20, 24, 255))
            self.portao_folhas.append((folha, x0))
        _placa(df, (300, 1650, 780, 1730), ["FECHA À 1h"], (200, 40, 50), (255, 255, 255), 40)
        luz = _luz([(540, 120, 600, 300, (0.95, 1.0, 1.05), 0.5, 1.2), (540, 1700, 700, 400, (0.8, 0.85, 0.9), 0.3, 1.3)],
                   (0.5, 0.5, 0.58))
        self.frente_portao = _iluminar(fr, luz)
        self.portao_folhas = [(_iluminar(fl, luz[250:1600, x0:x0 + fl.width]), x0) for fl, x0 in self.portao_folhas]

    def plano_portao(self, t, lt, beat, estado):
        img = self.fundo_portao.copy()
        motor = beat.get("motor")
        liga = _ease(lt / 1.2) if motor else 0.0
        # lá no fundo do corredor: faróis acendendo e luz de sódio que não é desta rodoviária
        _brilhar(img, self.g_farol_g, SODIO, 560, 760, 0.15 + 0.35 * liga)
        for xx in (520, 600):
            _brilhar(img, self.g_farol, (255, 246, 226), xx, 800, (0.15 + 0.75 * liga) * (0.85 + 0.15 * math.sin(t * 9)))
        self._fumaca(img, t, 820, 4, FUMACA, 30 + int(40 * liga), 16, 380)
        img.paste(self.frente_portao, (0, 0), self.frente_portao)
        # as duas folhas de vidro tremendo com o motor
        trem = (math.sin(t * 61) * 3 + math.sin(t * 37) * 2) * liga
        for k, (folha, x0) in enumerate(self.portao_folhas):
            img.paste(folha, (int(x0 + trem * (1 if k else -1)), 250), folha)
        d = ImageDraw.Draw(img)
        if motor:
            for k in range(3):  # linhas de vibração no vidro
                yy = 600 + k * 260 + math.sin(t * 20 + k) * 6
                d.line((90, yy, 300, yy + 6), fill=(220, 230, 240), width=3)
                d.line((780, yy + 30, 990, yy + 24), fill=(220, 230, 240), width=3)
        # copo de café no chão tremendo até tombar
        cx = 760 + (int(t * 40) % 3 - 1) * 2 * liga
        if motor and lt > 1.6:
            d.polygon([(cx - 40, 1770), (cx + 40, 1756), (cx + 46, 1786), (cx - 34, 1800)], fill=(236, 232, 222), outline=CONTORNO)
            d.ellipse((cx + 30, 1790, cx + 110, 1812), fill=(60, 40, 30))
        else:
            d.polygon([(cx - 28, 1700), (cx + 28, 1700), (cx + 20, 1790), (cx - 20, 1790)], fill=(236, 232, 222), outline=CONTORNO)
            d.rectangle((cx - 28, 1700, cx + 28, 1712), fill=(120, 40, 40))
        _pombo(d, 260 + math.sin(t * 0.5) * 80, 1820, t, 0.8, 1 if math.cos(t * 0.5) > 0 else -1)
        if self._tubo_pisca(t, 7.0) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 70))
        return img

    # ================================================ GUICHÊ (Dona Nilza)
    def _prep_guiche(self):
        fundo = Image.new("RGB", (W, H), (44, 40, 48))
        d = ImageDraw.Draw(fundo)
        # dentro da cabine: prateleira de pastas, calendário, cofre
        d.rectangle((0, 300, W, 1200), fill=(62, 58, 66))
        for k in range(5):
            d.rectangle((60 + k * 70, 380, 110 + k * 70, 560), fill=((120, 60, 60), (50, 80, 120), (160, 140, 60), (60, 110, 80), (100, 60, 120))[k],
                        outline=CONTORNO, width=3)
        d.rectangle((40, 560, 420, 580), fill=(110, 90, 70), outline=CONTORNO, width=3)
        d.rectangle((760, 360, 940, 560), fill=(238, 232, 214), outline=CONTORNO, width=3)
        d.rectangle((760, 360, 940, 410), fill=(200, 50, 60))
        d.text((780, 420), "DEZ 1994", font=fonte("black", 30), fill=(30, 26, 30))
        for k in range(15):
            d.rectangle((780 + (k % 5) * 30, 470 + (k // 5) * 26, 798 + (k % 5) * 30, 484 + (k // 5) * 26), fill=(130, 120, 120))
        d.ellipse((780 + 2 * 30 - 8, 470 + 4 * 26 - 34, 798 + 2 * 30 + 8, 484 + 4 * 26 - 34), outline=(220, 40, 60), width=4)
        self.fundo_guiche = fundo
        # frente: parede de pastilha com a janela, balcão, vidro e placas (vai por cima da Nilza)
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _pastilhas(fr, (0, 0, W, 330), 61, SALMAO, 28)
        _pastilhas(fr, (0, 1180, W, H), 62, SALMAO, 28)
        _pastilhas(fr, (0, 330, 90, 1180), 63, SALMAO, 28)
        _pastilhas(fr, (990, 330, W, 1180), 64, SALMAO, 28)
        df = ImageDraw.Draw(fr)
        df.rectangle((90, 330, 990, 1180), outline=(140, 146, 150, 255), width=18)
        # balcão de granito com a fenda
        df.rectangle((40, 1150, 1040, 1260), fill=(70, 66, 72, 255), outline=CONTORNO + (255,), width=6)
        _granilite(fr, (40, 1150, 1040, 1260), 65, (70, 66, 72), 300)
        df.rectangle((380, 1150, 700, 1178), fill=(14, 12, 16, 255))
        # placas
        df.rounded_rectangle((300, 60, 780, 220), radius=12, fill=(30, 60, 110, 255), outline=CONTORNO + (255,), width=6)
        f = fonte("black", 92)
        df.text((540 - df.textlength("GUICHÊ 7", font=f) / 2, 80), "GUICHÊ 7", font=f, fill=(255, 255, 255, 255))
        df.rounded_rectangle((120, 240, 520, 310), radius=8, fill=(240, 236, 220, 255), outline=CONTORNO + (255,), width=4)
        df.text((140, 252), "VIAÇÃO SERRA FRIA", font=fonte("black", 36), fill=(120, 30, 50, 255))
        df.rounded_rectangle((600, 1290, 980, 1360), radius=8, fill=(240, 200, 60, 255), outline=CONTORNO + (255,), width=4)
        df.text((618, 1302), "PAGAMENTO EM DINHEIRO", font=fonte("black", 30), fill=(20, 20, 24, 255))
        # vidro: reflexo, furo de falar com grade
        vidro = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dv = ImageDraw.Draw(vidro)
        dv.rectangle((99, 339, 981, 1150), fill=(170, 200, 220, 26))
        dv.polygon([(160, 339), (300, 339), (120, 1150), (99, 1150), (99, 600)], fill=(255, 255, 255, 30))
        dv.polygon([(820, 339), (870, 339), (700, 1150), (650, 1150)], fill=(255, 255, 255, 22))
        dv.ellipse((470, 900, 610, 1040), fill=(30, 30, 36, 90), outline=(170, 176, 180, 255), width=8)
        for k in range(7):
            for j in range(7):
                if (k - 3) ** 2 + (j - 3) ** 2 <= 9:
                    dv.ellipse((490 + k * 15, 920 + j * 15, 500 + k * 15, 930 + j * 15), fill=(10, 10, 14, 200))
        fr = Image.alpha_composite(vidro, fr)
        luz = _luz([(540, 160, 600, 300, (0.95, 1.0, 1.05), 0.5, 1.2), (540, 760, 600, 600, (1.0, 0.9, 0.75), 0.4, 1.2)],
                   (0.55, 0.55, 0.62))
        self.frente_guiche = _iluminar(fr, luz)
        self.fundo_guiche = _iluminar(self.fundo_guiche, luz)
        # persiana de ferro (fechado)
        per = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dp = ImageDraw.Draw(per)
        dp.rectangle((99, 339, 981, 1150), fill=(96, 100, 106, 255))
        for yy in range(360, 1150, 34):
            dp.line((99, yy, 981, yy), fill=(60, 62, 68, 255), width=5)
            dp.line((99, yy + 6, 981, yy + 6), fill=(130, 134, 140, 255), width=2)
        dp.rounded_rectangle((330, 640, 750, 760), radius=10, fill=(200, 40, 50, 255), outline=CONTORNO + (255,), width=5)
        f = fonte("black", 78)
        dp.text((540 - dp.textlength("FECHADO", font=f) / 2, 650), "FECHADO", font=f, fill=(255, 255, 255, 255))
        self.persiana = _iluminar(per, luz)

    def _nilza(self, img, cx, cy, esc, t, falando, expressao="sorriso", olhar=(0.0, 0.2)):
        s = esc
        d = ImageDraw.Draw(img)
        # permanente acaju dos anos 90: cachos fofos em volta da cabeça (ela parou em 1994)
        lw = max(3, int(6 * s))
        for ang in range(-200, 25, 18):
            a = math.radians(ang)
            hx, hy = cx + math.cos(a) * 140 * s, cy - 20 * s + math.sin(a) * 150 * s
            d.ellipse((hx - 46 * s, hy - 46 * s, hx + 46 * s, hy + 46 * s), fill=NILZA_CABELO, outline=CONTORNO, width=lw)
        personagem(img, cx, cy, esc, t, pele=NILZA_PELE, cabelo=NILZA_CABELO, roupa=NILZA_ROUPA, falando=falando,
                   olhar=olhar, expressao=expressao)
        d = ImageDraw.Draw(img)
        for k in range(5):  # cachos da franja por cima
            hx = cx - 100 * s + k * 50 * s
            d.ellipse((hx - 34 * s, cy - 168 * s, hx + 34 * s, cy - 100 * s), fill=NILZA_CABELO, outline=CONTORNO, width=lw)
        # brincos de argola dourados e batom; lenço magenta do uniforme
        for lado in (-1, 1):
            bx = cx + lado * 116 * s
            balanca = math.sin(t * 2.4 + lado) * 4 * s
            d.ellipse((bx - 22 * s + balanca, cy + 30 * s, bx + 22 * s + balanca, cy + 78 * s), outline=(226, 178, 60),
                      width=max(2, int(6 * s)))
        d.polygon([(cx - 70 * s, cy + 170 * s), (cx + 70 * s, cy + 170 * s), (cx, cy + 260 * s)], fill=MAGENTA, outline=CONTORNO)
        # crachá
        d.rectangle((cx + 90 * s, cy + 280 * s, cx + 170 * s, cy + 330 * s), fill=(240, 240, 240), outline=CONTORNO, width=3)
        d.text((cx + 98 * s, cy + 288 * s), "NILZA", font=fonte("black", max(10, int(22 * s))), fill=(30, 30, 40))

    def plano_guiche(self, t, lt, beat, estado):
        img = self.fundo_guiche.copy()
        d = ImageDraw.Draw(img)
        fechado = beat.get("fechado") or estado.get("fechado")
        if not fechado:
            fala = beat.get("voz") == "nilza"
            expr = "sorriso" if fala or beat.get("nilza") == "sorri" else "medo"
            self._nilza(img, 540, 700, 1.15, t, fala, expr, olhar=(math.sin(t * 0.6) * 0.3, 0.3))
            d = ImageDraw.Draw(img)
            # impressora matricial e luminária
            d.rectangle((700, 1010, 980, 1150), fill=(190, 186, 176), outline=CONTORNO, width=5)
            d.rectangle((720, 1030, 960, 1050), fill=(40, 40, 44))
            cab = 730 + abs(((t * 3) % 2) - 1) * 210 if beat.get("impressora") else 760
            d.rectangle((cab, 1024, cab + 24, 1056), fill=(60, 60, 64))
            d.line((120, 1150, 180, 900, 300, 880), fill=(40, 40, 50), width=10)
            d.polygon([(260, 840), (360, 860), (330, 920), (250, 900)], fill=(40, 50, 60), outline=CONTORNO)
        img.paste(self.frente_guiche, (0, 0), self.frente_guiche)
        d = ImageDraw.Draw(img)
        if fechado:
            desce = _ease(lt / 0.6) if beat.get("fechado") else 1.0
            off = int((1 - desce) * -820)
            per = self.persiana.crop((0, 339 - off, W, 1150)) if off < 0 else self.persiana.crop((0, 339, W, 1150))
            img.paste(per, (0, 339), per)
        # passagem saindo pela fenda
        if beat.get("impressora") and not fechado:
            sai = _ease(lt / 1.4)
            yb = 1160 + sai * 260
            d.polygon([(400, 1164), (680, 1164), (700, yb + 20), (380, yb + 20)], fill=PAPEL, outline=CONTORNO)
            for k in range(4):
                d.line((420, 1180 + k * (yb - 1160) / 4 + 10, 560, 1180 + k * (yb - 1160) / 4 + 10), fill=TINTA, width=5)
        # reflexo do tubo que passa no vidro
        if self._tubo_pisca(t, 4.0) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 60))
        return img

    # ================================================ PASSAGEM (POV, tela da série)
    def _prep_passagem(self):
        fundo = self.base_saguao.crop((100, 900, 980, 1900)).resize((W, H)).filter(ImageFilter.GaussianBlur(18))
        self.fundo_passagem = fundo.point(lambda v: int(v * 0.5))
        pw, ph = 900, 640
        frente = Image.new("RGBA", (pw, ph), PAPEL + (255,))
        d = ImageDraw.Draw(frente)
        for xx in range(0, pw, 30):  # serrilhado
            d.ellipse((xx - 6, -6, xx + 6, 6), fill=(0, 0, 0, 0))
        d.rectangle((0, 0, pw - 1, ph - 1), outline=(150, 140, 120, 255), width=4)
        d.rectangle((0, 0, pw, 96), fill=(30, 60, 110, 255))
        d.text((30, 18), "VIAÇÃO SERRA FRIA", font=fonte("black", 54), fill=(255, 255, 255, 255))
        d.line((660, 96, 660, ph), fill=(150, 140, 120, 255), width=3)
        for yy in range(110, ph, 26):
            d.line((664, yy, 676, yy), fill=(150, 140, 120, 255), width=2)
        f, fg = self.f_mat, self.f_mat_g
        campos = [("ORIGEM", "RODOVIÁRIA CENTRAL", 120), ("DESTINO", "NENHUM", 210), ("PLAT.", "09", 300),
                  ("PARTIDA", "02:10", 390)]
        for rot, val, yy in campos:
            d.text((30, yy), rot, font=f, fill=(110, 100, 90, 255))
            d.text((230, yy - 6), val, font=fg, fill=TINTA + (255,))
        d.text((30, 470), "DATA", font=f, fill=(110, 100, 90, 255))
        d.text((230, 464), "23/12/1994", font=fg, fill=TINTA + (255,))
        self.data_xy = (230, 464)
        d.text((30, 560), "PASSAGEIRO", font=f, fill=(110, 100, 90, 255))
        d.text((250, 552), "▇▇▇▇▇▇▇ ▇▇▇", font=fg, fill=TINTA + (255,))
        d.text((700, 120), "POLTRONA", font=fonte("xb", 30), fill=(110, 100, 90, 255))
        d.text((720, 160), "09", font=fonte("black", 130), fill=TINTA + (255,))
        d.text((700, 400), "SÓ IDA", font=fonte("black", 50), fill=(180, 40, 60, 255))
        _tex(frente, (0, 96, pw, ph), 0.04, 71, 2, 2)
        self.passagem_frente = frente
        verso = Image.new("RGBA", (pw, ph), _tom(PAPEL, 0.95) + (255,))
        dv = ImageDraw.Draw(verso)
        dv.rectangle((0, 0, pw - 1, ph - 1), outline=(150, 140, 120, 255), width=4)
        for k, s in enumerate(["CONDIÇÕES DE TRANSPORTE", "Bilhete nominal e intransferível.",
                               "Embarque 10 min antes."]):
            dv.text((30, 30 + k * 44), s, font=fonte("xb", 30), fill=(120, 110, 100, 255))
        # carimbo roxo torto
        car = Image.new("RGBA", (620, 200), (0, 0, 0, 0))
        dc = ImageDraw.Draw(car)
        dc.rounded_rectangle((6, 6, 614, 194), radius=20, outline=(150, 30, 90, 230), width=10)
        dc.text((34, 44), "TRANSFERIDA", font=fonte("black", 86), fill=(150, 30, 90, 230))
        car = car.rotate(-8, resample=Image.BICUBIC, expand=True)
        verso.paste(car, (120, 190), car)
        dv.text((150, 470), "TITULAR ANTERIOR:", font=fonte("xb", 34), fill=(110, 100, 90, 255))
        dv.text((150, 520), "Nilza R. S. — 23/12/94", font=fonte("black", 50), fill=TINTA + (255,))
        _tex(verso, (0, 0, pw, ph), 0.05, 72, 2, 2)
        self.passagem_verso = verso

    def _mao(self, img, cx, cy, lado, tensao, t, polegar=40):
        """Mão do POV segurando a borda da passagem: dedos por trás, polegar por cima do papel."""
        d = ImageDraw.Draw(img)
        tr = math.sin(t * 31 + lado) * 3 * tensao
        cx, cy = cx + tr, cy + tr * 0.5
        pe, cl = PELE, _tom(PELE, 1.14)
        # manga da jaqueta vindo da borda de baixo
        d.polygon([(cx - 120, cy + 120), (cx + 120, cy + 120), (cx + 200 * lado + 160, H + 40), (cx + 200 * lado - 160, H + 40)],
                  fill=MANGA, outline=CONTORNO)
        d.line((cx - 120, cy + 140, cx + 120, cy + 140), fill=_tom(MANGA, 0.7), width=26)
        for k in range(3):
            d.line((cx - 80 + k * 70, cy + 180, cx - 80 + k * 70 + lado * 60, H), fill=_tom(MANGA, 1.2), width=3)
        # palma
        d.rounded_rectangle((cx - 110, cy - 90, cx + 110, cy + 140), radius=80, fill=pe, outline=CONTORNO, width=8)
        d.ellipse((cx - 60, cy - 30, cx + 60, cy + 80), fill=cl)
        # polegar em cima do papel
        tx = cx - lado * 40
        d.rounded_rectangle((tx - polegar, cy - 230, tx + polegar, cy - 40), radius=40, fill=pe, outline=CONTORNO, width=8)
        d.rounded_rectangle((tx - polegar + 14, cy - 222, tx + polegar - 14, cy - 170), radius=22, fill=cl, outline=_tom(PELE, 0.7), width=3)
        d.line((tx - 26, cy - 120, tx + 22, cy - 120), fill=_tom(PELE, 0.75), width=4)

    def plano_passagem(self, t, lt, beat, estado):
        img = self.fundo_passagem.copy()
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        verso = beat.get("verso")
        papel = (self.passagem_verso if verso else self.passagem_frente).copy()
        if beat.get("data") and not verso:
            dp = ImageDraw.Draw(papel)
            x, y = self.data_xy
            prog = _ease(lt / 0.8)
            dp.arc((x - 30, y - 20, x + 330, y + 76), -90, -90 + 360 * prog, fill=(200, 30, 60, 255), width=8)
        ang = -4 + math.sin(t * 1.3) * 1.5 + math.sin(t * 27) * 0.6 * tens
        if verso:  # vira a passagem no começo do beat
            vira = _ease(lt / 0.45)
            papel = papel.resize((max(20, int(papel.width * (0.2 + 0.8 * vira))), papel.height))
        rot = papel.rotate(ang, resample=Image.BICUBIC, expand=True)
        px = int(540 - rot.width / 2 + math.sin(t * 0.9) * 8)
        py = int(900 - rot.height / 2 + math.sin(t * 1.4) * 8)
        sombra = Image.new("RGBA", rot.size, (0, 0, 0, 120))
        img.paste(sombra, (px + 18, py + 26), rot.split()[3].point(lambda v: min(v, 120)))
        img.paste(rot, (px, py), rot)
        # luz fria de cima varrendo o papel
        brilho_ = Image.new("L", (W, H), 0)
        bx = 200 + (t * 120) % 900
        ImageDraw.Draw(brilho_).polygon([(bx, 300), (bx + 120, 300), (bx - 80, 1200), (bx - 200, 1200)], fill=26)
        img.paste((255, 255, 255), (0, 0), brilho_.filter(ImageFilter.GaussianBlur(20)))
        # mãos: a esquerda segura o canto onde fica o nome (polegar em cima dele)
        if verso:
            self._mao(img, 120, 1380, -1, tens, t)
            self._mao(img, 960, 1340, 1, tens, t + 1.0)
        else:
            self._mao(img, 400, 1330, -1, tens, t, polegar=70)
            self._mao(img, 960, 1250, 1, tens, t + 1.0)
        return img

    # ================================================ LANCHONETE (Kátia)
    def _prep_lanchonete(self):
        img = Image.new("RGB", (W, H), (40, 34, 34))
        d = ImageDraw.Draw(img)
        # parede do fundo com azulejo branco e cardápio
        d.rectangle((0, 200, W, 1000), fill=(214, 214, 206))
        for xx in range(0, W, 60):
            d.line((xx, 200, xx, 1000), fill=(180, 180, 172), width=2)
        for yy in range(200, 1000, 60):
            d.line((0, yy, W, yy), fill=(180, 180, 172), width=2)
        d.rectangle((60, 260, 520, 600), fill=(30, 34, 30), outline=(120, 80, 50), width=12)
        f = fonte("xb", 34)
        for k, (item, p) in enumerate((("PASTEL", "8,00"), ("COXINHA", "7,50"), ("PÃO DE QUEIJO", "5,00"),
                                       ("CAFÉ", "4,00"), ("PINGADO", "5,00"))):
            d.text((90, 290 + k * 58), item, font=f, fill=(240, 240, 230))
            d.text((400, 290 + k * 58), p, font=f, fill=(250, 210, 90))
        # máquina de café e prateleira com copos
        d.rectangle((640, 480, 900, 760), fill=(170, 176, 180), outline=CONTORNO, width=6)
        d.rectangle((660, 500, 880, 560), fill=(60, 62, 66))
        for k in range(2):
            d.rectangle((690 + k * 110, 640, 730 + k * 110, 680), fill=(40, 40, 44))
            d.rectangle((690 + k * 110, 700, 730 + k * 110, 750), fill=(240, 240, 236), outline=CONTORNO, width=3)
        d.rectangle((560, 300, 1040, 320), fill=(110, 90, 70), outline=CONTORNO, width=3)
        for k in range(7):
            d.rectangle((580 + k * 64, 240, 620 + k * 64, 300), fill=(200, 220, 230), outline=CONTORNO, width=3)
        # balcão e estufa (quase vazia: um pastel só)
        d.rectangle((0, 1000, W, 1400), fill=(150, 40, 38), outline=CONTORNO, width=8)
        _tex(img, (0, 1000, W, 1400), 0.05, 81, 3, 3)
        d.rectangle((0, 980, W, 1010), fill=(200, 200, 196), outline=CONTORNO, width=4)
        d.rectangle((80, 820, 560, 990), fill=(120, 110, 90), outline=CONTORNO, width=6)
        d.rectangle((96, 836, 544, 974), fill=(200, 170, 110))
        d.ellipse((380, 900, 500, 950), fill=(220, 160, 70), outline=CONTORNO, width=4)
        _placa(d, (120, 1080, 520, 1160), ["FECHAMOS À 1h"], (240, 236, 220), (30, 30, 40), 44)
        # cadeiras viradas em cima das mesas, no canto
        for k in range(2):
            mx = 700 + k * 200
            d.rectangle((mx - 70, 1450, mx + 70, 1470), fill=(200, 196, 188), outline=CONTORNO, width=4)
            d.line((mx, 1470, mx, 1640), fill=METAL, width=10)
            d.line((mx - 50, 1450, mx - 40, 1350), fill=METAL, width=8)
            d.line((mx + 50, 1450, mx + 40, 1350), fill=METAL, width=8)
            d.rectangle((mx - 60, 1330, mx + 60, 1350), fill=(30, 110, 70), outline=CONTORNO, width=3)
        d.polygon([(0, 1400), (W, 1400), (W, H), (0, H)], fill=CHUMBO)
        _granilite(img, (0, 1400, W, H), 82, CHUMBO, 500)
        luz = _luz([(540, 260, 700, 400, (1.0, 0.95, 0.85), 0.55, 1.2), (320, 900, 300, 180, (1.0, 0.85, 0.6), 0.4, 1.4)],
                   (0.4, 0.38, 0.42))
        self.base_lanchonete = _iluminar(img, luz)

    def plano_lanchonete(self, t, lt, beat, estado):
        img = self.base_lanchonete.copy()
        d = ImageDraw.Draw(img)
        # vapor da máquina
        for k in range(4):
            fase = (t * 0.5 + k / 4) % 1
            vx, vy = 770 + math.sin(t * 1.3 + k) * 20, 470 - fase * 260
            sz = 14 + fase * 36
            m = Image.new("L", (int(sz * 2), int(sz * 2)), 0)
            ImageDraw.Draw(m).ellipse((0, 0, sz * 2, sz * 2), fill=int(80 * (1 - fase)))
            img.paste((230, 230, 230), (int(vx - sz), int(vy - sz)), m.filter(ImageFilter.GaussianBlur(5)))
        # Kátia atrás do balcão, puxando a porta de enrolar
        fala = beat.get("voz") == "katia"
        fechando = beat.get("porta")
        prog = 0.3 * _ease((lt - 0.4) / 2.6) if fechando else (1.0 if estado.get("porta") else 0.0)
        if prog < 0.98:
            braco = 200 + (1 - prog) * 0 + prog * 500
            personagem(img, 540, 720 + prog * 120, 0.95, t, pele=KATIA_PELE, cabelo=KATIA_CABELO, roupa=KATIA_ROUPA,
                       falando=fala, olhar=(-0.2, 0.4), expressao="medo")
            d = ImageDraw.Draw(img)
            d.chord((540 - 130, 720 + prog * 120 - 170, 540 + 130, 720 + prog * 120 - 40), 180, 360, fill=(240, 240, 240),
                    outline=CONTORNO, width=5)  # touca
            d.line((470, 880 + prog * 120, 500, 1000), fill=(240, 240, 236), width=12)  # alças do avental
            d.line((610, 880 + prog * 120, 580, 1000), fill=(240, 240, 236), width=12)
            d.rectangle((600, 900 + prog * 120, 680, 940 + prog * 120), fill=(240, 240, 240), outline=CONTORNO, width=3)
            if fechando:
                d.line((700, 820 + prog * 100, 760, braco), fill=KATIA_PELE, width=40)
        # porta de enrolar descendo
        if prog > 0:
            yb = 140 + prog * 1260
            per = Image.new("RGB", (W, int(yb - 140) + 1), (112, 118, 124))
            dp = ImageDraw.Draw(per)
            for yy in range(int(yb - 140), 0, -30):
                dp.line((0, yy, W, yy), fill=(70, 74, 80), width=5)
                dp.line((0, yy - 8, W, yy - 8), fill=(150, 154, 160), width=2)
            img.paste(per, (0, 140))
            d = ImageDraw.Draw(img)
            d.rectangle((0, yb - 20, W, yb), fill=(60, 62, 68), outline=CONTORNO, width=4)
            d.rectangle((500, yb - 60, 580, yb - 20), fill=(30, 30, 34))  # puxador
        d.rectangle((0, 100, W, 150), fill=(60, 62, 68), outline=CONTORNO, width=5)
        # neon "ABERTO" que apaga
        aceso = prog < 0.3 and int(t * 6) % 7 != 0
        _placa(d, (360, 30, 720, 96), ["ABERTO"], (40, 20, 30), (255, 90, 120) if aceso else (80, 40, 50), 46)
        if aceso:
            _brilhar(img, self.g_mag, (255, 90, 120), 540, 64, 0.35)
        # ventilador de parede girando
        d = ImageDraw.Draw(img)
        vx, vy = 960, 220
        for k in range(3):
            a = t * 14 + k * 2.09
            d.ellipse((vx + math.cos(a) * 50 - 30, vy + math.sin(a) * 50 - 18, vx + math.cos(a) * 50 + 30, vy + math.sin(a) * 50 + 18),
                      fill=(150, 156, 160))
        d.ellipse((vx - 16, vy - 16, vx + 16, vy + 16), fill=(60, 60, 64))
        d.ellipse((vx - 90, vy - 90, vx + 90, vy + 90), outline=(90, 94, 100), width=4)
        return img

    # ================================================ GUARDA-VOLUMES
    ARM = (120, 360, 960, 1420)

    def _prep_guardavolumes(self):
        img = Image.new("RGB", (W, H), (40, 42, 50))
        d = ImageDraw.Draw(img)
        _pastilhas(img, (0, 0, W, 360), 91, SALMAO, 26)
        d = ImageDraw.Draw(img)
        _placa(d, (200, 160, 880, 300), ["GUARDA-VOLUMES"], (30, 60, 110), (255, 255, 255), 74)
        x0, y0, x1, y1 = self.ARM
        d.rectangle((x0 - 20, y0 - 20, x1 + 20, y1 + 20), fill=(60, 66, 70), outline=CONTORNO, width=6)
        self.portas = {}
        cw, ch = (x1 - x0) / 4, (y1 - y0) / 4
        f = fonte("black", 44)
        for i in range(16):
            c, r = i % 4, i // 4
            ax, ay = x0 + c * cw, y0 + r * ch
            n = i + 1
            self.portas[n] = (ax + 6, ay + 6, ax + cw - 6, ay + ch - 6)
            d.rectangle(self.portas[n], fill=(98, 124, 126), outline=CONTORNO, width=5)
            for k in range(4):
                d.line((ax + 30, ay + 30 + k * 14, ax + 110, ay + 30 + k * 14), fill=(60, 80, 82), width=4)
            d.rectangle((ax + cw - 70, ay + ch / 2 - 30, ax + cw - 30, ay + ch / 2 + 30), fill=(190, 190, 180), outline=CONTORNO, width=3)
            d.text((ax + 30, ay + ch - 80), f"{n:02d}", font=f, fill=(240, 236, 220))
        _granilite(img, (0, 1440, W, H), 92, CHUMBO, 300)
        d.rectangle((0, 1440, W, H), outline=None)
        d.polygon([(0, 1440), (W, 1440), (W, H), (0, H)], fill=CHUMBO)
        _granilite(img, (0, 1440, W, H), 93, CHUMBO, 500)
        _placa(d, (240, 1490, 840, 1570), ["FECHA À MEIA-NOITE"], (240, 200, 60), (20, 20, 24), 44)
        _tex(img, (x0, y0, x1, y1), 0.05, 94, 4, 4)
        luz = _luz([(540, 200, 700, 400, (0.95, 1.0, 1.05), 0.6, 1.2), (540, 900, 600, 700, (0.9, 0.95, 1.0), 0.35, 1.3)],
                   (0.42, 0.42, 0.5))
        self.base_guardavolumes = _iluminar(img, luz)
        # dentro do armário 9: mala de couro
        x0, y0, x1, y1 = self.portas[9]
        dentro = Image.new("RGB", (int(x1 - x0), int(y1 - y0)), (14, 12, 14))
        dd = ImageDraw.Draw(dentro)
        dd.rounded_rectangle((14, 60, dentro.width - 14, dentro.height - 10), radius=14, fill=(110, 66, 40), outline=CONTORNO, width=4)
        dd.line((14, 120, dentro.width - 14, 120), fill=(70, 40, 24), width=6)
        dd.rectangle((dentro.width / 2 - 30, 40, dentro.width / 2 + 30, 64), outline=(70, 40, 24), width=8)
        for xx in (40, dentro.width - 54):
            dd.rectangle((xx, 104, xx + 16, 136), fill=(200, 170, 80))
        self.dentro_9 = dentro

    def _etiqueta(self, s):
        e = Image.new("RGBA", (int(300 * s), int(180 * s)), (0, 0, 0, 0))
        d = ImageDraw.Draw(e)
        d.rounded_rectangle((0, 0, e.width - 1, e.height - 1), radius=int(18 * s), fill=(236, 220, 176, 255), outline=CONTORNO + (255,), width=max(2, int(4 * s)))
        d.ellipse((int(16 * s), int(16 * s), int(40 * s), int(40 * s)), fill=(40, 30, 30, 255))
        d.text((int(56 * s), int(12 * s)), "PLAT. 9 · 23/12", font=fonte("black", max(10, int(30 * s))), fill=(120, 30, 50, 255))
        # nome escrito à mão: rabisco cursivo
        pts = []
        for k in range(60):
            u = k / 59
            pts.append((int((30 + u * 240) * s), int((110 + math.sin(u * 31) * 18 + math.sin(u * 13) * 10) * s)))
        d.line(pts, fill=TINTA + (255,), width=max(2, int(5 * s)))
        d.line((int(30 * s), int(150 * s), int(270 * s), int(150 * s)), fill=(150, 130, 100, 255), width=max(1, int(2 * s)))
        return e

    def plano_guardavolumes(self, t, lt, beat, estado):
        img = self.base_guardavolumes.copy()
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.portas[9]
        aberto = beat.get("armario") or estado.get("armario")
        if aberto:
            abre = _ease(lt / 0.7) if beat.get("armario") else 1.0
            img.paste(self.dentro_9, (int(x0), int(y0)))
            _brilhar(img, self.g_peq, (255, 200, 150), (x0 + x1) / 2, y0 + 20, 0.6 + 0.2 * math.sin(t * 9))
            # porta girando na dobradiça da esquerda (vira um trapézio fino)
            larg = (x1 - x0) * (1 - 0.85 * abre)
            d.polygon([(x0, y0), (x0 - larg * 0.9, y0 - 30 * abre), (x0 - larg * 0.9, y1 + 30 * abre), (x0, y1)],
                      fill=(80, 104, 106), outline=CONTORNO)
            # etiqueta pendurada balançando
            ang = math.sin(t * 2.4) * 12
            e = self._etiqueta(0.5).rotate(ang, resample=Image.BICUBIC, expand=True)
            ex, ey = int((x0 + x1) / 2 + 10), int(y0 + 130)
            d.line(((x0 + x1) / 2 - 10, y0 + 110, ex + e.width / 2, ey + 10), fill=(200, 190, 170), width=3)
            img.paste(e, (ex, ey), e)
        if beat.get("etiqueta"):
            e = self._etiqueta(2.4).rotate(math.sin(t * 2.4) * 5, resample=Image.BICUBIC, expand=True)
            m = Image.new("RGBA", (W, H), (0, 0, 0, 150))
            img.paste(m, (0, 0), m)
            img.paste(e, (int(540 - e.width / 2), int(800 - e.height / 2)), e)
        # fluorescente engasgando
        if self._tubo_pisca(t, 6.0) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 80))
        return img

    # ================================================ BANHEIRO (espelho)
    def _prep_banheiro(self):
        img = Image.new("RGB", (W, H), (200, 206, 204))
        d = ImageDraw.Draw(img)
        for xx in range(0, W, 54):
            d.line((xx, 0, xx, H), fill=(166, 172, 170), width=2)
        for yy in range(0, H, 54):
            d.line((0, yy, W, yy), fill=(166, 172, 170), width=2)
        d.rectangle((0, 1180, W, 1230), fill=SALMAO)  # faixa salmão
        _placa(d, (330, 60, 750, 140), ["SANITÁRIOS"], (30, 60, 110), (255, 255, 255), 52)
        # espelho
        self.esp = (80, 240, 1000, 1000)
        x0, y0, x1, y1 = self.esp
        d.rectangle((x0 - 14, y0 - 14, x1 + 14, y1 + 14), fill=METAL, outline=CONTORNO, width=6)
        ref = Image.new("RGB", (x1 - x0, y1 - y0), (150, 156, 160))
        dr = ImageDraw.Draw(ref)
        # reflexo: portas de box e corredor escuro atrás de você
        for k in range(4):
            dr.rectangle((40 + k * 210, 120, 220 + k * 210, 760), fill=(120, 80, 70), outline=CONTORNO, width=4)
            dr.rectangle((60 + k * 210, 140, 200 + k * 210, 740), fill=(140, 92, 80))
        dr.rectangle((0, 0, x1 - x0, 110), fill=(170, 176, 176))
        dr.rectangle((380, 60, 540, 760), fill=(16, 16, 22))  # porta de saída aberta para o corredor
        self.reflexo = ref.point(lambda v: int(v * 0.72))
        # pias
        for k in range(3):
            px = 230 + k * 310
            d.rounded_rectangle((px - 120, 1100, px + 120, 1180), radius=30, fill=(236, 238, 236), outline=CONTORNO, width=6)
            d.rectangle((px - 10, 1040, px + 10, 1100), fill=METAL, outline=CONTORNO, width=3)
            d.line((px, 1050, px + 40, 1050), fill=METAL, width=12)
        d.rectangle((0, 1230, W, H), fill=(110, 116, 120))
        for xx in range(0, W, 90):
            d.line((xx, 1230, xx - 200, H), fill=(90, 94, 98), width=3)
        _placa(d, (60, 1290, 560, 1360), ["NÃO JOGUE PAPEL NO VASO"], (240, 236, 220), (30, 30, 40), 32)
        d.rectangle((860, 1250, 980, 1420), fill=(240, 240, 236), outline=CONTORNO, width=5)  # papeleira
        luz = _luz([(540, 160, 700, 300, (0.95, 1.0, 1.05), 0.6, 1.2)], (0.48, 0.5, 0.52))
        self.base_banheiro = _iluminar(img, luz)

    def plano_banheiro(self, t, lt, beat, estado):
        img = self.base_banheiro.copy()
        x0, y0, x1, y1 = self.esp
        ref = self.reflexo.copy()
        dr = ImageDraw.Draw(ref)
        if beat.get("fila"):
            n = min(5, 1 + int(lt * 3))
            for k in range(n):
                cx = (660 + k * 70) if k % 2 == 0 else (250 - k * 30)
                cy = 250 + k * 30
                s = 0.9 - k * 0.08
                dr.rounded_rectangle((cx - 80 * s, cy + 50 * s, cx + 80 * s, 760), radius=int(60 * s), fill=(8, 8, 12), outline=(120, 110, 150), width=3)
                dr.ellipse((cx - 50 * s, cy - 60 * s, cx + 50 * s, cy + 50 * s), fill=(8, 8, 12), outline=(120, 110, 150), width=3)
                dr.rectangle((cx + 70 * s, cy + 300 * s, cx + 160 * s, cy + 380 * s), fill=(70, 44, 30), outline=(0, 0, 0))
                if int(t * 1.3 + k) % 4:
                    for lado in (-1, 1):
                        dr.ellipse((cx + lado * 18 * s - 4, cy - 10 * s - 4, cx + lado * 18 * s + 4, cy - 10 * s + 4), fill=(170, 160, 200))
        # você no espelho (silhueta contra a luz, ombros embaixo)
        resp = math.sin(t * 2.0) * 6
        dr.ellipse((350, 360 + resp, 570, 620 + resp), fill=(30, 28, 34))
        dr.rounded_rectangle((200, 580 + resp, 720, 900), radius=120, fill=(34, 44, 66))
        dr.line((460, 590 + resp, 460, 760), fill=(24, 30, 46), width=6)
        img.paste(ref, (x0, y0))
        d = ImageDraw.Draw(img)
        # manchas do espelho
        for k in range(6):
            d.ellipse((x0 + 60 + k * 150, y1 - 60, x0 + 100 + k * 150, y1 - 30), fill=(120, 124, 120))
        # gota caindo da torneira do meio
        fase = (t * 0.9) % 1
        gy = 1060 + fase * 60
        d.ellipse((574, gy - 6, 586, gy + 10), fill=(180, 220, 255))
        # papel toalha balançando
        d.polygon([(880, 1420), (960, 1420), (960 + math.sin(t * 3) * 8, 1500), (880 + math.sin(t * 3) * 8, 1500)], fill=(240, 240, 236))
        if self._tubo_pisca(t, 8.0) < 1 or (beat.get("fila") and int(t * 9) % 6 == 0):
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 110))
        return img

    # ================================================ CORREDOR DAS PLATAFORMAS
    def _prep_plataformas(self):
        img = Image.new("RGB", (W, H), (18, 20, 28))
        d = ImageDraw.Draw(img)
        vx, vy = 560, 820
        # teto de concreto com tubos em perspectiva
        d.polygon([(0, 0), (W, 0), (vx + 90, vy - 70), (vx - 90, vy - 70)], fill=(44, 46, 54))
        for k in range(8):
            f = (k + 1) / 9
            y = vy - 70 - (vy - 70) * (1 - f) ** 1.6
            lx = (1 - (1 - f) ** 1.6)
            d.rectangle((vx - 30 - 260 * (1 - lx), y, vx + 30 + 260 * (1 - lx), y + 12 * (1 - lx) + 3), fill=(230, 240, 245))
        # parede esquerda de pastilha
        parede = Image.new("RGB", (W, H), (0, 0, 0))
        _pastilhas(parede, (0, 0, W, H), 101, SALMAO, 30)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(0, 0), (vx - 90, vy - 70), (vx - 90, vy + 60), (0, 1500)], fill=255)
        img.paste(parede, (0, 0), m)
        # lado direito: baias abertas (escuro) com pilares
        d.polygon([(W, 0), (vx + 90, vy - 70), (vx + 90, vy + 60), (W, 1500)], fill=(10, 10, 16))
        # piso com faixa amarela
        d.polygon([(0, 1500), (vx - 90, vy + 60), (vx + 90, vy + 60), (W, 1500), (W, H), (0, H)], fill=CHUMBO)
        _granilite(img, (0, vy + 60, W, H), 102, CHUMBO, 900)
        d.polygon([(760, H), (900, H), (vx + 60, vy + 60), (vx + 50, vy + 60)], fill=(230, 190, 40))
        # pilares e placas numeradas 1..8 penduradas
        self.placas_plat = []
        for k in range(8):
            f = (k + 0.6) / 8.6
            esc = (1 - f) ** 1.5
            x = vx + 90 + (W - vx - 90) * esc
            ytop = (vy - 70) * (1 - esc)
            ybot = vy + 60 + (1500 - vy - 60) * esc
            larg = 60 * esc + 6
            d.rectangle((x - larg, ytop, x + larg * 0.3, ybot), fill=(150, 150, 146), outline=CONTORNO, width=max(1, int(4 * esc)))
            pl = 120 * esc + 14
            px = x - larg - pl * 1.4
            py = ytop + (vy - ytop) * 0.35
            d.rectangle((px, py, px + pl * 1.2, py + pl), fill=(30, 60, 110), outline=CONTORNO, width=max(1, int(4 * esc)))
            fnt = fonte("black", max(8, int(pl * 0.8)))
            s = str(8 - k) if False else str(k + 1)
            d.text((px + pl * 0.6 - d.textlength(s, font=fnt) / 2, py + pl * 0.05), s, font=fnt, fill=(255, 255, 255))
            self.placas_plat.append((px, py, pl))
        _placa(d, (60, 1560, 620, 1640), ["AGUARDE ATRÁS DA FAIXA"], (240, 200, 60), (20, 20, 24), 36)
        luz = _luz([(560, 400, 600, 700, (0.95, 1.0, 1.05), 0.55, 1.2), (560, 1400, 700, 600, (0.8, 0.85, 0.9), 0.4, 1.3)],
                   (0.38, 0.38, 0.46))
        self.base_plataformas = _iluminar(img, luz)
        self.vp = (vx, vy)

    def _fumaca(self, img, t, y0, faixas, cor, forca=60, vel=14, larg=520):
        e = 6
        neb = Image.new("L", (W // e, H // e), 0)
        dn = ImageDraw.Draw(neb)
        for k in range(faixas):
            x = ((t * (vel + k * 5) + k * 260) % 1500) - 300
            y = y0 + k * 46
            dn.ellipse((x / e, y / e, (x + larg) / e, (y + 60 + k * 10) / e), fill=forca + k * 6)
        neb = neb.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
        img.paste(cor, (0, 0), neb)

    def plano_plataformas(self, t, lt, beat, estado):
        img = self.base_plataformas.copy()
        d = ImageDraw.Draw(img)
        vx, vy = self.vp
        nove = beat.get("nove") or estado.get("nove")
        # fundo do corredor: fumaça de diesel e luz de sódio quando a 9 aparece
        self._fumaca(img, t, vy - 60, 3, FUMACA, 25 + (30 if nove else 0), 14, 300)
        if nove:
            _brilhar(img, self.g_farol_g, SODIO, vx, vy - 40, 0.45 * (_ease(lt / 0.8) if beat.get("nove") else 1.0))
            ac = _ease(lt / 0.8) if beat.get("nove") else 1.0
            px, py, pl = vx - 40, vy - 150, 70
            _brilhar(img, self.g_mag, MAGENTA, px + pl * 0.6, py + pl / 2, 0.5 * ac + 0.15 * math.sin(t * 5))
            d = ImageDraw.Draw(img)
            d.rectangle((px, py, px + pl * 1.2, py + pl), fill=(80, 30, 50), outline=MAGENTA, width=3)
            fnt = fonte("black", 58)
            d.text((px + pl * 0.6 - d.textlength("9", font=fnt) / 2, py + 2), "9", font=fnt, fill=_tom(MAGENTA, 0.4 + 0.6 * ac))
        # papel de bala rolando e pombo ao longe
        sx = 900 - ((t * 60) % 700)
        d.polygon([(sx, 1500), (sx + 24, 1490), (sx + 30, 1512), (sx + 6, 1518)], fill=(230, 220, 200))
        _pombo(d, 320 + math.sin(t * 0.4) * 60, 1300, t, 0.7, -1 if math.cos(t * 0.4) > 0 else 1)
        # tubo do meio engasgando de verdade
        if self._tubo_pisca(t, 10.0) < 1 or (nove and int(t * 5) % 7 == 0):
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 90))
        return img

    # ================================================ PLATAFORMA 9 (ônibus parado ao longe)
    def _prep_plataforma9(self):
        img = Image.new("RGB", (W, H), (20, 18, 28))
        d = ImageDraw.Draw(img)
        # pátio escuro com a luz laranja de sódio, de antigamente
        topo, base = (18, 12, 10), (104, 58, 26)
        for yy in range(0, 1100):
            f = yy / 1100
            d.line((0, yy, W, yy), fill=tuple(int(topo[i] + (base[i] - topo[i]) * f) for i in range(3)))
        d.polygon([(0, 1100), (W, 1100), (W, H), (0, H)], fill=(40, 40, 46))
        _granilite(img, (0, 1100, W, H), 111, (50, 50, 56), 500)
        for k in range(-5, 6):  # vagas pintadas
            d.line((540 + k * 40, 1100, 540 + k * 220, H), fill=(170, 160, 120), width=4)
        # o ônibus, parado, lá longe
        bx0, by0, bx1, by1 = 400, 860, 700, 1060
        self.onibus = (bx0, by0, bx1, by1)
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=22, fill=(84, 80, 92), outline=CONTORNO, width=4)
        d.rectangle((bx0 + 20, by0 + 46, bx1 - 20, by0 + 110), fill=(30, 30, 40))
        d.rectangle((bx0 + 12, by0 + 8, bx1 - 12, by0 + 38), fill=(14, 10, 14))
        d.rectangle((bx0 + 30, by0 + 120, bx1 - 30, by0 + 136), fill=(150, 140, 160))
        for xx in (bx0 + 60, bx1 - 60):
            d.ellipse((xx - 26, by1 - 20, xx + 26, by1 + 20), fill=(10, 10, 12))
        # portão da plataforma 9: grade aberta, pilares e placa enferrujada
        d.rectangle((0, 0, 150, H), fill=(54, 52, 60), outline=CONTORNO, width=6)
        d.rectangle((930, 0, W, H), fill=(54, 52, 60), outline=CONTORNO, width=6)
        _pastilhas(img, (0, 0, 150, 1300), 112, SALMAO_ESC, 26)
        _pastilhas(img, (930, 0, W, 1300), 113, SALMAO_ESC, 26)
        d.rectangle((0, 0, W, 120), fill=(40, 38, 46), outline=CONTORNO, width=6)
        for xx in range(150, 330, 30):  # grade recolhida à esquerda
            d.line((xx, 120, xx, 1500), fill=(80, 76, 84), width=8)
        d.line((150, 300, 330, 300), fill=(80, 76, 84), width=8)
        d.line((150, 1200, 330, 1200), fill=(80, 76, 84), width=8)
        _placa(d, (620, 1460, 1040, 1540), ["SÓ EMBARQUE"], (240, 200, 60), (20, 20, 24), 44)
        self._placa9 = Image.new("RGBA", (420, 180), (0, 0, 0, 0))
        dp = ImageDraw.Draw(self._placa9)
        dp.rounded_rectangle((0, 0, 419, 179), radius=12, fill=(30, 60, 110, 255), outline=CONTORNO + (255,), width=6)
        dp.text((26, 14), "PLATAFORMA", font=fonte("black", 54), fill=(240, 240, 240, 255))
        dp.text((170, 70), "9", font=fonte("black", 100), fill=(255, 255, 255, 255))
        _tex(self._placa9, (0, 0, 420, 180), 0.25, 114, 3, 3)
        rr = random.Random(115)
        for _ in range(14):  # ferrugem
            fx, fy, fr = rr.uniform(10, 400), rr.uniform(10, 160), rr.uniform(5, 16)
            dp.ellipse((fx - fr, fy - fr * 0.7, fx + fr, fy + fr * 0.7), fill=(140, 80, 44, 220))
            dp.line((fx, fy, fx + rr.uniform(-4, 4), fy + fr * 3), fill=(120, 64, 36, 160), width=3)
        for xx in (250, 830):  # postes de sódio de 1994
            d.rectangle((xx - 8, 420, xx + 8, 1110), fill=(40, 36, 34), outline=CONTORNO, width=3)
            d.polygon([(xx - 50, 420), (xx + 50, 420), (xx + 30, 450), (xx - 30, 450)], fill=(60, 52, 46), outline=CONTORNO)
        self.postes9 = (250, 830)
        luz = _luz([(540, 960, 400, 260, (1.1, 0.9, 0.7), 0.4, 1.3), (540, 140, 600, 300, (0.9, 0.95, 1.05), 0.4, 1.2),
                    (250, 700, 300, 500, (1.2, 0.75, 0.35), 0.35, 1.3), (830, 700, 300, 500, (1.2, 0.75, 0.35), 0.35, 1.3)],
                   (0.55, 0.5, 0.48))
        self.base_plataforma9 = _iluminar(img, luz)

    def plano_plataforma9(self, t, lt, beat, estado):
        img = self.base_plataforma9.copy()
        d = ImageDraw.Draw(img)
        bx0, by0, bx1, by1 = self.onibus
        # lâmpadas de sódio zumbindo (uma engasga) e o letreiro NENHUM correndo
        f = fonte("black", 26)
        msg = "NENHUM  ·  NENHUM  ·  "
        larg = d.textlength(msg, font=f)
        let = Image.new("RGB", (bx1 - bx0 - 24, 30), (14, 10, 14))
        ImageDraw.Draw(let).text((-(t * 50 % larg), 0), msg * 3, font=f, fill=MAGENTA)
        for i, xx in enumerate(self.postes9):
            g = 0.55 if i == 0 else (0.55 if math.sin(t * 3.1) < 0.85 else 0.15)
            _brilhar(img, self.g_farol_g, SODIO, xx, 470, g)
            _brilhar(img, self.g_peq, (255, 210, 140), xx, 446, g + 0.2)
        img.paste(let, (bx0 + 12, by0 + 8))
        _brilhar(img, self.g_mag, MAGENTA, (bx0 + bx1) / 2, by0 + 22, 0.3)
        pul = 0.75 + 0.15 * math.sin(t * 2.2)
        for xx in (bx0 + 50, bx1 - 50):
            _brilhar(img, self.g_farol_g, (240, 236, 255), xx, by0 + 150, 0.35 * pul)
            _brilhar(img, self.g_farol, (255, 250, 240), xx, by0 + 150, 0.9 * pul)
        # porta aberta com luz de dentro
        d.rectangle((bx1 - 90, by0 + 60, bx1 - 40, by1 - 14), fill=(230, 220, 200))
        # fumaça do escapamento rente ao chão, saindo de trás do ônibus
        self._fumaca(img, t, 1010, 4, FUMACA, 55, 22, 380)
        self._fumaca(img, t * 1.4 + 9, 1120, 3, _tom(FUMACA, 1.1), 35, 30, 520)
        # placa enferrujada balançando na corrente
        ang = math.sin(t * 1.3) * 4
        p = self._placa9.rotate(ang, resample=Image.BICUBIC, expand=True)
        d = ImageDraw.Draw(img)
        d.line((440, 120, 440, 210), fill=(90, 90, 96), width=6)
        d.line((640, 120, 640, 210), fill=(90, 90, 96), width=6)
        img.paste(p, (int(540 - p.width / 2), 200), p)
        return img

    # ================================================ POR CIMA DO OMBRO
    def _prep_ombro(self):
        base = self.base_plataformas.copy()
        self.fundo_ombro = base.resize((int(W * 1.25), int(H * 1.25))).crop((140, 200, 140 + W, 200 + H))
        self.fundo_ombro = self.fundo_ombro.filter(ImageFilter.GaussianBlur(2))
        om = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(om)
        # nuca e ombro esquerdo (você), de costas, bem perto da câmera
        d.ellipse((-140, 980, 400, 1640), fill=(26, 22, 22, 255), outline=CONTORNO + (255,), width=8)  # cabeça
        d.rounded_rectangle((-300, 1480, 560, 2300), radius=240, fill=MANGA + (255,), outline=CONTORNO + (255,), width=10)
        d.line((-200, 1600, 520, 1640), fill=_tom(MANGA, 0.7) + (255,), width=30)  # gola
        d.line((300, 1560, 420, 2000), fill=(110, 60, 40, 255), width=34)  # alça da mochila
        d.ellipse((330, 1100, 400, 1220), fill=_tom(PELE, 0.7) + (255,), outline=CONTORNO + (255,), width=6)  # orelha
        self.ombro_rgba = om

    def plano_ombro(self, t, lt, beat, estado):
        img = self.fundo_ombro.copy()
        _brilhar(img, self.g_farol_g, SODIO, 600, 600, 0.4 + 0.05 * math.sin(t * 7))
        self._fumaca(img, t, 640, 4, FUMACA, 40, 12, 400)
        d = ImageDraw.Draw(img)
        # o 9 aceso lá no fundo
        _brilhar(img, self.g_mag, MAGENTA, 600, 560, 0.4 + 0.1 * math.sin(t * 5))
        d.text((585, 520), "9", font=fonte("black", 70), fill=MAGENTA)
        if beat.get("nilza"):
            chega = _ease(lt / 0.9)
            nx = 1180 - chega * 330
            fala = beat.get("voz") == "nilza"
            self._nilza(img, nx, 900, 1.6, t, fala, "sorriso", olhar=(-0.9, 0.3))
            sombra = Image.new("L", (W, H), 0)
            ImageDraw.Draw(sombra).rectangle((int(nx - 400), 0, W, H), fill=40)
            img.paste((10, 8, 20), (0, 0), sombra.filter(ImageFilter.GaussianBlur(40)))
        resp = math.sin(t * 2.0) * 8 + math.sin(t * 23) * 2 * max(0.0, (estado["bpm"] - 110) / 40)
        img.paste(self.ombro_rgba, (0, int(resp)), self.ombro_rgba)
        return img

    # ================================================ PORTA DO ÔNIBUS POR DENTRO (Parte 2)
    def _prep_porta_onibus(self):
        img = Image.new("RGB", (W, H), (40, 34, 38))
        d = ImageDraw.Draw(img)
        # teto baixo e corredor em perspectiva até o fundo
        d.polygon([(0, 0), (W, 0), (700, 640), (380, 640)], fill=(70, 64, 60))
        d.polygon([(380, 640), (700, 640), (W, H), (0, H)], fill=(52, 40, 36))
        d.polygon([(450, 640), (630, 640), (900, H), (180, H)], fill=(96, 60, 44))  # carpete do corredor
        self.fila_poltronas = []
        for k in range(5):  # poltronas dos dois lados, cada vez menores
            f = 1 - k * 0.17
            yb = 640 + (H - 640) * (1 - f) ** 0.6 * 0
            y0 = int(1500 - k * 170 * f - k * 40)
            for lado in (-1, 1):
                x = 540 + lado * int(330 * f + 80)
                d.rounded_rectangle((x - 150 * f, y0 - 420 * f, x + 150 * f, y0 + 40), radius=40, fill=(120, 34, 40), outline=CONTORNO, width=5)
                d.rounded_rectangle((x - 120 * f, y0 - 380 * f, x + 120 * f, y0 - 200 * f), radius=30, fill=(148, 48, 54))
        d.rectangle((0, 0, W, 90), fill=(34, 30, 30))
        _placa(d, (330, 130, 750, 200), ["POLTRONA 9 · RESERVADA"], (240, 200, 60), (20, 20, 24), 30)
        # para-brisa no fundo: noite e luz de sódio
        d.rectangle((380, 420, 700, 640), fill=(30, 22, 16))
        # passagens amassadas no chão
        rr = random.Random(131)
        self.bolas = [(rr.randint(230, 850), rr.randint(1500, 1840), rr.randint(22, 38)) for _ in range(9)]
        luz = _luz([(540, 80, 700, 260, (1.1, 0.9, 0.7), 0.4, 1.3), (540, 1000, 600, 500, (1.2, 0.8, 0.45), 0.3, 1.3)], (0.5, 0.46, 0.46))
        self.base_porta_onibus = _iluminar(img, luz)

    def plano_porta_onibus(self, t, lt, beat, estado):
        img = self.base_porta_onibus.copy()
        d = ImageDraw.Draw(img)
        # passageiros de 1994 sentados, só nucas e um walkman; abrem espaço na poltrona 9 (o vulto se afasta)
        for k, (x, y) in enumerate([(240, 1020), (860, 1010), (300, 800), (780, 790), (330, 650)]):
            bal = math.sin(t * 1.2 + k) * 4
            d.ellipse((x - 55, y - 70 + bal, x + 55, y + 50 + bal), fill=(8, 8, 12), outline=(110, 100, 140), width=3)
            d.rounded_rectangle((x - 90, y + 50 + bal, x + 90, y + 220), radius=50, fill=(10, 10, 14))
        d.line((240 - 45, 1000, 240 + 45, 1000), fill=(180, 170, 150), width=5)  # fone do walkman
        # poltrona 9 livre, com o assento iluminado
        ps = (540 + math.sin(t * 2) * 3)
        d.rounded_rectangle((ps - 150, 1260, ps + 150, 1420), radius=40, fill=(176, 60, 68), outline=CONTORNO, width=5)
        _brilhar(img, self.g_farol_g, SODIO, ps, 1330, 0.25 + 0.1 * math.sin(t * 3))
        # passagens de 1994 amassadas no chão
        for (x, y, r) in self.bolas:
            d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=PAPEL, outline=CONTORNO, width=3)
            d.line((x - r * 0.6, y, x + r * 0.5, y - 6), fill=TINTA, width=3)
        # o motorista: vulto no banco da frente, o vidro mostra o ESPELHO sem rosto
        d.rounded_rectangle((470, 560, 610, 700), radius=34, fill=(8, 8, 12))
        d.rectangle((450, 470, 630, 530), fill=(150, 156, 160), outline=CONTORNO, width=4)  # retrovisor
        d.ellipse((520, 490, 560, 520), fill=(70, 74, 80))
        if beat.get("porta") or estado.get("porta"):
            avanco = _ease(lt / 1.2)
            # suas mãos entrando no quadro, segurando a passagem
            d.ellipse((130 + avanco * 120, 1700 - avanco * 120, 380 + avanco * 120, 1980 - avanco * 120), fill=PELE, outline=CONTORNO, width=6)
            d.rectangle((300 + avanco * 120, 1580 - avanco * 120, 470 + avanco * 120, 1700 - avanco * 120), fill=PAPEL, outline=CONTORNO, width=4)
        self._fumaca(img, t, 1880, 3, FUMACA, 45, 20, 380)
        if self._tubo_pisca(t, 3.0) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 100))
        return img

    # ================================================ PORTA DE VIDRO DA RUA (Parte 2)
    def _prep_porta_rua(self):
        img = Image.new("RGB", (W, H), (14, 16, 26))
        d = ImageDraw.Draw(img)
        # rua lá fora: poste, calçada, nada se mexendo além do vento
        d.rectangle((0, 1250, W, H), fill=(30, 30, 36))
        d.rectangle((0, 1180, W, 1260), fill=(70, 70, 78))
        d.rectangle((760, 300, 790, 1190), fill=(30, 28, 30))
        d.rectangle((700, 280, 860, 320), fill=(40, 36, 34))
        self.poste_rua = (780, 330)
        # moldura da porta de vidro e barra de empurrar
        d.rectangle((60, 120, 1020, 1700), outline=CHUMBO, width=34)
        d.line((540, 120, 540, 1700), fill=CHUMBO, width=26)
        d.rounded_rectangle((470, 880, 510, 1060), radius=18, fill=(200, 206, 212), outline=CONTORNO, width=4)
        d.rounded_rectangle((570, 880, 610, 1060), radius=18, fill=(200, 206, 212), outline=CONTORNO, width=4)
        _placa(d, (240, 1540, 840, 1620), ["SAÍDA · EMPURRE"], (30, 140, 78), (255, 255, 255), 40)
        luz = _luz([(780, 330, 500, 300, (1.1, 0.9, 0.6), 0.35, 1.3)], (0.45, 0.5, 0.6))
        self.base_porta_rua = _iluminar(img, luz)
        self.g_postezao = _radial(260, 1.6)

    def plano_porta_rua(self, t, lt, beat, estado):
        img = self.base_porta_rua.copy()
        d = ImageDraw.Draw(img)
        px, py = self.poste_rua
        _brilhar(img, self.g_postezao, SODIO, px, py, 0.5 + 0.1 * math.sin(t * 5))
        # mariposas no poste
        for k in range(5):
            a = t * (2 + k * 0.3) + k
            d.ellipse((px + math.cos(a) * 60 - 5, py + math.sin(a) * 40 - 4, px + math.cos(a) * 60 + 5, py + math.sin(a) * 40 + 4), fill=(240, 230, 200))
        # reflexo do saguão (LED branco) no vidro, com a fila de passageiros às suas costas
        refl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(refl)
        dr.rectangle((94, 154, 520, 1666), fill=(232, 240, 255, 34))
        dr.rectangle((560, 154, 986, 1666), fill=(232, 240, 255, 22))
        for k in range(4 if beat.get("fila", True) else 0):
            x = 260 + k * 190
            dr.ellipse((x - 46, 700, x + 46, 800), fill=(6, 6, 10, 150))
            dr.rounded_rectangle((x - 70, 800, x + 70, 1180), radius=40, fill=(6, 6, 10, 150))
        # você
        dr.ellipse((460, 760, 620, 930), fill=(10, 10, 16, 170))
        dr.rounded_rectangle((380, 920, 700, 1300), radius=90, fill=(34, 44, 66, 150))
        img.paste(refl, (0, 0), refl)
        # a porta não abre: a barra treme quando você empurra
        if beat.get("empurra"):
            tr = math.sin(t * 40) * 5
            img = img.transform((W, H), Image.AFFINE, (1, 0, tr, 0, 1, 0))
        return img

    # ================================================ FRESTA (Parte 3: a porta de ferro da lanchonete)
    def _prep_fresta(self):
        img = Image.new("RGB", (W, H), (34, 36, 44))
        d = ImageDraw.Draw(img)
        for yy in range(0, H, 34):
            d.line((0, yy, W, yy), fill=(92, 98, 106), width=6)
            d.line((0, yy + 8, W, yy + 8), fill=(150, 156, 162), width=2)
        d.rectangle((0, 0, W, 60), fill=(60, 62, 68), outline=CONTORNO, width=5)
        _placa(d, (300, 140, 780, 230), ["FECHADO"], (196, 64, 52), (255, 240, 220), 56)
        d.rectangle((0, 1560, W, H), fill=CHUMBO)
        _granilite(img, (0, 1560, W, H), 11, CHUMBO, 400)
        luz = _luz([(540, 80, 700, 400, (0.9, 0.95, 1.05), 0.8, 1.2)], (0.3, 0.3, 0.38))
        self.base_fresta = _iluminar(img, luz)

    def plano_fresta(self, t, lt, beat, estado):
        img = self.base_fresta.copy()
        d = ImageDraw.Draw(img)
        # a fresta: porta levantada um palmo, luz quente de dentro
        fy0, fy1 = 1180, 1330 + int(math.sin(t * 3) * 4)
        d.rectangle((0, fy0, W, fy1), fill=(255, 196, 120))
        d.rectangle((0, fy0, W, fy0 + 14), fill=(60, 62, 68))
        d.rectangle((0, fy1, W, fy1 + 12), fill=(60, 62, 68), outline=CONTORNO, width=3)
        # o olho da Kátia, arregalado, piscando
        ex, ey = 360, (fy0 + fy1) // 2
        pisca = int(t * 1.7) % 5 == 0 and (t * 1.7) % 1 < 0.25
        d.ellipse((ex - 90, ey - 40, ex + 90, ey + 40), fill=(250, 244, 236), outline=CONTORNO, width=5)
        if not pisca:
            ox = ex + math.sin(t * 2.2) * 26
            d.ellipse((ox - 30, ey - 32, ox + 30, ey + 32), fill=(60, 36, 24))
            d.ellipse((ox - 10, ey - 12, ox + 10, ey + 8), fill=(10, 8, 8))
        else:
            d.rectangle((ex - 90, ey - 40, ex + 90, ey + 40), fill=KATIA_PELE)
        d.line((ex - 100, ey - 70, ex + 90, ey - 58), fill=(70, 40, 30), width=10)  # sobrancelha
        # a mão passando a página dobrada pela fresta, tremendo
        av = _ease(min(1.0, lt / 1.6))
        px = 1080 - av * 420 + math.sin(t * 18) * 3
        d.polygon([(px, ey - 36), (px + 360, ey - 52), (px + 370, ey + 42), (px + 6, ey + 48)], fill=PAPEL, outline=CONTORNO)
        for k in range(5):
            d.line((px + 24, ey - 24 + k * 13, px + 330, ey - 36 + k * 13), fill=(120, 112, 96), width=3)
        d.ellipse((px + 280, ey - 60, px + 470, ey + 70), fill=KATIA_PELE, outline=CONTORNO, width=5)
        # fumaça do café vazando pela fresta e luz piscando no teto
        for k in range(3):
            fase = (t * 0.6 + k / 3) % 1
            vx, vy = 200 + k * 330 + math.sin(t + k) * 20, fy0 - fase * 220
            m = Image.new("L", (160, 160), 0)
            ImageDraw.Draw(m).ellipse((0, 0, 160, 160), fill=int(70 * (1 - fase)))
            img.paste((235, 235, 235), (int(vx - 80), int(vy - 80)), m.filter(ImageFilter.GaussianBlur(14)))
        if self._tubo_pisca(t, 2.4) < 1:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), 90))
        return img

    # ================================================ JORNAL (Parte 3: a página de 1994)
    def _prep_jornal(self):
        img = Image.new("RGB", (W, H), (40, 34, 30))
        d = ImageDraw.Draw(img)
        d.rectangle((90, 150, 990, 1700), fill=(226, 214, 184), outline=CONTORNO, width=6)
        for k in range(20):  # amarelado e dobras
            d.line((90, 150 + k * 78, 990, 150 + k * 78 + (k % 3) * 4), fill=(206, 192, 160), width=2)
        d.line((540, 150, 540, 1700), fill=(200, 186, 152), width=5)
        d.text((130, 176), "O CORREIO DA SERRA · 24/12/1994", font=fonte("black", 34), fill=(70, 60, 50))
        d.rectangle((120, 236, 960, 244), fill=(40, 34, 30))
        d.text((120, 270), "ÔNIBUS SOME", font=fonte("anton", 150), fill=(28, 24, 22))
        d.text((120, 430), "NA SERRA COM", font=fonte("anton", 150), fill=(28, 24, 22))
        d.text((120, 590), "40 A BORDO", font=fonte("anton", 150), fill=(150, 30, 30))
        d.rectangle((120, 780, 960, 788), fill=(40, 34, 30))
        # foto granulada: a fila da plataforma 9 sob a luz de sódio
        d.rectangle((120, 820, 960, 1340), fill=(150, 112, 70), outline=CONTORNO, width=5)
        d.rectangle((120, 1230, 960, 1340), fill=(96, 70, 48))
        d.rectangle((640, 860, 940, 1230), fill=(60, 48, 40), outline=CONTORNO, width=3)  # ônibus ao fundo
        d.rectangle((650, 880, 930, 960), fill=(200, 170, 110))
        xs = [180, 280, 380, 480, 580, 690]
        for i, x in enumerate(xs):
            h_ = 300 - i * 6
            d.ellipse((x - 34, 960 + i * 2, x + 34, 1030 + i * 2), fill=(60, 44, 38))
            d.rounded_rectangle((x - 46, 1030 + i * 2, x + 46, 1030 + h_ // 2 + 150), radius=30, fill=(48, 38, 36))
        self.foto_nilza = (280, 1000)
        self.foto_voce = (690, 1000)
        d.text((120, 1360), "Fila de embarque na plataforma 9, às 2h05. Ninguém", font=fonte("black", 30), fill=(70, 60, 50))
        d.text((120, 1398), "chegou a Santa Rita do Vale. A linha foi cancelada.", font=fonte("black", 30), fill=(70, 60, 50))
        for k in range(6):
            d.rectangle((120, 1470 + k * 36, 960 if k % 2 else 880, 1488 + k * 36), fill=(188, 176, 148))
        self.base_jornal = img

    def plano_jornal(self, t, lt, beat, estado):
        img = self.base_jornal.copy()
        d = ImageDraw.Draw(img)
        # um círculo de caneta vermelha que se fecha em volta de você na foto (e da Nilza jovem)
        av = _ease(lt / 1.8)
        nx, ny = self.foto_nilza
        d.ellipse((nx - 70, ny - 60, nx + 70, ny + 90), outline=(80, 150, 230), width=6)
        vx, vy = self.foto_voce
        raio = 120 - 36 * av
        d.ellipse((vx - raio, vy - raio * 1.1, vx + raio, vy + raio * 1.5), outline=(210, 40, 50), width=9)
        # a luz de sódio da foto piscando e a página tremendo na mão dela
        k = 0.88 + 0.12 * math.sin(t * 9)
        img.paste((232, 146, 58), (120, 820), Image.new("L", (840, 520), int(40 * k)))
        # dedos segurando as pontas da página
        for x in (60, 1020):
            d.ellipse((x - 70, 1580 - 30, x + 70, 1700), fill=KATIA_PELE, outline=CONTORNO, width=5)
        tr = math.sin(t * 22) * 4
        img = img.transform((W, H), Image.AFFINE, (1, 0, tr, 0, 1, 0))
        # poeira no feixe de luz
        d = ImageDraw.Draw(img)
        for j in range(8):
            fase = (t * 0.2 + j * 0.13) % 1
            dx = 140 + j * 110 + math.sin(t + j) * 18
            d.ellipse((dx, 100 + fase * 1500, dx + 10, 110 + fase * 1500), fill=(255, 240, 210))
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
