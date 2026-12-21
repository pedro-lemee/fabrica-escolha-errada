"""Gera a fala de cada beat com o Chatterbox Multilingual (licença MIT), clonando vozes prontas.

Uso: python -m fabrica.voz episodios/<serie>/parte-NN.json

Timbres "m-eleven" (Lucas) e "f-eleven" (Rafaela) vêm da conta ElevenLabs do Pedro (fabrica/eleven.py),
com reserva automática no Chatterbox. Timbres de referência: vozes-prontas/ (bancos CC BY 4.0 e Kokoro, ver CREDITOS.md) ou, para m-clip e
f-clip, segredos do GitHub decodificados em vozes-privadas/ (nunca no repositório).

Quem fala cada beat: campo "voz" do beat (padrão "narrador"). O episódio pode mapear personagem ->
timbre em "vozes", ex.: {"narrador": "pm_alex", "mae": "pf_dora"}. Sem mapa, o narrador é pm_alex e
qualquer outro personagem é pf_dora.
"""
import hashlib
import json
import os
import sys

from fabrica import eleven

PASTA_REFS = "vozes-prontas"
PADRAO = {"narrador": "m-cml12710"}
OUTRO = "f-cml3050"


PASTA_PRIVADA = "vozes-privadas"  # fora do git: referências que não podem ficar no repositório público
SEGREDOS = {"m-clip": "VOZ_REF_M_B64", "f-clip": "VOZ_REF_F_B64"}


def refs_privadas():
    """Abre as referências privadas em vozes-privadas/. Preferência: cofre/refs.tar.gpg (limpas, alta qualidade,
    cifradas com o segredo VOZ_CHAVE); senão, os segredos VOZ_REF_*_B64 (Ogg Opus em base64, mais comprimidos)."""
    import base64
    import io
    import subprocess
    import soundfile as sf
    os.makedirs(PASTA_PRIVADA, exist_ok=True)
    cofre = os.path.join("cofre", "refs.tar.gpg")
    if os.environ.get("VOZ_CHAVE") and os.path.exists(cofre):
        gpg = subprocess.run(["gpg", "--batch", "--pinentry-mode", "loopback", "--passphrase-fd", "0", "-d", cofre],
                             input=os.environ["VOZ_CHAVE"].encode() + b"\n", capture_output=True)
        if gpg.returncode == 0:
            subprocess.run(["tar", "-x", "-C", PASTA_PRIVADA], input=gpg.stdout, check=True)
            return sorted(t for t in SEGREDOS if os.path.exists(os.path.join(PASTA_PRIVADA, f"ref-{t}.wav")))
        print("aviso: não abri o cofre de vozes:", gpg.stderr.decode()[-200:], flush=True)
    feitas = []
    for timbre, var in SEGREDOS.items():
        if os.environ.get(var):
            a, sr = sf.read(io.BytesIO(base64.b64decode(os.environ[var])))
            sf.write(os.path.join(PASTA_PRIVADA, f"ref-{timbre}.wav"), a, sr)
            feitas.append(timbre)
    return feitas


def ajuste(timbre):
    """cfg_weight e exaggeration escolhidos por ferramentas/preparar_clip.py (vozes-prontas/ajustes.json)."""
    arq = os.path.join(PASTA_REFS, "ajustes.json")
    if os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            return json.load(f).get(timbre, {})
    return {}


def timbre_de(ep, quem):
    return ep.get("vozes", {}).get(quem) or PADRAO.get(quem) or OUTRO


def referencia(ep, quem, timbre=None):
    timbre = timbre or timbre_de(ep, quem)
    if timbre in SEGREDOS:
        arq = os.path.join(PASTA_PRIVADA, f"ref-{timbre}.wav")
        if not os.path.exists(arq):
            refs_privadas()
        if not os.path.exists(arq):
            sys.exit(f"Timbre {timbre} precisa do segredo {SEGREDOS[timbre]}.")
        return timbre, arq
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


_NUMEROS = {"1": "um", "2": "dois", "3": "três", "4": "quatro", "5": "cinco", "6": "seis", "7": "sete",
            "8": "oito", "9": "nove", "10": "dez", "11": "onze", "12": "doze"}


def _normalizar(txt):
    txt = txt.lower()
    for ch in ".,!?…:;\"'()-":
        txt = txt.replace(ch, " ")
    return [_NUMEROS.get(p, p) for p in txt.split()]


def nota_fala(transcritor, audio, sr, texto):
    """0 a 1: quanto a fala gerada bate com o texto. Pune palavra inventada no fim (alucinação)."""
    import difflib
    import numpy as np

    if sr != 16000:
        x = np.linspace(0, len(audio) - 1, int(len(audio) * 16000 / sr))
        audio = np.interp(x, np.arange(len(audio)), audio)
    segs, _ = transcritor.transcribe(audio.astype(np.float32), language="pt", beam_size=1)
    ouvido = _normalizar(" ".join(s.text for s in segs))
    esperado = _normalizar(texto)
    nota = difflib.SequenceMatcher(None, " ".join(esperado), " ".join(ouvido)).ratio()
    if len(ouvido) > len(esperado) + 1:
        nota -= 0.15 * (len(ouvido) - len(esperado) - 1)
    return nota, " ".join(ouvido)


def aparar(audio, sr):
    """Corta silêncio e ruído depois da última sílaba, deixando 0,15 s."""
    import numpy as np

    q = int(sr * 0.02)
    if len(audio) < q * 3:
        return audio
    rms = np.sqrt(np.convolve(audio ** 2, np.ones(q) / q, "same"))
    acima = np.where(rms > rms.max() * 0.06)[0]
    if len(acima) == 0:
        return audio
    return audio[: min(len(audio), acima[-1] + int(sr * 0.15))]


def gerar(caminho_ep, tentativas=3, nota_minima=0.8):
    import soundfile as sf

    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    pasta = os.path.join("vozes", "geradas", ep["serie"], f"parte-{ep['parte']:02d}")
    os.makedirs(pasta, exist_ok=True)
    modelo = transcritor = None
    textos = [b["texto"].replace("...", ", ").replace("…", ", ") for b in ep["beats"]]

    def marca_de(i, timbre):
        return hashlib.sha1(f"{textos[i]}|{timbre}|{json.dumps(ajuste(timbre), sort_keys=True)}".encode()).hexdigest()[:12]

    def pronta(i, timbre):
        destino = os.path.join(pasta, f"beat-{i:02d}.wav")
        return os.path.exists(destino) and os.path.exists(destino + ".hash") and open(destino + ".hash").read() == marca_de(i, timbre)

    # ElevenLabs (Lucas / Rafaela): confere créditos antes; sem créditos ou sem chave, o episódio inteiro vai para a reserva
    falta = sum(len(textos[i]) for i, b in enumerate(ep["beats"])
                if timbre_de(ep, b.get("voz", "narrador")) in eleven.VOZES and not pronta(i, timbre_de(ep, b.get("voz", "narrador"))))
    usar_eleven = True
    if falta:
        usados = {timbre_de(ep, b.get("voz", "narrador")) for b in ep["beats"]}
        usar_eleven, motivo = eleven.disponivel(falta, usados)
        if not usar_eleven:
            print(f"alerta de voz: {motivo}. Usando a reserva (Chatterbox) no episódio inteiro.", file=sys.stderr, flush=True)
    for i, b in enumerate(ep["beats"]):
        texto = textos[i]
        timbre = timbre_de(ep, b.get("voz", "narrador"))
        if timbre in eleven.VOZES and not usar_eleven:
            timbre = eleven.RESERVA[timbre]
        destino = os.path.join(pasta, f"beat-{i:02d}.wav")
        marca = marca_de(i, timbre)
        marca_arq = destino + ".hash"
        if pronta(i, timbre):
            continue
        tenso = b.get("bpm", 90) >= 120
        if timbre in eleven.VOZES:
            try:
                audio, sr = eleven.falar(timbre, texto, tenso, antes=textos[i - 1] if i else "",
                                         depois=textos[i + 1] if i + 1 < len(textos) else "")
            except Exception as e:  # 402 (plano), 401 (chave), 429 (créditos): episódio inteiro vai para a reserva
                detalhe = e.read()[:200].decode(errors="ignore") if hasattr(e, "read") else str(e)
                print(f"alerta de voz: ElevenLabs recusou a fala {i:02d}: {detalhe}. Refazendo o episódio com a reserva.",
                      file=sys.stderr, flush=True)
                for k in range(len(textos)):
                    for ext in ("", ".hash"):
                        arq = os.path.join(pasta, f"beat-{k:02d}.wav{ext}")
                        if os.path.exists(arq):
                            os.remove(arq)
                os.environ.pop("ELEVENLABS_API_KEY", None)
                return gerar(caminho_ep, tentativas, nota_minima)
            sf.write(destino, aparar(audio, sr), sr)
            with open(marca_arq, "w") as f:
                f.write(marca)
            print(f"fala {i:02d} ({timbre}, ElevenLabs): {texto[:50]}", flush=True)
            continue
        timbre, ref = referencia(ep, b.get("voz", "narrador"), timbre)
        if modelo is None:
            modelo = carregar_modelo()
            try:
                from faster_whisper import WhisperModel
                transcritor = WhisperModel("small", device="cpu", compute_type="int8")
            except Exception as e:  # sem transcritor, gera sem conferir
                print("aviso: sem conferência de fala:", e, flush=True)
        aj = ajuste(timbre)
        exag = min(0.9, aj.get("exaggeration", 0.6) + (0.15 if tenso else 0.0))
        cfg = aj.get("cfg_weight", 0.5)
        melhor = None
        for k in range(tentativas):
            wav = modelo.generate(texto, language_id="pt", audio_prompt_path=ref,
                                  exaggeration=exag, cfg_weight=cfg, temperature=0.8)
            audio = aparar(wav.squeeze(0).numpy(), modelo.sr)
            if transcritor is None:
                melhor = (1.0, "", audio)
                break
            nota, ouvido = nota_fala(transcritor, audio, modelo.sr, texto)
            if melhor is None or nota > melhor[0]:
                melhor = (nota, ouvido, audio)
            if nota >= nota_minima:
                break
            print(f"  fala {i:02d} tentativa {k + 1}: nota {nota:.2f}, ouvi '{ouvido}'", flush=True)
        sf.write(destino, melhor[2], modelo.sr)
        with open(marca_arq, "w") as f:
            f.write(marca)
        print(f"fala {i:02d} ({timbre}) nota {melhor[0]:.2f}: {texto[:50]}", flush=True)


if __name__ == "__main__":
    gerar(sys.argv[1])
