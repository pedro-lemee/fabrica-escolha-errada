"""Cenário da série Barbearia: barbearia de bairro às 20h, último cliente do ano. Cadeira de couro vermelho de
frente para o espelho grande de 1979, bancada com as navalhas e o pote azul de desinfetante, porta de vidro com a
rua e o poste, salinha dos fundos com o telefone de parede, quadro de fotos dos clientes e a calçada.

Planos (16, em 7 espaços; coberto = espelho tapado pela capa, fone = fone pendurado chiando tesoura, da Parte 3;
navalha = close da lâmina com o reflexo minúsculo e a mão do Dito pegando-a, cacos = cacos do espelho no piso xadrez
com um rosto em cada, da Parte 4):
- cadeira (LUGAR "cadeira"): espelho (POV da cadeira: o espelho inteiro com você de capa listrada e o reflexo
  do Seu Dito atrás, navalha na nuca; bancada embaixo; a tela da série), reflexo (close do rosto do reflexo no
  espelho: não pisca, sorri de um lado; o seu rosto apavorado embaixo), nuca (detalhe no espelho: a lâmina na
  linha do pezinho, atrás da orelha, o papel de pescoço, o arrepio e o suor), ombro (por cima do seu ombro: atrás
  de você, de verdade, não tem ninguém; no espelho, tem), maos (POV para baixo: suas mãos agarradas no braço
  cromado da cadeira, cabelo caindo na capa e no piso xadrez).
- salao: cadeira (plano geral de lado: a cadeira, o espelho em perspectiva, a porta dos fundos com a cortina de
  contas, o ventilador de teto e o Seu Dito voltando).
- bancada: bancada (detalhe por cima: pote azul com os pentes e bolhas, navalhas, a navalha "DITO" fechada,
  pincel, talco, toalha quente soltando vapor, máquina com o fio balançando).
- fundos: fundos (a salinha vista da porta: lâmpada pendurada balançando, Seu Dito de costas no telefone de
  parede, pia pingando, placa "FIADO SÓ AMANHÃ"), telefone (close do telefone de parede com o fio enrolado
  balançando e o Seu Dito de perfil, falando).
- parede: quadro (o quadro de cortiça "ÚLTIMO CLIENTE DO ANO" com fotos de 1979 a 2025 e o espaço de 2026 vazio,
  "23/12 · 20h" a lápis; a sombra do ventilador passando).
- porta: porta (a porta de vidro por dentro: placa ABERTO/FECHADO balançando no barbante, rua, poste, gato no
  muro; no vidro, o reflexo fraco de você na cadeira com ele atrás).
- calcada: calcada (a fachada vista do outro lado da rua: letreiro "BARBEARIA DO DITO · DESDE 1979", o poste
  de barbeiro girando, a vitrine acesa com você na cadeira, cachorro dormindo, mariposas no poste).

Placas: "BARBEARIA DO DITO · DESDE 1979" (letreiro), "CORTE 35 · BARBA 25 · PEZINHO 10" (tabela de preços),
"ÚLTIMO CLIENTE DO ANO" (quadro) e "FIADO SÓ AMANHÃ" (fundos).

Paleta própria: salmão do azulejo (#D9826E), vermelho-cereja do couro da cadeira (#A8142C), cromo (#C9D1D6),
azul do pote de desinfetante (#2D7FD8), piso xadrez preto e creme e o verde-prata do espelho velho. Diferente do
roxo/laranja do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV do O 1204, dos bordôs de Grupo,
Câmera e Wi-Fi, do musgo do Apartamento, do café/ciano da Chamada, do anil/cal do Sítio e do barro da Balsa.

Campos de beat: "dito": "fundos" | "voltando" | "atras" (onde está o barbeiro de verdade), "aperta" (a navalha
aperta: pele afunda, mãos tremem), "sobe" (a navalha sobe pela nuca durante o beat), "dois" (o Seu Dito volta
para trás de você e o espelho mostra os dois: ele e o reflexo), "mudo" (o telefone só chia tesoura).
Tudo que é estático é desenhado e iluminado uma vez no __init__; desenhar() só cola as camadas e anima o resto.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, brilho, fonte, personagem

SALMAO = (217, 130, 110)
SALMAO_ESC = (150, 78, 66)
REJUNTE = (238, 214, 198)
CREME = (232, 222, 196)
CEREJA = (168, 20, 44)
CEREJA_ESC = (96, 10, 26)
CROMO = (201, 209, 214)
CROMO_ESC = (104, 112, 122)
AZUL_POTE = (45, 127, 216)
PISO_A = (232, 226, 210)
PISO_B = (24, 22, 26)
FLUOR = (236, 242, 255)
NOITE = (12, 16, 28)
POSTE = (255, 222, 226)
JALECO = (236, 238, 240)
CAPA_ESC = (26, 38, 70)
CAPA_CLARA = (226, 228, 236)
MADEIRA = (122, 76, 46)
CORTICA = (178, 130, 82)
CONTORNO = (14, 10, 12)
PELE_VOCE = (176, 120, 86)
PELE_DITO = (198, 146, 110)
GRISALHO = (172, 168, 164)
OSSO = (228, 214, 184)
LAMINA = (214, 222, 230)
TINTA_ESPELHO = np.array([0.80, 0.90, 0.88], np.float32)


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
    if g <= 0.01:
        return
    img.paste(cor, (int(cx - mascara.width / 2), int(cy - mascara.height / 2)), _ganho(mascara, g))


def _txt(d, xy, s, tam, cor, nome="black", centro=False):
    f = fonte(nome, tam)
    x, y = xy
    if centro:
        x -= d.textlength(s, font=f) / 2
    d.text((x, y), s, font=f, fill=cor)


def _azulejo(img, caixa, seed, lado=90, cor=SALMAO):
    """Azulejo salmão com rejunte claro e variação de cor de peça para peça."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = caixa
    rng = np.random.default_rng(seed)
    d.rectangle(caixa, fill=REJUNTE)
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            f = 0.9 + rng.uniform(0, 0.16)
            d.rectangle((x + 3, y + 3, min(x1, x + lado - 3), min(y1, y + lado - 3)), fill=_tom(cor, f))
            d.line((x + 10, y + 10, x + lado * 0.4, y + 10), fill=_tom(cor, f * 1.12), width=4)
            x += lado
        y += lado


def _xadrez(img, caixa, fuga, n_col=9, n_lin=7, seed=0):
    """Piso xadrez preto e creme em perspectiva: linhas que fogem para o ponto (fx, fy)."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = caixa
    fx, fy = fuga
    largura = (x1 - x0) * 2.2
    for i in range(n_lin):
        a, b = i / n_lin, (i + 1) / n_lin
        ya, yb = y0 + (y1 - y0) * a ** 1.6, y0 + (y1 - y0) * b ** 1.6
        for j in range(-n_col, n_col + 1):
            def px(y, k):
                s = (y - fy) / max(1, (y1 - fy))
                return fx + (k / n_col) * largura * s
            pts = [(px(ya, j), ya), (px(ya, j + 1), ya), (px(yb, j + 1), yb), (px(yb, j), yb)]
            d.polygon(pts, fill=PISO_A if (i + j) % 2 == 0 else PISO_B)


def _navalha(d, x, y, ang, esc=1.0, aberta=True, brilho_t=None):
    """Navalha de barbeiro: cabo de osso e lâmina com fio escuro. (x, y) = ponta do cabo junto da lâmina."""
    ca, sa = math.cos(ang), math.sin(ang)

    def R(u, v):
        return (x + (u * ca - v * sa) * esc, y + (u * sa + v * ca) * esc)
    cabo = [R(0, -14), R(-170, -18), R(-182, -4), R(-172, 12), R(0, 12)]
    d.polygon(cabo, fill=OSSO, outline=CONTORNO)
    d.line([R(-20, -2), R(-160, -4)], fill=_tom(OSSO, 0.8), width=max(2, int(4 * esc)))
    d.ellipse([R(-8, -6)[0] - 6 * esc, R(-8, -6)[1] - 6 * esc, R(-8, -6)[0] + 6 * esc, R(-8, -6)[1] + 6 * esc],
              fill=CROMO_ESC)
    if aberta:
        lam = [R(0, -16), R(150, -22), R(172, -10), R(168, 18), R(0, 12)]
        d.polygon(lam, fill=LAMINA, outline=CONTORNO)
        d.line([R(4, 12), R(168, 18)], fill=(70, 76, 86), width=max(2, int(5 * esc)))
        d.line([R(10, -8), R(150, -14)], fill=(250, 252, 255), width=max(2, int(3 * esc)))
        if brilho_t is not None:
            u = 20 + (brilho_t % 1.6) / 1.6 * 150
            gx, gy = R(u, 0)
            d.line((gx - 8 * esc, gy - 18 * esc, gx + 8 * esc, gy + 18 * esc), fill=(255, 255, 255), width=max(2, int(5 * esc)))


def _bigode(d, cx, cy, s, cor=GRISALHO):
    """Bigode grisalho e cabelo grisalho de barbeiro por cima do rosto do visual.personagem."""
    my = cy + 82 * s
    d.chord((cx - 70 * s, my - 26 * s, cx + 70 * s, my + 30 * s), 180, 360, fill=cor, outline=CONTORNO, width=max(2, int(5 * s)))


def _capa(img, pts, seed=0, listra=46, ang=0.0):
    """Capa de corte listrada (azul-marinho e branco) recortada pelo polígono pts."""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    pad = Image.new("RGB", (W, H), CAPA_ESC)
    dp = ImageDraw.Draw(pad)
    for k in range(-40, 60):
        x = k * listra
        dp.polygon([(x, 0), (x + listra * 0.45, 0), (x + listra * 0.45 + H * ang, H), (x + H * ang, H)], fill=CAPA_CLARA)
    img.paste(pad, (0, 0), m)
    ImageDraw.Draw(img).line(list(pts) + [pts[0]], fill=CONTORNO, width=6)


def _pole(img, d, cx, y0, y1, r, t):
    """Poste de barbeiro: cilindro de vidro com a espiral vermelha, branca e azul girando, tampas cromadas."""
    alt = y1 - y0
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((cx - r, y0, cx + r, y1), radius=int(r * 0.6), fill=255)
    pad = Image.new("RGB", (W, H), (240, 240, 244))
    dp = ImageDraw.Draw(pad)
    passo = r * 1.6
    off = (t * 70) % (passo * 3)
    for k in range(-4, int(alt / passo) + 6):
        yb = y0 + k * passo - off
        cor = (CEREJA, (240, 240, 244), (40, 70, 170))[k % 3]
        dp.polygon([(cx - r, yb + r * 0.9), (cx + r, yb - r * 0.4), (cx + r, yb - r * 0.4 + passo * 0.95),
                    (cx - r, yb + r * 0.9 + passo * 0.95)], fill=cor)
    img.paste(pad, (0, 0), m)
    d.rectangle((cx - r * 0.55, y0, cx - r * 0.25, y1), fill=None)
    d.line((cx - r * 0.45, y0 + 10, cx - r * 0.45, y1 - 10), fill=(255, 255, 255), width=max(3, int(r * 0.18)))
    d.rounded_rectangle((cx - r * 1.25, y0 - r * 0.9, cx + r * 1.25, y0 + 4), radius=int(r * 0.4), fill=CROMO, outline=CONTORNO, width=4)
    d.rounded_rectangle((cx - r * 1.25, y1 - 4, cx + r * 1.25, y1 + r * 0.9), radius=int(r * 0.4), fill=CROMO, outline=CONTORNO, width=4)
    d.ellipse((cx - r * 0.5, y0 - r * 1.6, cx + r * 0.5, y0 - r * 0.7), fill=CROMO, outline=CONTORNO, width=3)


def _ventilador(d, cx, cy, s, t, cor=(60, 56, 54)):
    d.line((cx, cy - 90 * s, cx, cy), fill=cor, width=max(3, int(8 * s)))
    for k in range(3):
        a = t * 5.0 + k * 2.094
        ex, ey = cx + math.cos(a) * 240 * s, cy + math.sin(a) * 38 * s
        d.polygon([(cx, cy - 6 * s), (ex, ey - 14 * s), (ex, ey + 14 * s), (cx, cy + 6 * s)], fill=_tom(cor, 1.25), outline=CONTORNO)
    d.ellipse((cx - 30 * s, cy - 18 * s, cx + 30 * s, cy + 18 * s), fill=cor, outline=CONTORNO, width=3)


def _cortina_contas(d, caixa, t, forca=1.0, seed=0, passo=30, conta=20):
    """Cortina de contas coloridas na passagem para os fundos, balançando (fios espaçados: dá para ver através)."""
    x0, y0, x1, y1 = caixa
    cores = [(200, 60, 60), (240, 200, 80), (60, 140, 200), (90, 170, 90), (230, 230, 230)]
    n = max(1, int((x1 - x0) / passo))
    r = max(3, conta // 4)
    for k in range(n):
        x = x0 + passo / 2 + k * passo
        for j in range(int((y1 - y0) / conta)):
            yy = y0 + j * conta
            bal = math.sin(t * 1.6 + k * 0.35 + seed) * (j / 20) * 10 * forca
            c = cores[(k * 3 + j) % len(cores)]
            d.ellipse((x + bal - r, yy, x + bal + r, yy + conta * 0.7), fill=c)


def _dito_costas(d, cx, cy, s, t, braco=True):
    """Seu Dito de costas, ao telefone: jaleco branco, cabelo grisalho, cotovelo erguido segurando o fone."""
    resp = math.sin(t * 2.2) * 3 * s
    d.rounded_rectangle((cx - 120 * s, cy + 80 * s + resp, cx + 120 * s, cy + 480 * s), radius=int(70 * s), fill=JALECO, outline=CONTORNO, width=max(3, int(6 * s)))
    d.line((cx, cy + 120 * s, cx, cy + 470 * s), fill=_tom(JALECO, 0.8), width=max(2, int(4 * s)))
    d.ellipse((cx - 72 * s, cy - 80 * s, cx + 72 * s, cy + 80 * s), fill=GRISALHO, outline=CONTORNO, width=max(3, int(6 * s)))
    d.ellipse((cx - 50 * s, cy + 30 * s, cx + 50 * s, cy + 100 * s), fill=PELE_DITO)  # nuca
    if braco:
        gesto = math.sin(t * 2.7) * 10 * s
        d.line((cx + 100 * s, cy + 140 * s, cx + 150 * s, cy + 40 * s + gesto, cx + 70 * s, cy - 10 * s), fill=JALECO, width=int(46 * s), joint="curve")
        d.ellipse((cx + 46 * s, cy - 40 * s, cx + 96 * s, cy + 16 * s), fill=PELE_DITO, outline=CONTORNO, width=max(2, int(4 * s)))


class Cenario:
    Y_LEGENDA = {"espelho": 1680, "reflexo": 1700, "nuca": 1640, "ombro": 1700, "maos": 1180, "cadeira": 1720,
                 "bancada": 1660, "fundos": 1720, "telefone": 1720, "quadro": 1700, "porta": 1720, "calcada": 1740,
                 "seu_reflexo": 1720, "lamina": 1700, "coberto": 1700, "fone": 1720,
                 "navalha": 1700, "cacos": 1720}
    PLANOS_DE_TEXTO = ("quadro",)
    LUGAR = {"espelho": "cadeira", "reflexo": "cadeira", "nuca": "cadeira", "ombro": "cadeira", "maos": "cadeira",
             "cadeira": "salao", "bancada": "bancada", "fundos": "fundos", "telefone": "fundos", "quadro": "parede",
             "porta": "porta", "calcada": "calcada", "seu_reflexo": "cadeira", "lamina": "bancada", "coberto": "cadeira", "fone": "fundos",
             "navalha": "bancada", "cacos": "salao"}
    BALANCO = 0.25
    PLANO_FINAL = "espelho"
    ESTADO_INICIAL = {"relogio": "20:00", "bpm": 90, "dito": "fundos", "dois": False}
    COR_FALA = {"dito": (255, 196, 150)}
    POEIRA = 22
    COR_POEIRA = (255, 236, 230)
    GRAO = 7.0

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_fluor = _radial(420, 1.5, 160)
        self.g_poste = _radial(300, 1.6)
        self.g_lamp = _radial(260, 1.6)
        self.g_peq = _radial(60, 1.4)
        self.g_vitrine = _radial(420, 1.3, 300)
        self.sprite_poste = brilho(200, POSTE, 0.5)
        self._prep_espelho()
        self._prep_reflexo()
        self._prep_nuca()
        self._prep_ombro()
        self._prep_maos()
        self._prep_cadeira()
        self._prep_bancada()
        self._prep_fundos()
        self._prep_telefone()
        self._prep_quadro()
        self._prep_porta()
        self._prep_calcada()
        self._prep_seu_reflexo()
        self._prep_lamina()
        self._prep_coberto()
        self._prep_fone()
        self._prep_navalha()
        self._prep_cacos()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        reator = np.sin(2 * np.pi * 120 * tt) * 0.018 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.21 * tt))
        ventilador = np.convolve(rng.standard_normal(n), np.ones(120) / 120, "same") * 0.9 * (0.7 + 0.3 * np.sin(2 * np.pi * 2.5 * tt))
        rua = np.convolve(rng.standard_normal(n), np.ones(900) / 900, "same") * 2.2 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * tt))
        relogio = np.sin(2 * np.pi * 2400 * tt) * 0.02 * ((tt % 1.0) < 0.012)
        return (reator + ventilador + rua + relogio).astype(np.float32)

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        if "dito" in beat:
            estado["dito"] = beat["dito"]
        if beat.get("dois"):
            estado["dois"] = True

    def _flicker(self, img, t, forca=1.0):
        """A fluorescente velha engasga de vez em quando."""
        f = 0.0
        ciclo = t % 5.3
        if ciclo < 0.18:
            f = 0.45 * (1 if int(ciclo * 40) % 2 == 0 else 0.3)
        f += 0.03 * math.sin(t * 50)
        if f * forca > 0.02:
            img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int(min(1, f * forca) * 200)))

    def _tingir(self, img, caixa, t, manchas=None, glint=True):
        """Vidro do espelho: tinta verde-prata, manchas de oxidação nas bordas e um reflexo de luz passando."""
        x0, y0, x1, y1 = (int(v) for v in caixa)
        reg = np.asarray(img.crop((x0, y0, x1, y1)), np.float32) * TINTA_ESPELHO
        reg = Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), "RGB")
        if manchas is not None:
            reg.paste((70, 66, 52), (0, 0), manchas)
        if glint:
            gl = Image.new("L", reg.size, 0)
            dg = ImageDraw.Draw(gl)
            p = ((t * 0.12) % 1.4 - 0.2) * (x1 - x0 + y1 - y0)
            dg.polygon([(p, 0), (p + 90, 0), (p + 90 - (y1 - y0) * 0.6, y1 - y0), (p - (y1 - y0) * 0.6, y1 - y0)], fill=38)
            dg.polygon([(p + 130, 0), (p + 150, 0), (p + 150 - (y1 - y0) * 0.6, y1 - y0), (p + 130 - (y1 - y0) * 0.6, y1 - y0)], fill=30)
            reg.paste((255, 255, 255), (0, 0), gl.filter(ImageFilter.GaussianBlur(8)))
        img.paste(reg, (x0, y0))

    def _manchas(self, w, h, seed):
        rng = np.random.default_rng(seed)
        m = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(m)
        for _ in range(26):
            lado = rng.integers(0, 4)
            r = rng.uniform(14, 60)
            if lado == 0:
                cx, cy = rng.uniform(0, w), rng.uniform(0, 40)
            elif lado == 1:
                cx, cy = rng.uniform(0, w), h - rng.uniform(0, 40)
            elif lado == 2:
                cx, cy = rng.uniform(0, 40), rng.uniform(0, h)
            else:
                cx, cy = w - rng.uniform(0, 40), rng.uniform(0, h)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=int(rng.uniform(60, 140)))
        return m.filter(ImageFilter.GaussianBlur(10))

    def _salao_refletido(self, caixa, seed, porta_x=0.2, quadro=True):
        """O salão atrás de você, como aparece no espelho: azulejo, passagem para os fundos com luz quente, quadro
        de fotos, banco de espera, piso xadrez. Desenhado dentro da caixa, numa imagem do tamanho da tela."""
        img = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = caixa
        w, h = x1 - x0, y1 - y0
        d.rectangle((x0, y0, x1, y0 + h * 0.45), fill=CREME)
        _tex(img, (x0, y0, x1, y0 + h * 0.45), 0.04, seed, 8, 8)
        _azulejo(img, (x0, int(y0 + h * 0.45), x1, int(y0 + h * 0.8)), seed, lado=int(w / 11))
        d.rectangle((x0, y0 + h * 0.45 - 10, x1, y0 + h * 0.45), fill=CEREJA_ESC)
        _xadrez(img, (x0, int(y0 + h * 0.8), x1, y1), (x0 + w / 2, y0 + h * 0.5), n_col=6, n_lin=4)
        # passagem para os fundos
        px0 = x0 + w * porta_x
        px1 = px0 + w * 0.24
        d.rectangle((px0 - 12, y0 + h * 0.22 - 12, px1 + 12, y0 + h * 0.8), fill=MADEIRA, outline=CONTORNO, width=5)
        d.rectangle((px0, y0 + h * 0.22, px1, y0 + h * 0.8), fill=(255, 196, 120))
        d.rectangle((px0, y0 + h * 0.62, px1, y0 + h * 0.8), fill=(150, 96, 60))
        # quadro de fotos
        if quadro:
            qx0, qy0 = x0 + w * 0.62, y0 + h * 0.18
            d.rectangle((qx0, qy0, qx0 + w * 0.3, qy0 + h * 0.2), fill=CORTICA, outline=MADEIRA, width=8)
            for i in range(4):
                for j in range(2):
                    fx_, fy_ = qx0 + 14 + i * w * 0.07, qy0 + 14 + j * h * 0.09
                    d.rectangle((fx_, fy_, fx_ + w * 0.05, fy_ + h * 0.07), fill=(236, 230, 214) if (i + j) % 3 else (190, 170, 130))
            # banco de espera com revistas
            d.rounded_rectangle((x0 + w * 0.6, y0 + h * 0.62, x1 - 10, y0 + h * 0.7), radius=10, fill=CEREJA, outline=CONTORNO, width=4)
            d.rectangle((x0 + w * 0.64, y0 + h * 0.7, x0 + w * 0.66, y0 + h * 0.8), fill=CROMO_ESC)
            d.rectangle((x1 - w * 0.06, y0 + h * 0.7, x1 - w * 0.04, y0 + h * 0.8), fill=CROMO_ESC)
            d.polygon([(x0 + w * 0.7, y0 + h * 0.62), (x0 + w * 0.78, y0 + h * 0.6), (x0 + w * 0.8, y0 + h * 0.62)], fill=(200, 200, 80))
        # tubo fluorescente refletido
        d.rounded_rectangle((x0 + w * 0.25, y0 + 20, x0 + w * 0.75, y0 + 42), radius=10, fill=FLUOR)
        luz = _luz([(x0 + w * 0.5, y0 + 30, w * 0.9, h * 0.8, (0.35, 0.36, 0.40), 1, 1.2),
                    ((px0 + px1) / 2, y0 + h * 0.55, w * 0.3, h * 0.35, (0.4, 0.25, 0.1), 1, 1.5)], (0.62, 0.6, 0.64))
        return _iluminar(img, luz)

    def _voce(self, img, cx, cy, s, t, expressao="medo", olhar=(0.0, -0.4), capa_larg=1.0):
        """Você no espelho: rosto apavorado, papel de pescoço, capa listrada até embaixo."""
        personagem(img, cx, cy, s, t, pele=PELE_VOCE, cabelo=(34, 26, 22), roupa=CAPA_ESC, expressao=expressao,
                   olhar=olhar)
        d = ImageDraw.Draw(img)
        d.rectangle((cx - 52 * s, cy + 132 * s, cx + 52 * s, cy + 156 * s), fill=(250, 250, 246), outline=CONTORNO, width=3)
        lw = 330 * s * capa_larg
        _capa(img, [(cx - 60 * s, cy + 150 * s), (cx + 60 * s, cy + 150 * s), (cx + lw, cy + 700 * s),
                    (cx - lw, cy + 700 * s)], listra=int(40 * s) or 8, ang=0.12)
        # cabelo cortado na capa
        for k in range(9):
            hx = cx - 150 * s + (k * 37 % 300) * s
            hy = cy + 260 * s + (k * 53 % 220) * s
            d.line((hx, hy, hx + 10 * s, hy + 5 * s), fill=(34, 26, 22), width=max(2, int(3 * s)))

    def _reflexo(self, img, cx, cy, s, t, falando=False, olhar=(0.0, 0.0)):
        """O reflexo do Seu Dito: igual a ele, mas não pisca e sorri só de um lado."""
        personagem(img, cx, cy, s, t, pele=PELE_DITO, cabelo=GRISALHO, roupa=JALECO, expressao="sorriso",
                   olhar=olhar, piscar=False, falando=falando)
        d = ImageDraw.Draw(img)
        _bigode(d, cx, cy, s)
        # o canto da boca puxado para um lado
        d.arc((cx + 10 * s, cy + 70 * s, cx + 70 * s, cy + 120 * s), 300, 40, fill=CONTORNO, width=max(2, int(6 * s)))
        # olheira funda
        for lado in (-1, 1):
            d.arc((cx + lado * 52 * s - 34 * s, cy - 6 * s, cx + lado * 52 * s + 34 * s, cy + 48 * s), 20, 160,
                  fill=_tom(PELE_DITO, 0.6), width=max(2, int(5 * s)))
        # gola do jaleco
        d.polygon([(cx - 70 * s, cy + 160 * s), (cx, cy + 260 * s), (cx - 10 * s, cy + 160 * s)], fill=(250, 250, 250), outline=CONTORNO)
        d.polygon([(cx + 70 * s, cy + 160 * s), (cx, cy + 260 * s), (cx + 10 * s, cy + 160 * s)], fill=(250, 250, 250), outline=CONTORNO)

    def _mao_navalha(self, img, hx, hy, s, t, ang=math.pi, aperta=False, sobe=0.0):
        """Mão do reflexo segurando a navalha encostada na nuca."""
        d = ImageDraw.Draw(img)
        tremor = math.sin(t * 29) * (4 if aperta else 1.2) * s
        hy = hy - sobe * 60 * s + tremor
        _navalha(d, hx, hy, ang, s, brilho_t=t)
        d.ellipse((hx - 46 * s, hy - 38 * s, hx + 46 * s, hy + 38 * s), fill=PELE_DITO, outline=CONTORNO, width=max(2, int(5 * s)))
        for k in range(3):
            d.arc((hx - 40 * s + k * 26 * s, hy - 34 * s, hx - 10 * s + k * 26 * s, hy + 6 * s), 180, 360, fill=CONTORNO, width=max(2, int(3 * s)))
        return hy

    # ================================================ ESPELHO (POV da cadeira; a tela da série)
    ESP = (70, 300, 1010, 1310)

    def _prep_espelho(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 300), fill=CREME)
        _tex(img, (0, 0, W, 300), 0.05, 3, 6, 6)
        _azulejo(img, (0, 300, W, 1400), 4)
        # letreiro de madeira acima do espelho
        d.rounded_rectangle((150, 196, 930, 284), radius=14, fill=MADEIRA, outline=CONTORNO, width=6)
        _txt(d, (540, 204), "BARBEARIA DO DITO", 46, (246, 226, 180), "anton", centro=True)
        d.rectangle((420, 158, 660, 196), fill=CEREJA, outline=CONTORNO, width=4)
        _txt(d, (540, 160), "DESDE 1979", 28, (250, 240, 220), "black", centro=True)
        # tabela de preços na lateral do espelho (fica por cima do azulejo, à direita)
        # bancada
        d.rectangle((0, 1310, W, 1400), fill=(230, 226, 220), outline=CONTORNO, width=6)
        d.rectangle((0, 1400, W, H), fill=(150, 120, 96))
        for k in range(6):
            d.line((0, 1460 + k * 80, W, 1460 + k * 80), fill=(124, 98, 78), width=4)
        d.rectangle((40, 1430, 520, 1900), fill=(160, 130, 104), outline=CONTORNO, width=5)  # gaveta
        d.rounded_rectangle((230, 1600, 330, 1626), radius=10, fill=CROMO, outline=CONTORNO, width=3)
        self.base_espelho_fundo = img
        self.salao_esp = self._salao_refletido(self.ESP, 11)
        x0, y0, x1, y1 = self.ESP
        self.manchas_esp = self._manchas(x1 - x0, y1 - y0, 5)
        # moldura + objetos da bancada (camada RGBA por cima do espelho)
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        df = ImageDraw.Draw(fr)
        df.rectangle((x0 - 26, y0 - 26, x1 + 26, y1 + 10), outline=CROMO, width=26)
        df.rectangle((x0 - 30, y0 - 30, x1 + 30, y1 + 14), outline=CONTORNO, width=5)
        df.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=CONTORNO, width=4)
        # pote azul com pentes, navalhas, pincel, talco, borrifador
        df.rounded_rectangle((640, 1150, 790, 1350), radius=18, fill=AZUL_POTE + (230,), outline=CONTORNO + (255,), width=6)
        df.rectangle((632, 1130, 798, 1160), fill=CROMO + (255,), outline=CONTORNO + (255,), width=5)
        for k in range(4):
            df.rectangle((660 + k * 30, 1170, 676 + k * 30, 1300), fill=(20, 20, 24, 200))
        df.rounded_rectangle((830, 1210, 900, 1350), radius=12, fill=(240, 240, 236, 255), outline=CONTORNO + (255,), width=5)
        _txt(df, (865, 1240), "TALCO", 18, CONTORNO, "black", centro=True)
        df.rounded_rectangle((180, 1240, 260, 1350), radius=10, fill=(236, 220, 200, 255), outline=CONTORNO + (255,), width=5)
        df.ellipse((170, 1190, 270, 1260), fill=(250, 250, 248, 255), outline=CONTORNO + (255,), width=5)  # espuma
        df.rectangle((210, 1120, 230, 1200), fill=MADEIRA + (255,), outline=CONTORNO + (255,), width=3)
        _navalha(df, 470, 1345, 0.0, 0.9, aberta=False)
        df.rectangle((380, 1330, 470, 1352), fill=(250, 250, 250, 255))
        _txt(df, (388, 1328), "DITO", 18, CEREJA, "black")
        # tabela de preços pendurada no canto da moldura
        df.rectangle((870, 330, 1060, 560), fill=(250, 246, 232, 255), outline=CONTORNO + (255,), width=5)
        for i, linha in enumerate(("CORTE 35", "BARBA 25", "PEZINHO 10")):
            _txt(df, (965, 350 + i * 62), linha, 34, (40, 30, 30), "anton", centro=True)
        self.moldura_esp = fr

    def _cena_espelho(self, img, t, lt, beat, estado, caixa, s, cx, cy, dito_pos):
        """Conteúdo vivo dentro do espelho: Seu Dito real ao fundo, o reflexo atrás de você, você."""
        x0, y0, x1, y1 = caixa
        w, h = x1 - x0, y1 - y0
        d = ImageDraw.Draw(img)
        _ventilador(d, x0 + w * 0.5, y0 + h * 0.08, s * 0.8, t)
        # Seu Dito de verdade, lá na passagem dos fundos, de costas ao telefone
        if estado.get("dito") == "fundos" and dito_pos:
            _dito_costas(d, dito_pos[0], dito_pos[1], s * 0.32, t)
        px0 = x0 + w * 0.2
        _cortina_contas(d, (px0, y0 + h * 0.22, px0 + w * 0.24, y0 + h * 0.8), t, seed=1)
        aperta = bool(beat.get("aperta"))
        sobe = _ease(lt / 2.5) if beat.get("sobe") else 0.0
        # o reflexo atrás de você (corpo primeiro, mão depois)
        rx, ry = cx + 200 * s, cy - 190 * s
        dois = estado.get("dois")
        if dois:  # o Seu Dito real voltou e está atrás de você também: no espelho, são dois
            personagem(img, cx - 230 * s, cy - 170 * s, s * 0.86, t, pele=PELE_DITO, cabelo=GRISALHO, roupa=JALECO,
                       expressao="sorriso", olhar=(0.6, 0.3), falando=False)
            _bigode(d, cx - 230 * s, cy - 170 * s, s * 0.86)
        self._reflexo(img, rx, ry, s * 0.88, t, olhar=(-0.5, 0.6))
        d.line((rx - 120 * s, ry + 260 * s, cx - 60 * s, cy + 150 * s), fill=JALECO, width=int(70 * s))
        d.line((rx - 120 * s, ry + 260 * s, cx - 60 * s, cy + 150 * s), fill=CONTORNO, width=3)
        self._voce(img, cx, cy, s, t, olhar=(0.5, -0.5))
        # arrepio e suor
        for k in range(6):
            gx, gy = cx - 110 * s + (k % 3) * 14 * s, cy + 70 * s + (k // 3) * 16 * s
            d.ellipse((gx - 2, gy - 2, gx + 2, gy + 2), fill=_tom(PELE_VOCE, 0.75))
        gota = (lt * 0.5) % 1
        d.ellipse((cx + 96 * s - 5, cy - 40 * s + gota * 80 * s, cx + 96 * s + 5, cy - 24 * s + gota * 80 * s), fill=(220, 240, 255))
        self._mao_navalha(img, cx - 120 * s, cy + 140 * s, s * 0.8, t, ang=math.pi * 0.02, aperta=aperta, sobe=sobe)

    def plano_espelho(self, t, lt, beat, estado):
        img = self.base_espelho_fundo.copy()
        x0, y0, x1, y1 = self.ESP
        cena = self.salao_esp.copy()  # o que está no espelho fica dentro do espelho
        self._cena_espelho(cena, t, lt, beat, estado, self.ESP, 1.0, 560, 820, (x0 + 940 * 0.32, y0 + 1010 * 0.42))
        self._tingir(cena, self.ESP, t, self.manchas_esp)
        img.paste(cena.crop(self.ESP), (x0, y0))
        img.paste(self.moldura_esp, (0, 0), self.moldura_esp)
        d = ImageDraw.Draw(img)
        # bolhas no pote azul
        for k in range(5):
            fase = (t * 0.5 + k * 0.21) % 1
            bx = 670 + (k * 29) % 100 + math.sin(t * 3 + k) * 6
            by = 1330 - fase * 160
            d.ellipse((bx - 5, by - 5, bx + 5, by + 5), outline=(200, 230, 255), width=2)
        _brilhar(img, self.g_fluor, (255, 255, 255), 540, 120, 0.18)
        self._flicker(img, t)
        return img

    # ================================================ REFLEXO (close do rosto no espelho)
    def _prep_reflexo(self):
        caixa = (0, 0, W, H)
        base = self._salao_refletido((-200, -100, W + 300, H + 200), 21, porta_x=0.08, quadro=True)
        self.base_reflexo = base.filter(ImageFilter.GaussianBlur(4))
        self.manchas_ref = self._manchas(W, H, 8)
        del caixa

    def plano_reflexo(self, t, lt, beat, estado):
        img = self.base_reflexo.copy()
        d = ImageDraw.Draw(img)
        _cortina_contas(d, (-30, 380, 260, 1600), t, forca=1.4, seed=2, passo=46, conta=34)
        s = 1.7
        aperta = bool(beat.get("aperta"))
        # olhar dele desliza devagar até você (a câmera é você)
        ol = (-0.4 + 0.4 * _ease(lt / 1.5), 0.2)
        self._reflexo(img, 660, 640, s, t, olhar=ol)
        d.line((560, 1080, 120, 1500), fill=JALECO, width=110)  # o braço passa por trás da sua cabeça
        d.line((560, 1135, 140, 1555), fill=CONTORNO, width=5)
        self._voce(img, 300, 1290, 1.35, t, olhar=(0.7, -0.8), capa_larg=0.9)
        self._mao_navalha(img, 200, 1480, 1.25, t, ang=0.05, aperta=aperta)
        self._tingir(img, (0, 0, W, H), t, self.manchas_ref)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 28, H), fill=CROMO)
        d.line((28, 0, 28, H), fill=CONTORNO, width=5)
        self._flicker(img, t, 0.8)
        return img

    # ================================================ NUCA (detalhe no espelho)
    def _prep_nuca(self):
        img = Image.new("RGB", (W, H), SALMAO)
        _azulejo(img, (0, 0, W, H), 31, lado=150)
        img = img.filter(ImageFilter.GaussianBlur(6))
        d = ImageDraw.Draw(img)
        # cabeça de lado (orelha no centro), pezinho recém-cortado, pescoço, papel de pescoço e capa
        d.ellipse((-260, 120, 660, 1180), fill=(34, 26, 22), outline=CONTORNO, width=8)
        d.polygon([(-200, 700), (560, 700), (600, 1500), (-200, 1500)], fill=PELE_VOCE)
        d.ellipse((-300, 360, 520, 1100), fill=PELE_VOCE, outline=CONTORNO, width=8)  # rosto de lado
        d.chord((-260, 120, 660, 1180), 200, 345, fill=(34, 26, 22))
        d.polygon([(380, 560), (640, 520), (660, 1000), (520, 1060)], fill=(34, 26, 22))
        # pezinho: degradê raspado
        for k in range(30):
            yy = 980 + k * 6
            d.line((470 - k * 2, yy, 640 - k, yy), fill=_tom(PELE_VOCE, 0.55 + k * 0.015), width=6)
        d.line((520, 1060, 690, 1460), fill=CONTORNO, width=8)
        d.polygon([(520, 1060), (700, 1000), (900, 1500), (600, 1500)], fill=_tom(PELE_VOCE, 0.92))
        # orelha
        d.ellipse((330, 700, 470, 900), fill=_tom(PELE_VOCE, 1.05), outline=CONTORNO, width=7)
        d.arc((360, 730, 450, 870), 100, 300, fill=_tom(PELE_VOCE, 0.7), width=8)
        # papel de pescoço e capa
        d.rectangle((-20, 1420, 1100, 1490), fill=(250, 250, 246), outline=CONTORNO, width=5)
        self.base_nuca = img
        self.manchas_nuca = self._manchas(W, H, 12)

    def plano_nuca(self, t, lt, beat, estado):
        img = self.base_nuca.copy()
        _capa(img, [(-40, 1480), (1120, 1480), (1120, H), (-40, H)], listra=80, ang=0.08)
        d = ImageDraw.Draw(img)
        aperta = bool(beat.get("aperta"))
        sobe = _ease(lt / 2.5) if beat.get("sobe") else 0.0
        # arrepio
        for k in range(40):
            gx, gy = 520 + (k * 37) % 220, 1100 + (k * 53) % 300
            r = 3 + (1.5 if aperta else 0) + math.sin(t * 6 + k) * 0.8
            d.ellipse((gx - r, gy - r, gx + r, gy + r), fill=_tom(PELE_VOCE, 0.78))
        # suor escorrendo
        for k in range(2):
            fase = (lt * 0.35 + k * 0.5) % 1
            sx, sy = 600 + k * 90, 880 + fase * 520
            d.polygon([(sx, sy - 22), (sx - 11, sy + 6), (sx + 11, sy + 6)], fill=(214, 236, 255))
            d.ellipse((sx - 11, sy - 4, sx + 11, sy + 16), fill=(214, 236, 255))
        # lâmina encostada na linha do pezinho; mão dele entrando pela direita
        ny = 1150 - sobe * 170 + math.sin(t * 29) * (5 if aperta else 1.5)
        if aperta:
            d.arc((560, ny - 20, 760, ny + 30), 0, 180, fill=_tom(PELE_VOCE, 0.6), width=8)
        d.line((1200, ny + 260, 960, ny + 40), fill=JALECO, width=190)
        d.line((1200, ny + 165, 920, ny - 30), fill=CONTORNO, width=6)
        _navalha(d, 900, ny, math.pi + 0.08, 1.9, brilho_t=t)
        d.ellipse((840, ny - 90, 1040, ny + 90), fill=PELE_DITO, outline=CONTORNO, width=8)
        for k in range(4):
            d.rounded_rectangle((830 + k * 8, ny - 80 + k * 44, 900 + k * 8, ny - 40 + k * 44), radius=20,
                                fill=_tom(PELE_DITO, 1.05), outline=CONTORNO, width=6)
        self._tingir(img, (0, 0, W, H), t, self.manchas_nuca)
        self._flicker(img, t, 0.7)
        return img

    # ================================================ OMBRO (por cima do seu ombro)
    ESP_O = (430, 340, 1060, 1200)

    def _prep_ombro(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 330), fill=CREME)
        _azulejo(img, (0, 330, W, 1500), 41, lado=80)
        x0, y0, x1, y1 = self.ESP_O
        d.rectangle((0, 1200, W, 1300), fill=(230, 226, 220), outline=CONTORNO, width=5)
        d.rectangle((0, 1300, W, H), fill=(150, 120, 96))
        self.base_ombro = img
        self.salao_ombro = self._salao_refletido(self.ESP_O, 43, porta_x=0.1)
        self.manchas_ombro = self._manchas(x1 - x0, y1 - y0, 14)
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        df = ImageDraw.Draw(fr)
        df.rectangle((x0 - 20, y0 - 20, x1 + 40, y1 + 6), outline=CROMO, width=20)
        df.rectangle((x0 - 24, y0 - 24, x1 + 44, y1 + 10), outline=CONTORNO, width=5)
        df.rounded_rectangle((520, 1080, 610, 1210), radius=12, fill=AZUL_POTE + (230,), outline=CONTORNO + (255,), width=5)
        df.rounded_rectangle((660, 1120, 720, 1210), radius=10, fill=(240, 240, 236, 255), outline=CONTORNO + (255,), width=4)
        # encosto de cabeça cromado da cadeira e a sua cabeça de costas (grande, à esquerda)
        df.ellipse((-140, 820, 470, 1480), fill=(30, 24, 20, 255), outline=CONTORNO + (255,), width=8)
        df.ellipse((60, 900, 200, 1060), fill=(46, 36, 30, 255))
        df.polygon([(40, 1360), (330, 1330), (360, 1560), (60, 1600)], fill=PELE_VOCE + (255,))  # nuca de verdade
        for k in range(14):
            yy = 1330 + k * 7
            df.line((60 + k * 2, yy, 330 - k, yy), fill=_tom(PELE_VOCE, 0.55 + k * 0.03) + (255,), width=5)
        df.rectangle((20, 1520, 400, 1580), fill=(250, 250, 246, 255), outline=CONTORNO + (255,), width=5)
        self.frente_ombro = fr

    def plano_ombro(self, t, lt, beat, estado):
        img = self.base_ombro.copy()
        x0, y0, x1, y1 = self.ESP_O
        cena = self.salao_ombro.copy()
        self._cena_espelho(cena, t, lt, beat, estado, self.ESP_O, 0.62, 760, 800, (x0 + 630 * 0.22, y0 + 860 * 0.45))
        self._tingir(cena, self.ESP_O, t, self.manchas_ombro)
        img.paste(cena.crop(self.ESP_O), (x0, y0))
        img.paste(self.frente_ombro, (0, 0), self.frente_ombro)
        resp = math.sin(t * 1.4) * 6
        _capa(img, [(0, 1570 + resp), (420, 1560 + resp), (1080, 1700), (1080, H), (0, H)], listra=70, ang=0.15)
        d = ImageDraw.Draw(img)
        # atrás de você, de verdade, não tem ninguém: só a luz da fluorescente no azulejo
        _brilhar(img, self.g_fluor, (255, 255, 255), 300, 300, 0.12 + 0.05 * math.sin(t * 2))
        d.line((280, 1200, 300, 1240), fill=(30, 24, 20), width=3)
        self._flicker(img, t)
        return img

    # ================================================ MÃOS (POV para baixo, agarrado na cadeira)
    def _prep_maos(self):
        img = Image.new("RGB", (W, H), PISO_A)
        _xadrez(img, (0, 0, W, H), (540, -900), n_col=5, n_lin=9)
        d = ImageDraw.Draw(img)
        # base hidráulica cromada da cadeira e o descanso de pé
        d.ellipse((260, 1460, 820, 1720), fill=CROMO_ESC, outline=CONTORNO, width=8)
        d.ellipse((300, 1470, 780, 1680), fill=CROMO, outline=CONTORNO, width=5)
        d.rounded_rectangle((180, 1180, 900, 1300), radius=20, fill=CROMO, outline=CONTORNO, width=7)
        for k in range(8):
            d.line((220 + k * 85, 1190, 210 + k * 85, 1290), fill=CROMO_ESC, width=5)
        _txt(d, (540, 1205), "HIDRÁULICA", 40, CROMO_ESC, "anton", centro=True)
        d.polygon([(860, 1560), (1000, 1520), (1020, 1580), (880, 1620)], fill=CROMO, outline=CONTORNO)  # pedal
        # cabelo no chão
        rng = np.random.default_rng(3)
        for _ in range(60):
            hx, hy = rng.uniform(0, W), rng.uniform(900, H)
            a = rng.uniform(0, 6.28)
            d.line((hx, hy, hx + math.cos(a) * 26, hy + math.sin(a) * 26), fill=(40, 30, 24), width=4)
        luz = _luz([(540, -200, 1400, 1600, (0.5, 0.52, 0.56), 1, 1.0)], (0.4, 0.38, 0.42))
        self.base_maos = _iluminar(img, luz)
        # braços de couro cereja da cadeira
        br = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        db = ImageDraw.Draw(br)
        for lado in (-1, 1):
            cx = 540 + lado * 400
            db.rounded_rectangle((cx - 130, 380, cx + 130, 1150), radius=60, fill=CEREJA + (255,), outline=CONTORNO + (255,), width=8)
            db.rounded_rectangle((cx - 100, 420, cx - 40, 1100), radius=30, fill=_tom(CEREJA, 1.3) + (255,))
            db.rectangle((cx - 140, 1100, cx + 140, 1160), fill=CROMO + (255,), outline=CONTORNO + (255,), width=6)
            for k in range(6):
                db.ellipse((cx + 70, 440 + k * 120, cx + 90, 460 + k * 120), fill=CROMO + (255,))
        self.bracos = br

    def _mao_agarrada(self, d, cx, cy, lado, t, aperta):
        """Mão segurando o braço da cadeira, saindo de baixo da capa: dedos por cima, nós brancos no aperto."""
        tre = math.sin(t * 31 + lado) * (6 if aperta else 2)
        cx += tre
        d.rounded_rectangle((cx - 120, cy - 70, cx + 120, cy + 90), radius=60, fill=PELE_VOCE, outline=CONTORNO, width=7)
        for k in range(4):
            fx = cx - 90 + k * 58
            d.rounded_rectangle((fx - 26, cy + 40, fx + 26, cy + 170 - abs(k - 1.5) * 14), radius=26, fill=PELE_VOCE, outline=CONTORNO, width=6)
            nc = (244, 226, 214) if aperta else _tom(PELE_VOCE, 1.15)
            d.ellipse((fx - 14, cy + 30, fx + 14, cy + 56), fill=nc)
        d.rounded_rectangle((cx - lado * 150 - 30, cy - 40, cx - lado * 150 + 30, cy + 80), radius=28, fill=PELE_VOCE, outline=CONTORNO, width=6)

    def plano_maos(self, t, lt, beat, estado):
        img = self.base_maos.copy()
        img.paste(self.bracos, (0, 0), self.bracos)
        aperta = bool(beat.get("aperta"))
        resp = math.sin(t * 1.4) * 10
        _capa(img, [(140, -40), (940, -40), (980, 540 + resp), (760, 760), (540, 700 + resp), (320, 760), (100, 540 + resp)],
              listra=64, ang=0.05)
        d = ImageDraw.Draw(img)
        for lado in (-1, 1):
            self._mao_agarrada(d, 540 + lado * 400, 760, lado, t, aperta)
        # tufos de cabelo caindo da capa
        for k in range(6):
            fase = (t * 0.35 + k * 0.17) % 1
            hx = 300 + k * 90 + math.sin(t * 2 + k) * 30
            hy = 700 + fase * 1100
            d.line((hx, hy, hx + 22 * math.cos(t * 3 + k), hy + 14), fill=(34, 26, 22), width=5)
        # gota de suor caindo no couro
        g = (lt * 0.6) % 1
        d.ellipse((620 - 8, 300 + g * 700, 620 + 8, 322 + g * 700), fill=(214, 236, 255))
        self._flicker(img, t, 0.6)
        return img

    # ================================================ CADEIRA (plano geral do salão, de lado)
    def _prep_cadeira(self):
        img = Image.new("RGB", (W, H), CREME)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, 760), 0.05, 51, 8, 8)
        _azulejo(img, (0, 760, W, 1260), 52, lado=70)
        d.rectangle((0, 750, W, 764), fill=CEREJA_ESC)
        _xadrez(img, (0, 1260, W, H), (540, 820), n_col=7, n_lin=7)
        d.rectangle((0, 0, W, 90), fill=(210, 200, 176))
        # espelho em perspectiva na parede da esquerda
        self.esp_cad = [(0, 300), (250, 380), (250, 1160), (0, 1260)]
        d.polygon(self.esp_cad, fill=(150, 170, 168), outline=CROMO)
        d.line(self.esp_cad + [self.esp_cad[0]], fill=CONTORNO, width=8)
        d.polygon([(0, 1260), (250, 1160), (300, 1180), (0, 1330)], fill=(220, 216, 210), outline=CONTORNO)
        # passagem para os fundos (centro-direita) e quadro (direita)
        d.rectangle((560, 380, 800, 1300), fill=MADEIRA, outline=CONTORNO, width=6)
        d.rectangle((580, 400, 780, 1300), fill=(255, 196, 120))
        d.rectangle((580, 1060, 780, 1300), fill=(150, 96, 60))
        d.rectangle((850, 420, 1060, 640), fill=CORTICA, outline=MADEIRA, width=10)
        _txt(d, (955, 430), "ÚLTIMO CLIENTE", 20, (60, 30, 20), "black", centro=True)
        for i in range(3):
            for j in range(2):
                d.rectangle((870 + i * 62, 470 + j * 80, 920 + i * 62, 535 + j * 80), fill=(236, 230, 214) if (i + j) % 2 else (190, 170, 130))
        # banco de espera e cabide
        d.rounded_rectangle((830, 1060, 1080, 1130), radius=12, fill=CEREJA, outline=CONTORNO, width=5)
        d.rectangle((850, 1130, 870, 1300), fill=CROMO_ESC)
        d.line((1000, 700, 1000, 1050), fill=MADEIRA, width=10)
        d.ellipse((960, 680, 1040, 720), fill=MADEIRA)
        d.polygon([(970, 720), (1030, 720), (1050, 900), (950, 900)], fill=(90, 70, 50), outline=CONTORNO)
        # cadeira de barbeiro de lado (virada para o espelho)
        d.ellipse((260, 1500, 640, 1620), fill=CROMO_ESC, outline=CONTORNO, width=6)
        d.rectangle((420, 1340, 480, 1540), fill=CROMO, outline=CONTORNO, width=5)
        d.rounded_rectangle((280, 1160, 640, 1360), radius=40, fill=CEREJA, outline=CONTORNO, width=7)
        d.rounded_rectangle((540, 760, 660, 1300), radius=40, fill=CEREJA, outline=CONTORNO, width=7)
        d.rounded_rectangle((520, 690, 640, 780), radius=30, fill=CROMO, outline=CONTORNO, width=5)
        d.polygon([(260, 1360), (340, 1360), (300, 1500), (220, 1520)], fill=CROMO, outline=CONTORNO)
        luz = _luz([(540, 60, 1000, 1200, (0.55, 0.56, 0.6), 1, 1.1), (680, 800, 300, 600, (0.5, 0.3, 0.1), 1, 1.6)],
                   (0.42, 0.4, 0.44))
        self.base_cadeira = _iluminar(img, luz)

    def plano_cadeira(self, t, lt, beat, estado):
        img = self.base_cadeira.copy()
        d = ImageDraw.Draw(img)
        _cortina_contas(d, (580, 400, 780, 1300), t, forca=1.2, seed=3)
        # Seu Dito de verdade: nos fundos (sombra) ou voltando pela cortina / atrás de você
        lugar = estado.get("dito", "fundos")
        if estado.get("dois") or lugar in ("voltando", "atras"):
            k = _ease(lt / 1.6) if beat.get("dois") else 1.0
            dx = 900 - 120 * k  # entra pela cortina e para ao lado da cadeira
            personagem(img, dx, 760, 0.7, t, pele=PELE_DITO, cabelo=GRISALHO, roupa=JALECO, expressao="sorriso",
                       olhar=(-0.8, 0.2), falando=beat.get("voz") == "dito")
            _bigode(d, dx, 760, 0.7)
        else:
            sx = 680 + math.sin(t * 0.8) * 20
            d.ellipse((sx - 40, 700, sx + 40, 790), fill=(120, 80, 50))
            d.rounded_rectangle((sx - 60, 780, sx + 60, 1060), radius=30, fill=(120, 80, 50))
        # você na cadeira, de perfil, de capa
        resp = math.sin(t * 1.4) * 5
        _capa(img, [(470, 860), (540, 860), (660, 1380 + resp), (250, 1400 + resp)], listra=40, ang=0.1)
        d.ellipse((430, 620, 590, 800), fill=PELE_VOCE, outline=CONTORNO, width=6)
        d.chord((430, 610, 600, 790), 150, 350, fill=(34, 26, 22), outline=CONTORNO, width=6)
        d.ellipse((440, 690, 462, 712), fill=(250, 250, 245))
        d.ellipse((440, 694, 452, 706), fill=CONTORNO)
        d.rectangle((475, 800, 545, 860), fill=PELE_VOCE, outline=CONTORNO, width=5)
        d.rectangle((470, 840, 550, 862), fill=(250, 250, 246), outline=CONTORNO, width=3)
        # no espelho (à esquerda): você e o reflexo atrás de você
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon(self.esp_cad, fill=255)
        cam = Image.new("RGB", (W, H), (150, 170, 168))
        dc = ImageDraw.Draw(cam)
        dc.ellipse((90, 640, 170, 730), fill=_tom(PELE_VOCE, 0.85))
        dc.polygon([(80, 740), (180, 740), (210, 1100), (40, 1120)], fill=CAPA_ESC)
        for k in range(5):
            dc.line((60 + k * 30, 760, 50 + k * 34, 1110), fill=CAPA_CLARA, width=7)
        n_ref = 2 if estado.get("dois") else 1
        for r_ in range(n_ref):
            rx = 190 + r_ * 50 - 120 * r_
            dc.ellipse((rx - 40, 560 + r_ * 10, rx + 40, 650 + r_ * 10), fill=_tom(PELE_DITO, 0.85))
            dc.rounded_rectangle((rx - 60, 650 + r_ * 10, rx + 60, 1000), radius=30, fill=_tom(JALECO, 0.85))
        dc.line((150, 740, 120, 720), fill=LAMINA, width=6)
        cam = Image.fromarray((np.asarray(cam, np.float32) * TINTA_ESPELHO).astype(np.uint8))
        img.paste(cam, (0, 0), m)
        d = ImageDraw.Draw(img)
        d.line(self.esp_cad + [self.esp_cad[0]], fill=CONTORNO, width=8)
        # ventilador de teto e a fluorescente
        _ventilador(d, 640, 230, 1.0, t)
        d.rounded_rectangle((300, 96, 800, 126), radius=12, fill=FLUOR, outline=CONTORNO, width=4)
        _brilhar(img, self.g_fluor, (255, 255, 255), 550, 140, 0.25)
        self._flicker(img, t)
        return img

    # ================================================ BANCADA (detalhe por cima)
    def _prep_bancada(self):
        img = Image.new("RGB", (W, H), (226, 222, 214))
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.05, 61, 30, 30)
        for k in range(12):  # veios de fórmica
            d.line((0, 120 + k * 160, W, 160 + k * 150), fill=(212, 206, 196), width=3)
        d.rectangle((0, 0, W, 180), fill=CROMO)  # pé do espelho
        d.line((0, 180, W, 180), fill=CONTORNO, width=6)
        # pote azul grande, visto de cima em ângulo
        d.ellipse((560, 260, 980, 420), fill=_tom(AZUL_POTE, 0.7), outline=CONTORNO, width=7)
        d.rectangle((560, 340, 980, 860), fill=AZUL_POTE)
        d.ellipse((560, 780, 980, 940), fill=_tom(AZUL_POTE, 0.85), outline=CONTORNO, width=7)
        d.line((560, 340, 560, 860), fill=CONTORNO, width=7)
        d.line((980, 340, 980, 860), fill=CONTORNO, width=7)
        d.rectangle((600, 380, 640, 840), fill=_tom(AZUL_POTE, 1.4))
        for k in range(5):
            d.rectangle((640 + k * 60, 300, 668 + k * 60, 760), fill=(20, 20, 24))
            for j in range(10):
                d.line((640 + k * 60, 330 + j * 40, 630 + k * 60, 330 + j * 40), fill=(20, 20, 24), width=4)
        d.ellipse((560, 260, 980, 420), outline=CONTORNO, width=7)
        d.rectangle((600, 600, 940, 700), fill=(250, 250, 250), outline=CONTORNO, width=4)
        _txt(d, (770, 612), "DESINFETANTE", 44, (30, 60, 120), "anton", centro=True)
        # porta-navalhas com 4 navalhas e um espaço vazio... e a dele fechada com fita "DITO"
        d.rounded_rectangle((60, 1000, 540, 1120), radius=14, fill=MADEIRA, outline=CONTORNO, width=6)
        for k in range(4):
            d.rectangle((90 + k * 110, 1020, 150 + k * 110, 1100), fill=_tom(MADEIRA, 0.6))
        for k in range(3):
            _navalha(d, 140 + k * 110, 1000, -math.pi / 2, 0.55, aberta=False)
        d.rounded_rectangle((250, 1150, 1000, 1300), radius=20, fill=(40, 60, 70))  # toalhinha escura sob a navalha
        _navalha(d, 900, 1230, 0.0, 3.4, aberta=False)
        d.rectangle((500, 1186, 680, 1252), fill=(250, 250, 248), outline=CONTORNO, width=4)
        _txt(d, (590, 1186), "DITO", 50, CEREJA, "anton", centro=True)
        # pincel na caneca de espuma, talco, tesoura, pente, borrifador
        d.ellipse((80, 300, 360, 400), fill=(236, 220, 200), outline=CONTORNO, width=6)
        d.rectangle((80, 350, 360, 620), fill=(236, 220, 200))
        d.line((80, 350, 80, 620), fill=CONTORNO, width=6)
        d.line((360, 350, 360, 620), fill=CONTORNO, width=6)
        d.ellipse((80, 570, 360, 670), fill=(220, 204, 184), outline=CONTORNO, width=6)
        d.ellipse((90, 260, 350, 400), fill=(252, 252, 250), outline=CONTORNO, width=5)
        d.rectangle((200, 140, 250, 300), fill=MADEIRA, outline=CONTORNO, width=5)
        d.line((600, 1520, 900, 1360), fill=CROMO_ESC, width=16)  # tesoura
        d.line((620, 1380, 920, 1540), fill=CROMO_ESC, width=16)
        d.ellipse((560, 1490, 640, 1570), outline=CONTORNO, width=12)
        d.ellipse((900, 1520, 980, 1600), outline=CONTORNO, width=12)
        d.rounded_rectangle((100, 1300, 460, 1360), radius=20, fill=(30, 30, 34))  # pente
        for k in range(22):
            d.line((110 + k * 16, 1360, 110 + k * 16, 1400), fill=(30, 30, 34), width=6)
        # toalha dobrada
        d.rounded_rectangle((60, 1600, 520, 1880), radius=30, fill=(244, 244, 240), outline=CONTORNO, width=6)
        for k in range(4):
            d.line((80, 1650 + k * 60, 500, 1650 + k * 60), fill=(220, 220, 214), width=5)
        luz = _luz([(540, -100, 1100, 1500, (0.5, 0.52, 0.56), 1, 1.0)], (0.5, 0.48, 0.5))
        self.base_bancada = _iluminar(img, luz)

    def plano_bancada(self, t, lt, beat, estado):
        img = self.base_bancada.copy()
        d = ImageDraw.Draw(img)
        for k in range(8):  # bolhas no desinfetante
            fase = (t * 0.4 + k * 0.13) % 1
            bx = 620 + (k * 47) % 320 + math.sin(t * 2 + k) * 8
            by = 840 - fase * 460
            r = 6 + k % 3 * 3
            d.ellipse((bx - r, by - r, bx + r, by + r), outline=(210, 236, 255), width=3)
        for k in range(4):  # vapor da toalha quente
            fase = (t * 0.3 + k / 4) % 1
            vx, vy = 150 + k * 100 + math.sin(t + k) * 20, 1600 - fase * 300
            sz = 20 + fase * 50
            m = Image.new("L", (int(sz * 2), int(sz * 2)), 0)
            ImageDraw.Draw(m).ellipse((0, 0, sz * 2, sz * 2), fill=int(70 * (1 - fase)))
            img.paste((240, 240, 240), (int(vx - sz), int(vy - sz)), m.filter(ImageFilter.GaussianBlur(8)))
        # fio da máquina balançando na borda
        bal = math.sin(t * 1.3) * 40
        d.line([(1080, 900), (1000, 1000 + bal * 0.3), (1040 + bal, 1150), (1000, 1300 + bal * 0.5), (1080, 1400)],
               fill=(20, 20, 22), width=12, joint="curve")
        # espaço vazio no porta-navalhas brilha (a quarta não está ali)
        _brilhar(img, self.g_peq, (255, 240, 220), 450, 1060, 0.3 + 0.2 * math.sin(t * 3))
        self._flicker(img, t, 0.6)
        return img

    # ================================================ FUNDOS (a salinha vista da passagem)
    def _prep_fundos(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        _azulejo(img, (0, 0, W, H), 71, lado=110)
        # batente da passagem
        d.rectangle((120, 200, 960, H), fill=(230, 214, 186))
        _tex(img, (120, 200, 960, H), 0.06, 72, 10, 10)
        d.rectangle((120, 1500, 960, H), fill=(150, 120, 92))
        d.rectangle((120, 200, 960, H), outline=MADEIRA, width=36)
        # telefone de parede bege
        d.rounded_rectangle((690, 640, 850, 900), radius=20, fill=(222, 206, 170), outline=CONTORNO, width=6)
        d.rounded_rectangle((720, 690, 820, 780), radius=10, fill=(200, 184, 150), outline=CONTORNO, width=3)
        # pia com torneira, garrafa térmica, vassoura, prateleira com toalhas
        d.rectangle((180, 1180, 520, 1260), fill=(236, 236, 236), outline=CONTORNO, width=6)
        d.rectangle((210, 1260, 490, 1500), fill=(120, 90, 70), outline=CONTORNO, width=6)
        d.line((350, 1100, 350, 1170, 380, 1170), fill=CROMO, width=14)
        d.rounded_rectangle((560, 1050, 640, 1250), radius=14, fill=CEREJA, outline=CONTORNO, width=5)
        d.rectangle((580, 1020, 620, 1050), fill=(40, 40, 40))
        d.line((900, 900, 880, 1500), fill=MADEIRA, width=14)
        d.polygon([(850, 1500), (910, 1500), (930, 1620), (830, 1620)], fill=(200, 170, 90), outline=CONTORNO)
        d.rectangle((180, 560, 560, 590), fill=MADEIRA, outline=CONTORNO, width=4)
        for k in range(3):
            d.rounded_rectangle((200 + k * 120, 470, 300 + k * 120, 560), radius=12, fill=(244, 244, 240), outline=CONTORNO, width=4)
        # placa
        d.rectangle((200, 700, 560, 880), fill=(252, 230, 90), outline=CONTORNO, width=6)
        _txt(d, (380, 712), "FIADO SÓ", 64, CONTORNO, "anton", centro=True)
        _txt(d, (380, 790), "AMANHÃ", 64, CEREJA, "anton", centro=True)
        d.rectangle((300, 940, 520, 1080), fill=(250, 250, 246), outline=CONTORNO, width=4)  # calendário
        _txt(d, (410, 946), "DEZEMBRO 2026", 22, CEREJA, "black", centro=True)
        for i in range(5):
            for j in range(4):
                d.rectangle((316 + i * 40, 984 + j * 22, 340 + i * 40, 1000 + j * 22), fill=(120, 120, 120))
        d.ellipse((392, 1046, 424, 1076), outline=CEREJA, width=4)
        self.base_fundos = img

    def plano_fundos(self, t, lt, beat, estado):
        img = self.base_fundos.copy()
        d = ImageDraw.Draw(img)
        # lâmpada pendurada balançando
        a = math.sin(t * 1.1) * 0.18
        lx, ly = 540 + math.sin(a) * 300, 200 + math.cos(a) * 300
        d.line((540, 200, lx, ly), fill=(30, 30, 30), width=4)
        luz = _luz([(lx, ly + 30, 700, 900, (0.75, 0.55, 0.3), 1, 1.3)], (0.32, 0.28, 0.3), esc=8)
        img = _iluminar(img, luz)
        d = ImageDraw.Draw(img)
        d.ellipse((lx - 26, ly, lx + 26, ly + 60), fill=(255, 236, 180))
        _brilhar(img, self.g_lamp, (255, 220, 150), lx, ly + 30, 0.4)
        # pia pingando
        g = (t * 1.2) % 1
        d.ellipse((376, 1175 + g * 60, 386, 1190 + g * 60), fill=(200, 230, 255))
        # Seu Dito de costas, no telefone (ou vazio quando ele já voltou)
        if estado.get("dito", "fundos") == "fundos":
            _dito_costas(d, 700, 760, 1.0, t)
            fio = [(770, 800)] + [(760 + math.sin(t * 2 + k * 0.9) * 18 + k * 2, 900 + k * 40) for k in range(8)] + [(770, 900)]
            d.line(fio, fill=(200, 184, 150), width=8)
        # cortina de contas na frente (você olha através dela)
        _cortina_contas(d, (140, 200, 940, 1560), t, forca=0.8, seed=4, passo=70, conta=34)
        self._flicker(img, t, 0.5)
        return img

    # ================================================ TELEFONE (close de perfil)
    def _prep_telefone(self):
        img = Image.new("RGB", (W, H), SALMAO)
        _azulejo(img, (0, 0, W, H), 81, lado=170)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((60, 760, 420, 1360), radius=36, fill=(222, 206, 170), outline=CONTORNO, width=8)
        for i in range(3):
            for j in range(4):
                d.rounded_rectangle((110 + i * 96, 960 + j * 90, 180 + i * 96, 1030 + j * 90), radius=12, fill=(244, 236, 214), outline=CONTORNO, width=4)
                _txt(d, (145 + i * 96, 970 + j * 90), "123456789*0#"[j * 3 + i], 40, CONTORNO, "black", centro=True)
        d.rounded_rectangle((110, 800, 370, 920), radius=20, fill=(200, 184, 150), outline=CONTORNO, width=5)
        d.rectangle((140, 1400, 520, 1560), fill=(250, 250, 246), outline=CONTORNO, width=5)  # lista de telefones
        _txt(d, (330, 1410), "FORNECEDOR", 30, CEREJA, "black", centro=True)
        for k in range(3):
            d.line((170, 1460 + k * 30, 490, 1460 + k * 30), fill=(120, 120, 140), width=4)
        luz = _luz([(700, 300, 900, 1100, (0.7, 0.52, 0.3), 1, 1.2)], (0.35, 0.3, 0.32))
        self.base_telefone = _iluminar(img, luz)

    def plano_telefone(self, t, lt, beat, estado):
        img = self.base_telefone.copy()
        d = ImageDraw.Draw(img)
        falando = beat.get("voz") == "dito"
        personagem(img, 700, 760, 1.55, t, pele=PELE_DITO, cabelo=GRISALHO, roupa=JALECO,
                   expressao="medo" if beat.get("mudo") else "sorriso", olhar=(-0.9, 0.0), falando=falando)
        d = ImageDraw.Draw(img)
        _bigode(d, 700, 760, 1.55)
        # fone no ouvido + mão
        d.rounded_rectangle((400, 640, 500, 1080), radius=50, fill=(222, 206, 170), outline=CONTORNO, width=8)
        d.ellipse((410, 700, 530, 860), fill=(222, 206, 170), outline=CONTORNO, width=8)  # no ouvido
        d.ellipse((360, 1000, 520, 1120), fill=(222, 206, 170), outline=CONTORNO, width=8)
        d.rounded_rectangle((350, 820, 480, 980), radius=50, fill=PELE_DITO, outline=CONTORNO, width=7)
        # fio enrolado balançando até o aparelho
        pts = []
        for k in range(60):
            u = k / 59
            x = 430 - u * 240 + math.sin(u * 60) * 22 + math.sin(t * 1.8 + u * 4) * 40 * u * (1 - u) * 4
            y = 1100 + u * 220 + math.sin(t * 1.3) * 30 * u * (1 - u) * 4 + math.cos(u * 60) * 10
            pts.append((x, y))
        d.line(pts, fill=(200, 184, 150), width=10)
        if beat.get("mudo"):  # do outro lado da linha: só barulho de tesoura
            for k in range(3):
                r = 40 + ((t * 1.5 + k / 3) % 1) * 160
                d.arc((470 - r, 780 - r, 470 + r, 780 + r), 200, 290, fill=(255, 240, 220), width=5)
            _txt(d, (540, 330), "tsc... tsc...", 64, (255, 240, 220), "xb", centro=True)
        self._flicker(img, t, 0.5)
        return img

    # ================================================ QUADRO (fotos dos últimos clientes)
    ANOS = ("1979", "1985", "1991", "1997", "2003", "2008", "2012", "2016", "2019", "2022", "2024", "2025")

    def _prep_quadro(self):
        img = Image.new("RGB", (W, H), SALMAO)
        _azulejo(img, (0, 0, W, H), 91, lado=120)
        d = ImageDraw.Draw(img)
        d.rectangle((40, 260, 1040, 1620), fill=MADEIRA, outline=CONTORNO, width=8)
        d.rectangle((70, 290, 1010, 1590), fill=CORTICA)
        _tex(img, (70, 290, 1010, 1590), 0.12, 92, 3, 3)
        d.rectangle((150, 310, 930, 400), fill=(250, 246, 232), outline=CONTORNO, width=5)
        _txt(d, (540, 318), "ÚLTIMO CLIENTE DO ANO", 60, CEREJA, "anton", centro=True)
        self.fotos = []
        for idx, ano in enumerate(self.ANOS + ("2026",)):
            i, j = idx % 4, idx // 4
            fx, fy = 110 + i * 228, 440 + j * 280
            self.fotos.append((fx, fy, ano))
            if ano == "2026":
                continue
            sepia = idx < 6
            fundo = (196, 170, 128) if sepia else (226, 222, 210)
            d.rectangle((fx, fy, fx + 190, fy + 240), fill=(250, 248, 240), outline=CONTORNO, width=3)
            d.rectangle((fx + 12, fy + 12, fx + 178, fy + 186), fill=fundo)
            # dentro da foto: o espelho, o cliente de capa, e o reflexo do barbeiro olhando pra câmera
            d.rectangle((fx + 20, fy + 20, fx + 170, fy + 120), fill=_tom(fundo, 0.8))
            d.ellipse((fx + 74, fy + 70, fx + 116, fy + 112), fill=_tom(fundo, 0.6))
            d.polygon([(fx + 60, fy + 186), (fx + 130, fy + 186), (fx + 118, fy + 112), (fx + 72, fy + 112)],
                      fill=_tom(fundo, 0.45))
            d.ellipse((fx + 118, fy + 36, fx + 150, fy + 70), fill=_tom(fundo, 0.65))
            for lado in (-1, 1):  # olhinhos do reflexo, de frente
                d.ellipse((fx + 134 + lado * 7 - 3, fy + 48, fx + 134 + lado * 7 + 3, fy + 54), fill=(20, 16, 14))
            d.arc((fx + 124, fy + 52, fx + 144, fy + 64), 20, 160, fill=(20, 16, 14), width=2)
            _txt(d, (fx + 95, fy + 194), ano, 34, (60, 40, 30), "black", centro=True)
        # o espaço de 2026: só a tachinha e o cartão em branco, a lápis
        fx, fy, _ = self.fotos[-1]
        d.rectangle((fx, fy, fx + 190, fy + 240), fill=(244, 242, 236), outline=(150, 140, 130), width=3)
        _txt(d, (fx + 95, fy + 64), "2026", 40, (120, 120, 124), "xb", centro=True)
        _txt(d, (fx + 95, fy + 124), "23/12", 36, (90, 90, 96), "xb", centro=True)
        _txt(d, (fx + 95, fy + 170), "20h", 36, (90, 90, 96), "xb", centro=True)
        self.base_quadro = img

    def plano_quadro(self, t, lt, beat, estado):
        img = self.base_quadro.copy()
        d = ImageDraw.Draw(img)
        for fx, fy, ano in self.fotos:
            d.ellipse((fx + 85, fy - 10, fx + 105, fy + 10), fill=(220, 40, 40), outline=CONTORNO, width=2)
        # a ponta de uma foto levanta com o vento do ventilador
        fx, fy, _ = self.fotos[5]
        lev = 20 + 18 * math.sin(t * 5.0)
        d.polygon([(fx + 190, fy + 240), (fx + 190 - lev, fy + 240 - lev * 0.3), (fx + 190 - lev * 0.4, fy + 240 - lev)],
                  fill=(210, 206, 196), outline=CONTORNO)
        # sombra das pás do ventilador varrendo o quadro
        m = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(m)
        for k in range(3):
            a = t * 2.2 + k * 2.094
            dm.polygon([(540, 100), (540 + math.cos(a) * 1600, 100 + abs(math.sin(a)) * 1900),
                        (540 + math.cos(a + 0.18) * 1600, 100 + abs(math.sin(a + 0.18)) * 1900)], fill=60)
        img.paste((0, 0, 0), (0, 0), m.filter(ImageFilter.GaussianBlur(20)))
        _brilhar(img, self.g_fluor, (255, 255, 255), 540, 150, 0.15)
        # o cartão de 2026 pisca de leve na luz
        fx, fy, _ = self.fotos[-1]
        _brilhar(img, self.g_peq, (255, 250, 230), fx + 95, fy + 140, 0.25 + 0.15 * math.sin(t * 4))
        self._flicker(img, t, 0.7)
        return img

    # ================================================ PORTA (porta de vidro, rua à noite)
    def _prep_porta(self):
        img = Image.new("RGB", (W, H), NOITE)
        d = ImageDraw.Draw(img)
        # rua lá fora: casas, fios, muro, poste
        d.rectangle((0, 0, W, 900), fill=(16, 22, 38))
        for k, (x0, x1, alt, cor) in enumerate(((0, 360, 520, (54, 52, 70)), (360, 700, 620, (70, 58, 60)), (700, 1080, 480, (50, 60, 66)))):
            d.rectangle((x0, 900 - alt + 300, x1, 1200), fill=cor)
            d.rectangle((x0 + 60, 900 - alt + 380, x0 + 160, 900 - alt + 480), fill=(255, 210, 130) if k == 1 else (40, 44, 56))
            d.rectangle((x0 + 200, 900 - alt + 380, x0 + 290, 900 - alt + 480), fill=(40, 44, 56))
        d.rectangle((0, 1000, W, 1240), fill=(90, 86, 84))  # muro
        d.rectangle((0, 1240, W, 1420), fill=(40, 40, 46))  # rua
        d.rectangle((0, 1420, W, 1500), fill=(120, 116, 110))  # calçada
        d.line((0, 200, W, 260), fill=(10, 10, 14), width=4)
        d.line((0, 240, W, 330), fill=(10, 10, 14), width=4)
        d.rectangle((830, 200, 860, 1240), fill=(90, 92, 100))
        d.line((845, 220, 740, 220), fill=(90, 92, 100), width=14)
        luz = _luz([(740, 250, 520, 1100, (0.9, 0.7, 0.72), 1, 1.2)], (0.45, 0.45, 0.55))
        img = _iluminar(img, luz)
        d = ImageDraw.Draw(img)
        d.ellipse((700, 222, 780, 262), fill=POSTE)
        self.base_porta = img
        # porta de alumínio e vidro (camada por cima)
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        df = ImageDraw.Draw(fr)
        df.rectangle((0, 0, W, H), outline=(170, 176, 182, 255), width=90)
        df.rectangle((90, 980, W - 90, 1040), fill=(170, 176, 182, 255), outline=CONTORNO + (255,), width=4)
        df.rounded_rectangle((870, 1060, 920, 1300), radius=20, fill=CROMO + (255,), outline=CONTORNO + (255,), width=5)
        df.rectangle((0, 1800, W, H), fill=PISO_B + (255,))
        for k in range(6):
            df.rectangle((k * 180, 1800, k * 180 + 90, H), fill=PISO_A + (255,))
        _txt(df, (540, 1700), "PUXE", 50, (200, 206, 214), "anton", centro=True)
        self.moldura_porta = fr

    def plano_porta(self, t, lt, beat, estado):
        img = self.base_porta.copy()
        d = ImageDraw.Draw(img)
        _brilhar(img, self.g_poste, POSTE, 740, 300, 0.4)
        for k in range(4):  # mariposas no poste
            mx = 740 + math.sin(t * (2 + k) + k) * 70
            my = 300 + math.cos(t * (1.6 + k * 0.4) + k) * 50
            d.ellipse((mx - 5, my - 4, mx + 5, my + 4), fill=(230, 220, 210))
        # gato andando no muro
        gx = (t * 60 + 200) % 1400 - 160
        d.ellipse((gx - 50, 960, gx + 40, 1004), fill=(10, 10, 12))
        d.ellipse((gx + 30, 940, gx + 70, 980), fill=(10, 10, 12))
        d.polygon([(gx + 36, 946), (gx + 44, 924), (gx + 52, 944)], fill=(10, 10, 12))
        d.line((gx - 50, 980, gx - 80, 950 + math.sin(t * 4) * 12), fill=(10, 10, 12), width=8)
        d.ellipse((gx + 54, 954, gx + 60, 960), fill=(200, 220, 120))
        # moto passando lá longe (farol varrendo)
        fx = (t * 300) % 3000 - 900
        if -200 < fx < 1300:
            _brilhar(img, self.g_lamp, (255, 250, 230), fx, 1320, 0.5)
        # o vidro: reflexo fraco do salão — você na cadeira e ele atrás, de navalha na mão
        ref = Image.new("RGB", (W, H), (0, 0, 0))
        dr = ImageDraw.Draw(ref)
        dr.rectangle((90, 90, W - 90, 980), fill=(30, 26, 24))
        dr.rounded_rectangle((260, 380, 820, 900), radius=40, fill=(120, 40, 50))
        dr.ellipse((420, 300, 560, 450), fill=(150, 120, 100))
        dr.polygon([(360, 450), (620, 450), (700, 980), (280, 980)], fill=(70, 80, 110))
        for k in range(6):
            dr.line((330 + k * 60, 460, 300 + k * 70, 980), fill=(150, 150, 160), width=12)
        dr.ellipse((560, 170, 690, 310), fill=(160, 130, 110))
        dr.rounded_rectangle((520, 300, 740, 760), radius=50, fill=(190, 190, 196))
        dr.line((560, 400, 500, 450), fill=(220, 226, 236), width=10)
        dr.ellipse((588, 222, 602, 236), fill=(10, 10, 10))
        dr.ellipse((646, 222, 660, 236), fill=(10, 10, 10))
        dr.arc((590, 240, 660, 280), 20, 160, fill=(10, 10, 10), width=4)
        img = Image.blend(img, Image.fromarray(np.maximum(np.asarray(img), np.asarray(ref))), 0.5)
        img.paste(self.moldura_porta, (0, 0), self.moldura_porta)
        d = ImageDraw.Draw(img)
        # placa pendurada no barbante: do lado de dentro se lê FECHADO
        a = math.sin(t * 1.7) * 0.12
        px, py = 540 + math.sin(a) * 220, 300 + math.cos(a) * 220
        d.line((440, 300, px - 120, py), fill=(200, 200, 200), width=3)
        d.line((640, 300, px + 120, py), fill=(200, 200, 200), width=3)
        d.rectangle((px - 170, py, px + 170, py + 130), fill=(250, 246, 232), outline=CONTORNO, width=6)
        _txt(d, (px, py + 14), "FECHADO", 84, CEREJA, "anton", centro=True)
        self._flicker(img, t, 0.4)
        return img

    # ================================================ CALÇADA (a fachada vista do outro lado da rua)
    def _prep_calcada(self):
        img = Image.new("RGB", (W, H), NOITE)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 300), fill=(10, 14, 26))
        # fachada
        d.rectangle((0, 300, W, 1500), fill=(196, 180, 150))
        _tex(img, (0, 300, W, 1500), 0.08, 101, 6, 6)
        d.rectangle((0, 300, 160, 1500), fill=(110, 108, 112))  # vizinho: porta de aço
        for k in range(30):
            d.line((0, 320 + k * 40, 160, 320 + k * 40), fill=(80, 78, 84), width=6)
        d.rectangle((920, 300, W, 1500), fill=(110, 108, 112))
        for k in range(30):
            d.line((920, 320 + k * 40, W, 320 + k * 40), fill=(80, 78, 84), width=6)
        d.rectangle((180, 380, 900, 560), fill=MADEIRA, outline=CONTORNO, width=8)
        _txt(d, (540, 392), "BARBEARIA DO DITO", 88, (246, 226, 180), "anton", centro=True)
        _txt(d, (540, 500), "DESDE 1979", 40, (255, 200, 170), "black", centro=True)
        # vitrine acesa: por dentro, a cadeira cereja, você de capa e o espelho
        d.rectangle((200, 620, 880, 1360), fill=(244, 232, 210), outline=(170, 176, 182), width=18)
        d.rectangle((210, 630, 870, 900), fill=CREME)
        _azulejo(img, (210, 900, 870, 1180), 102, lado=50)
        d.rectangle((210, 1180, 870, 1350), fill=PISO_A)
        for k in range(14):
            d.rectangle((210 + k * 48, 1180 + (k % 2) * 40, 234 + k * 48, 1220 + (k % 2) * 40), fill=PISO_B)
        d.rectangle((260, 680, 560, 1100), fill=(160, 180, 176), outline=CROMO, width=10)  # espelho
        d.rounded_rectangle((470, 960, 660, 1140), radius=24, fill=CEREJA, outline=CONTORNO, width=5)
        d.rectangle((540, 1140, 580, 1260), fill=CROMO)
        d.rectangle((720, 700, 860, 1350), fill=(255, 196, 120))  # passagem dos fundos
        d.rectangle((0, 1500, W, 1640), fill=(130, 126, 120))  # calçada
        d.rectangle((0, 1640, W, 1670), fill=(180, 176, 170))  # meio-fio
        d.rectangle((0, 1670, W, H), fill=(36, 36, 42))  # rua
        for k in range(4):
            d.rectangle((k * 300 + 40, 1800, k * 300 + 200, 1820), fill=(200, 190, 120))
        luz = _luz([(540, 990, 600, 700, (0.8, 0.7, 0.55), 1, 1.0), (1000, 200, 500, 1200, (0.6, 0.5, 0.55), 1, 1.3)],
                   (0.42, 0.42, 0.52))
        self.base_calcada = _iluminar(img, luz)

    def plano_calcada(self, t, lt, beat, estado):
        img = self.base_calcada.copy()
        d = ImageDraw.Draw(img)
        # você na cadeira (de costas pra rua, de capa) e o vulto branco no espelho
        resp = math.sin(t * 1.4) * 3
        _capa(img, [(520, 900), (600, 900), (650, 1080 + resp), (470, 1080 + resp)], listra=18, ang=0.1)
        d.ellipse((520, 830, 600, 910), fill=(34, 26, 22), outline=CONTORNO, width=4)
        d.ellipse((380, 760, 430, 810), fill=_tom(PELE_DITO, 0.8))
        d.rounded_rectangle((365, 810, 445, 1000), radius=20, fill=(220, 224, 226))
        d.ellipse((330, 800, 380, 850), fill=_tom(PELE_VOCE, 0.8))
        _cortina_contas(d, (720, 700, 860, 1350), t, forca=0.6, seed=5)
        # poste de barbeiro girando na parede
        _pole(img, d, 960, 700, 1100, 40, t)
        # cachorro dormindo na calçada, rabo balançando
        d.ellipse((120, 1520, 330, 1610), fill=(140, 100, 60), outline=CONTORNO, width=5)
        d.ellipse((300, 1530, 380, 1600), fill=(140, 100, 60), outline=CONTORNO, width=5)
        d.polygon([(320, 1536), (334, 1506), (350, 1540)], fill=(110, 76, 44))
        d.line((120, 1560, 70, 1540 + math.sin(t * 6) * 20), fill=(140, 100, 60), width=12)
        # poste da rua, mariposas, fluorescente da vitrine engasgando
        d.rectangle((20, 0, 50, 1520), fill=(80, 82, 90))
        _brilhar(img, self.g_poste, POSTE, 120, 80, 0.35)
        for k in range(5):
            mx = 120 + math.sin(t * (2 + k * 0.7) + k) * 80
            my = 90 + math.cos(t * (1.5 + k * 0.3) + k) * 60
            d.ellipse((mx - 5, my - 4, mx + 5, my + 4), fill=(240, 230, 220))
        ciclo = t % 5.3
        if ciclo < 0.18 and int(ciclo * 40) % 2 == 0:
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).rectangle((200, 620, 880, 1360), fill=120)
            img.paste((0, 0, 0), (0, 0), m)
        return img

    # ================================================ SEU_REFLEXO (Parte 2: o SEU reflexo não virou)
    def _prep_seu_reflexo(self):
        base = self._salao_refletido((-200, -100, W + 300, H + 200), 33, porta_x=0.74, quadro=False)
        self.base_seu = base.filter(ImageFilter.GaussianBlur(5))
        self.manchas_seu = self._manchas(W, H, 14)

    def plano_seu_reflexo(self, t, lt, beat, estado):
        """Close do SEU rosto no espelho: a cabeça não acompanhou o pescoço, não pisca e sorri torto."""
        img = self.base_seu.copy()
        s = 2.15
        cx, cy = 540, 860
        personagem(img, cx, cy, s, t, pele=PELE_VOCE, cabelo=(34, 26, 22), roupa=CAPA_ESC, expressao="sorriso",
                   olhar=(0.0, 0.05), piscar=False)
        d = ImageDraw.Draw(img)
        # canto da boca puxado pra um lado e olheira funda (o mesmo sorriso do reflexo dele)
        d.arc((cx + 10 * s, cy + 70 * s, cx + 70 * s, cy + 120 * s), 300, 40, fill=CONTORNO, width=max(2, int(6 * s)))
        for lado in (-1, 1):
            d.arc((cx + lado * 52 * s - 34 * s, cy - 6 * s, cx + lado * 52 * s + 34 * s, cy + 48 * s), 20, 160,
                  fill=_tom(PELE_VOCE, 0.55), width=max(2, int(5 * s)))
        d.rectangle((cx - 52 * s, cy + 132 * s, cx + 52 * s, cy + 156 * s), fill=(250, 250, 246), outline=CONTORNO, width=3)
        _capa(img, [(cx - 60 * s, cy + 150 * s), (cx + 60 * s, cy + 150 * s), (cx + 560, H + 40), (cx - 560, H + 40)],
              listra=60, ang=0.12)
        # atrás, pequeno, o Seu Dito de verdade de costas, indo pra pia: o reflexo dele já não está
        ox = 760 + math.sin(t * 0.6) * 8
        d.ellipse((ox - 40, 470, ox + 40, 550), fill=_tom(PELE_DITO, 0.8), outline=CONTORNO, width=4)
        d.rounded_rectangle((ox - 60, 550, ox + 60, 800), radius=24, fill=JALECO, outline=CONTORNO, width=4)
        self._tingir(img, (0, 0, W, H), t, self.manchas_seu)
        d = ImageDraw.Draw(img)
        d.rectangle((W - 28, 0, W, H), fill=CROMO)
        d.line((W - 28, 0, W - 28, H), fill=CONTORNO, width=5)
        self._flicker(img, t, 0.9)
        return img

    # ================================================ LAMINA (Parte 2: a lâmina como espelho)
    def _prep_lamina(self):
        img = Image.new("RGB", (W, H), SALMAO)
        _azulejo(img, (0, 0, W, H), 41, lado=170)
        img = img.filter(ImageFilter.GaussianBlur(9))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1380, W, H), fill=CEREJA_ESC)  # couro do braço da cadeira, fora de foco
        d.rectangle((0, 1380, W, 1420), fill=CROMO_ESC)
        self.base_lamina = img
        # o que a lâmina reflete: o salão, minúsculo e distorcido, com o rosto dele atrás
        mini = self._salao_refletido((-100, -60, 800, 700), 51, porta_x=0.1, quadro=False).crop((0, 0, 700, 560))
        self.mini_lamina = mini

    def plano_lamina(self, t, lt, beat, estado):
        img = self.base_lamina.copy()
        d = ImageDraw.Draw(img)
        # a lâmina, enorme, atravessando o quadro na diagonal; vibra de leve (a mão dele)
        tremor = math.sin(t * 25) * (3.5 if beat.get("aperta") else 1.0)
        ang = -0.30
        x, y = 70, 1130 + tremor
        s = 5.0
        ca, sa = math.cos(ang), math.sin(ang)

        def R(u, v):
            return (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
        lam = [R(0, -16), R(150, -22), R(172, -10), R(168, 18), R(0, 12)]
        d.polygon(lam, fill=LAMINA, outline=CONTORNO)
        # reflexo dentro da lâmina: o salão e, no meio dele, o rosto sorrindo de lado
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).polygon(lam, fill=255)
        refl = Image.new("RGB", (W, H), LAMINA)
        mini = self.mini_lamina.resize((1500, 520))
        refl.paste(mini, (-200, 760 + int(tremor)))
        rd = ImageDraw.Draw(refl)
        fx, fy = 640 + math.sin(t * 0.8) * 10, 1010 + tremor
        rd.ellipse((fx - 52, fy - 60, fx + 52, fy + 60), fill=PELE_DITO, outline=CONTORNO, width=4)
        rd.chord((fx - 54, fy - 70, fx + 54, fy + 6), 180, 360, fill=GRISALHO)
        for lado in (-1, 1):
            rd.ellipse((fx + lado * 20 - 6, fy - 10, fx + lado * 20 + 6, fy + 4), fill=(20, 16, 16))
        rd.arc((fx - 20, fy + 10, fx + 26, fy + 42), 10, 170, fill=CONTORNO, width=5)
        rd.chord((fx - 38, fy + 14, fx + 38, fy + 44), 180, 360, fill=GRISALHO, outline=CONTORNO)
        refl = refl.filter(ImageFilter.GaussianBlur(1.5))
        img.paste(refl, (0, 0), mask)
        d = ImageDraw.Draw(img)
        d.polygon(lam, outline=CONTORNO)
        d.line([R(4, 12), R(168, 18)], fill=(70, 76, 86), width=18)  # o fio
        # brilho passando pelo fio
        u = 20 + (t % 1.6) / 1.6 * 150
        gx, gy = R(u, 0)
        d.line((gx - 30, gy - 70, gx + 30, gy + 70), fill=(255, 255, 255), width=20)
        # cabo de osso saindo do quadro e a mão dele
        cabo = [R(0, -14), R(-170, -18), R(-182, -4), R(-172, 12), R(0, 12)]
        d.polygon(cabo, fill=OSSO, outline=CONTORNO)
        hx, hy = R(-110, -2)
        d.ellipse((hx - 190, hy - 160, hx + 150, hy + 150), fill=PELE_DITO, outline=CONTORNO, width=8)
        for k in range(4):
            d.rounded_rectangle((hx + 90 + k * 6, hy - 150 + k * 70, hx + 300, hy - 100 + k * 70), radius=30,
                                fill=_tom(PELE_DITO, 1.05), outline=CONTORNO, width=6)
        # gotas de suor / arrepio: pele sua por baixo da lâmina
        for k in range(2):
            fase = (lt * 0.4 + k * 0.5) % 1
            sx, sy = 700 + k * 150, 1000 + fase * 360
            d.ellipse((sx - 12, sy - 6, sx + 12, sy + 20), fill=(214, 236, 255))
        self._flicker(img, t, 0.6)
        return img

    # ================================================ COBERTO (Parte 3: o espelho coberto pela capa)
    def _prep_coberto(self):
        self.base_coberto = self.base_espelho_fundo.copy()

    def plano_coberto(self, t, lt, beat, estado):
        """O espelho inteiro tapado pela capa listrada. Por baixo do pano, algo empurra: uma mão e depois a lâmina."""
        img = self.base_coberto.copy()
        x0, y0, x1, y1 = self.ESP
        d = ImageDraw.Draw(img)
        d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=(10, 14, 18))
        _capa(img, [(x0 - 20, y0 - 30), (x1 + 20, y0 - 30), (x1 + 40, y1 + 20), (x0 - 40, y1 + 20)], listra=64, ang=0.05)
        # o pano ondula e algo empurra de dentro do espelho (a mão do outro lado)
        empurra = beat.get("aperta") or beat.get("sobe")
        px = 560 + math.sin(t * 0.7) * 40
        py = 720 + math.sin(t * 1.1) * 30
        raio = 150 + (math.sin(t * 5) * 14 if empurra else math.sin(t * 1.4) * 6)
        sombra = Image.new("L", (W, H), 0)
        ds = ImageDraw.Draw(sombra)
        ds.ellipse((px - raio, py - raio * 1.3, px + raio, py + raio * 1.3), fill=70)
        for k in range(4):  # quatro dedos marcando o pano
            ds.rounded_rectangle((px - 110 + k * 58, py - raio * 1.7, px - 70 + k * 58, py - raio * 0.6), radius=20, fill=60)
        sombra = sombra.filter(ImageFilter.GaussianBlur(18))
        img.paste((0, 0, 0), (0, 0), sombra)
        # dobra e vinco da capa
        for k in range(3):
            xx = 250 + k * 280 + math.sin(t * 0.9 + k) * 10
            d.line((xx, y0 + 40, xx - 30, y1 - 40), fill=(10, 20, 50), width=5)
        # moldura cromada por cima, objetos da bancada embaixo
        img.paste(self.moldura_esp, (0, 0), self.moldura_esp)
        d = ImageDraw.Draw(img)
        # a ponta da lâmina rasgando o pano de dentro pra fora quando aperta
        if beat.get("aperta"):
            lx = px + 40 + math.sin(t * 20) * 4
            d.polygon([(lx, py - 150), (lx + 16, py - 40), (lx - 6, py - 40)], fill=LAMINA, outline=CONTORNO)
        # a sua mão, pequena, segurando a ponta da capa na lateral do espelho
        d.ellipse((x0 - 40, y0 + 20, x0 + 150, y0 + 190), fill=PELE_VOCE, outline=CONTORNO, width=6)
        for k in range(4):
            d.rounded_rectangle((x0 + 60 + k * 24, y0 + 90 + k * 8, x0 + 190 + k * 8, y0 + 125 + k * 8), radius=16, fill=PELE_VOCE, outline=CONTORNO, width=4)
        # bolhas no pote azul
        for k in range(5):
            fase = (t * 0.5 + k * 0.21) % 1
            bx = 670 + (k * 29) % 100 + math.sin(t * 3 + k) * 6
            by = 1330 - fase * 160
            d.ellipse((bx - 5, by - 5, bx + 5, by + 5), outline=(200, 230, 255), width=2)
        _brilhar(img, self.g_fluor, (255, 255, 255), 540, 120, 0.18)
        self._flicker(img, t)
        return img

    # ================================================ FONE (Parte 3: o fone pendurado, tesoura saindo dele)
    def _prep_fone(self):
        img = Image.new("RGB", (W, H), SALMAO)
        _azulejo(img, (0, 0, W, H), 97, lado=170)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((330, 120, 750, 760), radius=40, fill=(222, 206, 170), outline=CONTORNO, width=8)  # o aparelho na parede
        d.rounded_rectangle((380, 170, 700, 300), radius=20, fill=(200, 184, 150), outline=CONTORNO, width=5)
        d.rectangle((420, 760, 660, 820), fill=(200, 184, 150), outline=CONTORNO, width=5)
        d.rectangle((170, 1500, 910, 1740), fill=(250, 250, 246), outline=CONTORNO, width=5)  # calendário de 1979
        _txt(d, (540, 1516), "DEZEMBRO 1979", 54, CEREJA, "black", centro=True)
        for k in range(7):
            for j in range(3):
                n = 17 + k + j * 7
                if n <= 31:
                    _txt(d, (230 + k * 100, 1590 + j * 50), str(n), 34, (40, 30, 30), "anton")
        d.ellipse((530, 1578, 620, 1648), outline=CEREJA, width=7)  # o 23 circulado
        luz = _luz([(540, 40, 640, 900, (0.7, 0.52, 0.3), 1, 1.2)], (0.35, 0.3, 0.32))
        self.base_fone = _iluminar(img, luz)

    def plano_fone(self, t, lt, beat, estado):
        img = self.base_fone.copy()
        d = ImageDraw.Draw(img)
        # fio enrolado descendo do aparelho até o fone, que balança sozinho no ar
        bal = math.sin(t * 1.6) * 70
        fx, fy = 540 + bal, 1180
        pts = []
        for k in range(70):
            u = k / 69
            x = 540 + (fx - 540) * u * u + math.sin(u * 70) * 26
            y = 740 + (fy - 740) * u + math.cos(u * 70) * 10
            pts.append((x, y))
        d.line(pts, fill=(200, 184, 150), width=11)
        d.rounded_rectangle((fx - 90, fy - 30, fx + 90, fy + 40), radius=34, fill=(222, 206, 170), outline=CONTORNO, width=8)
        d.ellipse((fx - 150, fy - 70, fx - 40, fy + 70), fill=(222, 206, 170), outline=CONTORNO, width=8)
        d.ellipse((fx + 40, fy - 70, fx + 150, fy + 70), fill=(222, 206, 170), outline=CONTORNO, width=8)
        # do bocal sai o chiado: arcos e a tesoura abrindo e fechando
        for k in range(4):
            r = 50 + ((t * 1.3 + k / 4) % 1) * 230
            d.arc((fx - r, fy + 60 - r * 0.5, fx + r, fy + 60 + r * 0.5), 0, 180, fill=(255, 240, 220), width=5)
        ab = (math.sin(t * 6) + 1) / 2
        tx, ty = fx, fy + 320
        for lado in (-1, 1):
            ang = (0.12 + 0.30 * ab) * lado
            ex, ey = tx + math.sin(ang) * 260, ty - math.cos(ang) * 260
            d.line((tx, ty, ex, ey), fill=LAMINA, width=22)
            d.line((tx, ty, ex, ey), fill=CONTORNO, width=4)
            d.ellipse((tx - lado * 50 - 40, ty + 50 - 40, tx - lado * 50 + 40, ty + 50 + 40), outline=CROMO_ESC, width=14)
        _txt(d, (540, 330 + math.sin(t * 3) * 6), "tsc... tsc...", 72, (255, 240, 220), "xb", centro=True)
        if beat.get("aperta"):
            _txt(d, (540, 1330), "\"Dito? Termina o meu corte.\"", 46, (255, 226, 190), "xb", centro=True)
        self._flicker(img, t, 0.6)
        return img

    # ================================================ NAVALHA (Parte 4: a lâmina da bancada com o reflexo dentro)
    def _prep_navalha(self):
        img = Image.new("RGB", (W, H), SALMAO)
        _azulejo(img, (0, 0, W, H), 63, lado=170)
        img = img.filter(ImageFilter.GaussianBlur(8))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1400, W, H), fill=(60, 44, 40))
        d.rectangle((0, 1400, W, 1430), fill=CROMO_ESC)
        self.base_navalha = img

    def plano_navalha(self, t, lt, beat, estado):
        img = self.base_navalha.copy()
        d = ImageDraw.Draw(img)
        ang = -0.10 + math.sin(t * 0.9) * 0.015
        ca, sa = math.cos(ang), math.sin(ang)
        x, y, s = 330, 900, 4.4

        def R(u, v):
            return (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
        lam = [R(0, -22), R(160, -26), R(178, -8), R(170, 22), R(0, 20)]
        d.polygon(lam, fill=LAMINA, outline=CONTORNO)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).polygon(lam, fill=255)
        refl = Image.new("RGB", (W, H), (170, 184, 190))
        rd = ImageDraw.Draw(refl)
        vx, vy = 640, 905
        rd.rounded_rectangle((vx - 40, vy + 10, vx + 40, vy + 80), radius=18, fill=CAPA_ESC)
        rd.ellipse((vx - 28, vy - 36, vx + 28, vy + 22), fill=PELE_VOCE, outline=CONTORNO, width=3)
        rx = vx + 66 + math.sin(t * 1.1) * 8
        rd.ellipse((rx - 26, vy - 70, rx + 26, vy - 14), fill=PELE_DITO, outline=CONTORNO, width=3)
        rd.chord((rx - 28, vy - 78, rx + 28, vy - 36), 180, 360, fill=GRISALHO)
        rd.arc((rx - 12, vy - 44, rx + 16, vy - 22), 10, 170, fill=CONTORNO, width=3)
        refl = refl.filter(ImageFilter.GaussianBlur(0.8))
        img.paste(refl, (0, 0), mask)
        d = ImageDraw.Draw(img)
        d.polygon(lam, outline=CONTORNO)
        d.line([R(4, 20), R(170, 22)], fill=(70, 76, 86), width=12)
        u = 10 + (t % 1.8) / 1.8 * 160
        gx, gy = R(u, 0)
        d.line((gx - 20, gy - 70, gx + 20, gy + 70), fill=(255, 255, 255), width=14)
        # a mão do Dito desce sobre o cabo
        k = min(1.0, lt / 1.5)
        cabo = [R(0, -16), R(-110, -20), R(-120, -4), R(-110, 14), R(0, 16)]
        d.polygon(cabo, fill=OSSO, outline=CONTORNO)
        hx, hy = 40 + 40 * k, 560 + 290 * k + math.sin(t * 2) * 5
        d.ellipse((hx - 120, hy - 90, hx + 120, hy + 100), fill=PELE_DITO, outline=CONTORNO, width=7)
        for j in range(4):
            d.rounded_rectangle((hx + 20 + j * 4, hy - 70 + j * 44, hx + 200, hy - 36 + j * 44), radius=20,
                                fill=_tom(PELE_DITO, 1.05), outline=CONTORNO, width=5)
        _txt(d, (540, 1250), "DITO", 60, (90, 70, 60), "anton", centro=True)
        self._flicker(img, t, 0.6)
        return img

    # ================================================ CACOS (Parte 4: o espelho quebrado no piso xadrez)
    def _prep_cacos(self):
        img = Image.new("RGB", (W, H), PISO_B)
        _xadrez(img, (0, 0, W, H), (540, -700), n_col=6, n_lin=9, seed=7)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 130), fill=CEREJA_ESC)  # pé da cadeira
        self.base_cacos = img
        rnd = [(210, 520, 190, 0.3), (640, 420, 150, 1.4), (420, 880, 210, 2.2), (800, 960, 170, 0.9),
               (250, 1300, 180, 1.8), (700, 1380, 200, 2.7), (520, 1620, 140, 0.5)]
        self.cacos = rnd

    def plano_cacos(self, t, lt, beat, estado):
        img = self.base_cacos.copy()
        d = ImageDraw.Draw(img)
        for i, (cx, cy, r, ph) in enumerate(self.cacos):
            n = 5 + i % 3
            pts = []
            for k in range(n):
                a = k / n * 6.283 + ph
                rr = r * (0.55 + 0.45 * ((k * 37 + i * 11) % 10) / 10)
                pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8))
            d.polygon(pts, fill=(150, 186, 176), outline=(235, 244, 240))
            # um rosto em cada caco: olhos que seguem você e boca de lado
            ox = math.sin(t * 1.3 + ph) * 7
            fs = r / 150
            for lado in (-1, 1):
                d.ellipse((cx + lado * 26 * fs + ox - 8, cy - 14 * fs - 8, cx + lado * 26 * fs + ox + 8, cy - 14 * fs + 8), fill=(20, 16, 16))
            d.arc((cx - 24 * fs, cy + 4 * fs, cx + 30 * fs, cy + 40 * fs), 10, 170, fill=CONTORNO, width=4)
            if (i + int(t * 2)) % 7 == 0:
                d.chord((cx - 32 * fs, cy - 46 * fs, cx + 32 * fs, cy - 4 * fs), 180, 360, fill=GRISALHO)
        # brilho passando pelos cacos
        gx = (t * 300) % (W + 400) - 200
        d.line((gx, 0, gx - 300, H), fill=(255, 255, 255), width=14)
        # o seu sapato e o borrifador caído
        d.rounded_rectangle((820, 1560, 1040, 1700), radius=40, fill=(40, 34, 30), outline=CONTORNO, width=6)
        d.rounded_rectangle((90, 1500, 330, 1560), radius=20, fill=AZUL_POTE, outline=CONTORNO, width=5)
        self._flicker(img, t, 0.8)
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
