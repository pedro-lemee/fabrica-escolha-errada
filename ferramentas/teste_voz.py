"""Teste de vozes prontas (sem voz de pessoa real).

1) referencias: o Kokoro (Apache 2.0) gera ~10 s de cada timbre pt-BR (pm_alex, pf_dora).
2) amostras: o Chatterbox Multilingual (MIT) clona esses timbres com entonação mais natural.

Uso:
  python ferramentas/teste_voz.py referencias <pasta_modelos_kokoro> <pasta_saida>
  python ferramentas/teste_voz.py amostras <pasta_saida>
"""
import sys
import time

REFERENCIAS = {
    "pm_alex": "Eu moro com a minha mãe num apartamento pequeno, no terceiro andar. Toda noite ela "
               "confere a porta duas vezes antes de dormir. Hoje ela esqueceu. E eu só percebi isso tarde demais.",
    "pf_dora": "Filho, sou eu. Abre a porta, por favor. Eu esqueci a chave lá embaixo e o corredor tá "
               "muito escuro. Por que você tá demorando tanto? Eu sei que você tá acordado.",
}

FALAS = [
    ("narrador", "pm_alex", "Três e doze da manhã. Minha mãe bateu na porta do meu quarto.", 0.6),
    ("narrador", "pm_alex", "Só que ela acabou de me mandar mensagem: não abre. Eu tô trancada no banheiro.", 0.8),
    ("mae", "pf_dora", "Filho, abre a porta. Sou eu.", 0.6),
    ("mae", "pf_dora", "Por que você tá me olhando assim pelo vão da porta?", 0.9),
]


def referencias(modelos, saida):
    import soundfile as sf
    from kokoro_onnx import Kokoro

    k = Kokoro(f"{modelos}/kokoro-v1.0.int8.onnx", f"{modelos}/voices-v1.0.bin")
    for voz, texto in REFERENCIAS.items():
        audio, sr = k.create(texto, voice=voz, speed=1.0, lang="pt-br")
        sf.write(f"{saida}/ref-{voz}.wav", audio, sr)
        print(voz, round(len(audio) / sr, 1), "s", flush=True)


def amostras(saida):
    import soundfile as sf
    import torch

    _load = torch.load
    torch.load = lambda *a, **k: _load(*a, **{**k, "map_location": torch.device("cpu")})
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    for i, (quem, ref, texto, exag) in enumerate(FALAS):
        for cfg in (0.3, 0.5):
            t0 = time.time()
            wav = m.generate(texto, language_id="pt", audio_prompt_path=f"{saida}/ref-{ref}.wav",
                             exaggeration=exag, cfg_weight=cfg, temperature=0.8)
            sf.write(f"{saida}/cb-{i:02d}-{quem}-cfg{cfg}.wav", wav.squeeze(0).numpy(), m.sr)
            print(i, quem, f"cfg {cfg}: {wav.shape[-1] / m.sr:.1f}s de áudio em {time.time() - t0:.0f}s", flush=True)


def bancos(pasta_refs, saida):
    """Uma amostra por referência humana: ref-m-* fala como narrador, ref-f-* como a mãe."""
    import glob
    import os
    import soundfile as sf
    import torch

    _load = torch.load
    torch.load = lambda *a, **k: _load(*a, **{**k, "map_location": torch.device("cpu")})
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    os.makedirs(saida, exist_ok=True)
    for ref in sorted(glob.glob(f"{pasta_refs}/ref-[mf]-*.wav")):
        nome = os.path.basename(ref)[4:-4]
        falas = [f for f in FALAS if (f[0] == "narrador") == nome.startswith("m-")]
        for i, (_, _, texto, exag) in enumerate(falas):
            t0 = time.time()
            wav = m.generate(texto, language_id="pt", audio_prompt_path=ref,
                             exaggeration=exag, cfg_weight=0.5, temperature=0.8)
            sf.write(f"{saida}/{nome}-{i}.wav", wav.squeeze(0).numpy(), m.sr)
            print(nome, i, f"{wav.shape[-1] / m.sr:.1f}s em {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "referencias":
        referencias(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "bancos":
        bancos(sys.argv[2], sys.argv[3])
    else:
        amostras(sys.argv[2])
