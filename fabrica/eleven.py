"""Vozes da conta ElevenLabs do Pedro (plano grátis), pela API.

A chave fica só no segredo ELEVENLABS_API_KEY do GitHub; nunca é impressa.
Timbres: "m-eleven" = Brian (narrador), "f-eleven" = Sarah, "m-eleven-radio" = Daniel (rádio, interfone).
Decisão do Pedro (21/dez): sem voz reserva. Se a ElevenLabs recusar ou faltar crédito, o episódio falha e o gerente avisa.
"""
import json
import os
import subprocess
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io/v1"
# vozes padrão da ElevenLabs (as únicas que o plano grátis libera pela API; Lucas Z e Rafaella são da biblioteca e dão 402)
VOZES = {"m-eleven": "Brian", "f-eleven": "Sarah", "m-eleven-radio": "Daniel"}
IDS = {"m-eleven": "nPczCjzI2devNBz1zQrb", "f-eleven": "EXAVITQu4vr4xnSDxMaL", "m-eleven-radio": "onwK4e9ZLuTAKqWW03F9"}
MODELO = "eleven_multilingual_v2"  # o mais natural em português; 1 crédito por caractere
SR = 44100

_ids = dict(IDS)


def _pedir(caminho, corpo=None, binario=False):
    req = urllib.request.Request(API + caminho, method="POST" if corpo is not None else "GET",
                                 data=json.dumps(corpo).encode() if corpo is not None else None,
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"],
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        dados = r.read()
    return dados if binario else json.loads(dados)


def disponivel(caracteres, timbres=None):
    """(True, "") se dá para gerar `caracteres` agora; senão (False, motivo)."""
    if not os.environ.get("ELEVENLABS_API_KEY"):
        return False, "sem o segredo ELEVENLABS_API_KEY"
    try:
        try:
            sub = _pedir("/user/subscription")
            resta = sub["character_limit"] - sub["character_count"]
            if resta < caracteres:
                return False, f"créditos da ElevenLabs no mês: restam {resta}, o episódio precisa de {caracteres}"
        except urllib.error.HTTPError as e:  # chave sem "User: read": segue sem conferir os créditos
            if e.code != 401:
                raise
            resta = "?"
            print("aviso: a chave da ElevenLabs não lê os créditos (falta User: read); gerando sem conferir.", flush=True)
        precisa = [t for t in (timbres or VOZES) if t in VOZES]
        vozes = _pedir("/voices")["voices"]
        for v in vozes:
            for timbre in precisa:
                if timbre not in _ids and VOZES[timbre].lower() in v["name"].lower():
                    _ids[timbre] = v["voice_id"]
        faltam = [VOZES[t] for t in precisa if t not in _ids]
        if faltam:
            nomes = ", ".join(sorted(v["name"] for v in vozes))
            return False, f"vozes não encontradas na conta: {', '.join(faltam)} (a conta tem: {nomes})"
        print(f"ElevenLabs: {resta} créditos no mês; episódio usa {caracteres}.", flush=True)
        return True, ""
    except urllib.error.HTTPError as e:
        return False, f"ElevenLabs recusou ({e.code}): {e.read()[:200].decode(errors='ignore')}"
    except Exception as e:
        return False, f"ElevenLabs fora do ar: {e}"


def falar(timbre, texto, tenso=False, antes="", depois=""):
    """Gera a fala e devolve (audio float32 mono, SR)."""
    import numpy as np
    corpo = {
        "text": texto,
        "model_id": MODELO,
        "previous_text": antes,
        "next_text": depois,
        "voice_settings": {"stability": 0.32 if tenso else 0.45, "similarity_boost": 0.8,
                           "style": 0.4 if tenso else 0.2, "use_speaker_boost": True},
    }
    mp3 = _pedir(f"/text-to-speech/{_ids[timbre]}?output_format=mp3_44100_128", corpo, binario=True)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                         input=mp3, capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy(), SR
