"""Miniatura padrão do canal (1080x1920), igual em todo vídeo (decisão do Pedro, 22/dez):
logo do canal no topo, título curto grande e a pílula âmbar "PARTE N", sobre a cena mais forte do episódio
desenhada limpa (sem legenda nem contadores).

Uso:
  python -m fabrica.capa episodios/<serie>/parte-NN.json <saida.jpg> [video.mp4]

No episódio:
  "post.titulo_capa"  título curto (até ~3 palavras); sem ele, vale o nome da série ("titulo_serie").
  "post.capa_segundo" segundo do vídeo com a imagem mais forte (padrão: 72% da história).
  "post.capa_beat"    (opcional) índice do beat usado como fundo, no lugar de capa_segundo.

TikTok: a API só aceita como capa um quadro do próprio vídeo. anexar_capa() põe a miniatura como os últimos
0,3 s do vídeo e devolve o milissegundo desse quadro (videoCoverTimestampMs).
"""
import importlib
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

from fabrica import visual

AMBAR = (255, 183, 3)
TEAL = (64, 224, 208)
ESCURO = (8, 6, 14)
W, H = 1080, 1920
LOGO = os.path.join(os.path.dirname(__file__), "..", "marca", "avatar-escolha-errada.png")
CAPA_S = 0.3  # duração da miniatura no fim do vídeo (TikTok)


def titulo_curto(ep):
    return (ep["post"].get("titulo_capa") or ep.get("titulo_serie") or ep["serie"].replace("-", " ")).upper()


def _fundo_da_cena(ep):
    """Desenha a cena do beat mais forte sem HUD nem legenda (o mesmo desenho do vídeo)."""
    from fabrica import render
    cen = importlib.import_module(f"fabrica.cenas.{ep['cenario']}").Cenario()
    tempos, fim, _ = render.calcular_tempos(ep)
    enq = render.enquadramentos(ep, cen)
    alvo = ep["post"].get("capa_beat")
    if alvo is None:
        seg = ep["post"].get("capa_segundo")
        seg = fim * 0.72 if seg is None else seg
        alvo = max((i for i, tm in enumerate(tempos) if tm["inicio"] <= seg and tm["dur"] > 0), default=0)
    estado = {"letreiro": "", "relogio": "00:00", "bpm": 90, "med": 0, "med_ini": 0, "med_alvo": 0, "med_parado": True}
    estado.update(getattr(cen, "ESTADO_INICIAL", {}))
    if ep.get("medidor"):
        estado["med"] = estado["med_ini"] = estado["med_alvo"] = ep["medidor"].get("inicio", 0)
    for b, tm in zip(ep["beats"][: alvo + 1], tempos):  # o estado do cenário chega igual ao do vídeo
        estado["relogio"] = b.get("relogio", estado["relogio"])
        estado["bpm"] = b.get("bpm", estado["bpm"])
        if hasattr(cen, "inicio_beat"):
            cen.inicio_beat(b, estado)
        if "medidor" in b:
            estado["med"] = estado["med_ini"] = estado["med_alvo"] = b["medidor"]
    b, tm = ep["beats"][alvo], tempos[alvo]
    estado["dur_beat"] = tm["dur"]
    lt = min(tm["dur"] * 0.6, 2.5)
    img = render.enquadrar(cen.desenhar(b["plano"], tm["inicio"] + lt, lt, b, estado), enq[alvo], 0.6, 1.05)
    acab = visual.Acabamento(curvatura=getattr(cen, "CURVATURA", 0.07), grao=getattr(cen, "GRAO", 7.0),
                             poeira=getattr(cen, "POEIRA", 28))
    return acab.aplicar(img, tm["inicio"] + lt).convert("RGB")


def _fundo_do_video(ep, video):
    seg = ep["post"].get("capa_segundo")
    if seg is None:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    video], capture_output=True, text=True).stdout or 60)
        seg = round((dur - 10) * 0.72, 1)
    quadro = video + ".capa.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(seg), "-i", video, "-frames:v", "1", quadro], check=True)
    return Image.open(quadro).convert("RGB").resize((W, H))


def _texto_ajustado(dr, txt, tam_max, largura):
    tam = tam_max
    f = visual.fonte("anton", tam)
    while dr.textlength(txt, font=f) > largura and tam > 60:
        tam -= 6
        f = visual.fonte("anton", tam)
    return f, tam


def _quebrar(dr, txt, largura, tam):
    """Até 2 linhas, cada uma cabendo na largura com a fonte grande."""
    f = visual.fonte("anton", tam)
    if dr.textlength(txt, font=f) <= largura or " " not in txt:
        return [txt]
    palavras = txt.split()
    melhor = None
    for i in range(1, len(palavras)):
        a, b = " ".join(palavras[:i]), " ".join(palavras[i:])
        pior = max(dr.textlength(a, font=f), dr.textlength(b, font=f))
        if melhor is None or pior < melhor[0]:
            melhor = (pior, [a, b])
    return melhor[1]


def montar(ep, fundo):
    """Aplica o modelo padrão do canal sobre o fundo."""
    im = fundo.convert("RGB").resize((W, H))
    # escurece embaixo (área do título) e um pouco em cima (logo)
    grad = Image.new("L", (1, H))
    for y in range(H):
        baixo = (y - H * 0.40) / (H * 0.22)
        cima = (H * 0.12 - y) / (H * 0.12)
        grad.putpixel((0, y), int(max(0, min(235, max(baixo, cima * 0.75) * 255))))
    im = Image.composite(Image.new("RGB", (W, H), ESCURO), im, grad.resize((W, H)))
    dr = ImageDraw.Draw(im)

    # topo: logo + nome do canal
    try:
        logo = Image.open(LOGO).convert("RGBA").resize((128, 128))
        masc = Image.new("L", (128, 128), 0)
        ImageDraw.Draw(masc).rounded_rectangle([0, 0, 127, 127], radius=30, fill=255)
        im.paste(logo, (56, 64), masc)
    except OSError:
        pass
    f_canal = visual.fonte("anton", 72)
    dr.text((206, 70), "ESCOLHA ERRADA", font=f_canal, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
    f_sub = visual.fonte("black", 34)
    dr.text((208, 152), "HISTÓRIA DE TERROR · VOCÊ DECIDE", font=f_sub, fill=TEAL, stroke_width=3,
            stroke_fill=(0, 0, 0))

    # título curto, grande, até 2 linhas
    titulo = titulo_curto(ep)
    largura = W - 120
    linhas = _quebrar(dr, titulo, largura, 230)
    y = 1150 if len(linhas) == 1 else 1010
    fundo_txt = y
    for ln in linhas:
        f, tam = _texto_ajustado(dr, ln, 230, largura)
        x = (W - dr.textlength(ln, font=f)) / 2
        dr.text((x, y), ln, font=f, fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
        fundo_txt = dr.textbbox((x, y), ln, font=f, stroke_width=10)[3]
        y += tam * 1.04
    # traço âmbar sob o título (abaixo da caixa real do texto)
    y = fundo_txt + 22
    dr.rounded_rectangle([W / 2 - 150, y, W / 2 + 150, y + 14], radius=7, fill=AMBAR)
    y -= 20

    # pílula PARTE N (ou PARTE N · FINAL)
    txt = f"PARTE {ep['parte']}" + (" · FINAL" if ep.get("final") else "")
    f_p = visual.fonte("anton", 132)
    wp = dr.textlength(txt, font=f_p)
    x0, y0 = (W - wp) / 2 - 56, y + 80
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0 + 10, y0 + 14, x0 + wp + 122, y0 + 196], radius=44,
                                             fill=(0, 0, 0, 170))
    im.paste(sombra.filter(ImageFilter.GaussianBlur(10)), (0, 0), sombra.filter(ImageFilter.GaussianBlur(10)))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([x0, y0, x0 + wp + 112, y0 + 182], radius=44, fill=AMBAR)
    dr.text((x0 + 56, y0 + 14), txt, font=f_p, fill=(20, 14, 6))

    # moldura âmbar fina: a "cara" do canal no grid
    dr.rectangle([0, 0, W - 1, H - 1], outline=AMBAR, width=14)
    return im


def gerar(ep, video, destino):
    """Gera a miniatura padrão em destino (jpg). video é opcional: só é usado se desenhar a cena falhar."""
    try:
        fundo = _fundo_da_cena(ep)
    except Exception as e:  # cenário antigo ou estado que não reproduz: usa o quadro do vídeo
        print("aviso: capa com quadro do vídeo:", e, file=sys.stderr)
        if not video or not os.path.isfile(video):
            raise
        fundo = _fundo_do_video(ep, video)
    montar(ep, fundo).save(destino, quality=92)
    return destino


def anexar_capa(video, capa, destino):
    """Põe a miniatura como os últimos CAPA_S segundos do vídeo. Devolve (arquivo, ms do quadro da capa)."""
    sonda = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=r_frame_rate,sample_rate",
                            "-of", "json", video], capture_output=True, text=True, check=True)
    info = json.loads(sonda.stdout)
    dur = float(info["format"]["duration"])
    fps, sr = "24", "48000"
    for st in info.get("streams", []):
        if st.get("r_frame_rate", "0/0") != "0/0":
            fps = st["r_frame_rate"]
        if st.get("sample_rate"):
            sr = st["sample_rate"]
    filtro = (f"[1:v]scale={W}:{H},setsar=1,fps={fps},format=yuv420p[c];[0:v]setsar=1,format=yuv420p[v0];"
              f"[0:a]aformat=sample_rates={sr}:channel_layouts=stereo[a0];"
              f"[2:a]aformat=sample_rates={sr}:channel_layouts=stereo[a1];"
              "[v0][a0][c][a1]concat=n=2:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-loop", "1", "-t", str(CAPA_S), "-i", capa,
                    "-f", "lavfi", "-t", str(CAPA_S), "-i", f"anullsrc=r={sr}:cl=stereo",
                    "-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                    destino], check=True)
    return destino, int((dur + CAPA_S / 2) * 1000)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(gerar(json.load(f), sys.argv[3] if len(sys.argv) > 3 else None, sys.argv[2]))
