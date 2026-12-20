"""Gera a fala de cada beat com o Chatterbox Multilingual (licença MIT), clonando vozes prontas.

Uso: python -m fabrica.voz episodios/<serie>/parte-NN.json

Nenhuma voz de pessoa real: os timbres de referência ficam em vozes-prontas/ e foram gerados com o
Kokoro (Apache 2.0, vozes pm_alex e pf_dora, pt-BR) por ferramentas/teste_voz.py. O Chatterbox usa
esse timbre e dá a entonação.

Quem fala cada beat: campo "voz" do beat (padrão "narrador"). O episódio pode mapear personagem ->
timbre em "vozes", ex.: {"narrador": "pm_alex", "mae": "pf_dora"}. Sem mapa, o narrador é pm_alex e
qualquer outro personagem é pf_dora.
"""
import hashlib
import json
import os
import sys

PASTA_REFS = "vozes-prontas"
PADRAO = {"narrador": "pm_alex"}
OUTRO = "pf_dora"


def referencia(ep, quem):
    timbre = ep.get("vozes", {}).get(quem) or PADRAO.get(quem) or OUTRO
    arq = os.path.join(PASTA_REFS, f"ref-{timbre}.wav")
    if not os.path.exists(arq):
        sys.exit(f"Timbre sem referência: {arq}")
    return timbre, arq


def carregar_modelo():
    import torch
    _load = torch.load

    def load_cpu(*a, **k):  # pesos salvos em GPU precisam ser abertos na CPU do GitHub
        k.setdefault("map_location", torch.device("cpu"))
        return _load(*a, **k)

    torch.load = load_cpu
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    return ChatterboxMultilingualTTS.from_pretrained(device="cpu")


def gerar(caminho_ep):
    import soundfile as sf

    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    pasta = os.path.join("vozes", "geradas", ep["serie"], f"parte-{ep['parte']:02d}")
    os.makedirs(pasta, exist_ok=True)
    modelo = None
    for i, b in enumerate(ep["beats"]):
        texto = b["texto"].replace("...", ", ").replace("…", ", ")
        timbre, ref = referencia(ep, b.get("voz", "narrador"))
        destino = os.path.join(pasta, f"beat-{i:02d}.wav")
        marca = hashlib.sha1(f"{texto}|{timbre}".encode()).hexdigest()[:12]
        marca_arq = destino + ".hash"
        if os.path.exists(destino) and os.path.exists(marca_arq) and open(marca_arq).read() == marca:
            continue
        if modelo is None:
            modelo = carregar_modelo()
        tenso = b.get("bpm", 90) >= 120
        wav = modelo.generate(texto, language_id="pt", audio_prompt_path=ref,
                              exaggeration=0.75 if tenso else 0.6, cfg_weight=0.5, temperature=0.8)
        sf.write(destino, wav.squeeze(0).numpy(), modelo.sr)
        with open(marca_arq, "w") as f:
            f.write(marca)
        print(f"fala {i:02d} ({timbre}) pronta: {texto[:50]}", flush=True)


if __name__ == "__main__":
    gerar(sys.argv[1])
