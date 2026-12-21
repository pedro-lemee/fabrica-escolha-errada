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

## O que já está pronto (20/dez)

- `fabrica/render.py` + `fabrica/visual.py` + `fabrica/cenas/onibus.py`: vídeo 1080x1920 em 2D (testado: 62 s, renderiza em ~1 min com 2 núcleos).
- `fabrica/voz.py` (Chatterbox), `fabrica/postar.py` (API do Zernio), `.github/workflows/fabrica.yml`.
- `series/ultimo-onibus.md` (bíblia) e `episodios/ultimo-onibus/parte-01.json` (piloto 1, `"publicar": false`).
- `gerente.md`: rotina diária do gerente. `estado.json`, `decisoes.md`, `contas.json` (ids a preencher).
- `marca/`: foto de perfil e banner do YouTube.
- `ferramentas/preparar_voz.sh`: comprime a gravação do Pedro e salva como segredo.

**Ainda não testado de verdade:** o Chatterbox rodando no GitHub Actions; os campos da API do Zernio (escritos pela documentação em docs.zernio.com); o Zernio aceitar a URL de release do GitHub (ela redireciona).

## Próximos passos, em ordem

1. Conferir `gh auth status`. Criar e enviar o repositório: `gh repo create fabrica-escolha-errada --public --source . --push`.
2. Teste local: `pip install numpy pillow`, ter `ffmpeg`, rodar `python -m fabrica.render episodios/ultimo-onibus/parte-01.json saida`.
3. Voz: o Pedro grava 20 s ("Eram 23h47 quando o elevador parou. A luz piscou, e uma mensagem de um número desconhecido chegou no meu celular."). Rodar `ferramentas/preparar_voz.sh <arquivo>`.
4. Zernio: o Pedro cria a conta (plano grátis), conecta TikTok e YouTube e copia a chave; você salva o segredo. Pegar os ids das contas (painel do Zernio ou API, ver docs.zernio.com) e gravar em `contas.json`.
5. Rodar o teste no GitHub: `gh workflow run fabrica -f episodio=episodios/ultimo-onibus/parte-01.json`, acompanhar com `gh run watch`, baixar o vídeo da release e mostrar ao Pedro. Corrigir o que falhar.
6. Perfis (se não houver navegador automatizado, passe ao Pedro os textos e arquivos): YouTube com foto, banner, descrição, "não é para crianças", padrões de upload em português/Entretenimento e verificação por telefone; Página do Facebook vazia com foto e capa; TikTok com foto e bio. Instagram: só reservar o @, com compartilhamento para o Facebook desligado.
7. Escrever mais 4 pilotos originais (bíblia + Parte 1 cada, cenário novo em `fabrica/cenas/`) seguindo as regras abaixo, e uma fila de 20 premissas em `estado.json`.
8. Dia 5: legendas dos 2 primeiros pilotos para o Pedro postar no TikTok entre 19h e 21h; liberar `"publicar": true` no YouTube.
9. Gerente diário: no claude.ai, criar uma tarefa agendada às 16h40 com o prompt "Siga gerente.md do repositório fabrica-escolha-errada". Requer GitHub conectado ao claude.ai (com o app do Claude no repositório) e o conector do Zernio (`https://mcp.zernio.com/mcp`).

## Regras de roteiro e retenção (resumo da aba "Retenção e roteiros")

- Fórmula de premissa: cotidiano brasileiro + uma regra que quebra + um relógio correndo. Nunca elevador nem corrida de app (são de um concorrente).
- Bíblia antes do piloto: mistério com resposta decidida, finais das 5 primeiras partes, os dois caminhos de cada voto, uma "tela da série" (app, rádio, mensagem) que entrega as viradas. Máx. 3 personagens.
- Roteiro: 0–2 s ameaça + hora + um ponto de foco; virada 1 antes de 40 s; virada 2 pessoal; virada 3 sem resolver; últimos 8–10 s escolha com risco de cada opção e barra de tempo. Informação nova a cada 8–12 s; nada parado por mais de 3 s; legenda em toda fala.
- Metas: retenção TikTok >60% aos 3 s e >50% aos 5 s; queda no início = refazer a abertura; queda no meio = ritmo.
- Corte: Parte 2 com ~60% das views da Parte 1 é normal. Parar se uma parte ficar abaixo de 30% da Parte 1, ou abaixo da média do canal em 2 partes seguidas.
- Variedade: cada série muda cenário, paleta, personagens e tipo de ameaça (o YouTube não monetiza conteúdo repetitivo ou de molde). Fixos só a identidade: selo âmbar "PARTE N", relógio verde-água, medidor de batimentos.
- Fora sempre: marcas reais, pessoas reais, crianças em perigo, violência gráfica, número de linha de ônibus real.
