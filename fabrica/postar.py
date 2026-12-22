"""Agenda a publicação de um episódio no TikTok e no YouTube pela API do Zernio.

Uso: python -m fabrica.postar episodios/ultimo-onibus/parte-01.json <arquivo.mp4 | url-publica>

- Se receber um arquivo local, sobe para o armazenamento do Zernio (POST /media/uploads, PUT, complete)
  e usa a URL devolvida. Assim não dependemos de a URL do release do GitHub (que redireciona) funcionar.
- A chave vem do segredo ZERNIO_API_KEY (nunca no código: o repositório é público).
- Os ids das contas ficam em contas.json (ids não são segredo).
- Publica no próximo horário das 19h30 de São Paulo, ou na hora de "post.horario" e no dia de "post.data".
- "post.redes" limita as redes (ex.: ["youtube"] nos 2 primeiros pilotos, que você posta no TikTok pelo app).
"""
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

from fabrica import hashtags

BASE = "https://api.zernio.com/v2"
API = BASE + "/posts"
FUSO = dt.timezone(dt.timedelta(hours=-3))


def chamar(metodo, url, corpo=None, chave=None, extra=None):
    cab = {"Authorization": f"Bearer {chave}", "Content-Type": "application/json", **(extra or {})}
    if metodo == "POST":  # o Zernio exige Idempotency-Key nos POST
        cab.setdefault("Idempotency-Key", str(uuid.uuid4()))
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            texto = r.read().decode()
            return r.status, (json.loads(texto) if texto else {})
    except urllib.error.HTTPError as e:
        print("ERRO", metodo, url, e.code, e.read().decode()[:800])
        sys.exit(1)


def subir_video(caminho, chave, tipo="video/mp4"):
    tamanho = os.path.getsize(caminho)
    _, up = chamar("POST", BASE + "/media/uploads", {
        "filename": os.path.basename(caminho), "contentType": tipo, "size": tamanho}, chave)
    with open(caminho, "rb") as f:
        req = urllib.request.Request(up["uploadUrl"], data=f.read(), method="PUT",
                                     headers={"Content-Type": tipo})
    with urllib.request.urlopen(req, timeout=600) as r:
        if r.status >= 300:
            sys.exit(f"Falha no envio do vídeo: {r.status}")
    _, fim = chamar("POST", f"{BASE}/media/uploads/{up['id']}/complete", None, chave)
    print("vídeo no Zernio:", fim.get("status"), flush=True)
    return fim.get("url") or up["url"]


def proximo_horario(texto="19:30", data=None):
    """Hora de publicar. Com "data" (AAAA-MM-DD) usa esse dia; sem, o próximo horário livre (min. 20 min)."""
    h, m = map(int, texto.split(":"))
    agora = dt.datetime.now(FUSO)
    if data:
        alvo = dt.datetime.fromisoformat(data).replace(hour=h, minute=m, tzinfo=FUSO)
        if alvo <= agora + dt.timedelta(minutes=20):
            sys.exit(f"Data de publicação já passou: {alvo.isoformat()}")
        return alvo.isoformat()
    alvo = agora.replace(hour=h, minute=m, second=0, microsecond=0)
    if alvo <= agora + dt.timedelta(minutes=20):
        alvo += dt.timedelta(days=1)
    return alvo.isoformat()


def montar_corpo(ep, url, contas, capa=None):
    post = ep["post"]
    redes = os.environ.get("REDES", "").split() or post.get("redes", ["tiktok", "youtube"])
    plataformas = []
    if "tiktok" in redes:
        plataformas.append({"platform": "tiktok", "accountId": contas["tiktok"], "platformOptions": {
            "privacyLevel": "PUBLIC_TO_EVERYONE", "allowComment": True, "allowDuet": True, "allowStitch": True,
            "commercialContentType": "none", "expressConsentGiven": True,
            # sem rótulo de IA (decisão do Pedro, 21/dez): animação 2D claramente fictícia; se a rede detectar, ela marca
            "videoMadeWithAi": False,
            # capa do TikTok: um quadro do próprio vídeo (thumbnailUrl entraria como 1º quadro em conta pessoal)
            **({"videoCoverTimestampMs": int(post["capa_segundo"] * 1000)} if post.get("capa_segundo") is not None else {})}})
    if "youtube" in redes:
        plataformas.append({"platform": "youtube", "accountId": contas["youtube"], "platformOptions": {
            "title": hashtags.titulo_youtube(ep), "visibility": "public", "madeForKids": False,
            "containsSyntheticMedia": False,  # animação fictícia, sem pessoa real (decisão do Pedro, 21/dez)
            "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR",
            "categoryId": "24",  # Entretenimento
            "tags": hashtags.tags_youtube(ep),
            **({"thumbnailUrl": capa} if capa else {})}})
    # legenda própria por rede, com as hashtags da estratégia (fabrica/hashtags.py); sem crédito de voz
    for p in plataformas:
        p["customContent"] = hashtags.legenda(ep, p["platform"])
    legenda = plataformas[0]["customContent"]
    quando = {"publishNow": True} if os.environ.get("AGORA") == "1" else {
        "scheduledFor": proximo_horario(post.get("horario", "19:30"), post.get("data"))}
    return {
        "content": legenda,
        "mediaItems": [{"type": "video", "url": url, "mimeType": "video/mp4"}],
        "platforms": plataformas,
        **quando,
        "timezone": "America/Sao_Paulo",
        "externalId": f"{ep['serie']}-parte-{ep['parte']:02d}",  # metricas.py liga o post ao episódio por aqui
        "tags": [ep["serie"], f"v{versao(ep)}"],
    }


def versao(ep):
    return int(ep["post"].get("versao", 1))


def versao_sufixo(ep):
    return "" if versao(ep) == 1 else f"-v{versao(ep)}"  # v1 mantém a chave antiga (posts já feitos)


def ja_postado(ep, chave):
    """Post desta parte e versão que já está no Zernio (agendado para breve ou publicado), ou None.

    Evita post duplicado quando a fábrica roda de novo (reenvio, ajuste no JSON, push repetido).
    Post segurado (adiado para mais de 2 dias depois do horário do episódio) ou com falha não conta.
    """
    ext = f"{ep['serie']}-parte-{ep['parte']:02d}"
    req = urllib.request.Request(f"{API}?limit=100", headers={"Authorization": f"Bearer {chave}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = json.loads(r.read().decode() or "{}")
    except Exception as e:  # sem como conferir: segue (a Idempotency-Key ainda protege)
        print("aviso: não deu para conferir posts existentes:", e)
        return None
    limite = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)
    for p in dados.get("posts", dados.get("data", [])):
        if p.get("externalId") != ext or p.get("status") in ("failed", "error", "draft"):
            continue
        tags = [str(t) for t in p.get("tags") or []]
        v = next((int(t[1:]) for t in tags if t[:1] == "v" and t[1:].isdigit()), 1)
        if v != versao(ep):
            continue
        quando = p.get("scheduledFor") or p.get("publishedAt") or ""
        try:
            q = dt.datetime.fromisoformat(quando.replace("Z", "+00:00"))
            if q.tzinfo is None:
                q = q.replace(tzinfo=FUSO)
        except ValueError:
            q = None
        if q and q > limite:
            continue  # segurado de propósito
        return p.get("_id") or p.get("id")
    return None


def postar(caminho_ep, video):
    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    with open("contas.json", encoding="utf-8") as f:
        contas = json.load(f)
    chave = os.environ["ZERNIO_API_KEY"]
    existente = ja_postado(ep, chave)
    if existente and os.environ.get("FORCAR") != "1":
        print(f"já existe post desta parte (versão {versao(ep)}) no Zernio: {existente}. Nada a fazer.")
        return
    url = subir_video(video, chave) if os.path.isfile(video) else video
    # capa: marca/capas/<serie>-parte-NN.jpg (ou "post.capa"), enviada ao Zernio e usada no YouTube
    arq_capa = ep["post"].get("capa") or f"marca/capas/{ep['serie']}-parte-{ep['parte']:02d}.jpg"
    if not os.path.isfile(arq_capa) and os.path.isfile(video):  # parte nova: a capa sai do próprio vídeo
        from fabrica import capa as gerador
        arq_capa = gerador.gerar(ep, video, os.path.join(os.path.dirname(video) or ".", "capa.jpg")) or ""
    capa = subir_video(arq_capa, chave, "image/jpeg") if arq_capa and os.path.isfile(arq_capa) else None
    corpo = montar_corpo(ep, url, contas, capa)
    # uma publicação por parte de série: rodar de novo não duplica o post
    # (repostar de propósito uma parte já agendada/publicada = "post.versao" + 1; ver ja_postado)
    redes = "-".join(sorted(p["platform"] for p in corpo["platforms"]))
    idem = hashlib.sha1(f"{ep['serie']}-{ep['parte']}-{redes}{versao_sufixo(ep)}".encode()).hexdigest()
    status, resp = chamar("POST", API, corpo, chave, {"Idempotency-Key": idem})
    print(status, json.dumps(resp, ensure_ascii=False)[:500])


if __name__ == "__main__":
    postar(sys.argv[1], sys.argv[2])
