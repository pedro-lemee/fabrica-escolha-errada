"""Hashtags, tags e palavra-chave de cada rede, montadas na hora de postar (estratégia de 21/dez).

Pesquisa (21/dez/2026, resumo em decisoes.md):
- TikTok trava em 5 hashtags. Usar as 5, todas do nicho. #fyp/#viral/#parati não ajudam (e #parati puxa
  público em espanhol). #pov está saturada e #escolhaerrada não dá alcance: viram texto na legenda.
  O TikTok lê a legenda como busca: a frase "história de terror ... Parte N" vai antes das hashtags.
- YouTube: até 3 hashtags aparecem acima do título; acima de 60 ele ignora todas. 8 a 10 no total.
  Descrição e hashtags idênticas em todo vídeo contam como repetitivo: 2 tags mudam por história.
  O público busca "história de terror animada" e "história de terror parte N": isso vai no título.

O episódio escreve só a história em "post.legenda" (linhas só de hashtags são descartadas) e
"post.hashtags_historia": 2 hashtags do cenário/ameaça (sem #, ex.: ["onibus", "madrugada"]).
"""
import re
import unicodedata

TIKTOK_FIXAS = ["historiadeterror", "terror", "suspense"]
TIKTOK_ALTERNA = ["misterio", "assustador"]  # uma por parte, alternando (variação entre posts)

YOUTUBE_PRIMEIRAS = ["historiasdeterror", "terroranimado", "terrorpsicologico"]  # acima do título
YOUTUBE_DEPOIS = ["historiadeterror", "terror", "vocedecide", "terrorbrasileiro"]
YOUTUBE_FIM = ["shorts"]

YOUTUBE_TAGS_FIXAS = ["história de terror", "histórias de terror", "história de terror animada",
                      "terror animado", "terror psicológico", "suspense", "história de suspense",
                      "série de terror", "pov terror", "você decide", "escolha errada", "terror brasileiro"]

# Nunca usar: atraem público infantil, são enganosas ou de outro formato.
PROIBIDAS = {"fyp", "foryou", "foryoupage", "viral", "parati", "pravoce", "xyzbca", "creepypasta", "gore",
             "animacao", "desenho", "infantil", "roblox", "gacha", "oquevocefaria", "truecrime"}


def limpar(tag):
    tag = unicodedata.normalize("NFKD", str(tag)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", tag.lower())


def _unicas(tags):
    vistas, saida = set(), []
    for t in map(limpar, tags):
        if t and t not in vistas and t not in PROIBIDAS:
            vistas.add(t)
            saida.append(t)
    return saida


def _historia(ep):
    return _unicas(ep.get("post", {}).get("hashtags_historia", []))[:2]


def texto_sem_hashtags(legenda):
    """Tira linhas que são só hashtags e a linha de crédito de voz (decisão do Pedro, 21/dez)."""
    linhas = [l for l in legenda.strip().splitlines()
              if not re.fullmatch(r"\s*(#\S+\s*)+", l) and not l.strip().lower().startswith("vozes")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()


def linha(ep, rede):
    historia = _historia(ep)
    if rede == "tiktok":
        alterna = TIKTOK_ALTERNA[(ep.get("parte", 1) - 1) % len(TIKTOK_ALTERNA)]
        return " ".join("#" + t for t in _unicas(TIKTOK_FIXAS + historia[:1] + [alterna])[:5])
    return " ".join("#" + t for t in _unicas(YOUTUBE_PRIMEIRAS + historia + YOUTUBE_DEPOIS + YOUTUBE_FIM)[:10])


def palavra_chave(ep, rede):
    """Frase de busca antes das hashtags (o TikTok e o YouTube leem a legenda como texto de busca)."""
    n = ep.get("parte", 1)
    if ep.get("final"):
        return f"História de terror animada, Parte {n}, final. Escolha Errada."
    if rede == "tiktok":
        return f"História de terror em POV, Parte {n}. Escolha Errada: você decide o que acontece."
    return f"História de terror animada, Parte {n}. Escolha Errada: você decide o que acontece."


def legenda(ep, rede):
    return f"{texto_sem_hashtags(ep['post']['legenda'])}\n\n{palavra_chave(ep, rede)}\n{linha(ep, rede)}"


def titulo_youtube(ep):
    """Gancho + "| História de terror – Parte N" quando couber em 100 caracteres."""
    titulo = ep["post"]["titulo_youtube"].strip()
    n = ep.get("parte", 1)
    if "terror" not in titulo.lower():
        base = re.sub(r"\s*\|\s*Parte\s*\d+\s*$", "", titulo, flags=re.I)
        for sufixo in (f" | História de terror – Parte {n}", f" | Terror – Parte {n}", f" | Parte {n}"):
            if len(base + sufixo) <= 100:
                return base + sufixo
    return titulo[:100]


def tags_youtube(ep):
    """Campo "tags" do YouTube: cenário da história primeiro, depois as fixas (até 480 caracteres)."""
    post = ep.get("post", {})
    n = ep.get("parte", 1)
    genericas = {"suspense", "terror", "pov", "shorts", "historia de terror", "escolha errada", "voce decide"}
    proprias = [t for t in post.get("tags_youtube", []) if t.strip().lower() not in genericas]
    tags, total = [], 0
    for t in [f"história de terror parte {n}"] + proprias + YOUTUBE_TAGS_FIXAS:
        t = t.strip().lower()
        if t and t not in tags and total + len(t) + 1 <= 480:
            tags.append(t)
            total += len(t) + 1
    return tags
