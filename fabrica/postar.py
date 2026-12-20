"""Agenda a publicação de um episódio no TikTok e no YouTube pela API do Zernio.

Uso: python -m fabrica.postar episodios/ultimo-onibus/parte-01.json <url-publica-do-mp4>

- A chave vem do segredo ZERNIO_API_KEY (nunca no código: o repositório é público).
- Os ids das contas ficam em contas.json (ids não são segredo).
- Publica no próximo horário das 19h30 de São Paulo, ou na hora marcada em "post.horario".
- "post.redes" limita as redes (ex.: ["youtube"] nos 2 primeiros pilotos, que você posta no TikTok pelo app).
"""
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.request

API = "https://api.zernio.com/v2/posts"
FUSO = dt.timezone(dt.timedelta(hours=-3))


def proximo_horario(texto="19:30"):
    h, m = map(int, texto.split(":"))
    agora = dt.datetime.now(FUSO)
    alvo = agora.replace(hour=h, minute=m, second=0, microsecond=0)
    if alvo <= agora + dt.timedelta(minutes=20):
        alvo += dt.timedelta(days=1)
    return alvo.isoformat()


def montar_corpo(ep, url, contas):
    post = ep["post"]
    redes = post.get("redes", ["tiktok", "youtube"])
    plataformas = []
    if "tiktok" in redes:
        plataformas.append({"platform": "tiktok", "accountId": contas["tiktok"], "platformOptions": {
            "privacyLevel": "PUBLIC_TO_EVERYONE", "allowComment": True, "allowDuet": False, "allowStitch": False,
            "commercialContentType": "none", "expressConsentGiven": True, "videoMadeWithAi": True}})
    if "youtube" in redes:
        plataformas.append({"platform": "youtube", "accountId": contas["youtube"], "platformOptions": {
            "title": post["titulo_youtube"][:100], "visibility": "public", "madeForKids": False}})
    return {
        "content": post["legenda"],
        "mediaItems": [{"type": "video", "url": url, "mimeType": "video/mp4"}],
        "platforms": plataformas,
        "scheduledFor": proximo_horario(post.get("horario", "19:30")),
        "timezone": "America/Sao_Paulo",
    }


def postar(caminho_ep, url):
    with open(caminho_ep, encoding="utf-8") as f:
        ep = json.load(f)
    with open("contas.json", encoding="utf-8") as f:
        contas = json.load(f)
    corpo = montar_corpo(ep, url, contas)
    chave = os.environ["ZERNIO_API_KEY"]
    idem = hashlib.sha1(f"{ep['serie']}-{ep['parte']}-{url}".encode()).hexdigest()
    req = urllib.request.Request(API, data=json.dumps(corpo).encode(), method="POST", headers={
        "Authorization": f"Bearer {chave}", "Content-Type": "application/json", "Idempotency-Key": idem})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print(r.status, r.read().decode()[:500])
    except urllib.error.HTTPError as e:
        print("ERRO", e.code, e.read().decode()[:800])
        sys.exit(1)


if __name__ == "__main__":
    postar(sys.argv[1], sys.argv[2])
