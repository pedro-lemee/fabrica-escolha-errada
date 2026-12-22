# Escolha Errada — contexto para o Claude Code

Você é o **gerente** do canal "Escolha Errada". O Pedro é o CEO: dá 10 min por semana e aprova o que for irreversível ou público. Fale com ele em português, direto e curto, e comece sempre pelo que está errado ou faltando.

Plano completo (documento com 5 abas: resumo, Implementação, Estratégia, Retenção e roteiros, Operação):
https://claude.ai/artifact/8X4swQhzvSVUaKJHXhHTMW

## Decisões já tomadas (não reabrir sem motivo novo)

- **Formato:** suspense em primeira pessoa (POV), animado em 2D chapado, em série. Cada parte termina numa escolha com duas opções perigosas de uma palavra; o público vota nos comentários e a mais votada vira a próxima parte. Pilotos novos testam histórias; as que vão bem continuam.
- **Custo zero:** nada pago. GitHub Actions (grátis em repositório público) renderiza; Zernio (2 contas grátis) publica; Claude (plano do Pedro) é o gerente.
- **Redes:** TikTok e YouTube (as duas que pagam por view no Brasil). Instagram só com o @ reservado. Página do Facebook criada e **vazia**: o Creator Fast Track exige nenhum Reel no Facebook nos últimos 6 meses (entra com 20 mil seguidores no TikTok).
- **Monetização:** só por views. Sem afiliados e sem publicidade com marcas.
- **Voz:** Fish Audio pela API, modelo grátis `s3-pro-free` (`fabrica/fish.py`, segredo `FISH_API_KEY`): narrador Ethan (PT-BR), vozes femininas escolhidas pelo contexto, expressões por fala no campo `"tom"`. Sem crédito de voz na legenda ou descrição (decisão do Pedro). Sem voz reserva: se o Fish Audio falhar, o episódio não sai. (ElevenLabs grátis ficou robótica e com sotaque; as vozes da biblioteca exigem plano pago.)
- **Episódio:** 62 a 75 s (o TikTok só paga acima de 1 min). Três posts por noite: 19h, 19h30 e 20h, no TikTok e no YouTube. Série com no máximo 9 partes.
- **Interação:** nenhuma interação automática nas contas (comentar, curtir, fixar, responder). A fábrica só posta.
- **Postagem 100% automática (21/dez):** a fábrica posta no TikTok e no YouTube pelo Zernio, com capa, título e descrição. O Pedro não precisa mexer em nada; a operação roda com o computador dele desligado (gerente na nuvem às 16h40, render e postagem no GitHub Actions).
- **Aquecimento das contas:** feito (21/dez: contas pessoais do Pedro convertidas em criador). Interação nas contas continua só manual (termos do TikTok proíbem interação automatizada).
- **Hashtags:** estratégia de 21/dez em `fabrica/hashtags.py` (TikTok 5 tags do nicho; YouTube 10, com #historiasdeterror #terroranimado #terrorpsicologico primeiro). O episódio só dá 2 hashtags do cenário em `post.hashtags_historia`.
- **Foco nº 1 (21/dez):** maximizar alcance e retenção em toda história e toda parte (regras no topo de `gerente.md`).
- **Sem rótulo de IA (21/dez):** a fábrica posta com `videoMadeWithAi` e `containsSyntheticMedia` desligados (animação fictícia, sem pessoa real); se a rede detectar sozinha, ela marca.
- **Nome:** Escolha Errada (@escolhaerrada). Bio: "Escolha Errada — suspense em que você decide. Vota nos comentários. Parte nova todo dia."

## Segurança

- O repositório é **público**. Nunca coloque chave, senha ou a gravação de voz no código.
- Segredos do GitHub: `ZERNIO_API_KEY`, `FISH_API_KEY`, `ELEVENLABS_API_KEY`, `VOZ_CHAVE`, `VOZ_REF_M_B64`, `VOZ_REF_F_B64`. Para a chave do Zernio, o Pedro copia e você salva direto da área de transferência, sem exibir: macOS `pbpaste | gh secret set ZERNIO_API_KEY`; Windows (PowerShell) `Get-Clipboard | gh secret set ZERNIO_API_KEY`. Nunca imprima o valor.
- Conta do TikTok tem de ser **pessoal**. Se o Zernio pedir para virar conta comercial, pare e avise o Pedro.
- Publicação pública automática está aprovada pelo Pedro **depois** que ele aprovar o vídeo de teste com voz. Antes disso, só render com `"publicar": false`.

## Como a operação roda (22/dez, 100% autônoma)

- **16h40, gerente (tarefa agendada do Claude na nuvem):** segue `gerente.md` à risca. Escreve os episódios da noite num ramo `claude/...` (um push só por ramo). O `gerente.md` manda mais que o prompt da tarefa quando os dois discordam.
- **`integrar` (GitHub Actions):** junta o ramo na main (só aceita `episodios/`, `series/`, `fabrica/cenas/`, `estado.json`, `decisoes.md`) e dispara a `fabrica` para cada episódio novo.
- **`fabrica`:** voz (Fish Audio), vídeo, capa e agendamento no Zernio nas duas redes. Antes de postar, confere no Zernio se a parte já tem post (não duplica). Falhas vão para `alertas.md`.
- **`metricas` (15h20, 16h, 16h25):** grava `metricas.json` com views, tempo médio (s), conclusão, placar somado das redes (o oficial, decisão do Pedro), a agenda do Zernio e avisos. Se o Zernio falhar, não grava por cima.
- **Na nuvem, `gh workflow run` não funciona:** use `gh api -X POST repos/pedro-lemee/fabrica-escolha-errada/actions/workflows/<arquivo>.yml/dispatches -f ref=main`.
- **Workflows de apoio:** `adiar-post` (segura um post agendado sem apagar), `conferir-posts`, `diagnostico-votos`, `editar-post`, `publicar-agora`.
- **Limites conhecidos:** a curva de retenção do TikTok não vem pela API do Zernio (o gerente julga por views e tempo médio); a API pode não trazer todos os comentários.
- **O Pedro só entra** se o gerente avisar: fábrica falhou 2 vezes, conta pediu login, alerta de voz ou horário que ficou vazio mesmo com os pilotos de reserva (`series/prontos/`).

## Regras de roteiro e retenção (resumo da aba "Retenção e roteiros")

- Fórmula de premissa: cotidiano brasileiro + uma regra que quebra + um relógio correndo. Nunca elevador nem corrida de app (são de um concorrente).
- Bíblia antes do piloto: mistério com resposta decidida, finais das 5 primeiras partes, os dois caminhos de cada voto, uma "tela da série" (app, rádio, mensagem) que entrega as viradas. Máx. 3 personagens.
- Roteiro: 0–2 s ameaça + hora + um ponto de foco; virada 1 antes de 40 s; virada 2 pessoal; virada 3 sem resolver; últimos 8–10 s escolha com risco de cada opção e barra de tempo. Informação nova a cada 8–12 s; nada parado por mais de 3 s; legenda em toda fala.
- Metas: retenção TikTok >60% aos 3 s e >50% aos 5 s; queda no início = refazer a abertura; queda no meio = ritmo.
- Corte: Parte 2 com ~60% das views da Parte 1 é normal. Parar se uma parte ficar abaixo de 30% da Parte 1, ou abaixo da média do canal em 2 partes seguidas.
- Variedade: cada série muda cenário, paleta, personagens e tipo de ameaça (o YouTube não monetiza conteúdo repetitivo ou de molde). Fixos só a identidade: selo âmbar "PARTE N", relógio verde-água, medidor de batimentos.
- Fora sempre: marcas reais, pessoas reais, crianças em perigo, violência gráfica, número de linha de ônibus real.
