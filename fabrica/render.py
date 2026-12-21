"""Renderiza um episódio (JSON) em MP4 vertical 1080x1920.

Uso: python -m fabrica.render episodios/ultimo-onibus/parte-01.json saida/
Se existirem falas gravadas em vozes/geradas/<serie>/parte-NN/beat-XX.wav (feitas por fabrica/voz.py),
o tempo de cada cena segue a fala. Sem elas, o tempo é estimado pelo texto (modo de teste, sem voz).
"""
import importlib
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

from fabrica import visual
from fabrica.visual import W, H, FPS

SR = 44100
Y_LEGENDA = {"onibus": 1180, "senhora": 1470, "espelho": 900, "letreiro": 1300, "celular": 330}


# ------------------------------------------------------------------ tempo
VELOCIDADE_FALA = 1.12  # acelera a voz sem mudar o tom (atempo do ffmpeg); o episódio pode trocar com "velocidade"


def acelerar(caminho, fator):
    """Lê o WAV já acelerado pelo atempo do ffmpeg (mantém a altura da voz)."""
    saida = subprocess.run(["ffmpeg", "-v", "error", "-i", caminho, "-filter:a", f"atempo={fator}", "-f", "s16le",
                            "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(saida, dtype=np.int16).astype(np.float32) / 32768


def ler_wav(caminho, fator=1.0):
    if abs(fator - 1.0) > 1e-3:
        return acelerar(caminho, fator)
    with wave.open(caminho, "rb") as w:
        n = w.getnframes()
        sr = w.getframerate()
        ch = w.getnchannels()
        dados = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        dados = dados.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        x = np.linspace(0, len(dados) - 1, int(len(dados) * SR / sr))
        dados = np.interp(x, np.arange(len(dados)), dados)
    return dados


def pasta_vozes(ep):
    return os.path.join("vozes", "geradas", ep["serie"], f"parte-{ep['parte']:02d}")


def calcular_tempos(ep):
    tempos, t = [], 0.0
    pasta = pasta_vozes(ep)
    fator = ep.get("velocidade", VELOCIDADE_FALA)
    for i, b in enumerate(ep["beats"]):
        arq = os.path.join(pasta, f"beat-{i:02d}.wav")
        fala = ler_wav(arq, fator) if os.path.exists(arq) else None
        if fala is not None:
            dur = len(fala) / SR + 0.28  # respiro curto entre falas: ritmo de corte rápido
        else:
            dur = len(b["texto"].split()) * 0.36 + 0.7  # estimativa sem voz, já no ritmo acelerado
        if b["tipo"] == "tela":
            dur += 1.0  # tempo para ler a tela do celular
        dur = max(1.5, dur)
        tempos.append({"inicio": t, "dur": dur, "fala": fala})
        t += dur
    fim_historia = t
    # o TikTok só paga vídeos com mais de 1 minuto: o cartão de voto estica até 62 s se preciso
    ep["escolha"]["segundos"] = max(ep["escolha"].get("segundos", 9), 62 - fim_historia)
    if ep["escolha"]["segundos"] > 11:
        print(f"aviso de ritmo: história com {fim_historia:.1f} s; o cartão de voto fica parado "
              f"{ep['escolha']['segundos']:.1f} s. Acrescente uma virada (alvo: história de 52 s ou mais).", flush=True)
    total = t + ep["escolha"]["segundos"]
    return tempos, fim_historia, total


# ------------------------------------------------------------------ áudio
def _env(n, ataque=0.005, decai=0.5):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / ataque) * np.exp(-tt / decai)


def sfx(nome):
    n = int(SR * 1.6)
    tt = np.arange(n) / SR
    rng = np.random.default_rng(len(nome))
    if nome == "ding":
        s = (np.sin(2 * np.pi * 880 * tt) + 0.6 * np.sin(2 * np.pi * 1320 * tt)) * _env(n, decai=0.35) * 0.35
    elif nome == "vibra":
        buzz = np.sign(np.sin(2 * np.pi * 170 * tt)) * 0.18
        porta = ((tt % 0.35) < 0.22) & (tt < 1.0)
        s = buzz * porta
    elif nome == "botao":
        s = rng.standard_normal(n) * _env(n, decai=0.015) * 0.5
    elif nome == "freio":
        ruido = rng.standard_normal(n)
        chiado = np.sin(2 * np.pi * (2400 - 900 * tt) * tt) * 0.25
        s = (np.convolve(ruido, np.ones(8) / 8, "same") * 0.25 + chiado) * np.minimum(1, tt / 0.05) * np.exp(-tt / 0.7)
    elif nome == "susto":
        boom = np.sin(2 * np.pi * 42 * tt) * _env(n, decai=0.9) * 0.9
        agudo = sum(np.sin(2 * np.pi * f * tt) for f in (1046, 1108, 1174)) * _env(n, decai=0.5) * 0.12
        s = boom + agudo
    elif nome == "porta":  # três batidas secas na madeira
        s = np.zeros(n)
        for k in range(3):
            i = int(SR * (0.05 + k * 0.28))
            m = n - i
            tk = tt[:m]
            batida = (np.sin(2 * np.pi * 95 * tk) * 0.8 + rng.standard_normal(m) * 0.35) * _env(m, ataque=0.002, decai=0.06)
            s[i:] += batida
        s *= 0.8
    elif nome == "clique":
        s = rng.standard_normal(n) * _env(n, ataque=0.001, decai=0.01) * 0.7
        s[int(SR * 0.09):] += rng.standard_normal(n - int(SR * 0.09)) * _env(n - int(SR * 0.09), ataque=0.001, decai=0.008) * 0.5
    elif nome == "alerta":  # alarme de emergência: dois tons alternando, áspero
        f = np.where((tt * 4).astype(int) % 2 == 0, 853, 960)
        s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.16 * (tt < 1.5)
    elif nome == "interfone":
        s = (np.sin(2 * np.pi * 620 * tt) + 0.5 * np.sin(2 * np.pi * 1240 * tt)) * 0.18 * (((tt % 0.5) < 0.3) & (tt < 1.4))
    elif nome == "estatica":
        s = rng.standard_normal(n) * 0.18 * np.exp(-tt / 0.6)
    elif nome == "portao":  # motor do portão + trilho
        s = (np.sign(np.sin(2 * np.pi * 60 * tt)) * 0.08 + np.convolve(rng.standard_normal(n), np.ones(30) / 30, "same") * 0.5) * np.minimum(1, tt / 0.1)
        s[: int(SR * 0.08)] += rng.standard_normal(int(SR * 0.08)) * 0.5
    else:
        s = np.zeros(n)
    return s.astype(np.float32)


def batida_coracao():
    n = int(SR * 0.35)
    tt = np.arange(n) / SR
    lub = np.sin(2 * np.pi * 55 * tt) * _env(n, decai=0.06)
    dub = np.zeros(n)
    k = int(SR * 0.16)
    dub[k:] = np.sin(2 * np.pi * 48 * tt[: n - k]) * _env(n - k, decai=0.05) * 0.7
    return (lub + dub).astype(np.float32) * 0.8


def ambiente_padrao(n, tt, rng):
    """Ronco grave contínuo (ônibus). Cenários podem trocar definindo ambiente()."""
    ruido = rng.standard_normal(n).astype(np.float32)
    marrom = np.cumsum(ruido)
    marrom = marrom - np.convolve(marrom, np.ones(4000) / 4000, "same")
    marrom /= (np.abs(marrom).max() + 1e-6)
    motor = (np.sin(2 * np.pi * 52 * tt) * 0.5 + np.sin(2 * np.pi * 104 * tt) * 0.2) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * tt))
    return (marrom * 0.22 + motor * 0.10).astype(np.float32)


def montar_audio(ep, tempos, fim_historia, total, destino, cen=None):
    n = int(SR * total) + SR
    rng = np.random.default_rng(7)
    tt = np.arange(n) / SR
    amb = (cen.ambiente(n, tt, rng) if hasattr(cen, "ambiente") else ambiente_padrao(n, tt, rng)).astype(np.float32)
    voz = np.zeros(n, dtype=np.float32)
    efeitos = np.zeros(n, dtype=np.float32)
    for b, tm in zip(ep["beats"], tempos):
        i0 = int(tm["inicio"] * SR)
        if tm["fala"] is not None:
            f = tm["fala"]
            j = i0 + int(0.08 * SR)
            voz[j:j + len(f)] += f[: max(0, n - j)]
        if b.get("sfx"):
            s = sfx(b["sfx"])
            efeitos[i0:i0 + len(s)] += s[: max(0, n - i0)]
    # coração quando a tensão sobe
    bpm_atual = 90
    for b, tm in zip(ep["beats"], tempos):
        bpm_atual = b.get("bpm", bpm_atual)
        if bpm_atual >= 110:
            per = 60 / bpm_atual
            k = tm["inicio"]
            while k < tm["inicio"] + tm["dur"]:
                s = batida_coracao() * min(1.0, (bpm_atual - 100) / 40)
                i = int(k * SR)
                efeitos[i:i + len(s)] += s[: max(0, n - i)]
                k += per
    # tique-taque no cartão de voto
    k = fim_historia
    while k < total - 0.5:
        s = sfx("botao") * 0.6
        i = int(k * SR)
        efeitos[i:i + len(s)] += s[: max(0, n - i)]
        k += 1.0
    # abaixa o ambiente quando há fala
    env_voz = np.convolve(np.abs(voz), np.ones(4410) / 4410, "same")
    duck = 1 - 0.55 * np.clip(env_voz * 12, 0, 1)
    mix = amb * duck + voz * 1.0 + efeitos * 0.8
    mix = mix[: int(SR * total)]
    # nível próximo de -14 LUFS (aproximação por RMS) e limite de pico
    rms = np.sqrt(np.mean(mix ** 2)) + 1e-9
    mix *= (10 ** (-12 / 20)) / rms
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)
    pcm = (np.clip(mix, -0.98, 0.98) * 32767).astype(np.int16)
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ------------------------------------------------------------------ vídeo
def renderizar(caminho_ep, pasta_saida):
    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    cen = importlib.import_module(f"fabrica.cenas.{ep['cenario']}").Cenario()
    tempos, fim_historia, total = calcular_tempos(ep)
    os.makedirs(pasta_saida, exist_ok=True)
    nome = f"{ep['serie']}-parte-{ep['parte']:02d}"
    wav = os.path.join(pasta_saida, nome + ".wav")
    mp4 = os.path.join(pasta_saida, nome + ".mp4")
    montar_audio(ep, tempos, fim_historia, total, wav, cen)

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    estado = {"letreiro": "PRÓXIMA PARADA: VILA NOVA", "relogio": "23:52", "bpm": 90}
    estado.update(getattr(cen, "ESTADO_INICIAL", {}))
    y_legenda = {**Y_LEGENDA, **getattr(cen, "Y_LEGENDA", {})}
    balanco = getattr(cen, "BALANCO", 1.0)
    plano_final = getattr(cen, "PLANO_FINAL", "onibus")
    acab = visual.Acabamento(curvatura=getattr(cen, "CURVATURA", 0.07), grao=getattr(cen, "GRAO", 7.0),
                             poeira=getattr(cen, "POEIRA", 28))
    cor_poeira = getattr(cen, "COR_POEIRA", (255, 236, 200))
    maos = getattr(cen, "MAOS", {})  # plano -> pose das mãos do POV
    maos_cores = getattr(cen, "MAOS_CORES", {})
    cor_fala = getattr(cen, "COR_FALA", {})  # personagem -> cor da legenda
    n_frames = int(total * FPS)
    idx = 0
    ultimo_plano = None
    quadro_anterior, beat_anterior, fundo_voto, corte_de = None, -1, None, None
    for fr in range(n_frames):
        t = fr / FPS
        if t < fim_historia:
            while idx + 1 < len(tempos) and t >= tempos[idx + 1]["inicio"]:
                idx += 1
            b, tm = ep["beats"][idx], tempos[idx]
            lt = t - tm["inicio"]
            if lt < 1 / FPS:  # início do beat: atualiza estado
                estado["relogio"] = b.get("relogio", estado["relogio"])
                estado["bpm"] = b.get("bpm", estado["bpm"])
                if b.get("letreiro"):
                    estado["letreiro"] = b["letreiro"]
                if hasattr(cen, "inicio_beat"):
                    cen.inicio_beat(b, estado)
            estado["dur_beat"] = tm["dur"]
            plano = b["plano"]
            img = cen.desenhar(plano, t, lt, b, estado)
            ultimo_plano = (plano, b)
            # câmera: balanço (ônibus) ou mão tremendo (cenários parados), pequeno avanço a cada corte
            # e soco de zoom no susto; o tremor cresce com os batimentos
            tensao = max(0.0, (estado["bpm"] - 100) / 50)
            zoom = 1.035 + 0.035 * math.exp(-lt * 4) + (0.07 * math.exp(-lt * 6) if b.get("sfx") == "susto" else 0)
            zoom += 0.02 * min(1.0, lt / max(1.0, tm["dur"]))  # empurra devagar durante o beat
            amp = balanco * (1 + tensao)
            dx = (math.sin(t * 2.1) * 6 + math.sin(t * 23) * 2) * amp
            dy = (math.sin(t * 1.7) * 8 + math.sin(t * 19) * 2) * amp
            img = _camera(img, zoom, dx, dy)
            if plano in maos and not b.get("sem_maos"):
                visual.maos_pov(img, t, maos[plano], tensao=tensao, **maos_cores)
            susto = math.exp(-lt * 7) if b.get("sfx") == "susto" else 0.0
            img = acab.aplicar(img, t, susto, cor_poeira)
            if b.get("sfx") == "susto" and lt < 0.07:
                flash = Image.new("RGB", img.size, (255, 255, 255))
                img = Image.blend(img, flash, 0.45)
            # corte com mistura curta (4 quadros) para não pular seco
            if idx != beat_anterior:
                corte_de, beat_anterior = quadro_anterior, idx
            if corte_de is not None and lt < 0.13:
                img = Image.blend(corte_de, img, min(1.0, lt / 0.13))
            quadro_anterior = img.copy()
            visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], t)
            quem = b.get("voz", "narrador")
            cor = visual.BRANCO if quem == "narrador" else cor_fala.get(quem, visual.ROSA)
            fala_dur = len(tm["fala"]) / SR if tm["fala"] is not None else len(b["texto"].split()) * 0.30
            prog = (lt - 0.08) / max(0.5, fala_dur * 0.96)
            visual.legenda(img, b["texto"], b.get("destaque", []), y_legenda.get(plano, 1180), lt, cor_base=cor, prog=prog)
        else:
            lt = t - fim_historia
            plano, b = (plano_final, ep["beats"][-1])
            if fundo_voto is None:
                fundo_voto = acab.aplicar(_camera(cen.desenhar(plano, t, 5.0, b, estado), 1.035, 0, 0), t)
            img = _camera(fundo_voto, 1.0 + 0.03 * min(1.0, lt / 10), math.sin(t * 1.7) * 4, math.sin(t * 1.3) * 4)
            visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], t)
            visual.cartao_voto(img, ep["escolha"], lt, ep["parte"] + 1, t=t, bpm=estado["bpm"])
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    resumo = {"arquivo": mp4, "duracao_s": round(total, 1),
              "beats": [{"i": i, "inicio": round(tm["inicio"], 2), "dur": round(tm["dur"], 2)} for i, tm in enumerate(tempos)]}
    if not 60 < total <= 90:
        resumo["alerta"] = "duração fora da faixa 60–90 s"
    print(json.dumps(resumo, ensure_ascii=False))
    return resumo


def _camera(img, zoom, dx, dy):
    w2, h2 = int(W * zoom), int(H * zoom)
    big = img.resize((w2, h2), Image.BILINEAR)
    x0 = int((w2 - W) / 2 + dx)
    y0 = int((h2 - H) / 2 + dy)
    x0 = max(0, min(w2 - W, x0))
    y0 = max(0, min(h2 - H, y0))
    return big.crop((x0, y0, x0 + W, y0 + H))


if __name__ == "__main__":
    renderizar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "saida")
