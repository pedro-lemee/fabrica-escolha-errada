"""Prévia rápida: um quadro de cada beat (no meio dele) + o cartão de voto, numa folha só.

Uso: python ferramentas/previa.py episodios/<serie>/parte-01.json saida/previa.png [largura_da_miniatura]
Mostra o quadro como sai no vídeo (mãos do POV, lente, grão, legenda), sem a câmera tremendo.
Com largura 540 dá para conferir detalhes; o padrão 270 mostra o episódio inteiro numa folha.
"""
import importlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image  # noqa: E402

from fabrica import render, visual  # noqa: E402


MIN_PLANOS = 7
MAX_SEGUIDOS = 2


def previa(caminho_ep, destino, momento=0.6, w=270):
    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    cen = importlib.import_module(f"fabrica.cenas.{ep['cenario']}").Cenario()
    tempos, fim, total = render.calcular_tempos(ep)
    enq = render.enquadramentos(ep, cen)
    estado = {"letreiro": "", "relogio": "00:00", "bpm": 90}
    estado.update(getattr(cen, "ESTADO_INICIAL", {}))
    y_leg = {**render.Y_LEGENDA, **getattr(cen, "Y_LEGENDA", {})}
    quadros = []
    acab = visual.Acabamento(curvatura=getattr(cen, "CURVATURA", 0.07), grao=getattr(cen, "GRAO", 7.0),
                             poeira=getattr(cen, "POEIRA", 28))
    maos, maos_cores = getattr(cen, "MAOS", {}), getattr(cen, "MAOS_CORES", {})
    cor_fala = getattr(cen, "COR_FALA", {})
    for i_b, (b, tm) in enumerate(zip(ep["beats"], tempos)):
        estado["relogio"] = b.get("relogio", estado["relogio"])
        estado["bpm"] = b.get("bpm", estado["bpm"])
        if hasattr(cen, "inicio_beat"):
            cen.inicio_beat(b, estado)
        estado["dur_beat"] = tm["dur"]
        lt = min(tm["dur"] * momento, 2.5)
        t = tm["inicio"] + lt
        img = render.enquadrar(cen.desenhar(b["plano"], t, lt, b, estado), enq[i_b], momento, 1.05)
        if b["plano"] in maos and not b.get("sem_maos"):
            visual.maos_pov(img, t, maos[b["plano"]], tensao=max(0.0, (estado["bpm"] - 100) / 50), **maos_cores)
        img = acab.aplicar(img, t, 0.0, getattr(cen, "COR_POEIRA", (255, 236, 200)))
        med = ep.get("medidor")
        mtxt = None
        if med:
            v = b.get("medidor", med["inicio"])
            mtxt = (f"{med['rotulo']}: {v} {med.get('unidade', '')}".strip(), v <= med.get("perigo", -1), bool(b.get("medidor_parado")))
        visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], t, mtxt)
        quem = b.get("voz", "narrador")
        info = ep.get("personagens", {}).get(quem, {})
        cor = visual.BRANCO if quem == "narrador" else tuple(info.get("cor_legenda", cor_fala.get(quem, visual.ROSA)))
        visual.legenda(img, b["texto"], b.get("destaque", []), y_leg.get(b["plano"], 1180), lt, cor_base=cor, prog=0.7,
                       etiqueta=info.get("etiqueta") if quem != "narrador" else None)
        quadros.append(img)
    if ep.get("recap") and ep["parte"] >= 2:  # quadro do recap, com a escolha já acesa
        rimg = acab.aplicar(render._camera(cen.desenhar(getattr(cen, "PLANO_FINAL", "onibus"), 0.0, 5.0, ep["beats"][0], estado), 1.035, 0, 0), 0.0)
        visual.recap_voto(rimg, ep["recap"], 2.5, ep["parte"] - 1, t=2.5)
        quadros.insert(0, rimg)
    img = acab.aplicar(render._camera(cen.desenhar(getattr(cen, "PLANO_FINAL", "onibus"), fim + 2, 5.0, ep["beats"][-1], estado), 1.035, 0, 0), fim + 2)
    visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], fim + 2)
    if ep.get("final"):
        visual.cartela_fim(img, 2.0, t=fim + 2)
    else:
        visual.cartao_voto(img, ep["escolha"], 2.0, ep["parte"] + 1, t=fim + 2, bpm=estado["bpm"])
    quadros.append(img)
    col = 6 if w <= 270 else 4
    lin = math.ceil(len(quadros) / col)
    h = w * 16 // 9
    folha = Image.new("RGB", (w * col, h * lin), (0, 0, 0))
    for i, q in enumerate(quadros):
        folha.paste(q.convert("RGB").resize((w, h)), ((i % col) * w, (i // col) * h))
    folha.save(destino)
    print(destino, f"{len(quadros)} quadros, história {fim:.1f}s, total {total:.1f}s (sem voz)")
    # variedade de cenas (Pedro, 22/dez): muitos planos, câmera mudando, nada repetido em seguida
    planos = [b["plano"] for b in ep["beats"]]
    seguidos = sum(1 for i in range(1, len(planos)) if planos[i] == planos[i - 1])
    lugares = len({getattr(cen, "LUGAR", {}).get(p, p) for p in planos})
    print(f"cenas: {len(set(planos))} planos diferentes (mín. {MIN_PLANOS}), {seguidos} repetidos em seguida "
          f"(máx. {MAX_SEGUIDOS}), câmeras: {', '.join(e['nome'] for e in enq)}")
    problemas = []
    if len(set(planos)) < MIN_PLANOS:
        problemas.append(f"só {len(set(planos))} planos: acrescente planos novos ao cenário (fabrica/cenas/)")
    if seguidos > MAX_SEGUIDOS:
        problemas.append(f"{seguidos} beats seguidos no mesmo plano: troque o plano ou mude a câmera (\"camera\")")
    if total > render.LIMITE_S - 3:
        problemas.append(f"total estimado {total:.1f} s: a voz real pode passar de {render.LIMITE_S:.0f} s; "
                         "corte uma fala ou marque 2 beats com \"cortavel\": true")
    for p in problemas:
        print("AVISO:", p)
    return not problemas


if __name__ == "__main__":
    previa(sys.argv[1], sys.argv[2], w=int(sys.argv[3]) if len(sys.argv) > 3 else 270)
