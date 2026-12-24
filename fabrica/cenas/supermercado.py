"""Cenário da série Supermercado Fechando: supermercado de bairro às 21h58, dois minutos antes de fechar.
O alto-falante do teto chama você pelo nome para o caixa 6, que está queimado desde o incêndio
de 2009. A loja anda inteira: entrada com portas automáticas, carrinhos e a grade de enrolar; corredor de
enlatados; congelados com névoa; açougue com a balança; a fila de caixas e o caixa 6 queimado; o estoque nos
fundos; e o estacionamento visto pelo vidro.

Planos (13), por espaço (LUGAR):
- corredor: corredor (gôndolas de enlatados em perspectiva, alto-falante no teto, placa pendurada balançando,
  uma lata rolando), altofalante (close do alto-falante do teto: a grade vibra quando a voz fala), carrinho (POV
  com as mãos no carrinho: pão de forma, leite e pilha).
- frente: entrada (portas automáticas, fila de carrinhos, quadro "FUNCIONÁRIO DO MÊS: RUBENS" sem foto, a grade
  descendo; "grade": true), estacionamento (lá fora pelo vidro e pela grade; "fiscal_fora": true mostra a fiscal
  indo embora pro único carro).
- caixas: caixas (os quatro caixas, o 6 preto de fuligem com fita; "caixa6_luz": true acende a luminária "6"),
  caixa6 (close do caixa queimado; "imprimindo": true faz a impressora cuspir o cupom), cupom (POV com as mãos
  segurando o cupom das 22h00, um minuto no futuro: tela da série), fiscal (close da Jaque, colete mostarda,
  crachá e rádio;
  "expressao": "medo"|"raiva"|"sorriso"), ombro (por cima do ombro dela, olhando o caixa 6 lá no fundo).
- congelados: freezer (portas de vidro em perspectiva, luz menta, névoa rasteira andando).
- acougue: acougue (balcão refrigerado com bandejas embaladas, balança com visor vermelho, porta vaivém balançando).
- estoque: estoque (estantes de aço, palete, lâmpada pendurada balançando; "colete": true = o colete de fiscal
  vazio, com o crachá RUBENS, andando na sua direção).

Placas próprias: "CAIXA 6 · FORA DE SERVIÇO" (com fita zebrada "NÃO UTILIZAR"), "A LOJA FECHA ÀS 22H" e o quadro
"FUNCIONÁRIO DO MÊS · RUBENS" sem rosto. A ameaça é ouvida antes de ser vista: só a voz, o cupom e o colete vazio.

Paleta própria: azul-petróleo da loja quando as luzes apagam (#10262C), mostarda das gôndolas e do colete
(#E3A81E), verde-menta gelado dos freezers e da luminária do caixa (#7FF2C9), magenta das etiquetas de preço
(#E2337A) e a fuligem do caixa 6 (#1A1512). Diferente do roxo/laranja do Não Abre, do azul-gelo do Alerta
Extremo, do verde de CCTV e sódio do O 1204, do azul-marinho do Último Ônibus, dos bordôs de Grupo, Câmera e
Wi-Fi, do barro/ferrugem da Balsa e do anil/cal do Sítio.
Tudo que é estático é desenhado e iluminado uma vez no __init__; desenhar() só cola as camadas e anima o resto.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, fonte, personagem

PETROLEO = (16, 38, 44)
PETROLEO_ESC = (8, 20, 24)
MOSTARDA = (227, 168, 30)
MOSTARDA_ESC = (150, 104, 14)
MENTA = (127, 242, 201)
MAGENTA = (226, 51, 122)
FULIGEM = (26, 21, 18)
PISO = (178, 184, 170)
FLUOR = (232, 246, 226)
CONTORNO = (10, 12, 14)
PELE = (186, 128, 92)
MANGA = (62, 70, 92)  # moletom azul-acinzentado do POV
PAPEL = (240, 236, 222)
PELE_J = (138, 90, 64)  # Jaque, a fiscal
CABELO_J = (30, 20, 18)
VERMELHO_LED = (255, 52, 40)
F_PERSP, VPY = 560, 860  # distância focal e linha do horizonte do corredor


def _tom(cor, f):
    return tuple(max(0, min(255, int(c * f))) for c in cor)


def _mix(a, b, f):
    return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))


def _luz(fontes, ambiente, esc=4):
    """Mapa de luz (H, W, 3): ambiente + fontes elípticas (cx, cy, rx, ry, cor, força, expoente)."""
    hs, ws = H // esc, W // esc
    y, x = np.mgrid[0:hs, 0:ws].astype(np.float32) * esc
    m = np.zeros((hs, ws, 3), np.float32) + np.array(ambiente, np.float32)
    for cx, cy, rx, ry, cor, forca, ex in fontes:
        if max(cor) > 1.5:  # cor em 0–255: normaliza para multiplicador
            cor = tuple(c / 255 for c in cor)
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


def _P(X, Y, z, cx=540, vpy=VPY):
    """Ponto 3D do corredor (X para a direita, Y para cima, z profundidade) na tela."""
    return (cx + X * F_PERSP / z, vpy - Y * F_PERSP / z)


def _quad(d, X, Y0, Y1, z0, z1, cor, contorno=None, cx=540, vpy=VPY, w=2):
    """Retângulo numa parede lateral (X fixo) entre as alturas Y0–Y1 e as profundidades z0–z1."""
    pts = [_P(X, Y0, z0, cx, vpy), _P(X, Y1, z0, cx, vpy), _P(X, Y1, z1, cx, vpy), _P(X, Y0, z1, cx, vpy)]
    d.polygon(pts, fill=cor, outline=contorno, width=w if contorno else 0)
    return pts


def _texto_c(d, cx, y, s, f, cor):
    d.text((cx - d.textlength(s, font=f) / 2, y), s, font=f, fill=cor)


def _placa(img, cx, cy, linhas, tam, fundo, cor, ang=0.0, borda=CONTORNO, pad=18, nome="black"):
    """Placa retangular com texto centrado, girada de ang graus (para balançar)."""
    f = fonte(nome, tam)
    d0 = ImageDraw.Draw(img)
    larg = int(max(d0.textlength(s, font=f) for s in linhas) + pad * 2)
    alt = int(tam * 1.18 * len(linhas) + pad * 2)
    c = Image.new("RGBA", (larg + 8, alt + 8), (0, 0, 0, 0))
    dc = ImageDraw.Draw(c)
    dc.rounded_rectangle((4, 4, larg + 4, alt + 4), radius=10, fill=fundo + (255,), outline=borda + (255,), width=5)
    for i, s in enumerate(linhas):
        _texto_c(dc, (larg + 8) / 2, pad + 2 + i * tam * 1.18, s, f, cor + (255,))
    if abs(ang) > 0.01:
        c = c.rotate(ang, resample=Image.BICUBIC, expand=True)
    img.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)


def _colete(img, cx, cy, s, t, cracha="RUBENS", vazio=True, cor=MOSTARDA):
    """Colete de fiscal de loja. vazio=True: sem ninguém dentro (gola e cavas escuras, nada de pescoço)."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    lw = max(3, int(7 * s))
    co = cor + (255,)
    ce = _tom(cor, 0.62) + (255,)
    oco = (6, 8, 10, 255)
    # interior visto pela gola e pelas cavas (vazio)
    d.ellipse((cx - 70 * s, cy - 220 * s, cx + 70 * s, cy - 150 * s), fill=oco)
    for lado in (-1, 1):
        pts = [(cx + lado * 60 * s, cy - 210 * s), (cx + lado * 150 * s, cy - 190 * s), (cx + lado * 170 * s, cy - 40 * s),
               (cx + lado * 160 * s, cy + 230 * s), (cx + lado * 8 * s, cy + 250 * s), (cx + lado * 8 * s, cy - 120 * s)]
        d.polygon(pts, fill=co, outline=CONTORNO + (255,), width=lw)
        d.ellipse((cx + lado * 128 * s - 30 * s, cy - 170 * s, cx + lado * 128 * s + 34 * s, cy - 30 * s), fill=oco)  # cava
        # faixa refletiva
        d.polygon([(cx + lado * 12 * s, cy + 60 * s), (cx + lado * 164 * s, cy + 50 * s), (cx + lado * 164 * s, cy + 86 * s),
                   (cx + lado * 12 * s, cy + 96 * s)], fill=(214, 220, 214, 255))
        d.line((cx + lado * 90 * s, cy - 10 * s, cx + lado * 90 * s, cy + 40 * s), fill=ce, width=lw)  # bolso
    for k in range(5):  # zíper
        d.line((cx - 6 * s, cy - 110 * s + k * 70 * s, cx + 6 * s, cy - 90 * s + k * 70 * s), fill=(60, 60, 60, 255), width=lw)
    # crachá
    bx, by = cx - 150 * s, cy - 110 * s
    d.rounded_rectangle((bx, by, bx + 120 * s, by + 80 * s), radius=int(8 * s), fill=(244, 244, 236, 255),
                        outline=CONTORNO + (255,), width=max(2, int(4 * s)))
    d.rectangle((bx + 8 * s, by + 8 * s, bx + 38 * s, by + 46 * s), fill=(90, 96, 100, 255))  # foto vazia
    f = fonte("black", max(10, int(19 * s)))
    d.text((bx + 44 * s, by + 12 * s), cracha, font=f, fill=(20, 20, 20, 255))
    d.text((bx + 44 * s, by + 40 * s), "OP 06", font=fonte("xb", max(9, int(15 * s))), fill=(150, 30, 60, 255))
    img.paste(camada, (0, 0), camada)


def _maos_barra(img, t, y, tensao, x_mao=(300, 780), cor_barra=MOSTARDA, bob=0.0):
    """Mãos do POV segurando uma barra horizontal (alça do carrinho), com manga vindo de baixo."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    pe, cl, esc = PELE + (255,), _tom(PELE, 1.12) + (255,), _tom(PELE, 0.76) + (255,)
    cont = CONTORNO + (255,)
    for k, x in enumerate(x_mao):
        lado = -1 if k == 0 else 1
        tr = math.sin(t * 29 + k) * 4 * tensao + math.sin(t * 1.2 + k) * 4
        cx, cy = x + tr, y + tr * 0.5 + bob
        d.polygon([(cx - 120, cy + 40), (cx + 120, cy + 40), (cx + 170 + lado * 60, H + 40), (cx - 170 + lado * 60, H + 40)],
                  fill=MANGA + (255,), outline=cont, width=8)
        d.rounded_rectangle((cx - 130, cy + 30, cx + 130, cy + 80), radius=20, fill=_tom(MANGA, 0.7) + (255,))
        d.rounded_rectangle((cx - 112, cy - 70, cx + 112, cy + 70), radius=60, fill=pe, outline=cont, width=8)
        d.ellipse((cx - 70, cy - 40, cx + 60, cy + 30), fill=cl)
        for j in range(4):  # dedos dobrados por cima da barra
            fx = cx - 96 + j * 56
            d.rounded_rectangle((fx - 4, cy - 120, fx + 50, cy - 20), radius=24, fill=pe, outline=cont, width=7)
            d.ellipse((fx + 6, cy - 112, fx + 40, cy - 80), fill=cl)
            d.line((fx + 4, cy - 64, fx + 42, cy - 64), fill=esc, width=4)
        tx = cx - lado * 120  # polegar por baixo da barra
        d.rounded_rectangle((tx - 34, cy - 70, tx + 34, cy + 20), radius=30, fill=pe, outline=cont, width=7)
    img.paste(camada, (0, 0), camada)


def _maos_papel(img, t, caixa, tensao, bob=0.0):
    """Duas mãos segurando um papel pelas bordas laterais (polegar por cima, dedos por trás)."""
    x0, y0, x1, y1 = caixa
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    pe, cl = PELE + (255,), _tom(PELE, 1.12) + (255,)
    cont = CONTORNO + (255,)
    for lado, x in ((-1, x0), (1, x1)):
        tr = math.sin(t * 31 + lado) * 4 * tensao + math.sin(t * 1.3 + lado) * 5
        cy = y0 + (y1 - y0) * 0.62 + tr + bob
        cx = x + tr * 0.4
        d.polygon([(cx + lado * 30, cy + 60), (cx + lado * 210, cy + 10), (cx + lado * 420, H + 60), (cx + lado * 60, H + 60)],
                  fill=MANGA + (255,), outline=cont, width=8)
        d.rounded_rectangle((cx - 70 + lado * 60, cy - 90, cx + 70 + lado * 60, cy + 110), radius=60, fill=pe, outline=cont, width=8)
        d.rounded_rectangle((cx - 40 + lado * 10, cy - 110, cx + 40 + lado * 10, cy - 20), radius=36, fill=pe, outline=cont, width=7)
        d.ellipse((cx - 22 + lado * 6, cy - 100, cx + 18 + lado * 6, cy - 64), fill=cl)  # unha do polegar
    img.paste(camada, (0, 0), camada)


class Cenario:
    Y_LEGENDA = {"corredor": 1700, "altofalante": 1690, "carrinho": 700, "entrada": 1720, "estacionamento": 1700,
                 "caixas": 1700, "caixa6": 1720, "cupom": 1730, "fiscal": 1730, "ombro": 1730, "freezer": 1700,
                 "acougue": 1720, "estoque": 1700, "emergencia": 1720, "balanca": 1720}
    PLANOS_DE_TEXTO = ("cupom", "altofalante")
    LUGAR = {"corredor": "corredor", "altofalante": "corredor", "carrinho": "corredor", "entrada": "frente",
             "estacionamento": "frente", "caixas": "caixas", "caixa6": "caixas", "cupom": "caixas", "fiscal": "caixas",
             "ombro": "caixas", "freezer": "congelados", "acougue": "acougue", "estoque": "estoque",
             "emergencia": "estoque", "balanca": "acougue"}
    BALANCO = 0.4
    BOB_HZ = 0.3
    PLANO_FINAL = "caixa6"
    ESTADO_INICIAL = {"relogio": "21:58", "bpm": 92, "grade": 0.0, "caixa6_luz": False, "imprimindo": False,
                      "cupom_mm": 0.0, "colete": False, "fiscal_fora": False}
    COR_FALA = {"altofalante": MENTA, "fiscal": MOSTARDA}
    POEIRA = 22
    COR_POEIRA = (220, 255, 236)
    GRAO = 7.0

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_tubo = _radial(300, 1.8, 90)
        self.g_tubo_peq = _radial(120, 1.8, 40)
        self.g_led = _radial(40, 1.5)
        self.g_lamp = _radial(220, 1.6)
        self.g_menta = _radial(260, 1.7, 200)
        self.g_poste = _radial(200, 1.5, 260)
        self.g_bulbo = _radial(420, 1.5, 520)
        self._prep_corredor()
        self._prep_altofalante()
        self._prep_carrinho()
        self._prep_entrada()
        self._prep_estacionamento()
        self._prep_caixas()
        self._prep_caixa6()
        self._prep_cupom()
        self._prep_fiscal()
        self._prep_ombro()
        self._prep_freezer()
        self._prep_acougue()
        self._prep_estoque()
        self._prep_emergencia()
        self._prep_balanca()

    # ------------------------------------------------ som: zumbido de fluorescente, compressor dos freezers
    def ambiente(self, n, tt, rng):
        zumbido = (np.sin(2 * np.pi * 120 * tt) * 0.03 + np.sin(2 * np.pi * 240 * tt) * 0.012)
        compressor = np.sin(2 * np.pi * 47 * tt) * 0.05 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * tt))
        chiado = np.convolve(rng.standard_normal(n), np.ones(8) / 8, "same").astype(np.float32) * 0.03
        ar = np.convolve(rng.standard_normal(n), np.ones(400) / 400, "same") * 1.2
        pisca = np.sin(2 * np.pi * 3100 * tt) * 0.004 * (((tt % 7.3) < 0.12))  # tubo estalando
        return zumbido + compressor + chiado + ar + pisca

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        for k in ("caixa6_luz", "colete", "fiscal_fora"):
            if beat.get(k):
                estado[k] = True
        if beat.get("grade"):
            estado["grade_ini"] = estado.get("grade", 0.0)
            estado["grade_anim"] = True
        else:
            estado["grade_anim"] = False
        if beat.get("imprimindo"):
            estado["imprimindo"] = True
            estado["caixa6_luz"] = True

    def _grade(self, lt, estado):
        if estado.get("grade_anim"):
            estado["grade"] = max(estado.get("grade", 0.0), _ease(lt / 2.2))
        return estado.get("grade", 0.0)

    def _tubos(self, img, t, lista, apagados=()):
        """Glow das luminárias (cx, cy, escala); umas piscam, as de apagados ficam quase mortas."""
        for k, (cx, cy, e) in enumerate(lista):
            g = 0.55 + 0.05 * math.sin(t * 50 + k)
            if k in apagados:
                g = 0.12 if (math.sin(t * 9.3 + k) > 0.6 and (t * 3 + k) % 2.3 < 0.4) else 0.0
            elif k % 3 == 1 and (t + k) % 4.7 < 0.18:
                g *= 0.2
            m = self.g_tubo if e > 0.6 else self.g_tubo_peq
            _brilhar(img, m, FLUOR, cx, cy, g * min(1.0, e + 0.3))

    # ================================================ CORREDOR (enlatados, perspectiva)
    def _gondola(self, d, lado, z0=0.6, z1=9.0, seed=1, cx=540, vpy=VPY):
        rng = np.random.default_rng(seed)
        X = 1.05 * lado
        _quad(d, X, -1.0, 1.0, z0, z1, _tom(MOSTARDA, 0.5), cx=cx, vpy=vpy)
        niveis = (-0.92, -0.48, -0.04, 0.4, 0.84)
        rotulos = [(196, 40, 40), (236, 200, 60), (60, 140, 70), (230, 120, 40), (240, 236, 220), (90, 110, 190)]
        for i, yb in enumerate(niveis):
            if i < len(niveis) - 1:
                z = z0
                cor_lin = rotulos[rng.integers(len(rotulos))]
                while z < z1:
                    dz = 0.11 + z * 0.012
                    if rng.random() < 0.06:  # buraco na prateleira
                        z += dz * 2
                        cor_lin = rotulos[rng.integers(len(rotulos))]
                        continue
                    alt = 0.3 if i % 2 == 0 else 0.24
                    corpo = (184, 188, 192)
                    _quad(d, X - lado * 0.02, yb + 0.04, yb + 0.04 + alt, z, z + dz * 0.86, corpo, cx=cx, vpy=vpy)
                    _quad(d, X - lado * 0.022, yb + 0.04 + alt * 0.25, yb + 0.04 + alt * 0.78, z, z + dz * 0.86, cor_lin,
                          cx=cx, vpy=vpy)
                    if z < 2.2:  # aro da lata e brilho, só perto
                        p = _P(X - lado * 0.03, yb + 0.04 + alt, z + dz * 0.43, cx, vpy)
                        r = F_PERSP / z * 0.012
                        d.ellipse((p[0] - r * 2, p[1] - r, p[0] + r * 2, p[1] + r), fill=(220, 224, 228))
                    z += dz
                    if rng.random() < 0.12:
                        cor_lin = rotulos[rng.integers(len(rotulos))]
            # borda da prateleira (mostarda) com etiquetas magenta
            _quad(d, X - lado * 0.06, yb - 0.04, yb + 0.04, z0, z1, MOSTARDA, cx=cx, vpy=vpy)
            z = z0 + 0.2
            while z < z1 - 0.3:
                _quad(d, X - lado * 0.065, yb - 0.035, yb + 0.03, z, z + 0.09 + z * 0.01, MAGENTA, cx=cx, vpy=vpy)
                z += 0.55 + z * 0.15

    def _prep_corredor(self):
        img = Image.new("RGB", (W, H), PETROLEO)
        d = ImageDraw.Draw(img)
        # teto e piso
        d.polygon([_P(-1.05, 1.5, 0.5), _P(1.05, 1.5, 0.5), _P(1.05, 1.5, 9), _P(-1.05, 1.5, 9)], fill=(150, 160, 156))
        d.polygon([_P(-1.05, -1.0, 0.5), _P(1.05, -1.0, 0.5), _P(1.05, -1.0, 9), _P(-1.05, -1.0, 9)], fill=PISO)
        for z in (0.8, 1.2, 1.7, 2.4, 3.3, 4.6, 6.4):  # juntas do teto e do piso
            d.line((_P(-1.05, 1.5, z), _P(1.05, 1.5, z)), fill=(110, 120, 118), width=3)
            d.line((_P(-1.05, -1.0, z), _P(1.05, -1.0, z)), fill=(150, 156, 144), width=3)
        for X in (-0.5, 0, 0.5):
            d.line((_P(X, -1.0, 0.5), _P(X, -1.0, 9)), fill=(156, 162, 150), width=2)
        # fundo do corredor: parede da padaria/estoque, porta vaivém
        fx0, fy0 = _P(-1.05, 1.5, 9)
        fx1, fy1 = _P(1.05, -1.0, 9)
        d.rectangle((fx0, fy0, fx1, fy1), fill=(40, 70, 72))
        d.rectangle((fx0 + 40, fy0 + 60, fx1 - 40, fy1), fill=(24, 30, 32))
        self._gondola(d, -1, seed=3)
        self._gondola(d, 1, seed=8)
        # topo das gôndolas (caixas de estoque em cima)
        for lado in (-1, 1):
            z = 0.7
            while z < 8:
                _quad(d, 1.05 * lado, 1.0, 1.25, z, z + 0.4, (168, 120, 72), contorno=(90, 60, 34), w=2)
                z += 0.62
        # luminárias no teto (faixas transversais)
        self.tubos_corr = []
        for z in (0.9, 1.5, 2.4, 3.8, 6.0):
            a, b = _P(-0.55, 1.48, z), _P(0.55, 1.48, z)
            esp = max(3, int(F_PERSP / z * 0.05))
            d.rectangle((a[0], a[1] - esp, b[0], b[1] + esp), fill=FLUOR, outline=(120, 130, 126), width=2)
            self.tubos_corr.append(((a[0] + b[0]) / 2, a[1], min(1.0, 1.4 / z)))
        # alto-falante do teto
        ax, ay = _P(0.0, 1.5, 1.15)
        self.af_corr = (ax, ay + 40)
        d.ellipse((ax - 90, ay - 10, ax + 90, ay + 80), fill=(214, 218, 214), outline=CONTORNO, width=5)
        for k in range(6):
            d.arc((ax - 70 + k * 10, ay + 2 + k * 6, ax + 70 - k * 10, ay + 66 - k * 6), 0, 180, fill=(90, 96, 96), width=3)
        img = img.filter(ImageFilter.GaussianBlur(0.6))
        fontes = [(c[0], c[1] + 60, 700 * c[2], 420 * c[2], (255, 255, 240), 0.9 * c[2], 1.4) for c in self.tubos_corr]
        fontes.append((540, 1700, 900, 500, (200, 255, 230), 0.35, 1.6))
        img = _iluminar(img, _luz(fontes, (0.28, 0.36, 0.38)))
        # reflexo das luminárias no piso encerado
        refl = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(refl)
        for cx_, cy_, e in self.tubos_corr:
            ry = 2 * VPY - cy_
            dr.ellipse((cx_ - 220 * e, ry - 26 * e, cx_ + 220 * e, ry + 60 * e), fill=int(110 * e))
        img.paste((236, 250, 240), (0, 0), refl.filter(ImageFilter.GaussianBlur(14)))
        _tex(img, (0, 1160, W, H), 0.06, 11, 3, 3)
        d = ImageDraw.Draw(img)
        # fundo escurecendo (a loja está apagando de trás pra frente)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse((360, 640, 720, 1080), fill=150)
        img.paste(PETROLEO_ESC, (0, 0), m.filter(ImageFilter.GaussianBlur(60)))
        self.b_corredor = img
        self.placa_corr = None

    def plano_corredor(self, t, lt, beat, estado):
        img = self.b_corredor.copy()
        self._tubos(img, t, self.tubos_corr, apagados=(4,))
        d = ImageDraw.Draw(img)
        # placa pendurada balançando
        ang = math.sin(t * 1.3) * 4
        px, py = _P(0, 1.2, 2.2)
        d.line((px - 90, _P(0, 1.5, 2.2)[1], px - 90 + ang * 2, py - 30), fill=(60, 60, 60), width=3)
        d.line((px + 90, _P(0, 1.5, 2.2)[1], px + 90 + ang * 2, py - 30), fill=(60, 60, 60), width=3)
        _placa(img, px + ang * 2, py, ["CORREDOR 4", "ENLATADOS · MOLHOS"], 30, MOSTARDA, (20, 20, 20), ang=ang)
        # alto-falante pulsando quando fala
        ax, ay = self.af_corr
        if beat.get("voz") == "altofalante":
            _brilhar(img, self.g_led, MENTA, ax, ay, 0.7 + 0.3 * math.sin(t * 20))
        d.ellipse((ax + 70, ay - 30, ax + 82, ay - 18), fill=VERMELHO_LED if int(t * 2) % 2 else (90, 20, 20))
        # lata rolando no piso, vinda do fundo
        f = (lt * 0.16 + 0.15) % 1
        z = 8 - f * 6.5
        lx, ly = _P(0.25 - f * 0.2, -0.96, z)
        r = F_PERSP / z * 0.08
        rot = t * 9
        d.ellipse((lx - r, ly - r * 1.1, lx + r, ly + r * 0.3), fill=(190, 194, 200), outline=CONTORNO, width=2)
        d.arc((lx - r * 0.8, ly - r * 0.9, lx + r * 0.8, ly + r * 0.2), math.degrees(rot) % 360,
              (math.degrees(rot) + 140) % 360, fill=(196, 40, 40), width=max(2, int(r * 0.35)))
        return img

    # ================================================ ALTO-FALANTE (close do teto)
    def _prep_altofalante(self):
        img = Image.new("RGB", (W, H), (200, 206, 200))
        d = ImageDraw.Draw(img)
        for gx in range(-60, W + 60, 300):  # forro em placas, visto de baixo e inclinado
            d.line((gx, 0, gx + 140, H), fill=(140, 150, 146), width=6)
        for gy in range(0, H, 280):
            d.line((0, gy, W, gy + 60), fill=(140, 150, 146), width=6)
        _tex(img, (0, 0, W, H), 0.05, 21, 4, 4)
        # luminária ao lado
        d.rectangle((40, 170, 1040, 300), fill=(170, 176, 170), outline=CONTORNO, width=6)
        d.rectangle((70, 190, 1010, 280), fill=FLUOR)
        for k in range(8):
            d.line((70 + k * 120, 190, 70 + k * 120, 280), fill=(190, 200, 196), width=4)
        # sprinkler e detector de fumaça (incêndio)
        d.ellipse((860, 1120, 960, 1180), fill=(230, 230, 226), outline=CONTORNO, width=4)
        d.ellipse((890, 1136, 930, 1164), fill=(200, 60, 50))
        d.ellipse((110, 1100, 250, 1180), fill=(236, 236, 232), outline=CONTORNO, width=4)
        for k in range(5):
            d.line((140 + k * 20, 1120, 140 + k * 20, 1160), fill=(160, 160, 156), width=3)
        # alto-falante
        cx, cy, r = 540, 700, 290
        self.af = (cx, cy, r)
        d.ellipse((cx - r - 30, cy - r - 30, cx + r + 30, cy + r + 30), fill=(232, 234, 230), outline=CONTORNO, width=8)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(170, 174, 172), outline=(90, 96, 94), width=6)
        for yy in range(cy - r + 20, cy + r - 10, 26):
            for xx in range(cx - r + 20, cx + r - 10, 26):
                if (xx - cx) ** 2 + (yy - cy) ** 2 < (r - 22) ** 2:
                    d.ellipse((xx - 7, yy - 7, xx + 7, yy + 7), fill=(44, 50, 52))
        d.text((cx - 70, cy + r + 40), "SOM AMBIENTE", font=fonte("xb", 26), fill=(110, 116, 112))
        img = _iluminar(img, _luz([(540, 230, 900, 500, (255, 255, 240), 0.7, 1.4),
                                   (540, 760, 600, 600, (220, 255, 240), 0.25, 1.6)], (0.32, 0.4, 0.42)))
        self.b_altofalante = img

    def plano_altofalante(self, t, lt, beat, estado):
        img = self.b_altofalante.copy()
        d = ImageDraw.Draw(img)
        fala = beat.get("voz") == "altofalante"
        g = 0.5 + 0.05 * math.sin(t * 60)
        if (t % 3.1) < 0.15:
            g = 0.1
        _brilhar(img, self.g_tubo, FLUOR, 540, 240, g)
        cx, cy, r = self.af
        if fala:  # ondas de som e grade vibrando
            amp = 0.5 + 0.5 * abs(math.sin(t * 13)) * abs(math.sin(t * 4.7))
            for k in range(4):
                fr = ((t * 1.4 + k / 4) % 1)
                rr = r + 30 + fr * 260
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=_mix((200, 206, 200), MENTA, 1 - fr), width=int(10 * (1 - fr)) + 2)
            rr = r * (0.3 + 0.05 * amp)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(20, 24, 26), width=8)
            _brilhar(img, self.g_lamp, MENTA, cx, cy, 0.25 * amp)
        led = VERMELHO_LED if (fala or int(t * 2) % 2) else (80, 20, 20)
        d.ellipse((cx + r - 30, cy - r - 4, cx + r - 6, cy - r + 20), fill=led)
        # placa pendurada balançando
        ang = math.sin(t * 1.1) * 5
        d.line((330, 1060, 330 + ang * 3, 1190), fill=(70, 70, 70), width=4)
        d.line((750, 1070, 750 + ang * 3, 1190), fill=(70, 70, 70), width=4)
        _placa(img, 540 + ang * 3, 1250, ["ATENÇÃO", "A LOJA FECHA ÀS 22H"], 44, MAGENTA, (255, 255, 255), ang=ang)
        return img

    # ================================================ CARRINHO (POV com as mãos)
    def _prep_carrinho(self):
        fundo = self.b_corredor.resize((int(W * 1.25), int(H * 1.25)), Image.BILINEAR)
        fundo = fundo.crop((135, 120, 135 + W, 120 + H)).filter(ImageFilter.GaussianBlur(9))
        img = Image.blend(fundo, Image.new("RGB", (W, H), PETROLEO_ESC), 0.3)
        d = ImageDraw.Draw(img)
        # cesto de arame em perspectiva
        topo = [(150, 980), (930, 980), (1060, 1560), (20, 1560)]
        fundo_c = [(260, 1180), (820, 1180), (900, 1500), (180, 1500)]
        d.polygon(fundo_c, fill=(40, 46, 50))
        for k in range(15):  # arames
            f = k / 14
            a = (topo[0][0] + (topo[1][0] - topo[0][0]) * f, topo[0][1])
            b = (fundo_c[0][0] + (fundo_c[1][0] - fundo_c[0][0]) * f, fundo_c[0][1])
            d.line((a, b), fill=(170, 178, 182), width=4)
        # produtos
        d.rounded_rectangle((240, 1080, 560, 1330), radius=60, fill=(232, 196, 120), outline=CONTORNO, width=6)  # pão de forma
        d.rounded_rectangle((270, 1110, 530, 1300), radius=50, fill=(206, 150, 76))
        for k in range(5):
            d.line((290 + k * 50, 1120, 290 + k * 50, 1290), fill=(236, 210, 150), width=6)
        d.rectangle((240, 1180, 560, 1230), fill=(60, 110, 190))
        _texto_c(d, 400, 1184, "PÃO DE FORMA", fonte("black", 34), (255, 255, 255))
        d.polygon([(600, 980), (800, 980), (800, 1360), (600, 1360)], fill=(244, 244, 238), outline=CONTORNO)  # leite
        d.polygon([(600, 980), (700, 920), (800, 980)], fill=(226, 226, 220), outline=CONTORNO)
        d.rectangle((600, 1120, 800, 1220), fill=(40, 120, 200))
        _texto_c(d, 700, 1130, "LEITE", fonte("black", 44), (255, 255, 255))
        _texto_c(d, 700, 1180, "INTEGRAL 1L", fonte("xb", 24), (255, 255, 255))
        d.rounded_rectangle((560, 1300, 760, 1450), radius=14, fill=(238, 232, 214), outline=CONTORNO, width=5)  # pilha
        for k in range(2):
            d.rounded_rectangle((590 + k * 80, 1330, 650 + k * 80, 1430), radius=10, fill=(30, 30, 30))
            d.rectangle((590 + k * 80, 1330, 650 + k * 80, 1360), fill=MOSTARDA)
        _texto_c(d, 660, 1438, "PILHA AA", fonte("black", 20), (20, 20, 20))
        for k in range(15):  # arames por cima
            f = k / 14
            a = (topo[3][0] + (topo[2][0] - topo[3][0]) * f, topo[3][1])
            b = (fundo_c[3][0] + (fundo_c[2][0] - fundo_c[3][0]) * f, fundo_c[3][1])
            d.line((a, b), fill=(190, 196, 200), width=5)
        for k in range(4):
            y = 1300 + k * 70
            d.line((20 + k * 4, y + 200 - k * 10, 1060 - k * 4, y + 200 - k * 10), fill=(180, 186, 190), width=5)
        d.line((topo[3], topo[2]), fill=(200, 206, 210), width=10)
        # alça do carrinho
        d.rounded_rectangle((0, 1610, W, 1690), radius=36, fill=MOSTARDA, outline=CONTORNO, width=7)
        d.line((30, 1630, W - 30, 1630), fill=(255, 220, 120), width=6)
        self.b_carrinho = img

    def plano_carrinho(self, t, lt, beat, estado):
        img = self.b_carrinho.copy()
        self._tubos(img, t, [(540, 260, 1.0), (540, 520, 0.5)], apagados=(1,) if lt > 1.2 else ())
        d = ImageDraw.Draw(img)
        # aba da cadeirinha balançando e a etiqueta do preço do pão
        ang = math.sin(t * 2.1) * 0.08
        cx, cy = 540, 960
        pts = [(-300, 0), (300, 0), (300, -130), (-300, -130)]
        rot = [(cx + x * math.cos(ang) - y * math.sin(ang) * 0.3, cy + y * math.cos(ang)) for x, y in pts]
        d.polygon(rot, fill=MOSTARDA_ESC, outline=CONTORNO)
        for k in range(10):
            d.line((rot[0][0] + k * 60, rot[0][1], rot[3][0] + k * 60, rot[3][1]), fill=(120, 84, 12), width=4)
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        _maos_barra(img, t, 1640, tens + 0.3)
        return img

    # ================================================ ENTRADA (portas automáticas, carrinhos, grade)
    ENT_VIDRO = (40, 380, 800, 1300)

    def _prep_entrada(self):
        img = Image.new("RGB", (W, H), (120, 132, 128))
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.ENT_VIDRO
        # lá fora (céu e estacionamento)
        fora = Image.new("RGB", (x1 - x0, y1 - y0), (8, 18, 26))
        df = ImageDraw.Draw(fora)
        for k in range(12):
            df.rectangle((0, k * 40, x1 - x0, k * 40 + 40), fill=_mix((6, 14, 24), (20, 44, 54), k / 11))
        df.rectangle((0, 560, x1 - x0, y1 - y0), fill=(30, 36, 40))
        for k in range(6):
            df.line((80 + k * 170, 940, 200 + k * 140, 600), fill=(200, 200, 190), width=4)
        for px in (130, 600):  # postes
            df.rectangle((px - 6, 160, px + 6, 600), fill=(50, 56, 60))
            df.rectangle((px - 40, 150, px + 40, 170), fill=(70, 76, 80))
            df.ellipse((px - 30, 162, px + 30, 182), fill=(236, 255, 246))
        df.rounded_rectangle((300, 520, 520, 640), radius=30, fill=(110, 30, 40))  # carro
        df.polygon([(340, 520), (370, 460), (460, 460), (490, 520)], fill=(90, 26, 34))
        df.polygon([(355, 518), (378, 472), (452, 472), (476, 518)], fill=(40, 60, 70))
        for wx in (340, 480):
            df.ellipse((wx - 26, 610, wx + 26, 660), fill=(14, 14, 14))
        fora = _iluminar(fora.resize((W, H)), _luz([(180, 400, 300, 700, (220, 255, 240), 1.2, 1.3),
                                                    (820, 400, 300, 700, (220, 255, 240), 1.2, 1.3)],
                                                   (0.55, 0.6, 0.7))).resize((x1 - x0, y1 - y0))
        img.paste(fora, (x0, y0))
        self.fora_entrada = fora
        # caixilhos
        for xx in (x0, 230, 420, 610, x1):
            d.rectangle((xx - 10, y0, xx + 10, y1), fill=(60, 66, 70))
        d.rectangle((x0, y0 - 14, x1, y0 + 10), fill=(60, 66, 70))
        d.rectangle((0, 0, W, y0 - 14), fill=(150, 160, 154))
        d.rectangle((x1 + 10, y0 - 14, W, y1), fill=(196, 204, 198))  # coluna/parede da direita
        _tex(img, (x1 + 10, y0 - 14, W, y1), 0.05, 33, 3, 3)
        d = ImageDraw.Draw(img)
        # placa do horário sobre as portas
        d.rounded_rectangle((210, 210, 630, 320), radius=12, fill=PETROLEO, outline=CONTORNO, width=5)
        _texto_c(d, 420, 222, "HORÁRIO", fonte("xb", 30), MENTA)
        _texto_c(d, 420, 258, "7H ÀS 22H", fonte("black", 46), (255, 255, 255))
        # sensor da porta
        d.rounded_rectangle((380, 340, 460, 366), radius=8, fill=(40, 40, 44))
        # piso
        d.rectangle((0, y1, W, H), fill=PISO)
        for k in range(8):
            yy = y1 + 30 + k * k * 9
            d.line((0, yy, W, yy), fill=(150, 156, 144), width=3)
        d.rectangle((200, y1, 640, y1 + 120), fill=(50, 54, 50))  # capacho
        _texto_c(d, 420, y1 + 30, "BEM-VINDO", fonte("black", 44), (110, 116, 108))
        # quadro do funcionário do mês, na coluna da direita
        d.rectangle((830, 520, 1060, 900), fill=(120, 84, 40), outline=CONTORNO, width=6)
        d.rectangle((850, 540, 1040, 880), fill=(240, 236, 222))
        _texto_c(d, 945, 552, "FUNCIONÁRIO", fonte("black", 26), MAGENTA)
        _texto_c(d, 945, 582, "DO MÊS", fonte("black", 26), MAGENTA)
        d.rectangle((885, 620, 1005, 780), fill=(200, 200, 196))
        d.ellipse((915, 640, 975, 700), fill=(140, 140, 138))  # silhueta sem rosto
        d.rounded_rectangle((895, 700, 995, 790), radius=40, fill=(140, 140, 138))
        d.rectangle((885, 760, 1005, 780), fill=(200, 200, 196))
        _texto_c(d, 945, 800, "RUBENS", fonte("black", 36), (20, 20, 20))
        _texto_c(d, 945, 844, "CAIXA 06", fonte("xb", 22), (90, 90, 90))
        d.rectangle((860, 940, 1040, 1180), fill=(250, 250, 240), outline=CONTORNO, width=4)  # aviso de horário
        _texto_c(d, 950, 956, "AVISO", fonte("black", 30), (180, 20, 40))
        for k, s_ in enumerate(("Às 22h a grade", "fecha sozinha.", "Dirija-se", "ao caixa.")):
            _texto_c(d, 950, 1004 + k * 40, s_, fonte("xb", 26), (40, 40, 40))
        # fila de carrinhos encaixados (esquerda)
        for k in range(5):
            cx = 40 + k * 40
            cy = 1560 + k * 22
            s = 1 + k * 0.08
            d.polygon([(cx, cy - 300 * s), (cx + 260 * s, cy - 300 * s), (cx + 230 * s, cy - 90 * s), (cx + 20, cy - 90 * s)],
                      outline=(170, 178, 182), width=5)
            for j in range(6):
                d.line((cx + j * 44 * s, cy - 300 * s, cx + 20 + j * 36 * s, cy - 90 * s), fill=(150, 158, 162), width=3)
            d.rounded_rectangle((cx - 20, cy - 330 * s, cx + 30, cy - 300 * s), radius=10, fill=MOSTARDA, outline=CONTORNO, width=3)
            d.line((cx + 20, cy - 90 * s, cx + 30, cy + 40), fill=(150, 158, 162), width=6)
            d.ellipse((cx + 14, cy + 30, cx + 50, cy + 66), fill=(30, 30, 30))
        img = _iluminar(img, _luz([(420, 1500, 900, 600, (255, 255, 240), 0.45, 1.4),
                                   (945, 800, 260, 400, (255, 250, 230), 0.3, 1.5)], (0.62, 0.66, 0.66)))
        self.b_entrada = img

    def _grade_metal(self, img, caixa, f, t):
        """Grade de enrolar vazada (tubos e elos) descendo até a fração f, por fora do vidro."""
        if f <= 0.01:
            return
        x0, y0, x1, y1 = caixa
        yb = y0 + (y1 - y0) * f
        camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(camada)
        yy = yb
        k = 0
        while yy > y0:
            d.rectangle((x0, yy - 8, x1, yy), fill=(70, 76, 80, 255))
            for xx in range(int(x0) + (k % 2) * 45, int(x1), 90):
                d.rectangle((xx, yy - 56, xx + 8, yy - 8), fill=(56, 62, 66, 255))
            yy -= 56
            k += 1
        d.rectangle((x0, yb - 26, x1, yb), fill=(150, 156, 160, 255), outline=(40, 40, 40, 255))
        img.paste(camada, (0, 0), camada)

    def plano_entrada(self, t, lt, beat, estado):
        img = self.b_entrada.copy()
        x0, y0, x1, y1 = self.ENT_VIDRO
        g = self._grade(lt, estado)
        # portas automáticas: abrem e fecham de leve; travadas tremem
        if beat.get("grade") or estado.get("grade", 0) > 0.5:
            ab = max(0.0, 0.35 - lt * 0.5) + abs(math.sin(t * 17)) * 6 / 240 * (1 if lt < 1.6 else 0.2)
        else:
            ab = 0.12 + 0.08 * math.sin(t * 0.9)
        porta = self.fora_entrada.crop((230 - x0, 0, 610 - x0, y1 - y0))
        img.paste(porta, (230, y0))
        self._grade_metal(img, (x0, y0, x1, y1), g, t)
        d = ImageDraw.Draw(img)
        abre = int(ab * 190)
        for lado in (-1, 1):
            if lado < 0:
                bx0, bx1 = 230 - abre, 420 - abre
            else:
                bx0, bx1 = 420 + abre, 610 + abre
            camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
            dc = ImageDraw.Draw(camada)
            dc.rectangle((bx0, y0 + 10, bx1, y1), fill=(170, 220, 210, 40), outline=(70, 76, 80, 255), width=12)
            dc.line((bx0 + 40, y0 + 120, bx0 + 140, y0 + 20), fill=(255, 255, 255, 60), width=10)
            dc.rounded_rectangle((bx0 + 40, y0 + 470, bx1 - 40, y0 + 500), radius=12, fill=(230, 236, 236, 150))
            img.paste(camada, (0, 0), camada)
        # LED do sensor
        travada = beat.get("grade") or estado.get("grade", 0) > 0.5
        cor = VERMELHO_LED if travada else MENTA
        if int(t * 3) % 2 == 0:
            _brilhar(img, self.g_led, cor, 420, 353, 0.9)
        d.ellipse((410, 344, 430, 362), fill=cor)
        self._tubos(img, t, [(270, 40, 0.8), (810, 40, 0.8)])
        return img

    # ================================================ ESTACIONAMENTO (pelo vidro e pela grade)
    def _prep_estacionamento(self):
        img = Image.new("RGB", (W, H), (8, 18, 26))
        d = ImageDraw.Draw(img)
        for k in range(30):
            d.rectangle((0, k * 30, W, k * 30 + 30), fill=_mix((4, 10, 20), (24, 50, 60), k / 29))
        d.polygon([(0, 900), (W, 900), (W, H), (0, H)], fill=(34, 38, 42))
        _tex(img, (0, 900, W, H), 0.12, 41, 2, 2)
        d = ImageDraw.Draw(img)
        for k in range(-4, 9):  # vagas em perspectiva
            d.line((540 + k * 60, 900, 540 + k * 300, H), fill=(210, 210, 196), width=6)
        d.line((0, 1220, W, 1220), fill=(210, 210, 196), width=6)
        # casas e morro ao fundo, prédio com janela acesa
        for k, (x, w_, h_) in enumerate(((0, 220, 160), (220, 160, 110), (380, 260, 200), (640, 180, 130), (820, 260, 180))):
            d.rectangle((x, 900 - h_, x + w_, 900), fill=(14, 24, 30))
            for j in range(3):
                if (k + j) % 3 == 0:
                    d.rectangle((x + 30 + j * 60, 900 - h_ + 40, x + 60 + j * 60, 900 - h_ + 70), fill=(250, 220, 140))
        self.postes_est = [(180, 560), (900, 600)]
        for px, py in self.postes_est:
            d.rectangle((px - 10, py, px + 10, 1400), fill=(50, 56, 60))
            d.rectangle((px - 70, py - 16, px + 70, py + 10), fill=(70, 76, 80))
            d.ellipse((px - 50, py + 4, px + 50, py + 30), fill=(236, 255, 246))
        # o carro (o único)
        cx, cy = 560, 1340
        d.rounded_rectangle((cx - 230, cy - 90, cx + 230, cy + 80), radius=40, fill=(110, 30, 40), outline=CONTORNO, width=6)
        d.polygon([(cx - 160, cy - 90), (cx - 110, cy - 200), (cx + 110, cy - 200), (cx + 160, cy - 90)], fill=(90, 26, 34),
                  outline=CONTORNO)
        d.polygon([(cx - 140, cy - 96), (cx - 100, cy - 186), (cx + 100, cy - 186), (cx + 140, cy - 96)], fill=(30, 50, 60))
        for wx in (cx - 160, cx + 160):
            d.ellipse((wx - 50, cy + 30, wx + 50, cy + 120), fill=(14, 14, 14))
        d.rectangle((cx - 60, cy - 20, cx + 60, cy + 10), fill=(230, 230, 220))
        img = _iluminar(img, _luz([(180, 1100, 360, 700, (220, 255, 240), 1.1, 1.3),
                                   (900, 1150, 360, 700, (220, 255, 240), 1.1, 1.3)], (0.45, 0.5, 0.6)))
        # reflexo da loja no vidro (gôndolas mostarda) e a sua silhueta
        refl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(refl)
        for k in range(4):
            dr.rectangle((40 + k * 70, 300 + k * 40, 90 + k * 70, 1500 - k * 40), fill=MOSTARDA + (36,))
        dr.ellipse((690, 960, 900, 1190), fill=(0, 0, 0, 70))
        dr.rounded_rectangle((620, 1160, 980, 1700), radius=140, fill=(0, 0, 0, 70))
        img.paste(refl, (0, 0), refl.filter(ImageFilter.GaussianBlur(6)))
        self.b_estacionamento = img

    def plano_estacionamento(self, t, lt, beat, estado):
        img = self.b_estacionamento.copy()
        d = ImageDraw.Draw(img)
        for k, (px, py) in enumerate(self.postes_est):
            _brilhar(img, self.g_poste, (230, 255, 240), px, py + 90, 0.5 + 0.05 * math.sin(t * 40 + k))
            for j in range(2):  # mariposas
                a = t * (2.4 + j) + k * 3
                mx, my = px + math.sin(a) * 70, py + 40 + math.cos(a * 1.3) * 40
                asa = abs(math.sin(t * 38 + j)) * 10 + 2
                d.polygon([(mx, my), (mx - 14, my - asa), (mx - 16, my + 4)], fill=(80, 70, 60))
                d.polygon([(mx, my), (mx + 14, my - asa), (mx + 16, my + 4)], fill=(80, 70, 60))
        # sacola plástica voando pelo estacionamento
        sx = (t * 90) % (W + 300) - 150
        sy = 1500 + math.sin(t * 2.3) * 60
        d.polygon([(sx, sy), (sx + 50, sy - 30 + math.sin(t * 9) * 10), (sx + 90, sy + 10), (sx + 40, sy + 40)], fill=(226, 230, 224))
        # a Jaque indo embora (colete mostarda, cabelo preso em coque afro), sem olhar pra trás
        if estado.get("fiscal_fora") or beat.get("fiscal_fora"):
            f = min(1.0, lt / 3.0)
            nx = 330 + f * 140
            ny = 1240 - f * 40
            s = 1.0 - f * 0.2
            passo = math.sin(t * 7) * 12 * s
            d.line((nx - 10 * s, ny + 60 * s, nx - 18 * s + passo, ny + 150 * s), fill=(30, 30, 40), width=int(16 * s))
            d.line((nx + 10 * s, ny + 60 * s, nx + 18 * s - passo, ny + 150 * s), fill=(30, 30, 40), width=int(16 * s))
            d.rounded_rectangle((nx - 34 * s, ny - 60 * s, nx + 34 * s, ny + 70 * s), radius=int(16 * s), fill=MOSTARDA,
                                outline=CONTORNO, width=3)
            d.line((nx - 34 * s, ny + 10 * s, nx + 34 * s, ny + 10 * s), fill=(220, 226, 220), width=int(8 * s))
            d.ellipse((nx - 24 * s, ny - 110 * s, nx + 24 * s, ny - 58 * s), fill=PELE_J)
            d.ellipse((nx - 24 * s, ny - 112 * s, nx + 24 * s, ny - 84 * s), fill=CABELO_J)
            for k, (ox, oy) in enumerate(((-14, -128), (0, -136), (14, -128), (-6, -120), (8, -120))):  # coque afro
                d.ellipse((nx + (ox - 13) * s, ny + (oy - 13) * s, nx + (ox + 13) * s, ny + (oy + 13) * s), fill=CABELO_J)
        # a grade, por dentro do vidro
        self._grade_metal(img, (0, 0, W, 1660), 1.0 if estado.get("grade", 0) > 0.5 else 0.0, t)
        return img

    # ================================================ CAIXAS (os quatro, o 6 queimado)
    def _caixa(self, d, img, x, y, s, n, queimado=False):
        """Um caixa de frente: balcão, esteira, monitor, luminária numerada no poste."""
        cor = FULIGEM if queimado else (230, 232, 226)
        d.rectangle((x - 120 * s, y - 260 * s, x - 108 * s, y + 40 * s), fill=(80, 86, 90))  # poste
        d.rounded_rectangle((x - 170 * s, y - 360 * s, x - 60 * s, y - 250 * s), radius=int(14 * s),
                            fill=(30, 30, 30) if queimado else PETROLEO, outline=CONTORNO, width=4)
        _texto_c(d, x - 115 * s, y - 360 * s, str(n), fonte("black", int(90 * s)), (70, 64, 60) if queimado else MENTA)
        d.polygon([(x - 150 * s, y), (x + 150 * s, y), (x + 170 * s, y + 220 * s), (x - 170 * s, y + 220 * s)], fill=cor,
                  outline=CONTORNO)
        d.rectangle((x - 150 * s, y - 20 * s, x + 150 * s, y + 6 * s), fill=(20, 20, 22) if not queimado else (10, 8, 8))  # esteira
        d.rectangle((x + 40 * s, y - 130 * s, x + 140 * s, y - 50 * s), fill=(40, 44, 46), outline=CONTORNO, width=3)  # monitor
        d.rectangle((x + 50 * s, y - 120 * s, x + 130 * s, y - 60 * s), fill=(10, 10, 10) if queimado else (40, 90, 100))
        d.rectangle((x + 80 * s, y - 50 * s, x + 100 * s, y - 20 * s), fill=(60, 64, 66))
        if not queimado:  # sacolas penduradas
            for k in range(3):
                d.polygon([(x - 140 * s + k * 26 * s, y - 60 * s), (x - 116 * s + k * 26 * s, y - 60 * s),
                           (x - 110 * s + k * 26 * s, y - 4 * s), (x - 146 * s + k * 26 * s, y - 4 * s)], fill=(236, 238, 232))
        else:  # derretido, fita zebrada
            for k in range(6):
                d.line((x - 150 * s + k * 50 * s, y + 6 * s, x - 140 * s + k * 50 * s, y + 60 * s + (k % 2) * 30 * s),
                       fill=(10, 8, 8), width=int(14 * s))
            for k in range(8):
                cz = (240, 200, 30) if k % 2 == 0 else (20, 20, 20)
                d.polygon([(x - 190 * s + k * 50 * s, y - 70 * s), (x - 140 * s + k * 50 * s, y - 70 * s),
                           (x - 140 * s + k * 50 * s, y - 50 * s), (x - 190 * s + k * 50 * s, y - 50 * s)], fill=cz)

    def _prep_caixas(self):
        img = Image.new("RGB", (W, H), (60, 80, 82))
        d = ImageDraw.Draw(img)
        # vitrine da frente ao fundo (noite lá fora) e a grade
        d.rectangle((0, 380, W, 980), fill=(10, 20, 28))
        for xx in range(0, W, 180):
            d.rectangle((xx - 6, 380, xx + 6, 980), fill=(60, 66, 70))
        d.rectangle((0, 360, W, 390), fill=(60, 66, 70))
        d.rectangle((0, 0, W, 360), fill=(160, 170, 164))
        for k in range(3):
            d.rectangle((80 + k * 340, 120, 340 + k * 340, 150), fill=FLUOR)
        # faixa de ofertas
        d.rectangle((0, 300, W, 360), fill=MAGENTA)
        for k in range(4):
            _texto_c(d, 135 + k * 270, 306, "OFERTA", fonte("black", 40), (255, 255, 255))
        d.rectangle((0, 980, W, H), fill=PISO)
        for k in range(9):
            yy = 980 + 20 + k * k * 11
            d.line((0, yy, W, yy), fill=(150, 156, 144), width=3)
        self.caixa_xy = []
        for k, n in enumerate((4, 5, 6, 7)):
            x = 150 + k * 260
            self._caixa(d, img, x, 1180, 0.82, n, queimado=(n == 6))
            self.caixa_xy.append((x, 1180))
        # fuligem em volta do 3
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse((520, 700, 860, 1500), fill=170)
        img.paste(FULIGEM, (0, 0), m.filter(ImageFilter.GaussianBlur(50)))
        d = ImageDraw.Draw(img)
        _placa(img, 690, 1530, ["CAIXA 6", "FORA DE SERVIÇO"], 34, (250, 250, 240), (180, 20, 40))
        img = _iluminar(img, _luz([(200, 900, 500, 700, (255, 255, 240), 0.6, 1.4),
                                   (900, 900, 400, 700, (255, 255, 240), 0.4, 1.4)], (0.45, 0.5, 0.5)))
        self.b_caixas = img

    def plano_caixas(self, t, lt, beat, estado):
        img = self.b_caixas.copy()
        self._tubos(img, t, [(210, 135, 0.8), (550, 135, 0.8), (890, 135, 0.8)], apagados=(2,))
        d = ImageDraw.Draw(img)
        # esteira do caixa 1 ainda girando
        x, y = self.caixa_xy[0]
        for k in range(8):
            xx = x - 120 + ((k * 34 + t * 60) % 250)
            d.line((xx, y - 14, xx, y + 2), fill=(70, 70, 72), width=3)
        # luminária do caixa 6 acende sozinha (menta, piscando)
        x3, y3 = self.caixa_xy[2]
        lx, ly = x3 - 115 * 0.82, y3 - 305 * 0.82
        if estado.get("caixa6_luz") or beat.get("caixa6_luz") or (lt > 1.0 and int(t * 4) % 5 == 0):
            _brilhar(img, self.g_lamp, MENTA, lx, ly, 0.9 if estado.get("caixa6_luz") else 0.4)
            _texto_c(d, lx, ly - 55, "6", fonte("black", 74), MENTA)
        # sacolas balançando no caixa 4
        x4, y4 = self.caixa_xy[3]
        for k in range(3):
            sw = math.sin(t * 1.6 + k) * 6
            d.polygon([(x4 - 114 + k * 21, y4 - 49), (x4 - 95 + k * 21, y4 - 49), (x4 - 90 + k * 21 + sw, y4 + 4),
                       (x4 - 120 + k * 21 + sw, y4 + 4)], fill=(240, 242, 236), outline=(150, 150, 150))
        return img

    # ================================================ CAIXA 3 (close do queimado)
    def _prep_caixa6(self):
        img = Image.new("RGB", (W, H), (44, 50, 50))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 760), fill=(70, 84, 84))
        # poste com a luminária numerada
        d.rectangle((140, 230, 170, 1100), fill=(50, 50, 50))
        d.rounded_rectangle((60, 60, 260, 260), radius=20, fill=(24, 22, 20), outline=CONTORNO, width=6)
        self.lum6 = (160, 160)
        # balcão
        d.polygon([(0, 1000), (W, 960), (W, H), (0, H)], fill=(60, 54, 50))
        d.polygon([(0, 1000), (W, 960), (W, 1080), (0, 1120)], fill=(30, 26, 24))
        # esteira derretida
        d.polygon([(0, 1030), (700, 1006), (700, 1080), (0, 1110)], fill=(14, 12, 12))
        for k in range(9):
            xx = 40 + k * 76
            d.polygon([(xx, 1100), (xx + 40, 1094), (xx + 30, 1180 + (k % 3) * 40), (xx + 10, 1190 + (k % 2) * 50)], fill=(14, 12, 12))
        # leitor de código (vidro rachado)
        d.rectangle((300, 1110, 620, 1260), fill=(30, 30, 30), outline=CONTORNO, width=6)
        d.rectangle((330, 1130, 590, 1240), fill=(80, 30, 30))
        for a, b in (((360, 1140), (520, 1230)), ((450, 1135), (400, 1238)), ((460, 1185), (580, 1150))):
            d.line((a, b), fill=(200, 200, 200), width=3)
        # monitor rachado e teclado derretido
        d.rectangle((700, 520, 1020, 800), fill=(30, 30, 30), outline=CONTORNO, width=8)
        d.rectangle((720, 540, 1000, 780), fill=(6, 8, 8))
        d.line((760, 560, 880, 700, 980, 620), fill=(120, 130, 130), width=3)
        d.rectangle((840, 800, 880, 960), fill=(40, 40, 40))
        d.polygon([(620, 1160), (960, 1130), (990, 1260), (640, 1290)], fill=(34, 32, 30), outline=CONTORNO)
        for j in range(3):
            for k in range(6):
                d.rounded_rectangle((650 + k * 52 + j * 6, 1170 + j * 34, 690 + k * 52 + j * 6, 1196 + j * 34), radius=6,
                                    fill=(56, 52, 48))
        # impressora de cupom
        d.rounded_rectangle((740, 980, 1000, 1100), radius=16, fill=(40, 38, 36), outline=CONTORNO, width=6)
        d.rectangle((770, 990, 970, 1004), fill=(10, 10, 10))
        self.boca_impressora = (870, 996)
        # fuligem subindo pela parede
        m = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(m)
        for k in range(7):
            dm.polygon([(80 + k * 140, 1000), (150 + k * 140, 200 + (k % 3) * 120), (220 + k * 140, 1000)], fill=200)
        img.paste(FULIGEM, (0, 0), m.filter(ImageFilter.GaussianBlur(40)))
        _tex(img, (0, 0, W, H), 0.12, 61, 3, 3)
        d = ImageDraw.Draw(img)
        # placa da série colada com fita
        d.rectangle((300, 360, 660, 560), fill=(250, 248, 236), outline=CONTORNO, width=5)
        _texto_c(d, 480, 380, "CAIXA 6", fonte("black", 60), (180, 20, 40))
        _texto_c(d, 480, 450, "FORA DE SERVIÇO", fonte("black", 34), (20, 20, 20))
        _texto_c(d, 480, 500, "desde 22/12/2009", fonte("xb", 28), (90, 90, 90))
        for xx in (300, 620):
            d.polygon([(xx - 10, 350), (xx + 50, 340), (xx + 54, 370), (xx - 6, 380)], fill=(220, 210, 170))
        img = _iluminar(img, _luz([(540, 700, 800, 700, (255, 255, 240), 0.45, 1.3)], (0.5, 0.56, 0.56)))
        self.b_caixa6 = img
        self.fita = Image.new("RGBA", (1500, 70), (0, 0, 0, 0))
        df = ImageDraw.Draw(self.fita)
        for k in range(0, 1500, 70):
            df.polygon([(k, 0), (k + 35, 0), (k + 70, 70), (k + 35, 70)], fill=(240, 200, 30, 255))
            df.polygon([(k + 35, 0), (k + 70, 0), (k + 105, 70), (k + 70, 70)], fill=(20, 20, 20, 255))
        _texto_c(df, 750, 14, "NÃO UTILIZAR   ·   NÃO UTILIZAR", fonte("black", 36), (180, 20, 40, 255))

    def plano_caixa6(self, t, lt, beat, estado):
        img = self.b_caixa6.copy()
        d = ImageDraw.Draw(img)
        lx, ly = self.lum6
        aceso = estado.get("caixa6_luz") or beat.get("caixa6_luz")
        piscar = 1.0 if (math.sin(t * 13) > -0.3 or not aceso) else 0.2
        if aceso:
            _brilhar(img, self.g_lamp, MENTA, lx, ly, 0.9 * piscar)
        _texto_c(d, lx, ly - 80, "6", fonte("black", 150), MENTA if aceso and piscar > 0.5 else (60, 54, 50))
        # cupom saindo da impressora
        bx, by = self.boca_impressora
        if estado.get("imprimindo"):
            estado["cupom_mm"] = max(estado.get("cupom_mm", 0.0), min(560.0, lt * 220))
        comp = estado.get("cupom_mm", 0.0)
        if comp > 2:
            balanco = math.sin(t * 2.4) * 10
            pts = [(bx - 90, by), (bx + 90, by), (bx + 90 + balanco, by - comp), (bx - 90 + balanco, by - comp)]
            d.polygon(pts, fill=PAPEL, outline=(140, 136, 120))
            for k in range(int(comp // 34)):
                yy = by - 20 - k * 34
                w_ = 120 if k % 3 else 70
                d.line((bx - 70 + balanco * (k * 34 / comp), yy, bx - 70 + w_ + balanco * (k * 34 / comp), yy), fill=(60, 60, 60), width=5)
            _brilhar(img, self.g_led, VERMELHO_LED, bx + 110, by + 40, 0.8 if int(t * 6) % 2 else 0.3)
        # fumacinha fria subindo do teclado
        for k in range(3):
            f = (t * 0.25 + k / 3) % 1
            sx = 760 + k * 80 + math.sin(t + k) * 20
            sy = 1150 - f * 400
            r = 30 + f * 80
            m = Image.new("L", (int(r * 2), int(r * 2)), 0)
            ImageDraw.Draw(m).ellipse((0, 0, r * 2, r * 2), fill=int(60 * (1 - f)))
            img.paste((150, 156, 156), (int(sx - r), int(sy - r)), m.filter(ImageFilter.GaussianBlur(8)))
        # fita zebrada balançando
        fita = self.fita.rotate(-14 + math.sin(t * 1.7) * 1.5, resample=Image.BICUBIC, expand=True)
        img.paste(fita, (-160, 760), fita)
        return img

    # ================================================ CUPOM (tela da série, POV)
    CUPOM = (250, 300, 830, 1500)

    def _prep_cupom(self):
        fundo = self.b_caixa6.filter(ImageFilter.GaussianBlur(10))
        img = Image.blend(fundo, Image.new("RGB", (W, H), PETROLEO_ESC), 0.45)
        x0, y0, x1, y1 = self.CUPOM
        papel = Image.new("RGB", (x1 - x0, y1 - y0), PAPEL)
        dp = ImageDraw.Draw(papel)
        f, fb, fg = fonte("xb", 30), fonte("black", 32), fonte("black", 46)
        linhas = [("c", "SUPERMERCADO CENTRAL", fb), ("c", "CUPOM · CAIXA 06", f), ("l", "-" * 34, f),
                  ("l", "23/12/2026      22:00", fb), ("l", "OPERADOR: 06 RUBENS", fb), ("l", "-" * 34, f),
                  ("l", "PAO DE FORMA      7,49", f), ("l", "LEITE INTEGRAL 1L 5,99", f), ("l", "PILHA AA C/2      5,42", f),
                  ("l", "-" * 34, f), ("l", "TOTAL      R$ 18,90", fg), ("l", "-" * 34, f),
                  ("l", "PAGAMENTO:", f), ("l", "PENDENTE", fg), ("l", "TURNO: NOITE", fb),
                  ("c", "OBRIGADO E VOLTE SEMPRE", f)]
        y = 34
        self.cupom_marcas = {}
        for al, s, fn in linhas:
            if s in ("23/12/2026      22:00", "PENDENTE", "OPERADOR: 06 RUBENS"):
                self.cupom_marcas[s] = y
            if al == "c":
                _texto_c(dp, (x1 - x0) / 2, y, s, fn, (30, 30, 34))
            else:
                dp.text((34, y), s, font=fn, fill=(30, 30, 34))
            y += int(fn.size * 1.42)
        # o nome destacado de caneta? não: de impressão térmica falhando (faixas claras)
        y += 20
        for k in range(60):  # código de barras
            if (k * 7) % 5 < 3:
                dp.rectangle((60 + k * 7.5, y, 60 + k * 7.5 + (5 if k % 3 else 2), y + 90), fill=(30, 30, 34))
        _texto_c(dp, (x1 - x0) / 2, y + 100, "0006 0006 2312 2200", f, (30, 30, 34))
        _tex(papel, (0, 0, papel.width, papel.height), 0.03, 71, 2, 2)
        self.papel = papel
        # borda serrilhada de cima
        self.b_cupom = img

    def plano_cupom(self, t, lt, beat, estado):
        img = self.b_cupom.copy()
        x0, y0, x1, y1 = self.CUPOM
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        dx = math.sin(t * 27) * 3 * tens + math.sin(t * 1.1) * 4
        dy = math.sin(t * 1.4) * 6
        _brilhar(img, self.g_lamp, MENTA, 170, 160, 0.6 + 0.3 * math.sin(t * 9))
        sombra = Image.new("L", (x1 - x0 + 60, y1 - y0 + 60), 0)
        ImageDraw.Draw(sombra).rectangle((30, 30, x1 - x0 + 30, y1 - y0 + 30), fill=140)
        img.paste((0, 0, 0), (int(x0 + dx + 10), int(y0 + dy + 20)), sombra.filter(ImageFilter.GaussianBlur(14)))
        img.paste(self.papel, (int(x0 + dx), int(y0 + dy)))
        d = ImageDraw.Draw(img)
        for k in range(0, x1 - x0, 24):  # serrilhado do corte
            d.polygon([(x0 + dx + k, y0 + dy), (x0 + dx + k + 12, y0 + dy - 12), (x0 + dx + k + 24, y0 + dy)], fill=PAPEL)
        # a hora (um minuto no futuro) e o PENDENTE piscam, como impressão ainda quente
        if int(t * 2.5) % 2 == 0 and lt > 0.8:
            for k, (txt, larg, alt) in enumerate((("23/12/2026      22:00", 540, 44), ("PENDENTE", 300, 62))):
                yy = y0 + dy + self.cupom_marcas[txt]
                if k == 0 or lt > 1.6:
                    d.rectangle((x0 + dx + 24, yy - 4, x0 + dx + 24 + larg, yy + alt), outline=MAGENTA, width=5)
        if beat.get("operador") and lt > 0.6:
            # a linha do operador se apaga e se reescreve com o nome de quem está lendo o cupom
            yy = int(y0 + dy + self.cupom_marcas["OPERADOR: 06 RUBENS"])
            xx = int(x0 + dx + 34)
            d.rectangle((xx - 6, yy - 4, xx + 560, yy + 50), fill=PAPEL)
            n = int(len("OPERADOR: 06 LUCAS") * _ease((lt - 0.6) / 0.8))
            d.text((xx, yy), "OPERADOR: 06 LUCAS"[:n], font=fonte("black", 32), fill=(30, 30, 34))
            if n >= 18 and int(t * 4) % 2 == 0:
                d.rectangle((xx - 8, yy - 6, xx + 560, yy + 52), outline=MAGENTA, width=5)
        _maos_papel(img, t, (x0 + dx, y0 + dy, x1 + dx, y1 + dy), tens + 0.3)
        return img

    # ================================================ FISCAL (Jaque, close)
    def _prep_fiscal(self):
        fundo = self.b_caixas.resize((int(W * 1.5), int(H * 1.5)), Image.BILINEAR).crop((300, 500, 300 + W, 500 + H))
        self.b_fiscal = Image.blend(fundo.filter(ImageFilter.GaussianBlur(12)), Image.new("RGB", (W, H), PETROLEO_ESC), 0.35)

    def _jaque(self, img, cx, cy, s, t, beat, olhar=(0.0, 0.0)):
        """Jaque, fiscal de caixa (uns 35 anos): cachos pretos presos num coque afro alto com elástico magenta,
        argolas, colete mostarda por cima da camisa branca, rádio no ombro. O crachá tem foto, mas sem matrícula."""
        d = ImageDraw.Draw(img)
        lw = max(3, int(6 * s))
        balanca = math.sin(t * 1.9) * 4 * s
        # coque afro atrás da cabeça (cachos em bolinhas)
        for k, (ox, oy, r) in enumerate(((-70, -190, 62), (0, -220, 70), (70, -190, 62), (-40, -250, 52), (40, -250, 52),
                                         (0, -150, 66))):
            d.ellipse((cx + ox * s - r * s + balanca, cy + oy * s - r * s, cx + ox * s + r * s + balanca, cy + oy * s + r * s),
                      fill=CABELO_J, outline=CONTORNO, width=lw)
        fala = beat.get("voz") == "fiscal"
        personagem(img, cx, cy, s, t, pele=PELE_J, cabelo=CABELO_J, roupa=MOSTARDA, falando=fala,
                   olhar=olhar, expressao=beat.get("expressao", "medo"))
        d = ImageDraw.Draw(img)
        # elástico magenta na base do coque e cachinhos soltos na testa
        d.rounded_rectangle((cx - 64 * s, cy - 172 * s, cx + 64 * s, cy - 146 * s), radius=int(12 * s), fill=MAGENTA,
                            outline=CONTORNO, width=max(2, int(4 * s)))
        for k in range(5):
            x = cx - 90 * s + k * 42 * s
            d.arc((x, cy - 140 * s, x + 40 * s, cy - 96 * s), 0, 300, fill=CABELO_J, width=max(3, int(9 * s)))
        # argolas
        for lado in (-1, 1):
            ax = cx + lado * 118 * s
            d.ellipse((ax - 22 * s, cy + 30 * s, ax + 22 * s, cy + 80 * s), outline=(236, 196, 80), width=max(3, int(6 * s)))
        # gola da camisa branca por baixo do colete, faixa refletiva
        d.polygon([(cx - 60 * s, cy + 150 * s), (cx, cy + 260 * s), (cx + 60 * s, cy + 150 * s), (cx + 30 * s, cy + 140 * s),
                   (cx, cy + 200 * s), (cx - 30 * s, cy + 140 * s)], fill=(240, 240, 236))
        d.rectangle((cx - 226 * s, cy + 400 * s, cx + 226 * s, cy + 440 * s), fill=(214, 220, 214))
        # crachá (foto, nome, e a matrícula em branco)
        bx, by = cx + 60 * s, cy + 250 * s
        d.rounded_rectangle((bx, by, bx + 130 * s, by + 86 * s), radius=int(8 * s), fill=(244, 244, 236), outline=CONTORNO,
                            width=max(2, int(4 * s)))
        d.rectangle((bx + 8 * s, by + 8 * s, bx + 40 * s, by + 50 * s), fill=PELE_J)
        d.ellipse((bx + 10 * s, by + 2 * s, bx + 38 * s, by + 22 * s), fill=CABELO_J)
        d.text((bx + 46 * s, by + 10 * s), "JAQUE", font=fonte("black", max(10, int(22 * s))), fill=(20, 20, 20))
        d.text((bx + 46 * s, by + 44 * s), "MAT: ____", font=fonte("xb", max(9, int(14 * s))), fill=(150, 30, 60))
        # rádio comunicador no ombro, com LED
        rx, ry = cx - 190 * s, cy + 200 * s
        d.rounded_rectangle((rx, ry, rx + 70 * s, ry + 130 * s), radius=int(10 * s), fill=(30, 30, 32), outline=CONTORNO, width=3)
        d.line((rx + 50 * s, ry, rx + 50 * s, ry - 70 * s), fill=(30, 30, 32), width=int(12 * s))
        for k in range(4):
            d.line((rx + 12 * s, ry + 30 * s + k * 14 * s, rx + 58 * s, ry + 30 * s + k * 14 * s), fill=(70, 70, 74), width=3)
        if int(t * 2) % 2 == 0:
            d.ellipse((rx + 10 * s, ry + 8 * s, rx + 24 * s, ry + 22 * s), fill=(120, 255, 140))
        # caneta presa no bolso do colete
        d.rectangle((cx - 120 * s, cy + 300 * s, cx - 108 * s, cy + 370 * s), fill=MAGENTA, outline=CONTORNO, width=2)

    def plano_fiscal(self, t, lt, beat, estado):
        img = self.b_fiscal.copy()
        self._tubos(img, t, [(300, 120, 0.9), (800, 120, 0.9)])
        _brilhar(img, self.g_lamp, MENTA, 900, 520, 0.35 if estado.get("caixa6_luz") else 0.12)
        olhar = (0.8, -0.2) if beat.get("expressao") != "raiva" else (0.0, 0.0)
        self._jaque(img, 520, 900, 1.6, t, beat, olhar=olhar)
        return img

    # ================================================ OMBRO (por cima do ombro da fiscal, o caixa 6 no fundo)
    def _prep_ombro(self):
        fundo = self.b_caixas.resize((int(W * 1.35), int(H * 1.35)), Image.BILINEAR).crop((230, 300, 230 + W, 300 + H))
        self.b_ombro = fundo.filter(ImageFilter.GaussianBlur(1.5))

    def plano_ombro(self, t, lt, beat, estado):
        img = self.b_ombro.copy()
        d = ImageDraw.Draw(img)
        # luminária do caixa 6 piscando lá no fundo
        lx, ly = (150 + 2 * 260 - 94) * 1.35 - 230, (1180 - 250) * 1.35 - 300
        if estado.get("caixa6_luz") or int(t * 3) % 4 == 0:
            _brilhar(img, self.g_lamp, MENTA, lx, ly, 0.7)
        # nuca e ombro da Jaque em primeiro plano (contraluz)
        vira = math.sin(t * 0.7) * 10
        cor = _tom(MOSTARDA, 0.55)
        d.rounded_rectangle((-200, 1260, 640, 2200), radius=260, fill=cor, outline=CONTORNO, width=10)
        d.rectangle((-200, 1560, 640, 1610), fill=(120, 124, 120))
        d.rounded_rectangle((120 + vira, 1150, 330 + vira, 1330), radius=60, fill=_tom(PELE_J, 0.8), outline=CONTORNO, width=8)  # pescoço
        d.ellipse((40 + vira, 760, 420 + vira, 1240), fill=CABELO_J, outline=CONTORNO, width=10)  # cabeça (cachos)
        for k, (ox, oy, r) in enumerate(((150, 640, 90), (250, 600, 100), (340, 660, 84), (200, 540, 80), (300, 520, 74))):
            d.ellipse((ox + vira - r, oy - r, ox + vira + r, oy + r), fill=CABELO_J, outline=CONTORNO, width=8)  # coque afro
        d.rounded_rectangle((140 + vira, 700, 360 + vira, 740), radius=16, fill=MAGENTA, outline=CONTORNO, width=6)
        for k in range(7):
            cx_, cy_ = 90 + vira + (k % 4) * 80, 820 + (k // 4) * 160 + (k % 2) * 40
            d.arc((cx_, cy_, cx_ + 60, cy_ + 60), 30, 300, fill=(70, 52, 46), width=6)
        d.ellipse((380 + vira, 980, 430 + vira, 1060), fill=PELE_J, outline=CONTORNO, width=6)  # orelha
        d.ellipse((390 + vira, 1050, 430 + vira, 1110), outline=(236, 196, 80), width=6)  # argola
        # rádio no ombro
        d.rounded_rectangle((440, 1300, 530, 1460), radius=12, fill=(30, 30, 32), outline=CONTORNO, width=5)
        d.line((500, 1300, 500, 1210), fill=(30, 30, 32), width=14)
        if int(t * 2) % 2 == 0:
            d.ellipse((452, 1312, 470, 1330), fill=(120, 255, 140))
        return img

    # ================================================ FREEZER (congelados, névoa)
    def _prep_freezer(self):
        img = Image.new("RGB", (W, H), (20, 44, 50))
        d = ImageDraw.Draw(img)
        d.polygon([_P(-1.05, 1.5, 0.5), _P(1.05, 1.5, 0.5), _P(1.05, 1.5, 9), _P(-1.05, 1.5, 9)], fill=(110, 124, 124))
        d.polygon([_P(-1.05, -1.0, 0.5), _P(1.05, -1.0, 0.5), _P(1.05, -1.0, 9), _P(-1.05, -1.0, 9)], fill=(150, 162, 158))
        # portas de vidro dos freezers (direita), com luz menta e produtos
        self.portas_fz = []
        z = 0.62
        cores = [(220, 60, 60), (240, 200, 70), (90, 160, 220), (240, 240, 236), (120, 200, 120), (240, 140, 60)]
        k = 0
        while z < 8.5:
            dz = 0.55 + z * 0.12
            _quad(d, 1.05, -1.0, 1.2, z, z + dz, (40, 60, 64), contorno=(150, 160, 160), w=max(2, int(12 / z)))
            _quad(d, 1.03, -0.9, 1.1, z + dz * 0.05, z + dz * 0.95, (170, 240, 220))
            for j, yb in enumerate((-0.82, -0.36, 0.1, 0.56)):
                _quad(d, 1.02, yb, yb + 0.3, z + dz * 0.1, z + dz * 0.9, cores[(k + j) % len(cores)])
                _quad(d, 1.02, yb - 0.04, yb, z + dz * 0.05, z + dz * 0.95, (200, 210, 210))
            pa, pb = _P(1.0, 0.2, z + dz * 0.12), _P(1.0, -0.2, z + dz * 0.12)  # puxador
            d.line((pa, pb), fill=(230, 234, 234), width=max(3, int(16 / z)))
            self.portas_fz.append((z, dz))
            z += dz
            k += 1
        # ilha de sorvete (esquerda)
        _quad(d, -1.05, -1.0, -0.2, 0.6, 8.5, (220, 226, 224), contorno=(120, 130, 130), w=2)
        _quad(d, -1.04, -0.6, -0.25, 0.6, 8.5, MAGENTA)
        d.polygon([_P(-1.05, -0.2, 0.6), _P(-0.45, -0.2, 0.6), _P(-0.45, -0.2, 8.5), _P(-1.05, -0.2, 8.5)], fill=(150, 220, 210))
        for zz in (0.9, 1.5, 2.4, 3.6, 5.4):
            d.line((_P(-1.05, -0.2, zz), _P(-0.45, -0.2, zz)), fill=(200, 210, 210), width=max(2, int(10 / zz)))
        # placa pendurada
        for z_, (_, cy) in ((1.6, _P(0, 1.1, 1.6)),):
            px, py = _P(0, 1.1, z_)
        self.placa_fz = (px, py)
        fx0, fy0 = _P(-1.05, 1.5, 9)
        fx1, fy1 = _P(1.05, -1.0, 9)
        d.rectangle((fx0, fy0, fx1, fy1), fill=(10, 24, 28))
        img = _iluminar(img, _luz([(900, 900, 500, 1000, MENTA, 1.0, 1.2), (200, 1300, 500, 500, (200, 255, 240), 0.5, 1.5)],
                                  (0.42, 0.5, 0.52)))
        _tex(img, (0, 1150, W, H), 0.05, 81, 3, 3)
        self.b_freezer = img

    def plano_freezer(self, t, lt, beat, estado):
        img = self.b_freezer.copy()
        # uma porta tremendo de frio (luz piscando)
        z, dz = self.portas_fz[2]
        x_, y_ = _P(1.05, 0.0, z + dz / 2)
        _brilhar(img, self.g_menta, MENTA, x_, y_, 0.35 + 0.25 * (math.sin(t * 13) > 0.4))
        d = ImageDraw.Draw(img)
        # gotas escorrendo no vidro da porta mais perto
        z0, dz0 = self.portas_fz[0]
        for k in range(5):
            f = (t * (0.08 + k * 0.02) + k * 0.3) % 1
            gx, gy = _P(1.03, 1.0 - f * 1.8, z0 + dz0 * (0.2 + k * 0.15))
            d.line((gx, gy - 30, gx, gy), fill=(220, 255, 246), width=3)
            d.ellipse((gx - 5, gy - 4, gx + 5, gy + 8), fill=(230, 255, 250))
        # placa pendurada balançando
        ang = math.sin(t * 1.2) * 4
        px, py = self.placa_fz
        d.line((px - 100, 0, px - 100 + ang * 2, py - 40), fill=(70, 70, 70), width=3)
        d.line((px + 100, 0, px + 100 + ang * 2, py - 40), fill=(70, 70, 70), width=3)
        _placa(img, px + ang * 2, py, ["CONGELADOS", "FECHE A PORTA"], 36, MENTA, (10, 30, 30), ang=ang)
        # névoa rasteira saindo dos freezers
        e = 6
        neb = Image.new("L", (W // e, H // e), 0)
        dn = ImageDraw.Draw(neb)
        for k in range(9):
            x = W - ((t * (22 + k * 6) + k * 230) % 1600) + 200
            y = 1260 + k * 70
            dn.ellipse((x / e - 60, y / e, (x + 560) / e, (y + 90 + k * 12) / e), fill=70 + k * 8)
        neb = neb.filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR)
        img.paste((210, 246, 236), (0, 0), neb)
        return img

    # ================================================ AÇOUGUE (balança, balcão, vaivém)
    def _prep_acougue(self):
        img = Image.new("RGB", (W, H), (226, 232, 228))
        d = ImageDraw.Draw(img)
        for xx in range(0, W, 90):  # azulejo branco
            d.line((xx, 0, xx, 1060), fill=(186, 196, 192), width=3)
        for yy in range(0, 1060, 90):
            d.line((0, yy, W, yy), fill=(186, 196, 192), width=3)
        d.rectangle((0, 300, W, 360), fill=MAGENTA)
        # porta vaivém (fundo direita), moldura
        d.rectangle((690, 420, 1040, 1060), fill=(30, 36, 38), outline=CONTORNO, width=8)
        d.rectangle((690, 360, 1040, 420), fill=(240, 240, 232), outline=CONTORNO, width=4)
        _texto_c(d, 865, 372, "SOMENTE FUNCIONÁRIOS", fonte("black", 26), (180, 20, 40))
        # varal de linguiças
        d.line((60, 470, 620, 470), fill=(120, 124, 126), width=8)
        for k in range(7):
            x = 90 + k * 76
            d.line((x, 470, x, 500), fill=(120, 124, 126), width=4)
            d.rounded_rectangle((x - 16, 500, x + 16, 660 + (k % 2) * 30), radius=16, fill=(150, 60, 50), outline=CONTORNO, width=3)
        # placa do açougue
        d.rounded_rectangle((60, 120, 640, 270), radius=16, fill=(150, 30, 40), outline=CONTORNO, width=6)
        _texto_c(d, 350, 132, "AÇOUGUE", fonte("black", 80), (255, 255, 255))
        _texto_c(d, 350, 222, "CORTES DO DIA", fonte("xb", 32), (255, 220, 220))
        # balcão refrigerado
        d.rectangle((0, 1060, W, 1600), fill=(230, 232, 228), outline=CONTORNO, width=6)
        d.polygon([(0, 1060), (W, 1060), (W, 1180), (0, 1240)], fill=(170, 226, 220))
        for k in range(6):  # bandejas embaladas
            x = 40 + k * 170
            d.rounded_rectangle((x, 1260, x + 150, 1380), radius=12, fill=(250, 250, 250), outline=(140, 140, 140), width=3)
            d.rounded_rectangle((x + 14, 1272, x + 136, 1366), radius=24, fill=(196, 84, 90) if k % 2 else (210, 120, 110))
            d.line((x + 20, 1290, x + 60, 1280), fill=(255, 255, 255), width=5)
            d.rectangle((x + 40, 1392, x + 110, 1430), fill=MAGENTA)
        d.rectangle((0, 1460, W, 1600), fill=(196, 200, 196))
        d.rectangle((0, 1600, W, H), fill=PISO)
        # balança em cima do balcão
        d.rounded_rectangle((120, 880, 520, 1070), radius=20, fill=(220, 222, 218), outline=CONTORNO, width=6)
        d.rectangle((140, 860, 500, 890), fill=(190, 194, 196), outline=CONTORNO, width=4)
        d.rounded_rectangle((180, 920, 460, 1000), radius=8, fill=(20, 10, 10))
        self.visor = (180, 920, 460, 1000)
        _texto_c(d, 320, 1010, "BALANÇA · KG", fonte("xb", 24), (90, 90, 90))
        img = _iluminar(img, _luz([(540, 200, 900, 500, (255, 255, 240), 0.5, 1.3), (540, 1200, 700, 300, (200, 255, 240), 0.35, 1.6)],
                                  (0.55, 0.6, 0.6)))
        self.b_acougue = img

    def plano_acougue(self, t, lt, beat, estado):
        img = self.b_acougue.copy()
        d = ImageDraw.Draw(img)
        # porta vaivém balançando (alguém acabou de passar)
        ang = math.sin(t * 3.2) * math.exp(-((t % 6.0)) * 0.6) * 0.9
        for lado in (-1, 1):
            cxp = 865 + lado * 88
            larg = 170 * abs(math.cos(ang)) + 10
            x0 = cxp - larg / 2
            d.rectangle((x0, 430, x0 + larg, 1050), fill=(170, 176, 178), outline=CONTORNO, width=5)
            d.ellipse((cxp - 40 * abs(math.cos(ang)), 520, cxp + 40 * abs(math.cos(ang)), 600), fill=(20, 30, 34), outline=CONTORNO, width=4)
        # visor da balança
        x0, y0, x1, y1 = self.visor
        val = "0,000" if int(t * 3) % 7 else "0,03_"
        _texto_c(d, (x0 + x1) / 2, y0 + 6, val, fonte("black", 60), VERMELHO_LED)
        _brilhar(img, self.g_led, VERMELHO_LED, (x0 + x1) / 2, (y0 + y1) / 2, 0.4)
        # exaustor girando
        cx, cy = 900, 200
        d.ellipse((cx - 90, cy - 90, cx + 90, cy + 90), fill=(60, 64, 66), outline=CONTORNO, width=6)
        for k in range(4):
            a = t * 6 + k * math.pi / 2
            d.polygon([(cx, cy), (cx + math.cos(a) * 80, cy + math.sin(a) * 80), (cx + math.cos(a + 0.5) * 80, cy + math.sin(a + 0.5) * 80)],
                      fill=(150, 156, 158))
        self._tubos(img, t, [(300, 40, 0.8), (800, 40, 0.8)], apagados=(1,))
        return img

    # ================================================ ESTOQUE (fundos, lâmpada balançando, o colete vazio)
    def _prep_estoque(self):
        img = Image.new("RGB", (W, H), (26, 30, 30))
        d = ImageDraw.Draw(img)
        d.polygon([_P(-1.3, -1.0, 0.5), _P(1.3, -1.0, 0.5), _P(1.3, -1.0, 7), _P(-1.3, -1.0, 7)], fill=(70, 72, 68))
        rng = np.random.default_rng(91)
        for lado in (-1, 1):
            X = 1.3 * lado
            _quad(d, X, -1.0, 1.6, 0.6, 7, (40, 44, 46))
            for yb in (-0.95, -0.25, 0.45, 1.15):
                _quad(d, X - lado * 0.02, yb - 0.04, yb, 0.6, 7, (200, 90, 40))  # longarina laranja
                z = 0.7
                while z < 6.6:
                    dz = 0.3 + rng.random() * 0.3
                    alt = 0.35 + rng.random() * 0.25
                    cor = (168, 120, 72) if rng.random() < 0.7 else (140, 100, 60)
                    _quad(d, X - lado * 0.03, yb, yb + alt, z, z + dz * 0.9, cor, contorno=(90, 60, 34), w=2)
                    _quad(d, X - lado * 0.031, yb + alt * 0.5, yb + alt * 0.58, z, z + dz * 0.9, (220, 200, 160))
                    z += dz
            for zz in (0.7, 2.0, 4.0, 6.5):
                d.line((_P(X, -1.0, zz), _P(X, 1.6, zz)), fill=(60, 70, 74), width=max(3, int(20 / zz)))
        # fundo: porta de emergência
        fx0, fy0 = _P(-1.3, 1.6, 7)
        fx1, fy1 = _P(1.3, -1.0, 7)
        d.rectangle((fx0, fy0, fx1, fy1), fill=(50, 54, 52))
        d.rectangle((500, fy1 - 170, 580, fy1), fill=(90, 96, 94), outline=CONTORNO, width=3)
        d.rectangle((488, fy1 - 210, 592, fy1 - 180), fill=(40, 170, 90))
        _texto_c(d, 540, fy1 - 208, "SAÍDA", fonte("black", 22), (255, 255, 255))
        self.saida = (540, fy1 - 195)
        # palete com caixas plastificadas no meio do caminho (esquerda) e a paleteira
        d.polygon([(90, 1500), (430, 1500), (460, 1560), (70, 1560)], fill=(150, 110, 70), outline=CONTORNO)
        for j in range(3):
            for k in range(3):
                d.rectangle((100 + k * 108, 1500 - (j + 1) * 120, 200 + k * 108, 1500 - j * 120), fill=(168, 120, 72), outline=(90, 60, 34), width=3)
        filme = Image.new("L", (W, H), 0)
        dfi = ImageDraw.Draw(filme)
        dfi.rectangle((92, 1140, 422, 1500), fill=70)
        for k in range(6):
            dfi.line((92, 1160 + k * 60, 422, 1130 + k * 60), fill=140, width=6)
        img.paste((220, 230, 236), (0, 0), filme)
        d.line((560, 1700, 720, 1400), fill=(200, 60, 40), width=18)  # cabo da paleteira
        d.polygon([(500, 1690), (900, 1690), (900, 1740), (500, 1740)], fill=(200, 60, 40), outline=CONTORNO)
        self.lamp_est = (540, 380)
        d.line((540, 0, 540, 340), fill=(30, 30, 30), width=4)
        self.b_estoque_escuro = img.copy()
        self.b_estoque = img

    def plano_estoque(self, t, lt, beat, estado):
        # lâmpada pendurada balançando: a luz varre as estantes
        ang = math.sin(t * 1.5) * 0.35
        lx = 540 + math.sin(ang) * 340
        ly = 340 + math.cos(ang) * 40
        luz = _luz([(lx, ly + 500, 620, 900, (255, 236, 190), 1.4, 1.2), (540, 900, 200, 200, (120, 255, 160), 0.1, 1.5)],
                   (0.32, 0.36, 0.36), esc=8)
        img = _iluminar(self.b_estoque, luz)
        d = ImageDraw.Draw(img)
        d.line((540, 0, lx, ly), fill=(20, 20, 20), width=4)
        d.polygon([(lx - 50, ly - 10), (lx + 50, ly - 10), (lx + 70, ly + 30), (lx - 70, ly + 30)], fill=(50, 54, 52))
        _brilhar(img, self.g_lamp, (255, 240, 200), lx, ly + 40, 0.9)
        d.ellipse((lx - 22, ly + 20, lx + 22, ly + 60), fill=(255, 250, 220))
        sx, sy = self.saida
        _brilhar(img, self.g_led, (60, 220, 120), sx, sy, 0.6 + 0.3 * math.sin(t * 5))
        # o colete vazio andando pelo corredor do estoque
        if estado.get("colete") or beat.get("colete"):
            f = min(1.0, 0.25 + lt / 4.0)
            s = 0.35 + f * 0.75
            cx = 640 - f * 60 + math.sin(t * 3.4) * 10 * s
            cy = 860 + f * 300 + abs(math.sin(t * 3.4)) * 16 * s
            sombra = Image.new("L", (int(360 * s), int(70 * s)), 0)
            ImageDraw.Draw(sombra).ellipse((0, 0, 360 * s, 70 * s), fill=150)
            img.paste((0, 0, 0), (int(cx - 180 * s), int(cy + 330 * s)), sombra.filter(ImageFilter.GaussianBlur(10)))
            _colete(img, cx, cy, s, t)
        return img


    # ================================================ EMERGÊNCIA (Parte 2: a porta soldada desde 2009)
    def _prep_emergencia(self):
        img = Image.new("RGB", (W, H), (34, 38, 36))
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.10, 61, 5, 5)
        d.rectangle((0, 0, W, 360), fill=(48, 52, 50))
        # caixa de luz da saída de emergência acima da porta (apagada, cheia de pó)
        d.rectangle((300, 150, 780, 290), fill=(20, 60, 36), outline=CONTORNO, width=8)
        _texto_c(d, 540, 170, "SAÍDA DE EMERGÊNCIA", fonte("black", 46), (60, 110, 78))
        # porta de aço pintada de verde-escuro, com barra antipânico
        d.rectangle((250, 330, 830, 1560), fill=(44, 84, 60), outline=CONTORNO, width=10)
        d.rectangle((290, 370, 790, 1520), outline=(30, 60, 42), width=6)
        d.rectangle((250, 880, 830, 940), fill=(150, 156, 158), outline=CONTORNO, width=6)  # barra antipânico
        d.rectangle((280, 892, 800, 928), fill=(196, 202, 204))
        # cordões de solda por toda a fresta, grossos, enferrujados
        for yy in (340, 1550):
            for k in range(40):
                d.ellipse((250 + k * 15 - 4, yy - 10 + (k % 3) * 3, 250 + k * 15 + 18, yy + 14), fill=(176, 120, 70), outline=(70, 40, 20))
        for xx in (246, 826):
            for k in range(78):
                d.ellipse((xx - 12, 330 + k * 16, xx + 12, 352 + k * 16), fill=(176, 120, 70), outline=(70, 40, 20))
        # corrente com cadeado de fábrica na barra (não é de loja) e placa de aviso
        _placa(img, 540, 1190, ["PORTA INTERDITADA", "SOLDADA EM 23/12/2009"], 40, (250, 220, 40), (20, 20, 20), ang=-0.03)
        # marca de queimado subindo pela parede e extintor vazio
        d.polygon([(0, 1700), (240, 1700), (200, 900), (110, 540), (0, 380)], fill=(20, 16, 14))
        d.rounded_rectangle((900, 1000, 990, 1360), radius=34, fill=(176, 28, 30), outline=CONTORNO, width=6)
        d.rectangle((930, 960, 960, 1010), fill=(30, 30, 30))
        d.rectangle((0, 1600, W, H), fill=PISO)
        luz = _luz([(540, 80, 900, 500, (200, 255, 225), 0.5, 1.3), (540, 1500, 800, 300, (160, 200, 190), 0.3, 1.6)],
                   (0.42, 0.46, 0.46))
        self.b_emerg = _iluminar(img, luz)

    def plano_emergencia(self, t, lt, beat, estado):
        img = self.b_emerg.copy()
        d = ImageDraw.Draw(img)
        # a barra cede um fio quando a mão empurra, e volta (travada)
        k = max(0.0, math.sin(t * 5.2)) * min(1.0, lt / 0.6)
        d.rectangle((280, 892 + 14 * k, 800, 928 + 14 * k), outline=CONTORNO, width=3)
        # faísca fria da solda velha estalando
        if int(t * 7) % 5 == 0:
            for j in range(6):
                sx = 300 + (j * 97) % 480
                d.line((sx, 1200 + (j * 53) % 60, sx + 14, 1180), fill=(255, 230, 170), width=4)
        # lâmpada de emergência apagada: só um filete verde pisca no fundo da caixa de luz
        if int(t * 2) % 7 == 0:
            _brilhar(img, self.g_led, MENTA, 540, 220, 0.8)
        # sombra do colete passando pelo chão, vindo de trás
        if beat.get("tipo") == "narra":
            ox = 540 + math.sin(t * 0.7) * 460
            d.polygon([(ox - 60, 1740), (ox + 60, 1740), (ox + 90, H), (ox - 90, H)], fill=(10, 14, 14))
        # mãos do POV empurrando a barra
        tr = math.sin(t * 6) * 4
        for lado in (-1, 1):
            hx = 540 + lado * 200 + tr
            d.rounded_rectangle((hx - 90, 1480, hx + 90, H + 40), radius=50, fill=MANGA, outline=CONTORNO, width=8)
            d.ellipse((hx - 70, 1340 + 14 * k, hx + 70, 1480 + 14 * k), fill=PELE, outline=CONTORNO, width=8)
        _brilhar(img, self.g_lamp, MENTA, 540, 220, 0.18)
        return img

    # ================================================ BALANÇA (Parte 2: o visor marca o seu peso; o rádio da Jaque)
    def _prep_balanca(self):
        fundo = self.b_acougue.filter(ImageFilter.GaussianBlur(14))
        img = Image.blend(fundo, Image.new("RGB", (W, H), PETROLEO_ESC), 0.4)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1250, W, H), fill=(196, 200, 196))
        d.rectangle((0, 1250, W, 1290), fill=(150, 156, 156))
        # balança grande em perspectiva: corpo, bandeja de aço, visor de LED
        d.rounded_rectangle((60, 720, 1020, 1280), radius=40, fill=(214, 216, 212), outline=CONTORNO, width=10)
        d.rounded_rectangle((120, 1120, 960, 1240), radius=24, fill=(186, 192, 194), outline=CONTORNO, width=6)
        d.rounded_rectangle((120, 760, 960, 1060), radius=20, fill=(20, 10, 10), outline=CONTORNO, width=10)
        _texto_c(d, 540, 1262, "BALANÇA · MÁX 15 KG", fonte("xb", 34), (90, 90, 90))
        self.visor2 = (150, 790, 930, 1030)
        # rádio de plástico preto ao lado, antena, alto-falante e luz de transmissão
        d.rounded_rectangle((650, 280, 1000, 640), radius=34, fill=(32, 32, 36), outline=CONTORNO, width=8)
        d.rounded_rectangle((680, 320, 970, 480), radius=14, fill=(18, 18, 20), outline=(70, 70, 74), width=4)
        for k in range(8):
            d.line((700, 340 + k * 18, 950, 340 + k * 18), fill=(52, 52, 58), width=5)
        d.ellipse((690, 520, 760, 590), fill=(70, 70, 76), outline=CONTORNO, width=4)  # botão
        d.ellipse((790, 520, 860, 590), fill=(70, 70, 76), outline=CONTORNO, width=4)
        d.line((920, 280, 960, 40), fill=(150, 154, 156), width=8)  # antena
        _texto_c(d, 840, 604, "JAQUE · TURNO NOITE", fonte("xb", 22), (200, 200, 90))
        self.b_balanca = img

    def plano_balanca(self, t, lt, beat, estado):
        img = self.b_balanca.copy()
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.visor2
        # o visor sobe de 0 até o peso de quem olha
        k = _ease(lt / 0.9)
        kg = 74.0 * k
        val = f"{kg:5.1f}".replace(".", ",") + " kg"
        if int(t * 3) % 9 == 0 and k > 0.98:
            val = "VOCÊ"
        _texto_c(d, (x0 + x1) / 2, y0 + 50, val, fonte("black", 150), VERMELHO_LED)
        _brilhar(img, self.g_lamp, VERMELHO_LED, (x0 + x1) / 2, (y0 + y1) / 2, 0.5)
        # rádio: luz âmbar acende e a grade vibra quando a Jaque chia
        chia = beat.get("tipo") == "fala"
        if chia:
            for j in range(8):
                off = math.sin(t * 40 + j) * 3
                d.line((700, 340 + j * 18 + off, 950, 340 + j * 18 + off), fill=(150, 150, 160), width=5)
            d.ellipse((960, 290, 980, 310), fill=(255, 180, 40))
            _brilhar(img, self.g_led, (255, 180, 40), 970, 300, 0.9)
            rng = np.random.default_rng(int(t * 30))
            for _ in range(40):  # chuvisco do chiado
                px, py = int(rng.integers(684, 966)), int(rng.integers(324, 478))
                d.point((px, py), fill=(210, 210, 214))
        # mãos do POV apoiadas na borda do balcão, tremendo
        tr = math.sin(t * 31) * 2.5
        for lado in (-1, 1):
            hx = 540 + lado * 330 + tr
            d.rounded_rectangle((hx - 100, 1520, hx + 100, H + 40), radius=56, fill=MANGA, outline=CONTORNO, width=8)
            d.ellipse((hx - 75, 1400, hx + 75, 1540), fill=PELE, outline=CONTORNO, width=8)
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)
