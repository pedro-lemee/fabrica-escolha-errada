"""Prévia rápida: um quadro de cada beat (no meio dele) + o cartão de voto, numa folha só.

Uso: python ferramentas/previa.py episodios/<serie>/parte-01.json saida/previa.png
"""
import importlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image  # noqa: E402

from fabrica import render, visual  # noqa: E402


def previa(caminho_ep, destino, momento=0.6):
    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    cen = importlib.import_module(f"fabrica.cenas.{ep['cenario']}").Cenario()
    tempos, fim, total = render.calcular_tempos(ep)
    estado = {"letreiro": "", "relogio": "00:00", "bpm": 90}
    estado.update(getattr(cen, "ESTADO_INICIAL", {}))
    y_leg = {**render.Y_LEGENDA, **getattr(cen, "Y_LEGENDA", {})}
    quadros = []
    for b, tm in zip(ep["beats"], tempos):
        estado["relogio"] = b.get("relogio", estado["relogio"])
        estado["bpm"] = b.get("bpm", estado["bpm"])
        if hasattr(cen, "inicio_beat"):
            cen.inicio_beat(b, estado)
        estado["dur_beat"] = tm["dur"]
        lt = min(tm["dur"] * momento, 2.5)
        img = cen.desenhar(b["plano"], tm["inicio"] + lt, lt, b, estado)
        visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], tm["inicio"] + lt)
        visual.legenda(img, b["texto"], b.get("destaque", []), y_leg.get(b["plano"], 1180), lt)
        quadros.append(img)
    img = cen.desenhar(getattr(cen, "PLANO_FINAL", "onibus"), fim + 2, 5.0, ep["beats"][-1], estado)
    visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], fim + 2)
    visual.cartao_voto(img, ep["escolha"], 2.0, ep["parte"] + 1)
    quadros.append(img)
    col = 6
    lin = math.ceil(len(quadros) / col)
    w, h = 270, 480
    folha = Image.new("RGB", (w * col, h * lin), (0, 0, 0))
    for i, q in enumerate(quadros):
        folha.paste(q.convert("RGB").resize((w, h)), ((i % col) * w, (i // col) * h))
    folha.save(destino)
    print(destino, f"{len(quadros)} quadros, história {fim:.1f}s, total {total:.1f}s (sem voz)")


if __name__ == "__main__":
    previa(sys.argv[1], sys.argv[2])
