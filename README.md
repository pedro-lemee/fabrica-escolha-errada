# Fábrica Escolha Errada

Canal de suspense em POV, animado em 2D, em que o público escolhe a continuação nos comentários.

## Como roda

1. **Gerente (Claude, tarefa agendada diária):** lê votos e métricas em `metricas.json` (gravado pelo workflow `metricas`), segue `gerente.md`, decide os episódios da noite, escreve o JSON em `episodios/<serie>/parte-NN.json` e registra a decisão em `decisoes.md`.
2. **Fábrica (GitHub Actions, grátis em repositório público):** ao receber o JSON, gera as falas (`fabrica/voz.py`, Fish Audio), monta o vídeo 1080x1920 (`fabrica/render.py`), publica o MP4 como release e agenda o post no TikTok e no YouTube no horário de `post.horario` (19h, 19h30, 20h) (`fabrica/postar.py`, API do Zernio).
3. **Você:** relatório de segunda-feira, 10 minutos.

## Segredos do repositório (Settings → Secrets and variables → Actions)

- `ZERNIO_API_KEY`: chave da API do Zernio.
- `VOZ_REFERENCIA_B64`: a gravação de referência do narrador, em opus e base64. Fica fora do código porque o repositório é público.

## Arquivos

- `series/<serie>.md`: bíblia de cada série (premissa, mistério com resposta, escada de ganchos).
- `episodios/<serie>/parte-NN.json`: roteiro de cada episódio. `"post": {"publicar": true}` libera a publicação; sem isso, o vídeo é só renderizado para revisão.
- `fabrica/cenas/<cenario>.py`: o cenário desenhado de cada série. Série nova ganha cenário novo.
- `contas.json`: ids das contas no Zernio (não são segredo).
- `estado.json`: séries ativas, fila de pilotos e números de cada parte.

## Testar no computador

```
python -m fabrica.render episodios/ultimo-onibus/parte-01.json saida
```

Sem falas geradas, o tempo de cada cena é estimado pelo texto e o vídeo sai sem voz.

Fontes: Inter e Anton, licença SIL Open Font License (ver `fontes/`).
