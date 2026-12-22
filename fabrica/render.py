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


RECAP_S, SILENCIO_S, CARTELA_S = 3.5, 0.3, 1.0  # abertura da Parte 2 em diante


def abertura(ep):
    """Duração da abertura (recap da escolha anterior + silêncio + cartela PARTE N); 0 no piloto."""
    return RECAP_S + SILENCIO_S + CARTELA_S if ep.get("recap") and ep["parte"] >= 2 else 0.0


LIMITE_S = 75.0  # duração máxima do vídeo (decisão do Pedro: 62 a 75 s)

# enquadramentos de câmera: (zoom extra, foco x, foco y, deslocamento x, deslocamento y do foco durante o beat)
ENQUADRAMENTOS = {
    "geral": (1.0, 0.5, 0.5, 0.0, 0.0),
    "close": (1.22, 0.5, 0.42, 0.0, 0.0),
    "detalhe": (1.42, 0.5, 0.5, 0.0, 0.0),
    "pan-dir": (1.2, 0.40, 0.5, 0.20, 0.0),
    "pan-esq": (1.2, 0.60, 0.5, -0.20, 0.0),
    "sobe": (1.2, 0.5, 0.60, 0.0, -0.20),
    "desce": (1.2, 0.5, 0.40, 0.0, 0.20),
    "leve": (1.08, 0.5, 0.5, 0.0, 0.0),
}
CICLO = ["geral", "close", "pan-dir", "detalhe", "sobe", "pan-esq", "desce"]
CICLO_TELA = ["geral", "leve"]  # celular, painel e cartaz: texto legível, sem close forte
PLANOS_DE_TEXTO = ("celular", "tela", "painel", "bilhete", "placa", "cartaz", "caderno", "quadro", "monitor",
                   "radio", "ficha", "cupom", "visor", "passagem", "alerta", "letreiro", "app", "roteador",
                   "interfone", "camera")  # o cenário pode acrescentar os seus em PLANOS_DE_TEXTO


def enquadramentos(ep, cen=None):
    """Um enquadramento por beat: o do JSON ("camera": nome, "foco": [x, y] de 0 a 1) ou automático.
    O mesmo plano nunca volta com a mesma câmera em beats seguidos, e cada vez que volta ganha outro ângulo,
    para o vídeo não parecer repetido."""
    vezes, saida, anterior = {}, [], None
    for b in ep["beats"]:
        plano = b["plano"]
        nome = b.get("camera")
        texto = PLANOS_DE_TEXTO + tuple(getattr(cen, "PLANOS_DE_TEXTO", ()))
        ciclo = CICLO_TELA if (b.get("tipo") == "tela" or any(k in plano for k in texto)) else CICLO
        if nome not in ENQUADRAMENTOS:
            n = vezes.get(plano, 0)
            nome = ciclo[n % len(ciclo)]
            if anterior == (plano, nome):
                nome = ciclo[(n + 1) % len(ciclo)]
        vezes[plano] = vezes.get(plano, 0) + 1
        z, fx, fy, px, py = ENQUADRAMENTOS[nome]
        if b.get("foco"):
            fx, fy = b["foco"]
        saida.append({"nome": nome, "zoom": z, "fx": fx, "fy": fy, "px": px, "py": py})
        anterior = (plano, nome)
    return saida


def enquadrar(img, e, prog, zoom=1.035, dx=0.0, dy=0.0):
    """Aplica o enquadramento do beat; prog (0 a 1) move a câmera nas panorâmicas."""
    prog = max(0.0, min(1.0, prog))
    suave = prog * prog * (3 - 2 * prog)
    return _camera(img, zoom * e["zoom"], dx, dy, e["fx"] + e["px"] * suave, e["fy"] + e["py"] * suave)


def calcular_tempos(ep):
    if ep.get("final") and not ep.get("escolha"):
        ep["escolha"] = {"segundos": 8}  # Parte final: sem voto, só a cartela FIM
    tempos, t = [], abertura(ep)
    pasta = pasta_vozes(ep)
    fator = ep.get("velocidade", VELOCIDADE_FALA)
    for i, b in enumerate(ep["beats"]):
        arq = os.path.join(pasta, f"beat-{i:02d}.wav")
        fala = ler_wav(arq, fator) if os.path.exists(arq) else None
        if fala is not None:
            dur = len(fala) / SR + 0.28  # respiro curto entre falas: ritmo de corte rápido
        else:
            # estimativa sem voz, calibrada com a voz real do Fish Audio (22/dez: a voz saiu 2–14% mais longa
            # que a estimativa antiga de 0,36 s por palavra)
            dur = len(b["texto"].split()) * 0.40 + 0.75
        if b["tipo"] == "tela":
            dur += 1.0  # tempo para ler a tela do celular
        dur = max(1.5, dur)
        tempos.append({"inicio": t, "dur": dur, "fala": fala})
        t += dur
    fim_historia = t
    # voz real longa demais: corta beats marcados "cortavel" (do último para o primeiro) até caber em 75 s
    if all(tm["fala"] is not None for tm in tempos):
        cortaveis = [i for i, b in enumerate(ep["beats"]) if b.get("cortavel")]
        while fim_historia + max(ep["escolha"].get("segundos", 9), 62 - fim_historia) > LIMITE_S and cortaveis:
            i = cortaveis.pop()
            corte = tempos[i]["dur"]
            tempos[i].update(dur=0.0, fala=None, pulado=True)
            for tm in tempos[i + 1:]:
                tm["inicio"] -= corte
            fim_historia -= corte
            print(f"aviso de duração: beat {i} cortado ({corte:.1f} s) para caber em {LIMITE_S:.0f} s", file=sys.stderr, flush=True)
        t = fim_historia
    # o TikTok só paga vídeos com mais de 1 minuto: o cartão de voto estica até 62 s se preciso
    ep["escolha"]["segundos"] = max(ep["escolha"].get("segundos", 9), 62 - fim_historia)
    if ep["escolha"]["segundos"] > 11:
        print(f"aviso de ritmo: história (com abertura) de {fim_historia:.1f} s; o cartão de voto fica parado "
              f"{ep['escolha']['segundos']:.1f} s. Acrescente uma virada (alvo: história de 52 s ou mais).", file=sys.stderr, flush=True)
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


def _filtro(x, baixo=None, alto=None):
    """Passa-banda por FFT (simples e suficiente para efeito de voz)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if baixo:
        m *= 1 / (1 + (baixo / np.maximum(f, 1)) ** 4)
    if alto:
        m *= 1 / (1 + (f / alto) ** 4)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)


def efeito_voz(f, efeito, rng):
    """radio: banda de telefone/rádio, saturação, chiado e clique de PTT no começo e no fim.
    sussurro: mais baixo, sem grave e com reverb curto."""
    if efeito == "radio":
        pico = np.abs(f).max() + 1e-9
        y = _filtro(f / pico, 300, 3400)
        y = np.tanh(y * 3.0) * 0.55
        y += _filtro(rng.standard_normal(len(y)).astype(np.float32), 2000, 7000) * 0.025
        clique = rng.standard_normal(int(0.012 * SR)).astype(np.float32) * 0.5
        cauda = (rng.standard_normal(int(0.09 * SR)) * np.exp(-np.arange(int(0.09 * SR)) / (0.03 * SR))).astype(np.float32) * 0.25
        return (np.concatenate([clique, y, cauda]) * pico).astype(np.float32)
    if efeito == "sussurro":
        y = _filtro(f, 250, None) * 0.6
        n_ir = int(0.25 * SR)
        ir = (rng.standard_normal(n_ir) * np.exp(-np.arange(n_ir) / (0.06 * SR))).astype(np.float32)
        ir /= np.abs(ir).sum() / 4 + 1e-9
        tam = len(y) + n_ir
        molhado = np.fft.irfft(np.fft.rfft(y, tam) * np.fft.rfft(ir, tam), tam)[:tam].astype(np.float32)
        seco = np.concatenate([y, np.zeros(n_ir, np.float32)])
        return seco * 0.75 + molhado * 0.35
    return f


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
    personagens = ep.get("personagens", {})
    for b, tm in zip(ep["beats"], tempos):
        i0 = int(tm["inicio"] * SR)
        if tm["fala"] is not None:
            f = efeito_voz(tm["fala"], personagens.get(b.get("voz", "narrador"), {}).get("efeito"), rng)
            j = i0 + int(0.08 * SR)
            voz[j:j + len(f)] += f[: max(0, n - j)]
        if b.get("sfx") and not tm.get("pulado"):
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
    ab = abertura(ep)
    if ab:
        i_r = int(RECAP_S * SR)
        amb[:i_r] *= 0.5  # recap: só ambiente baixo e um ding quando a escolha acende
        s = sfx("ding")
        k = int(1.25 * SR)
        efeitos[k:k + len(s)] += s[: max(0, n - k)]
        i_s, i_c = i_r, int((RECAP_S + SILENCIO_S) * SR)
        amb[i_s:i_c] = 0
        efeitos[i_s:i_c] = 0  # silêncio total antes da cartela: corte dramático
        s = sfx("susto") * 0.8
        efeitos[i_c:i_c + len(s)] += s[: max(0, n - i_c)]
    mix = amb * duck + voz * 1.0 + efeitos * 0.8
    mix[int(fim_historia * SR):] *= 0.5  # cartão de voto: só ambiente e tique-taque, baixo
    mix = mix[: int(SR * total)]
    # normaliza só o pico aqui; o nível final (-14 LUFS, sem achatar a dinâmica) é feito pelo loudnorm do ffmpeg
    mix *= 0.9 / (np.abs(mix).max() + 1e-9)
    pcm = (np.clip(mix, -0.98, 0.98) * 32767).astype(np.int16)
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def loudnorm(wav):
    """Duas passadas do loudnorm em modo linear: -14 LUFS integrado, pico -1,5 dBTP, dinâmica preservada."""
    alvo = "I=-14:LRA=20:TP=-1.5"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", f"loudnorm={alvo}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        filtro = (f"loudnorm={alvo}:measured_I={m['input_i']}:measured_LRA={m['input_lra']}:measured_TP={m['input_tp']}"
                  f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError):
        filtro = f"loudnorm={alvo}"
    saida = wav.replace(".wav", "-lufs.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", filtro, "-ar", str(SR), saida], check=True)
    os.replace(saida, wav)


# ------------------------------------------------------------------ vídeo
def renderizar(caminho_ep, pasta_saida):
    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    cen = importlib.import_module(f"fabrica.cenas.{ep['cenario']}").Cenario()
    tempos, fim_historia, total = calcular_tempos(ep)
    enq = enquadramentos(ep, cen)
    os.makedirs(pasta_saida, exist_ok=True)
    nome = f"{ep['serie']}-parte-{ep['parte']:02d}"
    wav = os.path.join(pasta_saida, nome + ".wav")
    mp4 = os.path.join(pasta_saida, nome + ".mp4")
    montar_audio(ep, tempos, fim_historia, total, wav, cen)
    loudnorm(wav)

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
    ab = abertura(ep)
    med = ep.get("medidor")
    estado["med"] = med["inicio"] if med else 0
    luz_atual, bob_hz, bob_fase = 1.0, getattr(cen, "BOB_HZ", 0.3), 0.0
    preto = Image.new("RGB", (W, H), (0, 0, 0))
    fundo_recap = None

    def medidor_hud():
        if not med:
            return None
        parado = estado.get("med_parado", False)
        return (f"{med['rotulo']}: {int(round(estado['med']))} {med.get('unidade', '')}".strip(),
                estado["med"] <= med.get("perigo", -1), parado)

    for fr in range(n_frames):
        t = fr / FPS
        if t < ab:  # abertura da Parte 2+: recap, silêncio, cartela
            if t < RECAP_S:
                if fundo_recap is None:
                    fundo_recap = acab.aplicar(_camera(cen.desenhar(plano_final, 0.0, 5.0, ep["beats"][0], estado),
                                                       1.035, 0, 0), 0.0)
                img = _camera(fundo_recap, 1.0 + 0.02 * t / RECAP_S, 0, 0)
                visual.recap_voto(img, ep["recap"], t, ep["parte"] - 1, t=t)
            elif t < RECAP_S + SILENCIO_S:
                img = preto.copy()
            else:
                img = preto.copy()
                visual.cartela_parte(img, ep["parte"], t - RECAP_S - SILENCIO_S)
            proc.stdin.write(img.convert("RGB").tobytes())
            continue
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
                estado["med_ini"] = estado["med"]
                estado["med_alvo"] = b.get("medidor", estado["med"])
                estado["med_parado"] = bool(b.get("medidor_parado"))
            estado["dur_beat"] = tm["dur"]
            if med and not estado["med_parado"]:
                estado["med"] = estado["med_ini"] + (estado["med_alvo"] - estado["med_ini"]) * min(1.0, lt / tm["dur"])
            plano = b["plano"]
            img = cen.desenhar(plano, t, lt, b, estado)
            # luz do beat (0 = breu) com transição suave, e silhuetas que aparecem mesmo no escuro
            luz_atual += (b.get("luz", 1.0) - luz_atual) * min(1.0, 4.0 / FPS)
            if luz_atual < 0.995:
                img = Image.blend(preto, img.convert("RGB"), max(0.0, luz_atual))
            if b.get("silhuetas"):
                visual.silhuetas(img, t, lt, b["silhuetas"], luz_atual, seed=idx)
            ultimo_plano = (plano, b)
            # câmera: balanço (ônibus) ou mão tremendo (cenários parados), pequeno avanço a cada corte
            # e soco de zoom no susto; o tremor cresce com os batimentos
            tensao = max(0.0, (estado["bpm"] - 100) / 50)
            zoom = 1.035 + 0.035 * math.exp(-lt * 4) + (0.07 * math.exp(-lt * 6) if b.get("sfx") == "susto" else 0)
            zoom += 0.02 * min(1.0, lt / max(1.0, tm["dur"]))  # empurra devagar durante o beat
            amp = balanco * (1 + tensao)
            # balanço contínuo do corpo: correr ~2,2 Hz, andar ~1,2 Hz, parado ~0,3 Hz (bob_hz no beat)
            bob_hz += (b.get("bob_hz", getattr(cen, "BOB_HZ", 0.3)) - bob_hz) * min(1.0, 3.0 / FPS)
            bob_fase += 2 * math.pi * bob_hz / FPS
            a_bob = 3 + 10 * min(1.0, bob_hz / 2.2)
            dx = (math.sin(t * 2.1) * 6 + math.sin(t * 23) * 2) * amp + a_bob * 0.4 * math.sin(bob_fase / 2)
            dy = (math.sin(t * 1.7) * 8 + math.sin(t * 19) * 2) * amp + a_bob * math.sin(bob_fase)
            img = enquadrar(img, enq[idx], lt / max(0.5, tm["dur"]), zoom, dx, dy)
            if plano in maos and not b.get("sem_maos"):
                visual.maos_pov(img, t, maos[plano], tensao=tensao, **{"bob": a_bob * 1.6 * math.sin(bob_fase + 0.6),
                                                                         **maos_cores})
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
            visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], t, medidor_hud())
            quem = b.get("voz", "narrador")
            info = ep.get("personagens", {}).get(quem, {})
            cor = visual.BRANCO if quem == "narrador" else tuple(info.get("cor_legenda", cor_fala.get(quem, visual.ROSA)))
            fala_dur = len(tm["fala"]) / SR if tm["fala"] is not None else len(b["texto"].split()) * 0.30
            prog = (lt - 0.08) / max(0.5, fala_dur * 0.96)
            visual.legenda(img, b["texto"], b.get("destaque", []), y_legenda.get(plano, 1180), lt, cor_base=cor, prog=prog,
                           etiqueta=info.get("etiqueta") if quem != "narrador" else None)
        else:
            lt = t - fim_historia
            plano, b = (plano_final, ep["beats"][-1])
            if fundo_voto is None:
                fundo_voto = acab.aplicar(_camera(cen.desenhar(plano, t, 5.0, b, estado), 1.035, 0, 0), t)
            img = _camera(fundo_voto, 1.0 + 0.03 * min(1.0, lt / 10), math.sin(t * 1.7) * 4, math.sin(t * 1.3) * 4)
            visual.hud(img, ep["titulo_serie"], ep["parte"], estado["relogio"], estado["bpm"], t, medidor_hud())
            if ep.get("final"):
                visual.cartela_fim(img, lt, t=t)
            else:
                visual.cartao_voto(img, ep["escolha"], lt, ep["parte"] + 1, t=t, bpm=estado["bpm"])
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    resumo = {"arquivo": mp4, "duracao_s": round(total, 1),
              "beats": [{"i": i, "inicio": round(tm["inicio"], 2), "dur": round(tm["dur"], 2)} for i, tm in enumerate(tempos)]}
    if not 60 < total <= LIMITE_S + 1:
        resumo["alerta"] = (f"duração {total:.1f} s fora da faixa 60–{LIMITE_S:.0f} s: corte uma fala ou marque "
                            "beats com \"cortavel\": true")
    print(json.dumps(resumo, ensure_ascii=False))
    return resumo


def _camera(img, zoom, dx, dy, fx=0.5, fy=0.5):
    w2, h2 = int(W * zoom), int(H * zoom)
    big = img.resize((w2, h2), Image.BILINEAR)
    x0 = int(fx * w2 - W / 2 + dx)
    y0 = int(fy * h2 - H / 2 + dy)
    x0 = max(0, min(w2 - W, x0))
    y0 = max(0, min(h2 - H, y0))
    return big.crop((x0, y0, x0 + W, y0 + H))


if __name__ == "__main__":
    renderizar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "saida")
