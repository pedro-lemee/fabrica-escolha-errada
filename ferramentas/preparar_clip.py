"""Prepara as referências m-clip / f-clip e escolhe o ajuste de clonagem mais parecido com a voz original.

Roda no GitHub (workflow preparar-voz), nunca localmente: o áudio de origem só existe cifrado em cofre/.

Uso: python ferramentas/preparar_clip.py <pasta_pacote> <vocals.wav> <saida>
  pasta_pacote: original.flac + trechos.json ({"m": [[ini, fim], ...], "f": [...]})
  vocals.wav:   voz separada da música pelo Demucs
  saida:        refs/ref-{m,f}-clip.wav, amostras/*.wav, ajustes.json, resultado.json

Para cada voz testa: referência limpa (Demucs) ou original, cfg_weight 0.3/0.5, exaggeration 0.5/0.8.
A nota é a semelhança de voz (cosseno entre embeddings do VoiceEncoder do próprio Chatterbox) entre a fala
gerada e os trechos originais daquela voz.
"""
import itertools
import json
import os
import sys
import time

import numpy as np
import soundfile as sf

FRASES = {
    "m": ["Três e doze da manhã. Minha mãe bateu na porta do meu quarto.",
          "Na câmera do décimo segundo andar, a porta do 1204 tava aberta."],
    "f": ["Filho? Abre a porta. Sou eu.",
          "Por que você não abre? Eu tô ouvindo você respirar."],
}


def mono(a):
    return a.mean(axis=1) if a.ndim > 1 else a


def reamostrar(a, sr, novo):
    if sr == novo:
        return a.astype(np.float32)
    x = np.linspace(0, len(a) - 1, int(len(a) * novo / sr))
    return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def recortes(audio, sr, trechos):
    out = []
    for ini, fim in trechos:
        x = audio[max(0, int((ini - 0.05) * sr)):int((fim + 0.1) * sr)].copy()
        n = int(0.02 * sr)
        if len(x) > 2 * n:
            x[:n] *= np.linspace(0, 1, n)
            x[-n:] *= np.linspace(1, 0, n)
            out.append(x)
    return out


def montar_ref(pedacos, sr, alvo=11.0):
    """Junta os trechos mais limpos (maior energia de fala) até ~alvo segundos."""
    ordem = sorted(range(len(pedacos)), key=lambda i: -np.sqrt(np.mean(pedacos[i] ** 2)))
    escolhidos, tot = [], 0.0
    for i in ordem:
        if tot >= alvo:
            break
        escolhidos.append(i)
        tot += len(pedacos[i]) / sr
    pausa = np.zeros(int(0.22 * sr), dtype=np.float32)
    y = np.concatenate([np.concatenate([pedacos[i], pausa]) for i in sorted(escolhidos)])
    return (y / (np.abs(y).max() + 1e-9) * 0.9).astype(np.float32)


def main(pasta, vocais_wav, saida):
    import torch
    _load = torch.load
    torch.load = lambda *a, **k: _load(*a, **{**k, "map_location": torch.device("cpu")})
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    trechos = json.load(open(os.path.join(pasta, "trechos.json")))
    orig, sr_o = sf.read(os.path.join(pasta, "original.flac"))
    voc, sr_v = sf.read(vocais_wav)
    orig, voc = reamostrar(mono(orig), sr_o, 24000), reamostrar(mono(voc), sr_v, 24000)
    sr = 24000
    os.makedirs(os.path.join(saida, "refs"), exist_ok=True)
    os.makedirs(os.path.join(saida, "amostras"), exist_ok=True)

    m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")

    def emb(wavs, sr_w):
        e = m.ve.embeds_from_wavs([reamostrar(w, sr_w, 16000) for w in wavs], sample_rate=16000)
        e = np.asarray(e, dtype=np.float32)
        return e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-9)

    resultado, ajustes = {}, {}
    for v in ("m", "f"):
        alvo = emb(recortes(voc, sr, trechos[v]), sr).mean(axis=0)
        alvo /= np.linalg.norm(alvo)
        refs = {}
        for nome, fonte in (("limpa", voc), ("original", orig)):
            arq = os.path.join(saida, f"ref-{v}-{nome}.wav")
            sf.write(arq, montar_ref(recortes(fonte, sr, trechos[v]), sr), sr)
            refs[nome] = arq
        notas = []
        for ref, cfg, exag in itertools.product(refs, (0.3, 0.5), (0.5, 0.8)):
            sims = []
            for k, frase in enumerate(FRASES[v]):
                t0 = time.time()
                wav = m.generate(frase, language_id="pt", audio_prompt_path=refs[ref],
                                 exaggeration=exag, cfg_weight=cfg, temperature=0.8).squeeze(0).numpy()
                sims.append(float(emb([wav], m.sr)[0] @ alvo))
                sf.write(os.path.join(saida, "amostras", f"{v}-{ref}-cfg{cfg}-exag{exag}-{k}.wav"), wav, m.sr)
                print(f"{v} {ref} cfg={cfg} exag={exag} frase {k}: semelhança {sims[-1]:.3f} ({time.time() - t0:.0f}s)",
                      flush=True)
            notas.append({"ref": ref, "cfg": cfg, "exag": exag, "semelhanca": round(float(np.mean(sims)), 4)})
        notas.sort(key=lambda n: -n["semelhanca"])
        melhor = notas[0]
        resultado[v] = notas
        ajustes[f"{v}-clip"] = {"cfg_weight": melhor["cfg"], "exaggeration": melhor["exag"],
                                "referencia": melhor["ref"], "semelhanca": melhor["semelhanca"]}
        sf.write(os.path.join(saida, "refs", f"ref-{v}-clip.wav"), sf.read(refs[melhor["ref"]])[0], sr)
        print(f"== {v}: melhor {melhor}", flush=True)
    json.dump(resultado, open(os.path.join(saida, "resultado.json"), "w"), indent=1)
    json.dump(ajustes, open(os.path.join(saida, "ajustes.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
