"""Vozes do Fish Audio pela API (modelo s3-pro-free: grátis, uso justo).

A chave fica só no segredo FISH_API_KEY do GitHub; nunca é impressa.
Expressões: o beat pode ter "tom" (ex.: "[scared][whispering]"), que vai só para a voz, nunca para a legenda.
Sem "tom", o tom sai do bpm da cena. Tags aceitas: emoções em inglês entre colchetes ([scared], [nervous],
[worried], [anxious], [calm], [sad], [surprised], [whispering], [soft tone], [shouting], [in a hurry tone],
[panting], [gasping], [sighing], [sobbing], [break], [long-break]); no máximo 3 por fala.
"""
import json
import os
import subprocess
import urllib.error
import urllib.request

API = "https://api.fish.audio/v1/tts"
MODELO = os.environ.get("FISH_MODELO", "s3-pro-free")
SR = 44100
# ids públicos da biblioteca do Fish Audio (vozes genéricas, nenhuma imita pessoa real ou personagem)
IDS = {
    "m-fish": "ee7e5e540b6e40f291f590e5d925638e",        # Ethan (PT-BR): narrador grave, para narração tensa
    "f-fish-madura": "74f28613269e48d19d001f0c39e901dc",  # senhora 50+: mãe, senhora, vizinha
    "f-fish": "43cb828c735a4ef680599f4409e94004",         # voz feminina calma e quente: mulher adulta jovem
    "m-fish-radio": "9a408277daac45f988599ecd4e2f07d9",   # Ethan (PT-BR) descontraído: rádio, interfone, segundo homem
}
VOZES = IDS


def tom_padrao(bpm):
    if bpm >= 140:
        return "[scared][in a hurry tone]"
    if bpm >= 125:
        return "[nervous]"
    if bpm >= 110:
        return "[worried]"
    return "[calm][soft tone]"


def disponivel(caracteres, timbres=None):
    if not os.environ.get("FISH_API_KEY"):
        return False, "sem o segredo FISH_API_KEY"
    print(f"Fish Audio ({MODELO}): episódio usa {caracteres} caracteres.", flush=True)
    return True, ""


def falar(timbre, texto, tenso=False, antes="", depois="", tom=None, bpm=90):
    """Gera a fala e devolve (audio float32 mono, SR)."""
    import numpy as np
    corpo = {"text": f"{tom or tom_padrao(bpm)} {texto}", "reference_id": IDS[timbre], "format": "mp3",
             "mp3_bitrate": 192, "latency": "normal", "normalize": True}
    req = urllib.request.Request(API, method="POST", data=json.dumps(corpo).encode(),
                                 headers={"Authorization": "Bearer " + os.environ["FISH_API_KEY"],
                                          "Content-Type": "application/json", "model": MODELO})
    import time
    for tentativa in range(4):  # falha passageira (rede, 429, 5xx): tenta de novo; 401/402 não adianta repetir
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                mp3 = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 402, 403) or tentativa == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if tentativa == 3:
                raise
        time.sleep(15 * (tentativa + 1))
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                         input=mp3, capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy(), SR
