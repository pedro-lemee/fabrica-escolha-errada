"""Gera a fala de cada beat com o Chatterbox Multilingual (licença MIT), clonando a voz de referência.

Uso: python -m fabrica.voz episodios/ultimo-onibus/parte-01.json

A voz de referência NÃO fica no repositório (ele é público). Ela vem do segredo VOZ_REFERENCIA_B64
(áudio opus em base64) e é gravada em vozes/referencia-narrador.ogg só durante a execução.
Personagens sem referência própria usam a do narrador com o tom alterado.
"""
import base64
import hashlib
import json
import os
import subprocess
import sys


def preparar_referencias():
    os.makedirs("vozes", exist_ok=True)
    destino = os.path.join("vozes", "referencia-narrador.ogg")
    b64 = os.environ.get("VOZ_REFERENCIA_B64")
    if b64 and not os.path.exists(destino):
        with open(destino, "wb") as f:
            f.write(base64.b64decode(b64))
    if not os.path.exists(destino):
        sys.exit("Sem voz de referência: defina o segredo VOZ_REFERENCIA_B64.")
    wav = os.path.join("vozes", "referencia-narrador.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", destino, "-ac", "1", "-ar", "24000", wav], check=True)
    return {"narrador": wav}


def carregar_modelo():
    import torch
    _load = torch.load

    def load_cpu(*a, **k):  # pesos salvos em GPU precisam ser abertos na CPU do GitHub
        k.setdefault("map_location", torch.device("cpu"))
        return _load(*a, **k)

    torch.load = load_cpu
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    return ChatterboxMultilingualTTS.from_pretrained(device="cpu")


def mudar_tom(src, dst, semitons):
    fator = 2 ** (semitons / 12)
    filtro = f"asetrate=24000*{fator:.4f},aresample=24000,atempo={1 / fator:.4f}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", filtro, dst], check=True)


def gerar(caminho_ep):
    import torchaudio as ta

    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    refs = preparar_referencias()
    pasta = os.path.join("vozes", "geradas", ep["serie"], f"parte-{ep['parte']:02d}")
    os.makedirs(pasta, exist_ok=True)
    modelo = None
    for i, b in enumerate(ep["beats"]):
        texto = b["texto"].replace("...", ", ").replace("…", ", ")
        quem = b.get("voz", "narrador")
        ref = refs.get(quem, refs["narrador"])
        destino = os.path.join(pasta, f"beat-{i:02d}.wav")
        marca = hashlib.sha1(f"{texto}|{quem}".encode()).hexdigest()[:12]
        marca_arq = destino + ".hash"
        if os.path.exists(destino) and open(marca_arq).read() == marca:
            continue
        if modelo is None:
            modelo = carregar_modelo()
        tenso = b.get("bpm", 90) >= 120
        wav = modelo.generate(texto, language_id="pt", audio_prompt_path=ref,
                              exaggeration=0.7 if tenso else 0.55, cfg_weight=0.4)
        ta.save(destino, wav, modelo.sr)
        if quem != "narrador" and quem not in refs:
            tmp = destino + ".tmp.wav"
            os.replace(destino, tmp)
            mudar_tom(tmp, destino, 3)  # personagem secundária: tom mais alto
            os.remove(tmp)
        with open(marca_arq, "w") as f:
            f.write(marca)
        print(f"fala {i:02d} pronta: {texto[:50]}")


if __name__ == "__main__":
    gerar(sys.argv[1])
