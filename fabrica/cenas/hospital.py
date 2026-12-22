"""Cenário da série Plantão do Quarto 14: ala B de um hospital geral às 3h20, plantão noturno. O painel de chamadas
da enfermagem acende o quarto 14, interditado desde a reforma de 2016, a cada 10 minutos.

Planos (12, em 6 espaços):
- posto (posto de enfermagem): posto (geral: balcão, prontuários, monitor, o painel na parede, relógio, corredor
  saindo à esquerda), painel (close do painel de chamadas: grade 01–16 + POSTO, visor com a chamada; a tela da
  série), dalva (close da enfermeira Dalva, com expressão).
- corredor (corredor da ala B): corredor (perspectiva com as portas e as lâmpadas de chamada; no fundo, o tapume e
  a lâmpada do 14), porta14 (a porta do 14 de frente: fita zebrada em X, lacre, placa de interdição, lâmpada de
  chamada), ficha (POV: as mãos segurando a ficha do leito 14 internado desde 2016 e sem alta), janela (a janela do fim do
  corredor dando para o estacionamento, a ala velha em ângulo e o vigia com a lanterna).
- quarto 14: quarto14 (pela fresta da fita: cama embrulhada em plástico, entulho da reforma, campainha balançando),
  pera (close da campainha de uma cama, acesa; "mao": true = a mão do POV; "ari": true = a mão do paciente do 13
  apertando a campainha).
- medicacao (sala de medicação): bancada, gaveteiro, geladeira de vacina, o copinho "LEITO 14 · 03:40".
- copa (copa dos funcionários): Dalva na bancada mexendo o café, micro-ondas com a hora, mural com a foto de 2016.
- escada (escada de serviço): lance subindo para o 4º andar, "SAÍDA" verde, porta corta-fogo fechando sozinha.

Paleta própria: salmão desbotado das paredes de hospital antigo (#BE806C), piso vinílico cinza-ardósia (#60687A),
marfim da fluorescente (#ECE4CE), magenta da lâmpada de chamada (#FF3C9A) e o vinho do pijama cirúrgico da Dalva
(#70283A). Diferente do roxo/laranja do Não Abre, do azul-gelo do Alerta Extremo, do verde de CCTV e sódio do
O 1204, do azul-marinho do Último Ônibus, dos bordôs de Grupo, Câmera e Wi-Fi, do musgo do Regras do Apartamento,
do café/ciano da Chamada de Vídeo, do barro/ferrugem da Balsa e do anil/mel do Rádio do Sítio.

Campos de beat: "chamada": N (quarto aceso no painel e no corredor; 0 apaga), "descendo": true (as chamadas
descem 13, 12, 11... até o POSTO durante o beat), "expressao": "calma" | "seria" | "medo" (Dalva),
"vulto": true (alguém na janela do 14, visto da janela do corredor), "mao": true (a mão do POV entra no plano pera), "ari": true (a mão do seu Ari, do 13, aperta a campainha no plano pera).
Dalva "fala" (boca mexendo) em todo beat com "voz": "dalva". Tudo o que é estático é pintado e iluminado uma vez
no __init__; desenhar() só cola as camadas e anima o resto.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from fabrica.visual import W, H, fonte, personagem

SALMAO = (190, 128, 108)
SALMAO_ESC = (128, 80, 68)
PISO = (96, 104, 122)
PISO_ESC = (58, 62, 76)
BARRA = (74, 84, 100)
MARFIM = (236, 228, 206)
MAGENTA = (255, 60, 154)
MAGENTA_ESC = (90, 24, 56)
VINHO = (112, 40, 58)
NOITE = (16, 14, 20)
CONTORNO = (14, 10, 12)
FITA = (240, 196, 40)
VERDE_SAIDA = (70, 230, 130)
INOX = (168, 176, 186)
PELE = (172, 118, 88)
PELE_DALVA = (150, 100, 78)
MANGA = (60, 110, 120)  # pijama cirúrgico do técnico (POV)
BEGE = (206, 196, 172)
LED_FRIO = (220, 236, 255)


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
    """Textura multiplicativa (parede, piso, papel) numa região; sx/sy esticam o ruído."""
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


def _escurecer(img, v):
    if v > 0:
        img.paste((0, 0, 0), (0, 0), Image.new("L", (W, H), int(min(255, v))))


def _hora(relogio):
    try:
        h, m = (int(v) for v in relogio.split(":"))
    except (ValueError, AttributeError):
        h, m = 3, 20
    return h, m


def _placa(d, caixa, linhas, fundo, cor, fnt, contorno=CONTORNO, raio=10, entre=1.15):
    x0, y0, x1, y1 = caixa
    d.rounded_rectangle(caixa, radius=raio, fill=fundo, outline=contorno, width=5)
    alturas = [fnt.getbbox(l)[3] - fnt.getbbox(l)[1] for l in linhas]
    total = sum(alturas) * entre
    y = (y0 + y1) / 2 - total / 2
    for l, a in zip(linhas, alturas):
        w = d.textlength(l, font=fnt)
        d.text(((x0 + x1) / 2 - w / 2, y - fnt.getbbox(l)[1]), l, font=fnt, fill=cor)
        y += a * entre


def _texto_girado(img, xy, texto, fnt, cor, ang, fundo=None, pad=10):
    w = int(fnt.getlength(texto)) + pad * 2
    h = int(fnt.size * 1.4) + pad * 2
    cam = Image.new("RGBA", (w, h), (0, 0, 0, 0) if fundo is None else fundo + (255,))
    ImageDraw.Draw(cam).text((pad, pad), texto, font=fnt, fill=cor)
    cam = cam.rotate(ang, expand=True, resample=Image.BICUBIC)
    img.paste(cam, (int(xy[0] - cam.width / 2), int(xy[1] - cam.height / 2)), cam)


def _fita(img, p0, p1, larg=70, seed=0):
    """Fita zebrada amarela e preta entre dois pontos (com faixas diagonais)."""
    x0, y0 = p0
    x1, y1 = p1
    comp = int(math.hypot(x1 - x0, y1 - y0))
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    fita = Image.new("RGBA", (comp, larg), FITA + (255,))
    df = ImageDraw.Draw(fita)
    for k in range(-larg, comp + larg, 60):
        df.polygon([(k, 0), (k + 28, 0), (k + 28 - larg, larg), (k - larg, larg)], fill=(24, 20, 18, 255))
    df.rectangle((0, 0, comp - 1, larg - 1), outline=(60, 46, 12, 255), width=3)
    rot = fita.rotate(-ang, expand=True, resample=Image.BICUBIC)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    img.paste(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)), rot)


def _relogio_parede(d, cx, cy, r, relogio, t, f_num):
    d.ellipse((cx - r - 12, cy - r - 12, cx + r + 12, cy + r + 12), fill=(40, 44, 52), outline=CONTORNO, width=6)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(240, 238, 228), outline=(60, 60, 66), width=3)
    for k in range(12):
        a = math.radians(k * 30)
        d.line((cx + math.sin(a) * r * 0.82, cy - math.cos(a) * r * 0.82, cx + math.sin(a) * r * 0.94,
                cy - math.cos(a) * r * 0.94), fill=(30, 30, 36), width=5 if k % 3 == 0 else 3)
    h, m = _hora(relogio)
    am = math.radians(m * 6)
    ah = math.radians((h % 12) * 30 + m * 0.5)
    d.line((cx, cy, cx + math.sin(ah) * r * 0.5, cy - math.cos(ah) * r * 0.5), fill=(20, 20, 24), width=9)
    d.line((cx, cy, cx + math.sin(am) * r * 0.78, cy - math.cos(am) * r * 0.78), fill=(20, 20, 24), width=6)
    s = math.radians(int(t) % 60 * 6)
    d.line((cx, cy, cx + math.sin(s) * r * 0.86, cy - math.cos(s) * r * 0.86), fill=(220, 40, 60), width=3)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(220, 40, 60))


def _rosto_dalva(img, cx, cy, s, t, falando, expressao, olhar=(0.0, 0.0), sombra=0.0, brilho_oculos=0.0):
    """Dalva, enfermeira veterana: cabelo grisalho preso em coque, óculos de armação fina com cordão,
    pijama cirúrgico vinho, estetoscópio e crachá. 'calma' = pálpebras pesadas; 'seria' = boca reta;
    'medo' = pupilas pequenas e sobrancelhas altas."""
    d = ImageDraw.Draw(img)
    cab = (168, 164, 160)
    lw = max(3, int(8 * s))
    d.ellipse((cx - 70 * s, cy - 215 * s, cx + 70 * s, cy - 100 * s), fill=cab, outline=CONTORNO, width=lw)  # coque
    expr = {"medo": "medo", "seria": "raiva"}.get(expressao, "neutro")
    personagem(img, cx, cy, s, t, pele=PELE_DALVA, cabelo=cab, roupa=VINHO, falando=falando, olhar=olhar,
               expressao=expr, sombra_rosto=sombra)
    d = ImageDraw.Draw(img)
    pisca = (t % 3.7) < 0.12
    if expressao == "calma" and not pisca:  # pálpebras pesadas: sabe e não diz
        for lado in (-1, 1):
            ex, ey = cx + lado * 52 * s, cy + 5 * s
            d.chord((ex - 33 * s, ey - 31 * s, ex + 33 * s, ey + 31 * s), 180, 360, fill=_tom(PELE_DALVA, 0.86),
                    outline=CONTORNO, width=lw)
    if expressao == "seria":
        d.rectangle((cx - 40 * s, cy + 92 * s, cx + 40 * s, cy + 128 * s), fill=PELE_DALVA)
        if not falando:
            d.line((cx - 34 * s, cy + 108 * s, cx + 34 * s, cy + 108 * s), fill=CONTORNO, width=lw)
    # rugas e olheira
    for lado in (-1, 1):
        ex = cx + lado * 52 * s
        d.arc((ex - 30 * s, cy + 22 * s, ex + 30 * s, cy + 52 * s), 20, 160, fill=_tom(PELE_DALVA, 0.7), width=max(2, int(4 * s)))
        d.line((cx + lado * 88 * s, cy + 10 * s, cx + lado * 104 * s, cy + 2 * s), fill=_tom(PELE_DALVA, 0.7), width=max(2, int(3 * s)))
    # óculos
    for lado in (-1, 1):
        ex, ey = cx + lado * 52 * s, cy + 5 * s
        d.rounded_rectangle((ex - 44 * s, ey - 34 * s, ex + 44 * s, ey + 32 * s), radius=int(16 * s),
                            outline=(60, 50, 50), width=max(3, int(6 * s)))
        if brilho_oculos > 0.05:
            d.line((ex - 30 * s, ey - 22 * s, ex - 10 * s, ey - 28 * s), fill=_tom(MAGENTA, 0.5 + 0.5 * brilho_oculos),
                   width=max(3, int(7 * s)))
    d.line((cx - 8 * s, cy - 2 * s, cx + 8 * s, cy - 2 * s), fill=(60, 50, 50), width=max(3, int(6 * s)))
    # cordão dos óculos
    d.line((cx - 96 * s, cy + 6 * s, cx - 120 * s, cy + 120 * s, cx - 80 * s, cy + 220 * s), fill=(200, 170, 60), width=max(2, int(3 * s)))
    d.line((cx + 96 * s, cy + 6 * s, cx + 120 * s, cy + 120 * s, cx + 80 * s, cy + 220 * s), fill=(200, 170, 60), width=max(2, int(3 * s)))
    # estetoscópio
    d.arc((cx - 120 * s, cy + 150 * s, cx + 120 * s, cy + 380 * s), 200, 340, fill=(40, 44, 50), width=max(4, int(12 * s)))
    d.line((cx + 110 * s, cy + 250 * s, cx + 130 * s, cy + 420 * s), fill=(40, 44, 50), width=max(4, int(12 * s)))
    d.ellipse((cx + 104 * s, cy + 410 * s, cx + 160 * s, cy + 466 * s), fill=INOX, outline=CONTORNO, width=lw)
    # crachá
    x0, y0 = cx - 190 * s, cy + 300 * s
    d.line((x0 + 60 * s, y0, cx - 40 * s, cy + 160 * s), fill=(40, 80, 150), width=max(2, int(6 * s)))
    d.rounded_rectangle((x0, y0, x0 + 130 * s, y0 + 170 * s), radius=int(10 * s), fill=(240, 240, 236), outline=CONTORNO, width=max(2, int(5 * s)))
    d.rectangle((x0 + 20 * s, y0 + 20 * s, x0 + 110 * s, y0 + 90 * s), fill=(150, 150, 160))
    if s >= 0.9:
        f = fonte("black", max(12, int(26 * s)))
        d.text((x0 + 14 * s, y0 + 100 * s), "DALVA", font=f, fill=(30, 30, 40))
        d.text((x0 + 14 * s, y0 + 130 * s), "ENF.", font=fonte("xb", max(10, int(20 * s))), fill=VINHO)


def _mao_segura(d, cx, cy, s, lado, t, tensao=0.0):
    """Mão do POV segurando uma borda (prancheta) por baixo: polegar por cima, dedos por trás."""
    tre = math.sin(t * 29 + lado) * 3 * tensao
    x, y = cx + tre, cy + tre * 0.5
    d.rounded_rectangle((x - 120 * s, y + 120 * s, x + 120 * s, y + 520 * s), radius=int(60 * s), fill=MANGA, outline=CONTORNO, width=8)
    d.rounded_rectangle((x - 100 * s, y - 20 * s, x + 100 * s, y + 200 * s), radius=int(70 * s), fill=PELE, outline=CONTORNO, width=8)
    d.rounded_rectangle((x - lado * 20 * s - 30 * s, y - 120 * s, x - lado * 20 * s + 30 * s, y + 40 * s), radius=int(28 * s),
                        fill=PELE, outline=CONTORNO, width=7)
    d.rounded_rectangle((x - lado * 20 * s - 18 * s, y - 110 * s, x - lado * 20 * s + 18 * s, y - 76 * s), radius=12,
                        fill=_tom(PELE, 1.15))


class Cenario:
    Y_LEGENDA = {"posto": 1640, "painel": 1600, "dalva": 1700, "corredor": 1500, "porta14": 1680, "ficha": 470,
                 "janela": 1660, "quarto14": 1600, "pera": 1500, "medicacao": 1660, "copa": 1720, "escada": 1680}
    PLANOS_DE_TEXTO = ("painel", "ficha")
    LUGAR = {"posto": "posto", "painel": "posto", "dalva": "posto", "corredor": "corredor", "porta14": "corredor",
             "ficha": "corredor", "janela": "corredor", "quarto14": "quarto14", "pera": "quarto14",
             "medicacao": "medicacao", "copa": "copa", "escada": "escada"}
    PLANO_FINAL = "corredor"
    MAOS = {"corredor": "baixas", "porta14": "baixas", "escada": "baixas"}
    MAOS_CORES = {"pele": PELE, "manga": MANGA, "y_base": 1880}
    ESTADO_INICIAL = {"relogio": "03:20", "bpm": 90, "chamada": 14, "descendo": False, "vulto": False}
    COR_FALA = {"dalva": (255, 182, 39)}
    POEIRA = 22
    COR_POEIRA = (240, 230, 255)
    GRAO = 7.0
    QUARTOS = list(range(1, 17))

    def __init__(self):
        y, x = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        v = np.zeros((H, W, 4), dtype=np.uint8)
        v[..., 3] = ((np.clip(dist - 0.55, 0, 1) * 1.6).clip(0, 0.85) * 255).astype(np.uint8)
        self.vinheta = Image.fromarray(v, "RGBA")
        del y, x, dist, v
        self.g_lamp = _radial(130, 1.6)
        self.g_lamp_peq = _radial(40, 1.5)
        self.g_lamp_gr = _radial(420, 1.8)
        self.g_tubo = _radial(300, 1.8, 90)
        self.g_tela = _radial(260, 1.7, 180)
        self.g_lanterna = _radial(90, 1.4)
        self.g_saida = _radial(160, 1.6, 90)
        self.f_num = fonte("black", 46)
        self.f_num_peq = fonte("black", 28)
        self.f_placa = fonte("black", 40)
        self.f_placa_peq = fonte("xb", 26)
        self.f_lcd = fonte("black", 52)
        self.f_ficha = fonte("xb", 34)
        self.f_ficha_g = fonte("black", 44)
        self._prep_posto()
        self._prep_painel()
        self._prep_dalva()
        self._prep_corredor()
        self._prep_porta14()
        self._prep_ficha()
        self._prep_janela()
        self._prep_quarto14()
        self._prep_pera()
        self._prep_medicacao()
        self._prep_copa()
        self._prep_escada()

    # ------------------------------------------------ som
    def ambiente(self, n, tt, rng):
        reator = np.sin(2 * np.pi * 120 * tt) * 0.018 + np.sin(2 * np.pi * 240 * tt) * 0.008  # zumbido da fluorescente
        ar = np.convolve(rng.standard_normal(n), np.ones(220) / 220, "same") * 1.2  # ar-condicionado central
        bip = np.sin(2 * np.pi * 1760 * tt) * 0.012 * ((tt % 5.3) < 0.07)  # monitor distante
        return (reator + ar + bip).astype(np.float32)

    # ------------------------------------------------ estado
    def inicio_beat(self, beat, estado):
        if "chamada" in beat:
            estado["chamada"] = int(beat["chamada"])
        estado["descendo"] = bool(beat.get("descendo"))
        if beat.get("vulto"):
            estado["vulto"] = True

    def _acesos(self, estado, lt):
        """Quartos acesos agora e se o POSTO está chamando (na descida 13 → 12 → 11 → POSTO)."""
        if estado.get("descendo"):
            dur = max(2.0, estado.get("dur_beat", 4.0))
            k = int(lt / dur * 4.5)
            seq = [13, 12, 11, 0]
            atual = seq[min(k, 3)]
            return ([atual] if atual else []), atual == 0
        c = estado.get("chamada", 0)
        return ([c] if c else []), False

    def _pisca(self, t, rapido=False):
        return 1.0 if (t * (3.0 if rapido else 1.6)) % 1 < 0.55 else 0.25

    def _fluor(self, t, seed=0.0):
        """Fluorescente velha: quase sempre firme, com engasgos curtos."""
        f = 1.0
        ph = (t + seed) % 4.3
        if ph < 0.18:
            f = 0.55 + 0.45 * (int(t * 40) % 2)
        return f

    # ================================================ POSTO (geral)
    def _prep_posto(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 300), fill=(206, 200, 186))  # forro
        for k in range(0, W, 120):
            d.line((k, 0, k, 300), fill=(170, 164, 150), width=3)
        d.line((0, 150, W, 150), fill=(170, 164, 150), width=3)
        d.rectangle((300, 60, 780, 110), fill=MARFIM, outline=CONTORNO, width=5)  # luminária
        d.rectangle((0, 300, W, 316), fill=SALMAO_ESC)
        d.rectangle((0, 1040, W, 1100), fill=BARRA, outline=CONTORNO, width=4)  # barra de proteção
        # corredor saindo à esquerda (abertura escura com perspectiva)
        d.polygon([(0, 330), (250, 430), (250, 1060), (0, 1200)], fill=(40, 34, 40))
        d.polygon([(70, 420), (250, 470), (250, 1030), (70, 1090)], fill=(70, 56, 58))
        d.rectangle((150, 560, 220, 900), fill=(46, 40, 46), outline=CONTORNO, width=3)
        d.rectangle((0, 316, 250, 340), fill=SALMAO_ESC)
        # placa POSTO DE ENFERMAGEM
        _placa(d, (330, 340, 900, 430), ["POSTO DE ENFERMAGEM · ALA B"], (36, 70, 110), (236, 240, 246), self.f_placa_peq)
        # painel de chamadas (pequeno) na parede
        self.mini_painel = (620, 470, 950, 720)
        x0, y0, x1, y1 = self.mini_painel
        d.rounded_rectangle(self.mini_painel, radius=12, fill=BEGE, outline=CONTORNO, width=5)
        d.rectangle((x0 + 18, y0 + 16, x1 - 18, y0 + 62), fill=(20, 26, 22))
        self.mini_cel = {}
        for i, q in enumerate(self.QUARTOS):
            cx = x0 + 40 + (i % 8) * 36
            cy = y0 + 100 + (i // 8) * 56
            d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=(70, 60, 62), outline=CONTORNO, width=2)
            d.text((cx - 10, cy + 14), f"{q:02d}", font=fonte("xb", 14), fill=(50, 46, 46))
            self.mini_cel[q] = (cx, cy)
        self.mini_cel[0] = (x1 - 50, y1 - 34)
        d.rounded_rectangle((x1 - 90, y1 - 56, x1 - 12, y1 - 12), radius=8, fill=(70, 60, 62), outline=CONTORNO, width=2)
        d.text((x1 - 84, y1 - 52), "POSTO", font=fonte("xb", 16), fill=(230, 230, 230))
        # relógio de parede
        self.rel_posto = (440, 590, 80)
        # placa SILÊNCIO
        _placa(d, (300, 760, 520, 880), ["SILÊNCIO", "PACIENTES", "DORMINDO"], (240, 240, 236), (40, 50, 70), self.f_placa_peq, entre=1.05)
        # quadro de avisos com escala
        d.rectangle((580, 760, 960, 1010), fill=(150, 110, 70), outline=CONTORNO, width=5)
        rr = random.Random(3)
        for k in range(6):
            px, py = 600 + (k % 3) * 120, 780 + (k // 3) * 110
            d.rectangle((px, py, px + 100, py + 90), fill=rr.choice([(240, 236, 220), (250, 240, 150), (210, 230, 250)]), outline=(80, 70, 60), width=2)
            for j in range(4):
                d.line((px + 10, py + 18 + j * 18, px + 90 - rr.randint(0, 30), py + 18 + j * 18), fill=(90, 90, 110), width=3)
            d.ellipse((px + 44, py - 6, px + 56, py + 6), fill=(220, 40, 60))
        # balcão (primeiro plano)
        d.rectangle((0, 1180, W, 1260), fill=(226, 220, 206), outline=CONTORNO, width=6)  # tampo
        d.rectangle((0, 1260, W, H), fill=(150, 104, 90), outline=CONTORNO, width=6)
        for k in range(0, W, 180):
            d.line((k, 1260, k, H), fill=(120, 80, 70), width=4)
        # prontuários em pé (pastas coloridas)
        for k in range(9):
            px = 60 + k * 44
            cor = [(60, 110, 170), (200, 70, 70), (230, 190, 60), (80, 150, 100)][k % 4]
            d.rectangle((px, 1010, px + 38, 1180), fill=cor, outline=CONTORNO, width=3)
            d.rectangle((px + 6, 1030, px + 32, 1056), fill=(240, 240, 236))
        d.rectangle((40, 1160, 470, 1184), fill=(90, 90, 96), outline=CONTORNO, width=3)
        # monitor do computador
        self.monitor = (610, 900, 960, 1150)
        d.rectangle((760, 1150, 810, 1186), fill=(50, 50, 56), outline=CONTORNO, width=3)
        d.rectangle(self.monitor, fill=(36, 38, 46), outline=CONTORNO, width=8)
        # cadeira com o casaco da Dalva
        d.rounded_rectangle((480, 960, 600, 1180), radius=20, fill=(40, 40, 48), outline=CONTORNO, width=5)
        d.polygon([(470, 980), (610, 980), (590, 1140), (490, 1150)], fill=(170, 140, 110), outline=CONTORNO)
        d.line((500, 1010, 580, 1010), fill=(130, 100, 80), width=4)
        # caneca e papéis no tampo
        d.rounded_rectangle((520, 1120, 580, 1190), radius=8, fill=(240, 240, 236), outline=CONTORNO, width=4)
        d.text((528, 1140), "D", font=fonte("black", 30), fill=VINHO)
        d.polygon([(90, 1230), (380, 1210), (400, 1250), (110, 1262)], fill=(246, 244, 236), outline=(120, 120, 120))
        _tex(img, (0, 300, W, 1040), 0.05, 11, 6, 6)
        _tex(img, (0, 1260, W, H), 0.06, 12, 3, 10)
        luz = _luz([(540, 80, 700, 900, (1.0, 0.96, 0.86), 0.75, 1.1),
                    (785, 1020, 360, 260, (0.65, 0.8, 1.0), 0.45, 1.4),
                    (120, 760, 260, 500, (0.4, 0.35, 0.5), 0.15, 1.5)], (0.30, 0.28, 0.34))
        self.base_posto = _iluminar(img, luz)

    def _luzes_mini(self, img, d, t, estado, lt):
        acesos, posto = self._acesos(estado, lt)
        pis = self._pisca(t, rapido=estado.get("descendo"))
        for q in acesos:
            cx, cy = self.mini_cel[q]
            _brilhar(img, self.g_lamp_peq, MAGENTA, cx, cy, 0.9 * pis)
            d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=MAGENTA if pis > 0.5 else MAGENTA_ESC)
        if posto:
            cx, cy = self.mini_cel[0]
            _brilhar(img, self.g_lamp, MAGENTA, cx, cy, 0.8 * pis)
            x1, y1 = self.mini_painel[2], self.mini_painel[3]
            d.rounded_rectangle((x1 - 90, y1 - 56, x1 - 12, y1 - 12), radius=8, fill=MAGENTA if pis > 0.5 else MAGENTA_ESC)
            d.text((x1 - 84, y1 - 52), "POSTO", font=fonte("xb", 16), fill=(255, 255, 255))
        return acesos, posto, pis

    def plano_posto(self, t, lt, beat, estado):
        img = self.base_posto.copy()
        d = ImageDraw.Draw(img)
        acesos, posto, pis = self._luzes_mini(img, d, t, estado, lt)
        x0, y0, x1, y1 = self.mini_painel
        txt = "CHAMADA: POSTO" if posto else (f"CHAMADA: QUARTO {acesos[0]:02d}" if acesos else "")
        if txt and pis > 0.5:
            d.text((x0 + 26, y0 + 22), txt, font=fonte("xb", 22), fill=MAGENTA)
        cx, cy, r = self.rel_posto
        _relogio_parede(d, cx, cy, r, estado["relogio"], t, self.f_num)
        # monitor: tela azulada com linhas do sistema rolando
        mx0, my0, mx1, my1 = self.monitor
        d.rectangle((mx0 + 14, my0 + 14, mx1 - 14, my1 - 14), fill=(150, 186, 220))
        for k in range(7):
            yy = my0 + 30 + ((k * 30 + t * 12) % 200)
            d.line((mx0 + 30, yy, mx1 - 40 - (k * 37) % 120, yy), fill=(60, 90, 130), width=6)
        if acesos and pis > 0.5:
            d.rectangle((mx0 + 30, my0 + 30, mx1 - 30, my0 + 74), fill=MAGENTA)
        # brilho magenta da chamada reflete no tampo e na parede
        g = (0.5 if (acesos or posto) else 0) * pis + (0.4 if posto else 0)
        _brilhar(img, self.g_lamp_gr, MAGENTA, 800, 640, g * 0.35)
        # soro no suporte (corredor), gota caindo
        d.line((200, 520, 200, 1060), fill=INOX, width=6)
        d.line((170, 520, 230, 520), fill=INOX, width=6)
        d.rounded_rectangle((176, 530, 224, 620), radius=10, fill=(220, 230, 236), outline=CONTORNO, width=3)
        gy = 650 + ((t * 0.8) % 1) * 60
        d.ellipse((196, gy, 204, gy + 10), fill=(200, 230, 255))
        d.line((200, 630, 200, 720), fill=(220, 230, 236), width=3)
        _escurecer(img, (1 - self._fluor(t)) * 160)
        return img

    # ================================================ PAINEL (tela da série)
    PAINEL = (90, 360, 990, 1380)

    def _prep_painel(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.06, 21, 5, 5)
        x0, y0, x1, y1 = self.PAINEL
        d.rounded_rectangle((x0 + 18, y0 + 22, x1 + 18, y1 + 22), radius=30, fill=_tom(SALMAO, 0.55))  # sombra
        d.rounded_rectangle(self.PAINEL, radius=30, fill=BEGE, outline=CONTORNO, width=8)
        d.rounded_rectangle((x0 + 22, y0 + 22, x1 - 22, y1 - 22), radius=20, outline=_tom(BEGE, 0.78), width=4)
        for sx, sy in ((x0 + 40, y0 + 40), (x1 - 40, y0 + 40), (x0 + 40, y1 - 40), (x1 - 40, y1 - 40)):
            d.ellipse((sx - 10, sy - 10, sx + 10, sy + 10), fill=INOX, outline=CONTORNO, width=2)
            d.line((sx - 6, sy, sx + 6, sy), fill=(80, 80, 80), width=2)
        f_tit = fonte("black", 34)
        t1 = "CHAMADA DE ENFERMAGEM · ALA B"
        d.text(((x0 + x1) / 2 - d.textlength(t1, font=f_tit) / 2, y0 + 58), t1, font=f_tit, fill=(50, 54, 66))
        self.lcd = (x0 + 70, y0 + 120, x1 - 70, y0 + 250)
        d.rounded_rectangle(self.lcd, radius=12, fill=(18, 22, 20), outline=CONTORNO, width=6)
        self.cel = {}
        cw, ch = 170, 122
        gx0, gy0 = x0 + 95, y0 + 285
        for i, q in enumerate(self.QUARTOS):
            cx = gx0 + (i % 4) * (cw + 10) + cw / 2
            cy = gy0 + (i // 4) * (ch + 8) + ch / 2
            d.rounded_rectangle((cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2), radius=14, fill=(226, 218, 196),
                                outline=(90, 84, 74), width=4)
            d.ellipse((cx - 28, cy - 50, cx + 28, cy + 6), fill=(84, 70, 74), outline=CONTORNO, width=4)
            n = f"{q:02d}"
            d.text((cx - d.textlength(n, font=self.f_num) / 2, cy + 2), n, font=self.f_num, fill=(40, 40, 48))
            self.cel[q] = (cx, cy - 22)
        # fita velha em cima do 14 (alguém tentou tapar) e etiqueta do teste
        cx, cy = self.cel[14]
        _texto_girado(img, (cx + 30, cy - 8), " INTERDITADO ", fonte("black", 20), (40, 30, 10), 18, fundo=(236, 206, 110), pad=5)
        # botões
        by = y1 - 150
        self.bt_posto = (x0 + 90, by, x0 + 330, by + 100)
        d.rounded_rectangle(self.bt_posto, radius=16, fill=(84, 70, 74), outline=CONTORNO, width=5)
        d.text((x0 + 140, by + 28), "POSTO", font=self.f_num_peq, fill=(230, 226, 220))
        d.rounded_rectangle((x0 + 360, by, x0 + 600, by + 100), radius=16, fill=(70, 150, 110), outline=CONTORNO, width=5)
        d.text((x0 + 395, by + 28), "ATENDER", font=self.f_num_peq, fill=(240, 250, 240))
        d.rounded_rectangle((x0 + 630, by, x1 - 90, by + 100), radius=16, fill=(190, 70, 70), outline=CONTORNO, width=5)
        d.text((x0 + 655, by + 28), "CANCELAR", font=self.f_num_peq, fill=(250, 240, 240))
        # etiqueta de manutenção e post-it do ramal
        d.rectangle((x1 - 220, y1 + 40, x1 - 20, y1 + 120), fill=(240, 240, 236), outline=(90, 90, 90), width=3)
        d.text((x1 - 208, y1 + 50), "REVISADO", font=fonte("black", 22), fill=(40, 40, 60))
        d.text((x1 - 208, y1 + 80), "MAR/2016", font=fonte("black", 26), fill=(190, 40, 40))
        _texto_girado(img, (x0 + 150, y1 + 90), "MANUT. RAMAL 2231", fonte("xb", 24), (50, 50, 50), -4, fundo=(250, 236, 120), pad=12)
        luz = _luz([(540, 200, 900, 1300, (1.0, 0.97, 0.88), 0.7, 1.1)], (0.36, 0.33, 0.38))
        self.base_painel = _iluminar(img, luz)

    def plano_painel(self, t, lt, beat, estado):
        img = self.base_painel.copy()
        d = ImageDraw.Draw(img)
        acesos, posto, pis = self._acesos(estado, lt) + (self._pisca(t, rapido=estado.get("descendo") or estado["bpm"] > 105),)
        for q in acesos:
            cx, cy = self.cel[q]
            _brilhar(img, self.g_lamp, MAGENTA, cx, cy, 1.0 * pis)
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=MAGENTA if pis > 0.5 else MAGENTA_ESC, outline=CONTORNO, width=4)
            d.ellipse((cx - 14, cy - 20, cx + 2, cy - 6), fill=(255, 200, 230))
        if 14 in acesos:  # a fita velha continua por cima da luz
            cx, cy = self.cel[14]
            _texto_girado(img, (cx + 30, cy - 8), " INTERDITADO ", fonte("black", 20), (40, 30, 10), 18, fundo=(236, 206, 110), pad=5)
        if posto:
            x0, y0, x1, y1 = self.bt_posto
            _brilhar(img, self.g_lamp_gr, MAGENTA, (x0 + x1) / 2, (y0 + y1) / 2, 0.5 * pis)
            d.rounded_rectangle(self.bt_posto, radius=16, fill=MAGENTA if pis > 0.5 else MAGENTA_ESC, outline=CONTORNO, width=5)
            d.text((x0 + 50, y0 + 28), "POSTO", font=self.f_num_peq, fill=(255, 255, 255))
        # visor: texto da chamada piscando + hora
        lx0, ly0, lx1, ly1 = self.lcd
        if posto:
            txt = "CHAMADA: POSTO"
        elif acesos:
            txt = f"CHAMADA: QUARTO {acesos[0]:02d}"
        else:
            txt = "SEM CHAMADAS"
        cor = MAGENTA if (acesos or posto) else (90, 200, 150)
        if pis > 0.5 or not (acesos or posto):
            d.text((lx0 + 28, ly0 + 18), txt, font=self.f_lcd, fill=cor)
        d.text((lx1 - 170, ly0 + 82), estado["relogio"], font=fonte("xb", 34), fill=(90, 200, 150))
        if acesos == [14]:
            d.text((lx0 + 28, ly0 + 84), "LEITO 14 · ALA B", font=fonte("xb", 30), fill=(200, 120, 160))
        # reflexo da fluorescente passando no acrílico
        x0, y0, x1, y1 = self.PAINEL
        fx = x0 + ((t * 120) % (x1 - x0 + 400)) - 200
        cam = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cam).polygon([(fx, y0 + 20), (fx + 60, y0 + 20), (fx - 140, y1 - 20), (fx - 200, y1 - 20)], fill=26)
        img.paste((255, 255, 255), (0, 0), cam)
        # mosquito andando na borda do painel
        ang = t * 0.9
        mx, my = x1 - 40 + math.sin(ang * 1.7) * 14, y0 + 300 + (t * 40) % 700
        d.ellipse((mx - 5, my - 7, mx + 5, my + 7), fill=(20, 18, 18))
        d.line((mx - 5, my - 2, mx - 14, my - 9), fill=(20, 18, 18), width=2)
        d.line((mx + 5, my - 2, mx + 14, my - 9), fill=(20, 18, 18), width=2)
        _escurecer(img, (1 - self._fluor(t, 1.3)) * 140)
        return img

    # ================================================ DALVA (close)
    def _prep_dalva(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 260), fill=(206, 200, 186))
        d.rectangle((0, 1300, W, 1380), fill=BARRA)
        # fundo do posto desfocado: armário, quadro, painel
        d.rectangle((60, 300, 360, 900), fill=(220, 214, 200), outline=CONTORNO, width=4)
        for k in range(4):
            d.rectangle((80, 330 + k * 140, 340, 450 + k * 140), outline=(160, 150, 140), width=4)
        d.rectangle((700, 340, 1040, 600), fill=BEGE, outline=CONTORNO, width=4)
        for i in range(16):
            cx, cy = 730 + (i % 8) * 38, 420 + (i // 8) * 60
            d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(84, 70, 74))
        d.rectangle((0, 1380, W, H), fill=(150, 104, 90))
        img = img.filter(ImageFilter.GaussianBlur(9))
        _tex(img, (0, 0, W, H), 0.04, 31, 6, 6)
        luz = _luz([(540, 60, 900, 1000, (1.0, 0.96, 0.86), 0.6, 1.2)], (0.28, 0.26, 0.32))
        self.base_dalva = _iluminar(img, luz)
        self.mini_dalva = {i: (730 + (i % 8) * 38, 420 + (i // 8) * 60) for i in range(16)}

    def plano_dalva(self, t, lt, beat, estado):
        img = self.base_dalva.copy()
        d = ImageDraw.Draw(img)
        acesos, posto = self._acesos(estado, lt)
        pis = self._pisca(t, rapido=estado.get("descendo"))
        for q in acesos:
            cx, cy = self.mini_dalva[q - 1]
            _brilhar(img, self.g_lamp, MAGENTA, cx, cy, 0.9 * pis)
        g = pis if (acesos or posto) else 0.0
        _brilhar(img, self.g_lamp_gr, MAGENTA, 980, 520, 0.4 * g)
        falando = beat.get("voz") == "dalva"
        expr = beat.get("expressao", "calma")
        olhar = (-0.6, -0.1) if expr == "calma" else (0.0, 0.2)
        _rosto_dalva(img, 520, 880, 1.55, t, falando, expr, olhar=olhar, brilho_oculos=0.6 * g)
        # luz magenta pulsando no lado direito do rosto
        cam = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cam).ellipse((560, 560, 1000, 1300), fill=int(70 * g))
        img.paste(MAGENTA, (0, 0), cam.filter(ImageFilter.GaussianBlur(60)))
        _escurecer(img, (1 - self._fluor(t, 2.1)) * 140)
        return img

    # ================================================ CORREDOR (perspectiva)
    VP = (540, 860)

    def _prep_corredor(self):
        img = Image.new("RGB", (W, H), NOITE)
        d = ImageDraw.Draw(img)
        vx, vy = self.VP
        fx0, fy0, fx1, fy1 = 420, 700, 660, 1010  # fundo do corredor (o 14)
        d.polygon([(0, 0), (W, 0), (fx1, fy0), (fx0, fy0)], fill=(176, 170, 156))  # forro
        d.polygon([(0, 0), (fx0, fy0), (fx0, fy1), (0, 1500)], fill=SALMAO)  # parede esq
        d.polygon([(W, 0), (fx1, fy0), (fx1, fy1), (W, 1500)], fill=_tom(SALMAO, 0.9))  # parede dir
        d.polygon([(0, 1500), (fx0, fy1), (fx1, fy1), (W, 1500), (W, H), (0, H)], fill=PISO)  # piso
        # barras de proteção nas paredes
        d.polygon([(0, 1150), (fx0, 935), (fx0, 950), (0, 1200)], fill=BARRA)
        d.polygon([(W, 1150), (fx1, 935), (fx1, 950), (W, 1200)], fill=BARRA)
        # juntas do piso
        for k in range(1, 12):
            u = (k / 12) ** 1.8
            y = fy1 + (1500 - fy1) * u + (H - 1500) * max(0, u - 0.6) * 0
            xl = fx0 - fx0 * u
            xr = fx1 + (W - fx1) * u
            d.line((xl, y, xr, y), fill=PISO_ESC, width=2 + int(u * 3))
        for k in range(-6, 7):
            d.line((540 + k * 50, fy1, 540 + k * 260, H), fill=PISO_ESC, width=2)
        # portas: posições em profundidade (u de 0 = perto a 1 = fundo)
        self.portas = []
        numeros_esq = [2, 4, 6, 8, 10, 12]
        numeros_dir = [1, 3, 5, 7, 9, 11, 13]
        for lado, nums in ((-1, numeros_esq), (1, numeros_dir)):
            for i, q in enumerate(nums):
                u0 = 0.12 + i * 0.13 + (0.06 if lado > 0 else 0)
                u1 = u0 + 0.07
                if u1 > 0.92:
                    continue

                def P(u, yy):
                    # u: profundidade (0 perto, 1 fundo); yy: altura relativa (0 chão, 1 teto da porta)
                    xe = (0 if lado < 0 else W) + ((fx0 if lado < 0 else fx1) - (0 if lado < 0 else W)) * u
                    ychao = 1500 + (fy1 - 1500) * u
                    ytopo = 300 + (fy0 + 40 - 300) * u
                    return xe, ychao + (ytopo - ychao) * yy

                a, b, c, e = P(u0, 0), P(u1, 0), P(u1, 0.72), P(u0, 0.72)
                d.polygon([a, b, c, e], fill=(84, 110, 128), outline=CONTORNO)
                m1, m2 = P((u0 + u1) / 2 - 0.01, 0.55), P((u0 + u1) / 2 + 0.01, 0.6)
                d.rectangle((min(m1[0], m2[0]), min(m1[1], m2[1]), max(m1[0], m2[0]) + 2, max(m1[1], m2[1])), fill=(50, 60, 70))
                lamp = P((u0 + u1) / 2, 0.82)
                tam = max(6, int(24 * (1 - (u0 + u1) / 2)))
                d.ellipse((lamp[0] - tam, lamp[1] - tam * 0.7, lamp[0] + tam, lamp[1] + tam * 0.7), fill=(90, 72, 80), outline=CONTORNO)
                num = P(u0 + 0.01, 0.78)
                fsz = max(12, int(40 * (1 - u0)))
                d.text((num[0] - fsz * 0.4 if lado > 0 else num[0], num[1] - fsz), f"{q:02d}", font=fonte("black", fsz), fill=(240, 236, 226))
                self.portas.append((q, lamp, tam))
        # fundo: tapume com a porta do 14 e a fita
        d.rectangle((fx0, fy0, fx1, fy1), fill=(130, 118, 100))
        for k in range(fx0, fx1, 30):
            d.line((k, fy0, k, fy1), fill=(110, 98, 84), width=2)
        d.rectangle((490, 780, 590, 1010), fill=(70, 92, 110), outline=CONTORNO, width=3)
        d.text((520, 800), "14", font=fonte("black", 30), fill=(240, 236, 226))
        self.lamp14 = (540, 754, 16)
        d.ellipse((524, 744, 556, 764), fill=(90, 72, 80), outline=CONTORNO)
        # tubos fluorescentes no forro
        self.tubos = []
        for k in range(5):
            u = 0.1 + k * 0.19
            y = 0 + (fy0 - 0) * u ** 0.9
            hw = (540 - 120) * (1 - u) + 40
            hh = max(6, 40 * (1 - u))
            d.rectangle((540 - hw * 0.45, y + 50 * (1 - u), 540 + hw * 0.45, y + 50 * (1 - u) + hh), fill=MARFIM, outline=CONTORNO)
            self.tubos.append((540, y + 50 * (1 - u) + hh / 2, hw * 0.45, hh))
        # cadeira de rodas (dir, perto) e maca (esq)
        d.ellipse((800, 1380, 1000, 1580), outline=(40, 40, 46), width=14)
        d.line((900, 1380, 900, 1580), fill=(70, 70, 76), width=5)
        d.line((800, 1480, 1000, 1480), fill=(70, 70, 76), width=5)
        d.rectangle((840, 1200, 1060, 1290), fill=(40, 70, 110), outline=CONTORNO, width=5)
        d.rectangle((840, 1080, 880, 1290), fill=(40, 70, 110), outline=CONTORNO, width=5)
        d.line((850, 1290, 840, 1400), fill=INOX, width=8)
        d.polygon([(0, 1240), (230, 1150), (260, 1190), (0, 1310)], fill=(220, 226, 230), outline=CONTORNO)
        d.line((40, 1290, 40, 1420), fill=INOX, width=8)
        d.line((200, 1190, 200, 1300), fill=INOX, width=8)
        # placa ALA B pendurada
        _placa(d, (390, 330, 690, 400), ["ALA B · LEITOS 01–16"], (36, 70, 110), (236, 240, 246), fonte("xb", 24))
        d.line((440, 300, 440, 330), fill=INOX, width=3)
        d.line((640, 300, 640, 330), fill=INOX, width=3)
        _tex(img, (0, 0, W, H), 0.05, 41, 4, 4)
        luz = _luz([(540, 200, 700, 700, (1.0, 0.96, 0.86), 0.45, 1.2),
                    (540, 1300, 900, 600, (0.9, 0.9, 1.0), 0.25, 1.3),
                    (540, 860, 260, 260, (1.0, 0.95, 0.9), 0.2, 1.5)], (0.2, 0.19, 0.24))
        self.base_corredor = _iluminar(img, luz)

    def plano_corredor(self, t, lt, beat, estado):
        img = self.base_corredor.copy()
        d = ImageDraw.Draw(img)
        acesos, posto = self._acesos(estado, lt)
        pis = self._pisca(t, rapido=estado.get("descendo"))
        # tubos: o mais perto engasga
        for i, (cx, cy, hw, hh) in enumerate(self.tubos):
            f = self._fluor(t, i * 1.7) if i != 1 else (0.2 if (t * 7) % 1 < 0.35 else 1.0)
            _brilhar(img, self.g_tubo, (255, 248, 226), cx, cy + 30, 0.22 * f * (1 - i * 0.12))
        for q, (lx, ly), tam in self.portas:
            if q in acesos:
                _brilhar(img, self.g_lamp, MAGENTA, lx, ly, 0.9 * pis)
                d.ellipse((lx - tam, ly - tam * 0.7, lx + tam, ly + tam * 0.7), fill=MAGENTA if pis > 0.5 else MAGENTA_ESC)
        lx, ly, tam = self.lamp14
        if 14 in acesos:
            _brilhar(img, self.g_lamp, MAGENTA, lx, ly, 1.0 * pis)
            _brilhar(img, self.g_lamp_gr, MAGENTA, 540, 1300, 0.18 * pis)  # reflexo no piso
            d.ellipse((lx - tam, ly - 10, lx + tam, ly + 10), fill=MAGENTA if pis > 0.5 else MAGENTA_ESC)
        # fitas no tapume balançando com o ar-condicionado
        sw = math.sin(t * 1.4) * 6
        _fita(img, (430, 740 + sw), (650, 980 - sw), 22)
        _fita(img, (650, 740 - sw), (430, 980 + sw), 22)
        # papel no chão arrastando com a corrente de ar
        px = 300 + ((t * 30) % 300)
        d.polygon([(px, 1640), (px + 70, 1630), (px + 80, 1660), (px + 6, 1672)], fill=(220, 220, 214), outline=CONTORNO)
        _escurecer(img, (1 - self._fluor(t, 0.6)) * 120)
        return img

    # ================================================ PORTA 14 (de frente)
    PORTA = (290, 560, 790, 1620)

    def _prep_porta14(self):
        img = Image.new("RGB", (W, H), SALMAO)
        d = ImageDraw.Draw(img)
        _tex(img, (0, 0, W, H), 0.07, 51, 5, 5)
        d.rectangle((0, 1620, W, H), fill=PISO)
        d.rectangle((0, 1400, W, 1460), fill=BARRA, outline=CONTORNO, width=4)
        x0, y0, x1, y1 = self.PORTA
        d.rectangle((x0 - 34, y0 - 34, x1 + 34, y1), fill=(220, 212, 196), outline=CONTORNO, width=6)  # batente
        d.rectangle(self.PORTA, fill=(84, 110, 128), outline=CONTORNO, width=7)
        d.rectangle((x0 + 20, y0 + 20, x1 - 20, y1 - 20), outline=(66, 90, 106), width=4)
        # visor de vidro aramado, escuro
        d.rectangle((440, 700, 640, 900), fill=(20, 22, 30), outline=CONTORNO, width=6)
        for k in range(440, 640, 25):
            d.line((k, 700, k, 900), fill=(50, 54, 64), width=1)
        for k in range(700, 900, 25):
            d.line((440, k, 640, k), fill=(50, 54, 64), width=1)
        d.polygon([(450, 710), (500, 710), (455, 790)], fill=(60, 64, 80))
        # maçaneta com corrente e cadeado
        d.rounded_rectangle((690, 1060, 760, 1100), radius=12, fill=INOX, outline=CONTORNO, width=4)
        for k in range(6):
            d.ellipse((700 - k * 22, 1100 + k * 16, 724 - k * 22, 1124 + k * 16), outline=(120, 120, 126), width=5)
        d.rounded_rectangle((560, 1190, 630, 1270), radius=10, fill=(190, 150, 60), outline=CONTORNO, width=4)
        d.arc((570, 1150, 620, 1210), 180, 360, fill=INOX, width=8)
        # placa número
        d.rounded_rectangle((470, 600, 610, 670), radius=8, fill=(236, 240, 246), outline=CONTORNO, width=4)
        d.text((500, 602), "14", font=fonte("black", 56), fill=(36, 70, 110))
        # lacre de papel atravessando a fresta
        d.rectangle((760, 1000, 840, 1240), fill=(244, 240, 228), outline=(120, 110, 100), width=2)
        _texto_girado(img, (800, 1120), "LACRADO 03/2016", fonte("xb", 22), (170, 30, 30), 90)
        # placa de interdição ao lado
        d.rectangle((830, 620, 1050, 900), fill=FITA, outline=CONTORNO, width=6)
        for k in range(830, 1050, 40):
            d.polygon([(k, 620), (k + 20, 620), (k + 4, 650), (k - 16, 650)], fill=(24, 20, 18))
        _placa(d, (846, 666, 1034, 884), ["INTERDITADO", "REFORMA", "2016", "ACESSO", "PROIBIDO"], (250, 246, 236), (30, 30, 30), fonte("black", 26), raio=4, entre=1.08)
        # suporte de acrílico com a ficha
        d.rectangle((330, 960, 460, 1140), fill=(200, 214, 220), outline=CONTORNO, width=4)
        d.rectangle((344, 980, 446, 1130), fill=(244, 242, 232))
        for k in range(6):
            d.line((354, 1000 + k * 20, 436 - (k * 13) % 30, 1000 + k * 20), fill=(90, 90, 110), width=3)
        # marcas na parede de equipamento arrancado (régua de gases)
        d.rectangle((60, 760, 220, 1010), outline=_tom(SALMAO, 0.75), width=6)
        for k in range(3):
            d.ellipse((100 + k * 40, 860, 120 + k * 40, 880), fill=_tom(SALMAO, 0.6))
        # lâmpada de chamada acima da porta (domo)
        d.rectangle((490, 440, 590, 470), fill=(200, 200, 196), outline=CONTORNO, width=4)
        d.chord((490, 400, 590, 500), 180, 360, fill=(90, 72, 80), outline=CONTORNO, width=4)
        # poeira e respingos de tinta no chão
        rr = random.Random(5)
        for _ in range(60):
            x = rr.randint(0, W)
            y = rr.randint(1640, H)
            d.ellipse((x, y, x + rr.randint(4, 14), y + rr.randint(3, 8)), fill=_tom(PISO, rr.uniform(1.1, 1.4)))
        luz = _luz([(540, 300, 800, 900, (1.0, 0.96, 0.86), 0.35, 1.2),
                    (540, 1300, 700, 700, (0.8, 0.8, 0.95), 0.15, 1.3)], (0.2, 0.19, 0.24))
        self.base_porta14 = _iluminar(img, luz)
        self.poeira = [(rr.uniform(200, 880), rr.uniform(420, 1500), rr.uniform(0, 6.28), rr.uniform(2, 5)) for _ in range(40)]

    def plano_porta14(self, t, lt, beat, estado):
        img = self.base_porta14.copy()
        d = ImageDraw.Draw(img)
        acesos, _ = self._acesos(estado, lt)
        pis = self._pisca(t, rapido=estado["bpm"] > 110) if 14 in acesos else 0.0
        if pis:
            _brilhar(img, self.g_lamp_gr, MAGENTA, 540, 470, 0.55 * pis)
            d.chord((490, 400, 590, 500), 180, 360, fill=MAGENTA if pis > 0.5 else MAGENTA_ESC, outline=CONTORNO, width=4)
        # fita zebrada em X (balança de leve)
        sw = math.sin(t * 1.2) * 8
        _fita(img, (250, 620 + sw), (830, 1500 - sw), 70)
        _fita(img, (830, 640 - sw), (250, 1480 + sw), 70)
        # poeira no feixe da lâmpada
        for (px, py, ph, r) in self.poeira:
            x = px + math.sin(t * 0.7 + ph) * 30
            y = py + ((t * 14 + ph * 40) % 300) - 150
            g = 150 + int(80 * pis)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(g, int(g * 0.8), int(g * 0.9)))
        _escurecer(img, (1 - self._fluor(t, 3.1)) * 120)
        return img

    # ================================================ FICHA (POV com a prancheta)
    def _prep_ficha(self):
        img = Image.new("RGB", (W, H), (70, 92, 110))
        d = ImageDraw.Draw(img)
        for k in range(0, W, 60):
            d.line((k, 0, k + 40, H), fill=(64, 86, 102), width=3)
        img = img.filter(ImageFilter.GaussianBlur(6))
        d = ImageDraw.Draw(img)
        # prancheta
        d.rounded_rectangle((150, 620, 930, 1720), radius=26, fill=(130, 84, 50), outline=CONTORNO, width=8)
        d.rounded_rectangle((380, 590, 700, 690), radius=14, fill=INOX, outline=CONTORNO, width=6)
        d.rectangle((190, 680, 890, 1680), fill=(244, 240, 226), outline=(120, 110, 100), width=3)
        _tex(img, (190, 680, 890, 1680), 0.05, 61, 3, 3)
        d = ImageDraw.Draw(img)
        f, fg = self.f_ficha, self.f_ficha_g
        d.text((220, 700), "HOSPITAL GERAL · ALA B", font=f, fill=(36, 70, 110))
        d.line((220, 750, 860, 750), fill=(36, 70, 110), width=4)
        d.text((220, 770), "FICHA DO LEITO", font=fg, fill=(30, 30, 40))
        d.rounded_rectangle((690, 770, 860, 840), radius=10, fill=(30, 30, 40))
        d.text((716, 772), "14", font=fonte("black", 58), fill=(250, 250, 250))
        linhas = [("PACIENTE:", ""), ("INTERNAÇÃO:", "14/03/2016  03:20"), ("PRESCRIÇÃO:", "03:30 · 03:40 · 03:50"),
                  ("ALTA:", "")]
        y = 880
        for rot, val in linhas:
            d.text((220, y), rot, font=f, fill=(60, 60, 76))
            d.line((450, y + 40, 860, y + 40), fill=(150, 150, 160), width=2)
            if val:
                d.text((460, y), val, font=f, fill=(40, 40, 120))
            y += 90
        d.text((460, 880), "?", font=fonte("black", 40), fill=(170, 40, 40))
        self.alta_y = y - 90
        d.text((220, y + 10), "ASSINATURA DA ENFERMAGEM:", font=f, fill=(60, 60, 76))
        self.assin_y = y + 80
        d.line((240, y + 200, 840, y + 200), fill=(150, 150, 160), width=2)
        # carimbo
        _texto_girado(img, (700, 1560), " INTERNADO ", fonte("black", 40), (170, 40, 40), 12)
        luz = _luz([(560, 600, 800, 900, (1.0, 0.95, 0.88), 0.55, 1.1)], (0.36, 0.34, 0.4))
        self.base_ficha = _iluminar(img, luz)

    def plano_ficha(self, t, lt, beat, estado):
        img = self.base_ficha.copy()
        tens = max(0.0, (estado["bpm"] - 100) / 50)
        d = ImageDraw.Draw(img)
        # o olho do POV corre a ficha: um traço de caneta circula o campo ALTA, que está em branco
        if lt > 0.6:
            p = _ease((lt - 0.6) / 0.8)
            ay = self.alta_y
            d.arc((200, ay - 30, 880, ay + 80), -90, -90 + 360 * p, fill=MAGENTA, width=6)
        if lt > 1.5:  # o cursor do campo vazio piscando, como quem espera alguém escrever
            if int(t * 2.4) % 2 == 0:
                d.rectangle((462, self.alta_y + 4, 470, self.alta_y + 40), fill=(170, 40, 40))
        # luz magenta da lâmpada de cima pulsando
        pis = self._pisca(t)
        _brilhar(img, self.g_lamp_gr, MAGENTA, 540, 300, 0.35 * pis)
        _mao_segura(d, 230, 1600, 1.0, -1, t, tens)
        _mao_segura(d, 850, 1600, 1.0, 1, t, tens)
        _escurecer(img, (1 - self._fluor(t, 0.4)) * 100)
        return img

    # ================================================ JANELA (estacionamento)
    def _prep_janela(self):
        img = Image.new("RGB", (W, H), (10, 12, 22))
        d = ImageDraw.Draw(img)
        # céu com nuvem de chuva iluminada pela cidade
        for k in range(0, 900, 6):
            c = int(14 + 22 * (k / 900))
            d.rectangle((0, k, W, k + 6), fill=(c, c + 2, c + 14))
        # ala velha em ângulo (à esquerda): fachada com janelas
        d.polygon([(0, 200), (520, 420), (520, 1400), (0, 1500)], fill=(120, 96, 86))
        self.janelas_ala = []
        for andar in range(4):
            for col in range(4):
                u0, u1 = col / 4 + 0.03, (col + 1) / 4 - 0.05
                xa, xb = 520 * u0, 520 * u1
                def yat(x, f):
                    top = 200 + (420 - 200) * x / 520
                    bot = 1500 + (1400 - 1500) * x / 520
                    return top + (bot - top) * f
                f0, f1 = 0.08 + andar * 0.22, 0.08 + andar * 0.22 + 0.13
                poly = [(xa, yat(xa, f0)), (xb, yat(xb, f0)), (xb, yat(xb, f1)), (xa, yat(xa, f1))]
                d.polygon(poly, fill=(26, 28, 36), outline=CONTORNO)
                self.janelas_ala.append((andar, col, poly))
        self.jan14 = [p for (a, c, p) in self.janelas_ala if a == 0 and c == 2][0]
        _placa(d, (60, 1300, 420, 1370), ["ALA B · ANTIGA"], (40, 60, 90), (220, 226, 236), fonte("xb", 26))
        # estacionamento lá embaixo
        d.polygon([(520, 1150), (W, 1100), (W, 1500), (520, 1500)], fill=(36, 38, 46))
        for k in range(5):
            x = 560 + k * 110
            d.line((x, 1180, x - 40, 1480), fill=(200, 200, 190), width=4)
        rr = random.Random(8)
        for k in range(4):
            x, y = 580 + k * 110, 1260 + (k % 2) * 30
            cor = rr.choice([(150, 40, 40), (60, 70, 90), (180, 180, 186), (40, 40, 44)])
            d.rounded_rectangle((x, y, x + 90, y + 160), radius=24, fill=cor, outline=CONTORNO, width=4)
            d.rounded_rectangle((x + 12, y + 20, x + 78, y + 60), radius=10, fill=(30, 36, 50))
        # guarita e poste
        d.rectangle((940, 1160, 1060, 1290), fill=(200, 196, 180), outline=CONTORNO, width=4)
        d.rectangle((960, 1180, 1040, 1230), fill=(250, 220, 140))
        d.line((800, 1150, 800, 820), fill=(80, 84, 90), width=10)
        d.line((800, 820, 860, 820), fill=(80, 84, 90), width=8)
        # moldura da janela (interior): parede salmão, caixilho de alumínio, persiana
        moldura = Image.new("L", (W, H), 255)
        ImageDraw.Draw(moldura).rectangle((90, 300, 990, 1480), fill=0)
        parede = Image.new("RGB", (W, H), SALMAO)
        _tex(parede, (0, 0, W, H), 0.06, 71, 5, 5)
        dp = ImageDraw.Draw(parede)
        dp.rectangle((0, 1560, W, 1620), fill=BARRA)
        dp.rectangle((0, 1620, W, H), fill=PISO)
        img.paste(parede, (0, 0), moldura)
        d = ImageDraw.Draw(img)
        d.rectangle((90, 300, 990, 1480), outline=(150, 156, 164), width=22)
        d.line((540, 300, 540, 1480), fill=(150, 156, 164), width=18)
        d.rectangle((70, 1480, 1010, 1520), fill=(214, 210, 200), outline=CONTORNO, width=4)  # peitoril
        for k in range(12):
            d.rectangle((100, 312 + k * 22, 980, 330 + k * 22), fill=(220, 214, 196), outline=(150, 140, 126))
        _texto_girado(img, (790, 1430), "NÃO ABRIR · TRAVA DE SEGURANÇA", fonte("xb", 22), (200, 40, 40), 0, fundo=(244, 240, 228), pad=8)
        luz = _luz([(540, 1700, 900, 500, (1.0, 0.95, 0.86), 0.35, 1.2),
                    (800, 840, 300, 300, (0.9, 0.95, 1.0), 0.6, 1.5)], (0.55, 0.55, 0.62))
        self.base_janela = _iluminar(img, luz)
        self.gotas = [(rr.uniform(110, 970), rr.uniform(0, 1), rr.uniform(0.6, 1.4)) for _ in range(90)]

    def plano_janela(self, t, lt, beat, estado):
        img = self.base_janela.copy()
        d = ImageDraw.Draw(img)
        # luz do poste (LED frio) pulsando de leve
        _brilhar(img, self.g_lamp, LED_FRIO, 850, 830, 0.55 + 0.05 * math.sin(t * 9))
        # janela do 14 na ala velha: brilho magenta e, com vulto, alguém parado de pé
        acesos, _ = self._acesos(estado, lt)
        pis = self._pisca(t) if 14 in acesos or estado.get("vulto") else 0
        poly = self.jan14
        cx = sum(p[0] for p in poly) / 4
        cy = sum(p[1] for p in poly) / 4
        d.polygon(poly, fill=_tom(MAGENTA, 0.25 + 0.3 * pis), outline=CONTORNO)
        _brilhar(img, self.g_lamp, MAGENTA, cx, cy, 0.35 * pis + 0.15)
        if estado.get("vulto") or beat.get("vulto"):
            ap = _ease(lt / 0.8)
            v = (int(14 * ap + 60 * (1 - ap)),) * 3
            d.ellipse((cx - 14, cy - 66, cx + 14, cy - 38), fill=v)
            d.rounded_rectangle((cx - 22, cy - 38, cx + 22, cy + 50), radius=12, fill=v)
        # vigia com a lanterna apontando para cima
        vx, vy = 880, 1320
        d.ellipse((vx - 14, vy - 60, vx + 14, vy - 32), fill=(40, 36, 34))
        d.rounded_rectangle((vx - 20, vy - 32, vx + 20, vy + 30), radius=8, fill=(30, 40, 70))
        ang = -2.3 + math.sin(t * 1.3) * 0.08
        bx, by = vx + math.cos(ang) * 600, vy + math.sin(ang) * 600
        cam = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cam).polygon([(vx - 4, vy - 20), (bx - 60, by), (bx + 60, by)], fill=40)
        img.paste((255, 250, 220), (0, 0), cam.filter(ImageFilter.GaussianBlur(6)))
        _brilhar(img, self.g_lanterna, (255, 250, 220), vx - 6, vy - 24, 0.9)
        # chuva no vidro
        for (gx, gy, v) in self.gotas:
            y = 310 + ((gy + t * 0.25 * v) % 1) * 1160
            d.line((gx, y, gx - 2, y + 26 * v), fill=(170, 180, 200), width=2)
        # reflexo do corredor no vidro
        cam = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cam).rectangle((620, 360, 960, 420), fill=30)
        img.paste(MARFIM, (0, 0), cam.filter(ImageFilter.GaussianBlur(10)))
        return img

    # ================================================ QUARTO 14 (pela fresta)
    def _prep_quarto14(self):
        img = Image.new("RGB", (W, H), (34, 30, 38))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 1180), fill=(70, 52, 52))  # parede salmão no escuro
        d.rectangle((0, 1180, W, H), fill=(44, 46, 58))
        # janela com persiana e luz do poste entrando
        d.rectangle((640, 340, 980, 860), fill=(60, 70, 96), outline=CONTORNO, width=8)
        for k in range(14):
            d.rectangle((650, 350 + k * 36, 970, 370 + k * 36), fill=(30, 32, 44))
        # calendário velho descascando
        d.rectangle((180, 380, 360, 600), fill=(200, 190, 170), outline=CONTORNO, width=4)
        d.rectangle((180, 380, 360, 440), fill=(150, 50, 50))
        d.text((200, 390), "MARÇO 2016", font=fonte("black", 26), fill=(250, 240, 230))
        for r_ in range(4):
            for c_ in range(6):
                d.rectangle((194 + c_ * 27, 460 + r_ * 32, 214 + c_ * 27, 480 + r_ * 32), outline=(120, 110, 100), width=2)
        d.line((290, 520, 316, 548), fill=(200, 30, 30), width=5)
        d.line((316, 520, 290, 548), fill=(200, 30, 30), width=5)
        # cama hospitalar embrulhada em plástico
        d.rectangle((200, 1040, 860, 1180), fill=(150, 156, 164), outline=CONTORNO, width=6)
        d.rectangle((180, 820, 230, 1300), fill=INOX, outline=CONTORNO, width=4)  # cabeceira
        d.rectangle((830, 900, 880, 1300), fill=INOX, outline=CONTORNO, width=4)
        d.rounded_rectangle((220, 920, 850, 1060), radius=30, fill=(200, 210, 214), outline=CONTORNO, width=5)  # colchão
        d.rounded_rectangle((240, 880, 420, 960), radius=26, fill=(214, 220, 224), outline=CONTORNO, width=4)  # travesseiro
        d.line((260, 1060, 820, 1060), fill=(90, 96, 104), width=6)
        # grade lateral
        d.rectangle((400, 990, 760, 1010), fill=INOX, outline=CONTORNO, width=3)
        for k in range(5):
            d.line((420 + k * 80, 1010, 420 + k * 80, 1080), fill=INOX, width=6)
        for k in range(2):
            d.ellipse((240 + k * 560, 1290, 290 + k * 560, 1340), fill=(30, 30, 30))
        # entulho: sacos, lata de tinta, escada de pintor
        d.rectangle((40, 1260, 200, 1400), fill=(180, 170, 150), outline=CONTORNO, width=4)
        d.text((60, 1300), "CIMENTO", font=fonte("black", 26), fill=(80, 70, 60))
        d.ellipse((900, 1300, 1020, 1340), fill=(200, 200, 204), outline=CONTORNO, width=3)
        d.rectangle((900, 1320, 1020, 1440), fill=(210, 210, 214), outline=CONTORNO, width=4)
        d.line((900, 1330, 1020, 1330), fill=(200, 60, 60), width=6)
        d.line((960, 700, 900, 1280), fill=(150, 120, 80), width=12)
        d.line((1040, 700, 1060, 1280), fill=(150, 120, 80), width=12)
        for k in range(6):
            y = 780 + k * 90
            d.line((960 - (y - 700) * 0.1, y, 1040 + (y - 700) * 0.035, y), fill=(150, 120, 80), width=8)
        _tex(img, (0, 0, W, H), 0.08, 81, 4, 4)
        luz = _luz([(810, 600, 500, 900, (0.6, 0.7, 1.0), 0.6, 1.2),
                    (540, 1000, 500, 300, (0.7, 0.75, 1.0), 0.3, 1.3)], (0.32, 0.30, 0.40))
        self.base_quarto14 = _iluminar(img, luz)
        # faixas de luz da persiana (sobreposição pronta)
        faixa = Image.new("L", (W, H), 0)
        df = ImageDraw.Draw(faixa)
        for k in range(9):
            y = 900 + k * 70
            df.polygon([(600, y - 500), (980, y - 500), (700, y + 30), (60, y + 30)], fill=24)
        self.faixas = faixa.filter(ImageFilter.GaussianBlur(4))
        # fresta: máscara escura com o batente e as fitas por cima
        fr = Image.new("RGBA", (W, H), (8, 8, 10, 255))
        dfr = ImageDraw.Draw(fr)
        dfr.polygon([(170, 260), (930, 220), (960, 1680), (130, 1720)], fill=(0, 0, 0, 0))
        self.fresta = fr.filter(ImageFilter.GaussianBlur(14))

    def _pera(self, d, img, px, py, ang, comp, t, acesa, esc=1.0):
        ex = px + math.sin(ang) * comp
        ey = py + math.cos(ang) * comp
        d.line((px, py, ex, ey), fill=(190, 190, 196), width=int(6 * esc))
        d.rounded_rectangle((ex - 26 * esc, ey, ex + 26 * esc, ey + 110 * esc), radius=int(24 * esc), fill=(200, 200, 196),
                            outline=CONTORNO, width=max(3, int(5 * esc)))
        cor = MAGENTA if acesa else (120, 40, 60)
        if acesa:
            _brilhar(img, self.g_lamp, MAGENTA, ex, ey + 40 * esc, 0.8)
        d.ellipse((ex - 16 * esc, ey + 24 * esc, ex + 16 * esc, ey + 56 * esc), fill=cor, outline=CONTORNO, width=max(2, int(4 * esc)))

    def plano_quarto14(self, t, lt, beat, estado):
        img = self.base_quarto14.copy()
        d = ImageDraw.Draw(img)
        # carro passando lá fora: as faixas da persiana deslizam
        desl = int(((t * 80) % 400) - 200)
        img.paste((180, 196, 255), (desl, 0), self.faixas)
        # plástico da cama brilhando (respira com o ar)
        for k in range(5):
            x = 260 + k * 120 + math.sin(t * 1.5 + k) * 10
            d.arc((x, 930, x + 140, 1040), 200, 320, fill=(240, 246, 255), width=4)
        d.line((300, 905 + math.sin(t * 2) * 4, 400, 900), fill=(250, 250, 255), width=3)
        # afundado no colchão
        d.ellipse((520, 960, 700, 1010), fill=(170, 178, 186))
        # campainha balançando na grade
        acesos, _ = self._acesos(estado, lt)
        ang = math.sin(t * 3.1) * 0.5 * math.exp(-((lt % 6) * 0.15))
        self._pera(d, img, 560, 1000, ang, 150, t, 14 in acesos and self._pisca(t) > 0.5)
        # poeira no ar
        for k in range(26):
            x = (k * 97 + t * 10 * (1 + k % 3)) % W
            y = 400 + (k * 173 + math.sin(t + k) * 20) % 1100
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(170, 180, 210))
        img.paste(self.fresta, (0, 0), self.fresta)
        sw = math.sin(t * 1.3) * 6
        _fita(img, (-40, 300 + sw), (1120, 520 - sw), 80)
        _fita(img, (-40, 1500 - sw), (1120, 1300 + sw), 80)
        return img

    # ================================================ PERA (campainha, close)
    def _prep_pera(self):
        img = Image.new("RGB", (W, H), (180, 190, 196))
        d = ImageDraw.Draw(img)
        for k in range(10):
            d.arc((-200 + k * 140, 200 + k * 30, 600 + k * 140, 1400 + k * 30), 190, 300, fill=(150, 160, 170), width=10)
        _tex(img, (0, 0, W, H), 0.05, 91, 8, 8)
        d.rectangle((0, 1460, W, 1520), fill=INOX, outline=CONTORNO, width=5)  # grade
        luz = _luz([(900, 300, 900, 1400, (0.65, 0.75, 1.0), 0.6, 1.1)], (0.22, 0.22, 0.30))
        self.base_pera = _iluminar(img, luz)

    def plano_pera(self, t, lt, beat, estado):
        img = self.base_pera.copy()
        d = ImageDraw.Draw(img)
        for k in range(6):
            x = 100 + k * 160 + math.sin(t * 1.2 + k) * 12
            d.arc((x, 500, x + 260, 900), 200, 330, fill=(236, 244, 255), width=6)
        acesos, _ = self._acesos(estado, lt)
        ang = math.sin(t * 2.6) * 0.35 if not beat.get("ari") else math.sin(t * 9.0) * 0.02
        self._pera(d, img, 520, 380, ang, 380, t, (bool(acesos) and self._pisca(t) > 0.5) or not acesos, esc=3.0)
        if beat.get("ari"):  # a mão do seu Ari (13), manga da camisola, apertando a campainha
            aperta = 0.5 + 0.5 * math.sin(t * 9.0)
            hx, hy = 520 + math.sin(ang) * 380, 930 + 10 * aperta
            d.rounded_rectangle((hx - 80, hy + 80, hx + 80, H + 40), radius=60, fill=(176, 204, 222), outline=CONTORNO, width=8)
            for k in range(5):
                d.ellipse((hx - 60 + k * 26, hy + 200 + k * 70, hx - 44 + k * 26, hy + 216 + k * 70), fill=(120, 150, 180))
            d.rounded_rectangle((hx - 86, hy - 40, hx + 86, hy + 130), radius=56, fill=(206, 168, 140), outline=CONTORNO, width=8)
            for k in range(4):  # dedos fechados em volta da pera
                d.rounded_rectangle((hx - 78 + k * 40, hy - 70 - 8 * aperta, hx - 44 + k * 40, hy + 20), radius=16,
                                    fill=(196, 158, 130), outline=CONTORNO, width=6)
            d.line((hx - 70, hy + 60, hx + 70, hy + 50), fill=(160, 120, 100), width=4)
            # pulseira de internação do 13
            d.rounded_rectangle((hx - 84, hy + 150, hx + 84, hy + 206), radius=12, fill=(246, 246, 240), outline=CONTORNO, width=5)
            d.text((hx - 60, hy + 156), "LEITO 13", font=fonte("black", 34), fill=(36, 70, 110))
        if beat.get("mao"):
            p = _ease(lt / 1.6)
            hx, hy = 980 - 260 * p, 1900 - 500 * p
            d.rounded_rectangle((hx - 90, hy, hx + 90, hy + 600), radius=60, fill=MANGA, outline=CONTORNO, width=8)
            d.rounded_rectangle((hx - 80, hy - 140, hx + 80, hy + 60), radius=60, fill=PELE, outline=CONTORNO, width=8)
            d.rounded_rectangle((hx - 70, hy - 260, hx - 26, hy - 100), radius=22, fill=PELE, outline=CONTORNO, width=7)
        return img

    # ================================================ MEDICAÇÃO
    def _prep_medicacao(self):
        img = Image.new("RGB", (W, H), (226, 226, 218))
        d = ImageDraw.Draw(img)
        # azulejo branco
        for y in range(0, 1200, 90):
            for x in range(0, W, 90):
                d.rectangle((x, y, x + 88, y + 88), fill=(222, 224, 216), outline=(190, 192, 186), width=2)
        d.rectangle((0, 1200, W, H), fill=SALMAO_ESC)
        # gaveteiro com etiquetas
        d.rectangle((60, 300, 620, 860), fill=(206, 210, 214), outline=CONTORNO, width=6)
        rr = random.Random(12)
        for r_ in range(6):
            for c_ in range(4):
                x, y = 80 + c_ * 135, 320 + r_ * 90
                d.rectangle((x, y, x + 125, y + 80), fill=rr.choice([(80, 140, 200), (230, 200, 70), (220, 110, 90), (110, 180, 130)]),
                            outline=CONTORNO, width=3)
                d.rectangle((x + 20, y + 14, x + 105, y + 40), fill=(244, 244, 238))
                d.line((x + 28, y + 27, x + 90 - rr.randint(0, 30), y + 27), fill=(60, 60, 70), width=3)
        # geladeira de vacina
        d.rectangle((700, 300, 1020, 1000), fill=(236, 238, 240), outline=CONTORNO, width=6)
        d.rectangle((730, 340, 990, 620), fill=(170, 200, 220), outline=CONTORNO, width=4)
        for k in range(3):
            d.line((740, 420 + k * 70, 980, 420 + k * 70), fill=INOX, width=4)
        d.rectangle((760, 660, 960, 730), fill=(30, 30, 34), outline=CONTORNO, width=4)
        # placa
        _placa(d, (90, 180, 610, 270), ["SALA DE MEDICAÇÃO", "ACESSO RESTRITO"], (36, 70, 110), (236, 240, 246), fonte("black", 30))
        # bancada inox
        d.rectangle((0, 1060, W, 1120), fill=INOX, outline=CONTORNO, width=6)
        d.rectangle((0, 1120, W, H), fill=(196, 200, 204), outline=CONTORNO, width=5)
        for k in range(0, W, 270):
            d.line((k, 1120, k, H), fill=(150, 154, 160), width=4)
            d.rectangle((k + 110, 1180, k + 160, 1200), fill=INOX, outline=CONTORNO, width=2)
        # caixa de descarte amarela
        d.polygon([(60, 900), (260, 900), (240, 1064), (80, 1064)], fill=(240, 200, 50), outline=CONTORNO)
        d.text((86, 960), "DESCARTE", font=fonte("black", 30), fill=(40, 30, 10))
        # torneira e pia
        d.rectangle((820, 1040, 1040, 1070), fill=(130, 136, 144), outline=CONTORNO, width=3)
        d.line((930, 900, 930, 960, 880, 980), fill=INOX, width=16)
        # bandeja com copinhos
        d.rounded_rectangle((300, 1000, 760, 1080), radius=14, fill=(150, 170, 186), outline=CONTORNO, width=5)
        for k in range(5):
            x = 330 + k * 80
            d.polygon([(x, 960), (x + 50, 960), (x + 44, 1030), (x + 6, 1030)], fill=(240, 246, 250), outline=CONTORNO)
        # o copinho do 14, na frente, com etiqueta de esparadrapo
        d.polygon([(420, 1210), (660, 1210), (630, 1520), (450, 1520)], fill=(242, 246, 250), outline=CONTORNO)
        d.ellipse((420, 1180, 660, 1240), fill=(220, 226, 232), outline=CONTORNO, width=5)
        for k, (cx, cy, c) in enumerate(((510, 1206, (236, 236, 236)), (560, 1214, (240, 190, 70)), (590, 1202, (200, 80, 90)))):
            d.ellipse((cx - 22, cy - 12, cx + 22, cy + 12), fill=c, outline=CONTORNO, width=3)
        d.rectangle((420, 1300, 660, 1420), fill=(244, 236, 214), outline=(150, 140, 120), width=3)
        d.text((436, 1310), "LEITO 14", font=fonte("black", 44), fill=(30, 30, 40))
        d.text((436, 1362), "03:40", font=fonte("black", 44), fill=(180, 30, 40))
        _tex(img, (0, 0, W, H), 0.04, 101, 4, 4)
        luz = _luz([(540, 1000, 700, 600, (1.0, 0.97, 0.9), 0.55, 1.1),
                    (540, 0, 900, 800, (0.95, 1.0, 1.0), 0.4, 1.2)], (0.30, 0.30, 0.34))
        self.base_medicacao = _iluminar(img, luz)

    def plano_medicacao(self, t, lt, beat, estado):
        img = self.base_medicacao.copy()
        d = ImageDraw.Draw(img)
        # termômetro da geladeira piscando
        temp = "4,2°C" if (t % 2) < 1.6 else "4,3°C"
        d.text((790, 670), temp, font=fonte("black", 46), fill=(120, 240, 160))
        # gota caindo da torneira
        gy = 980 + ((t * 1.3) % 1) ** 2 * 60
        d.ellipse((874, gy, 886, gy + 16), fill=(180, 220, 250))
        # luz magenta entrando pela porta (corredor) à direita
        acesos, posto = self._acesos(estado, lt)
        g = self._pisca(t) if (acesos or posto) else 0
        _brilhar(img, self.g_lamp_gr, MAGENTA, 1080, 1300, 0.3 * g)
        # sombra do POV passando e a mão chegando perto do copinho
        _escurecer(img, (1 - self._fluor(t, 2.7)) * 130)
        return img

    # ================================================ COPA
    def _prep_copa(self):
        img = Image.new("RGB", (W, H), (216, 214, 200))
        d = ImageDraw.Draw(img)
        for y in range(700, 1200, 70):
            for x in range(0, W, 70):
                d.rectangle((x, y, x + 68, y + 68), fill=(226, 230, 226), outline=(186, 190, 186), width=2)
        d.rectangle((0, 0, W, 700), fill=SALMAO)
        _tex(img, (0, 0, W, 700), 0.06, 111, 5, 5)
        d = ImageDraw.Draw(img)
        # armário alto
        d.rectangle((40, 260, 560, 560), fill=(196, 160, 120), outline=CONTORNO, width=6)
        d.line((300, 260, 300, 560), fill=CONTORNO, width=4)
        for x in (270, 330):
            d.rectangle((x - 6, 380, x + 6, 440), fill=INOX)
        # mural de cortiça com escala e a foto de 2016
        d.rectangle((600, 250, 1040, 640), fill=(170, 120, 74), outline=CONTORNO, width=6)
        d.rectangle((620, 270, 820, 520), fill=(244, 244, 236), outline=(90, 90, 90), width=2)
        d.text((632, 280), "ESCALA", font=fonte("black", 26), fill=(36, 70, 110))
        d.text((632, 310), "NOTURNA · DEZ", font=fonte("xb", 18), fill=(36, 70, 110))
        for k in range(8):
            d.line((632, 350 + k * 20, 800 - (k * 23) % 60, 350 + k * 20), fill=(90, 90, 100), width=3)
        d.rectangle((640, 460, 800, 476), fill=(255, 230, 90))  # DALVA marcada todas as noites
        # foto da equipe
        d.rectangle((850, 300, 1020, 450), fill=(240, 236, 220), outline=(90, 90, 90), width=3)
        d.rectangle((862, 312, 1008, 412), fill=(150, 160, 150))
        for k in range(4):
            x = 880 + k * 34
            d.ellipse((x - 12, 340, x + 12, 364), fill=(120, 90, 70))
            d.rectangle((x - 14, 364, x + 14, 412), fill=(70, 110, 120) if k != 2 else VINHO)
        d.text((866, 418), "EQUIPE 2016", font=fonte("black", 22), fill=(30, 30, 30))
        d.ellipse((928, 292, 942, 306), fill=(30, 90, 200))
        _placa(d, (620, 540, 1020, 620), ["COPA · FUNCIONÁRIOS"], (36, 70, 110), (236, 240, 246), fonte("xb", 26))
        # bancada com micro-ondas, garrafa térmica e pia
        d.rectangle((0, 1160, W, 1220), fill=(70, 66, 70), outline=CONTORNO, width=5)
        d.rectangle((0, 1220, W, H), fill=(196, 160, 120), outline=CONTORNO, width=5)
        for k in range(0, W, 270):
            d.line((k, 1220, k, H), fill=(150, 120, 90), width=4)
        d.rectangle((60, 880, 420, 1160), fill=(230, 230, 226), outline=CONTORNO, width=6)
        d.rectangle((80, 910, 300, 1130), fill=(30, 34, 40), outline=CONTORNO, width=4)
        d.rectangle((320, 920, 400, 970), fill=(16, 20, 18), outline=CONTORNO, width=3)
        self.relogio_micro = (326, 924)
        for k in range(3):
            d.rectangle((330, 990 + k * 46, 390, 1024 + k * 46), fill=(200, 200, 196), outline=CONTORNO, width=2)
        # garrafa térmica
        d.rounded_rectangle((470, 940, 560, 1160), radius=20, fill=(190, 40, 46), outline=CONTORNO, width=5)
        d.rectangle((486, 900, 544, 950), fill=(40, 40, 44), outline=CONTORNO, width=4)
        luz = _luz([(540, 200, 800, 800, (1.0, 0.97, 0.88), 0.55, 1.1),
                    (200, 1020, 300, 300, (0.9, 0.95, 1.0), 0.25, 1.4)], (0.30, 0.28, 0.32))
        self.base_copa = _iluminar(img, luz)

    def plano_copa(self, t, lt, beat, estado):
        img = self.base_copa.copy()
        d = ImageDraw.Draw(img)
        # relógio do micro-ondas: dois pontos piscando
        hh = estado["relogio"].replace(":", ":" if (t % 1) < 0.5 else " ")
        d.text(self.relogio_micro, hh, font=fonte("black", 30), fill=(120, 240, 160))
        # Dalva de perfil-três-quartos, mexendo o café, olhando o relógio
        falando = beat.get("voz") == "dalva"
        expr = beat.get("expressao", "seria")
        _rosto_dalva(img, 800, 880, 1.0, t, falando, expr, olhar=(-0.4, -0.4))
        # caneca na mão com colher mexendo
        cx, cy = 690, 1180
        d.rounded_rectangle((cx - 50, cy - 80, cx + 50, cy + 20), radius=12, fill=(240, 240, 236), outline=CONTORNO, width=5)
        d.text((cx - 16, cy - 66), "D", font=fonte("black", 40), fill=VINHO)
        ang = t * 4.0
        sx, sy = cx + math.cos(ang) * 20, cy - 80 + math.sin(ang) * 6
        d.line((sx, sy, sx + 30, sy - 110), fill=INOX, width=8)
        d.rounded_rectangle((cx + 20, cy - 60, cx + 120, cy + 10), radius=30, fill=PELE_DALVA, outline=CONTORNO, width=6)
        # vapor subindo
        for k in range(4):
            fase = (t * 0.6 + k * 0.25) % 1
            vy = cy - 100 - fase * 260
            vx = cx - 10 + math.sin(t * 2 + k) * 24
            g = int(200 * (1 - fase))
            cam = Image.new("L", (W, H), 0)
            ImageDraw.Draw(cam).ellipse((vx - 30, vy - 40, vx + 30, vy + 40), fill=max(0, g // 4))
            img.paste((250, 250, 250), (0, 0), cam.filter(ImageFilter.GaussianBlur(10)))
        acesos, posto = self._acesos(estado, lt)
        g = self._pisca(t) if (acesos or posto) else 0
        _brilhar(img, self.g_lamp_gr, MAGENTA, 0, 900, 0.3 * g)  # chamada piscando pela porta
        _escurecer(img, (1 - self._fluor(t, 1.9)) * 120)
        return img

    # ================================================ ESCADA DE SERVIÇO
    def _prep_escada(self):
        img = Image.new("RGB", (W, H), _tom(SALMAO, 0.8))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1100, W, H), fill=BARRA)
        # lance subindo (degraus em diagonal)
        for k in range(12):
            x0 = 120 + k * 70
            y0 = 1700 - k * 90
            d.rectangle((x0, y0, W, y0 + 90), fill=(150, 150, 156), outline=CONTORNO, width=4)
            d.rectangle((x0, y0, W, y0 + 16), fill=(230, 200, 60))  # faixa antiderrapante
        # corrimão
        d.line((60, 1500, 940, 560), fill=INOX, width=18)
        d.line((60, 1500, 60, 1720), fill=INOX, width=14)
        for k in range(6):
            x = 140 + k * 160
            y = 1415 - k * 171
            d.line((x, y, x, y + 200), fill=INOX, width=8)
        # número do andar pintado
        d.text((90, 300), "4", font=fonte("black", 260), fill=(240, 236, 226))
        d.text((90, 590), "ALA B · INTERDITADA", font=fonte("black", 38), fill=(240, 236, 226))
        # porta corta-fogo (patamar, alto à direita)
        self.porta_cf = (700, 220, 1040, 700)
        d.rectangle((690, 210, 1050, 710), fill=(40, 34, 40))
        _placa(d, (60, 700, 520, 790), ["PORTA CORTA-FOGO", "MANTENHA FECHADA"], (200, 40, 40), (250, 240, 236), fonte("black", 26))
        # placa SAÍDA (verde)
        d.rectangle((380, 160, 640, 240), fill=(20, 80, 40), outline=CONTORNO, width=4)
        d.text((410, 170), "SAÍDA ↓", font=fonte("black", 48), fill=VERDE_SAIDA)
        _tex(img, (0, 0, W, H), 0.07, 121, 4, 4)
        luz = _luz([(510, 200, 600, 700, (0.5, 1.0, 0.7), 0.35, 1.3),
                    (300, 1200, 700, 900, (1.0, 0.95, 0.86), 0.35, 1.2)], (0.2, 0.2, 0.24))
        self.base_escada = _iluminar(img, luz)

    def plano_escada(self, t, lt, beat, estado):
        img = self.base_escada.copy()
        d = ImageDraw.Draw(img)
        # porta corta-fogo fechando sozinha devagar
        x0, y0, x1, y1 = self.porta_cf
        ab = 0.55 * (1 - _ease(lt / 3.0))
        xm = x0 + (x1 - x0) * ab
        d.polygon([(xm, y0), (x1, y0), (x1, y1), (xm, y1)], fill=(170, 40, 40), outline=CONTORNO)
        d.rectangle((xm + 30, (y0 + y1) / 2 - 10, xm + 110, (y0 + y1) / 2 + 10), fill=INOX)
        if ab > 0.05:
            acesos, posto = self._acesos(estado, lt)
            g = self._pisca(t) if (acesos or posto) else 0.2
            _brilhar(img, self.g_lamp, MAGENTA, (x0 + xm) / 2, (y0 + y1) / 2, 0.5 * g * ab * 2)
        _brilhar(img, self.g_saida, VERDE_SAIDA, 510, 200, 0.35 + 0.05 * math.sin(t * 5))
        _escurecer(img, (1 - self._fluor(t, 0.9)) * 160)
        return img

    # ------------------------------------------------ entrada
    def desenhar(self, plano, t, lt, beat, estado):
        img = getattr(self, f"plano_{plano}")(t, lt, beat, estado)
        img.paste(self.vinheta, (0, 0), self.vinheta)
        return img
