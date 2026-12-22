"""Coleta números e votos de cada episódio pela API do Zernio e grava metricas.json (só números, sem texto
nem nome de quem comentou: o repositório é público).

Uso: python -m fabrica.metricas   (precisa de ZERNIO_API_KEY no ambiente)

- Lê as publicações dos últimos 45 dias nas contas de contas.json, inclusive as postadas fora do Zernio
  (pilotos que o Pedro posta pelo app do TikTok).
- Liga cada publicação a um episódio pelo externalId ("<serie>-parte-NN", posto pela fábrica) ou pela legenda.
- Votos: um por pessoa, a primeira das duas palavras da escolha que aparecer no comentário.
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.zernio.com/v2"


def get(caminho, chave, **params):
    url = f"{BASE}{caminho}?{urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {chave}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            corpo = json.loads(e.read().decode())
        except Exception:
            corpo = {}
        return e.code, corpo


def paginas(caminho, chave, **params):
    cursor = None
    for _ in range(50):
        st, r = get(caminho, chave, cursor=cursor, **params)
        if st != 200:
            yield st, r
            return
        yield st, r
        cursor = (r.get("pagination") or {}).get("nextCursor")
        if not cursor or not (r.get("pagination") or {}).get("hasMore", True):
            return


def sem_acento(txt):
    return "".join(c for c in unicodedata.normalize("NFD", txt or "") if unicodedata.category(c) != "Mn").lower()


def episodios():
    eps = {}
    for arq in sorted(glob.glob(os.path.join("episodios", "*", "parte-*.json"))):
        with open(arq, encoding="utf-8") as f:
            ep = json.load(f)
        chave = f"{ep['serie']}-parte-{ep['parte']:02d}"
        eps[chave] = ep
    return eps


class ColetaIncompleta(Exception):
    pass


def posts_da_fabrica(chave, eps):
    """Posts que a fábrica criou no Zernio (externalId = episódio): id do Zernio e id na rede -> episódio."""
    mapa, posts = {}, []
    lista = []
    for st, r in paginas("/posts", chave, limit=100):
        if st != 200:
            raise ColetaIncompleta(f"/posts respondeu {st}")
        lista += r.get("posts", r.get("data", []))
    for p in lista:
        ext = p.get("externalId")
        if ext not in eps:
            continue
        pid = p.get("_id") or p.get("id")
        posts.append((ext, pid, p))
        if pid:
            mapa[str(pid)] = ext
        for pl in p.get("platforms") or []:
            if pl.get("platformPostId"):
                mapa[str(pl["platformPostId"])] = ext
    return mapa, posts


def achar_episodio(row, eps, mapa=None):
    ext = (row.get("post") or {}).get("externalId") or row.get("externalId")
    if ext in eps:
        return ext
    for k in ("postId", "platformPostId", "externalPostId"):
        if mapa and str(row.get(k)) in mapa:
            return mapa[str(row.get(k))]
    conteudo = sem_acento((row.get("post") or {}).get("content", ""))[:60]
    if conteudo:
        for chave, ep in eps.items():
            if sem_acento(ep["post"]["legenda"])[:40] in conteudo or conteudo[:40] in sem_acento(ep["post"]["legenda"]):
                return chave
    pid = str(row.get("platformPostId", ""))
    for chave, ep in eps.items():
        if pid and pid in [str(v) for v in ep["post"].get("ids_externos", {}).values()]:
            return chave
    return None


NAO_VOTO = {"corredor", "corredores", "corrente", "correto", "correta", "corrida", "seguro", "segura-se",
            "seguranca", "ligacao", "ligado", "ligada", "apagao", "virgem", "virus", "abraco", "abracos", "ligeiro",
            "tampao", "saia", "atendente", "atendimento"}


def radical(w):
    return w[:-2] if len(w) > 4 and w[-2:] in ("ar", "er", "ir") else w


def casa_opcao(palavra, alvo):
    """A palavra do comentário vale como voto se for a opção, o imperativo ("segura", "corre", "sai") ou outra
    forma do mesmo verbo ("segurei", "corri", "corra", "correria"). Palavras parecidas que não são o verbo
    ("corredor", "seguro") ficam de fora."""
    if palavra in NAO_VOTO:
        return None
    for w, o in alvo.items():
        if palavra in (w, w[:-1]):
            return o
        r = radical(w)
        folga = 3 if len(r) >= 4 else 1  # radical curto ("lig", "vir") pega muita palavra parecida
        if len(r) >= 3 and r != w and palavra.startswith(r) and len(palavra) <= len(w) + folga:
            return o
    return None


def contar_votos(chave, conta, post_id, ep):
    if ep.get("final") or not ep.get("escolha"):
        return {}  # última parte da série: não pede voto
    opcoes = [ep["escolha"]["a"]["palavra"], ep["escolha"]["b"]["palavra"]]
    alvo = {sem_acento(o): o for o in opcoes}
    votos = {o: 0 for o in opcoes}
    quem = set()
    total = 0
    for st, r in paginas("/comments", chave, accountId=conta, postId=post_id, limit=100):
        if st != 200:
            return {"erro": st}
        for c in r.get("data", []):
            total += 1
            autor = (c.get("from") or {}).get("id") or c.get("id")
            if autor in quem:
                continue
            palavras = re.findall(r"[a-z]+", sem_acento(c.get("message", "")))
            for p in palavras:
                o = casa_opcao(p, alvo)
                if o:
                    votos[o] += 1
                    quem.add(autor)
                    break
    return {"votos": votos, "comentarios_lidos": total}


def retencao(curva):
    """Aceita a curva como lista por segundo ou lista de {second, value}; devolve % aos 3 s e 5 s."""
    if not curva:
        return None
    if isinstance(curva, dict):
        curva = curva.get("points") or curva.get("data") or list(curva.values())
    pontos = {}
    for i, p in enumerate(curva):
        if isinstance(p, dict):
            s = p.get("second", p.get("s", i))
            v = p.get("value", p.get("percent", p.get("retention")))
        else:
            s, v = i, p
        if isinstance(v, (int, float)):
            pontos[int(s)] = float(v)
    return {f"{s}s": pontos.get(s) for s in (3, 5, 10, 30)} if pontos else None


def coletar(chave):
    with open("contas.json", encoding="utf-8") as f:
        contas = json.load(f)
    eps = episodios()
    hoje = dt.date.today()
    saida = {"atualizado": dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).isoformat(timespec="minutes"), "episodios": {}, "agenda": {}, "avisos": []}
    mapa, posts = posts_da_fabrica(chave, eps)
    linhas = []
    for st, r in paginas("/metrics/posts", chave, accountId=",".join(contas.values()), include="post",
                         fromDate=(hoje - dt.timedelta(days=45)).isoformat(),
                         toDate=(hoje + dt.timedelta(days=1)).isoformat(), limit=100):
        if st != 200:
            raise ColetaIncompleta(f"/metrics/posts respondeu {st}")
        linhas += r.get("data", [])
    # post da fábrica publicado que a lista por conta não trouxe: pede as métricas pelo id do post
    vistos = {(str(x.get("postId")), x.get("platform")) for x in linhas}
    for ext, pid, p in posts:
        faltam = [pl.get("platform") for pl in p.get("platforms") or []
                  if pl.get("status") == "published" and (str(pid), pl.get("platform")) not in vistos]
        if not faltam:
            continue
        st, r = get("/metrics/posts", chave, postId=pid)
        novas = [x for x in (r.get("data") or []) if x.get("platform") in faltam] if st == 200 else []
        linhas += novas
        for rede in set(faltam) - {x.get("platform") for x in novas}:
            saida["avisos"].append(f"{ext} {rede}: publicado, mas o Zernio ainda não tem métricas")
    for row in linhas:
        ep_id = achar_episodio(row, eps, mapa)
        if not ep_id:
            continue
        rede = row.get("platform")
        # a mesma parte postada de novo (a antiga foi apagada): vale a versão que está no ar e, entre elas, a mais
        # recente (sem data de publicação = acabou de sair = mais recente)
        removido = (row.get("syncError") or {}).get("code") == "post_not_found"
        antigo = saida["episodios"].get(ep_id, {}).get(rede)
        if antigo:
            if removido and not antigo.get("removido"):
                continue
            if not (antigo.get("removido") and not removido) and \
                    (antigo.get("publicado") or "9999") > (row.get("publishedAt") or "9999"):
                continue
        m = row.get("metrics") or {}
        item = {
            "publicado": row.get("publishedAt"),
            "url": row.get("platformPostUrl"),
            "views": m.get("views"), "likes": m.get("likes"), "comentarios": m.get("comments"),
            "compartilhamentos": m.get("shares"),
            # o Zernio devolve averageWatchTime em milissegundos (totalWatchTime / views confirma)
            "tempo_medio_s": round(m["averageWatchTime"] / 1000, 1) if m.get("averageWatchTime") else None,
            "conclusao": m.get("completionRate"),
            "sincronizado": row.get("lastSyncedAt"),
            **({"erro_sync": row.get("syncError")} if row.get("syncError") else {}),
            **({"removido": True} if removido else {}),
        }
        if rede == "tiktok" and row.get("postId"):
            st2, r2 = get("/metrics/posts", chave, postId=row["postId"], include="retentionCurve")
            dados = [x for x in (r2.get("data") or []) if x.get("platform") in (None, "tiktok")] if st2 == 200 else []
            if dados:
                item["retencao"] = retencao(dados[0].get("retentionCurve"))
        alvo = row.get("platformPostId") or row.get("postId")
        item.update(contar_votos(chave, row.get("accountId"), alvo, eps[ep_id]))
        saida["episodios"].setdefault(ep_id, {})[rede] = item
    # agenda: o que a fábrica mandou ao Zernio e em que estado está (agendado, segurado, substituído, publicado)
    agora = dt.datetime.now(dt.timezone.utc)

    def data(txt):
        try:
            d = dt.datetime.fromisoformat((txt or "").replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=dt.timezone(dt.timedelta(hours=-3)))
        except (ValueError, TypeError):
            return None

    for ext, pid, p in posts:
        quando = p.get("scheduledFor")
        item = {"post": pid, "quando": quando, "status": p.get("status"),
                "redes": {pl.get("platform"): pl.get("status") for pl in p.get("platforms") or []}}
        q = data(quando)
        planejado = eps[ext]["post"].get("data")
        if q and q > agora and planejado and q.date() > dt.date.fromisoformat(planejado) + dt.timedelta(days=1):
            item["segurado"] = True  # adiado de propósito (adiar-post) para depois do dia planejado
            if q < agora + dt.timedelta(days=10):
                saida["avisos"].append(f"{ext}: post segurado {pid} vai sair sozinho em {quando}; "
                                       "adie de novo (adiar-post) se ainda não for para sair")
        saida["agenda"].setdefault(ext, []).append(item)
        for rede, st in item["redes"].items():
            if st in ("failed", "error"):
                saida["avisos"].append(f"{ext} {rede}: post com falha no Zernio ({pid})")
    for ext, itens in saida["agenda"].items():
        # se a parte tem outra versão não segurada, a segurada foi substituída e não trava a série
        if any(not i.get("segurado") for i in itens):
            for i in itens:
                if i.pop("segurado", False):
                    i["substituido"] = True
        # duas versões da mesma parte no ar/agendadas: só a mais recente vale (a velha foi apagada ou trocada)
        validos = sorted((i for i in itens if not i.get("substituido") and i.get("quando")),
                         key=lambda i: i["quando"])
        for i in validos[:-1]:
            if set(i["redes"]) == set(validos[-1]["redes"]):
                i["substituido"] = True
    # placar somando as redes (o placar oficial é o que o Zernio mostra; decisão do Pedro, 22/dez)
    for ep_id, redes in saida["episodios"].items():
        placar = {}
        for item in redes.values():
            for k, v in (item.get("votos") or {}).items():
                placar[k] = placar.get(k, 0) + v
        redes["placar"] = placar
        for rede, item in list(redes.items()):
            if not isinstance(item, dict) or rede == "placar":
                continue
            if item.get("erro") == 404:
                saida["avisos"].append(f"{ep_id} {rede}: post não encontrado na rede (provavelmente apagado)")
            elif "erro" in item:
                saida["avisos"].append(f"{ep_id} {rede}: comentários não lidos (erro {item['erro']})")
            elif (item.get("comentarios") or 0) > 0 and not item.get("comentarios_lidos") and not eps[ep_id].get("final"):
                saida["avisos"].append(f"{ep_id} {rede}: {item['comentarios']} comentários na rede, nenhum lido pela API")
        redes["completo"] = True
        redes["views_total"] = sum((i.get("views") or 0) for k, i in redes.items() if isinstance(i, dict) and "views" in i)
    return saida


if __name__ == "__main__":
    chave = os.environ.get("ZERNIO_API_KEY")
    if not chave:
        sys.exit("Defina ZERNIO_API_KEY.")
    try:
        dados = coletar(chave)
    except ColetaIncompleta as e:
        sys.exit(f"Coleta incompleta, metricas.json não foi alterado: {e}")
    with open("metricas.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    print(json.dumps({"episodios": len(dados["episodios"]), "avisos": dados["avisos"]}, ensure_ascii=False))
