"""Capa do Short (1080x1920): um quadro forte do vídeo + 3 linhas de chamada + pílula âmbar "PARTE N".

Uso: python -m fabrica.capa episodios/<serie>/parte-NN.json <video.mp4> <saida.jpg>
O episódio define em "post.capa_texto" as 3 linhas (a do meio em âmbar, a mais forte) e, se quiser,
"post.capa_segundo" (o segundo do vídeo usado como fundo; padrão: 72% da história).
"""
import json
import subprocess
import sys

from PIL import Image, ImageDraw

from fabrica import visual

AMBAR = (255, 183, 3)
TEAL = (64, 224, 208)


def gerar(ep, video, destino):
    post = ep["post"]
    linhas = post.get("capa_texto")
    if not linhas or len(linhas) != 3:
        return None
    seg = post.get("capa_segundo")
    if seg is None:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                                   capture_output=True, text=True).stdout or 60)
        seg = round((dur - 10) * 0.72, 1)
    quadro = destino + ".quadro.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(seg), "-i", video, "-frames:v", "1", quadro], check=True)
    im = Image.open(quadro).convert("RGB")
    W, H = im.size
    grad = Image.new("L", (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(max(0, min(255, (y - H * 0.42) / (H * 0.12) * 255))))
    im = Image.composite(Image.new("RGB", (W, H), (8, 6, 14)), im, grad.resize((W, H)))
    dr = ImageDraw.Draw(im)

    def linha(txt, y, tam, cor):
        f = visual.fonte("anton", tam)
        while dr.textlength(txt, font=f) > W - 90:
            tam -= 6
            f = visual.fonte("anton", tam)
        dr.text(((W - dr.textlength(txt, font=f)) / 2, y), txt, font=f, fill=cor, stroke_width=8, stroke_fill=(0, 0, 0))
        return y + tam * 1.12

    y = H * 0.58
    y = linha(linhas[0].upper(), y, 128, (255, 255, 255))
    y = linha(linhas[1].upper(), y, 150, AMBAR)
    y = linha(linhas[2].upper(), y, 112, (255, 255, 255))
    f = visual.fonte("anton", 70)
    txt = f"PARTE {ep['parte']}"
    w = dr.textlength(txt, font=f)
    x0, y0 = (W - w) / 2 - 34, y + 30
    dr.rounded_rectangle([x0, y0, x0 + w + 68, y0 + 104], radius=26, fill=AMBAR)
    dr.text((x0 + 34, y0 + 10), txt, font=f, fill=(20, 14, 6))
    f2 = visual.fonte("anton", 58)
    t2 = "VOCÊ DECIDE O QUE ACONTECE"
    dr.text(((W - dr.textlength(t2, font=f2)) / 2, y0 + 140), t2, font=f2, fill=TEAL, stroke_width=5, stroke_fill=(0, 0, 0))
    im.save(destino, quality=90)
    return destino


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(gerar(json.load(f), sys.argv[2], sys.argv[3]))
