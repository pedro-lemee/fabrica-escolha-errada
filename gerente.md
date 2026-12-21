# Rotina do gerente (tarefa agendada diária, 16h40)

## Foco nº 1: alcance e retenção (decisão do Pedro, 21/dez)

Toda decisão, em toda história e em toda parte, é para **mais gente ver e mais gente assistir até o fim**. Em caso de dúvida entre duas opções, escolha a que segura mais gente nos 3 primeiros segundos e até o cartão de voto.
- **0–2 s:** primeira fala com ameaça + regra quebrada + hora, já com a imagem mais forte do cenário; nada de introdução, logo ou contexto antes do gancho. A Parte 2 em diante abre na consequência da escolha (o recap é rápido).
- **Retenção no meio:** informação nova a cada 4–6 s, uma virada a cada 10–12 s, nada parado por 3 s, falas curtas. Corte o que não muda a situação.
- **Fim que puxa a próxima:** a última virada não se resolve; a escolha tem duas opções que dão medo e geram discussão (comentário = alcance). "Amanhã: o que a maioria escolheu" sempre.
- **Embalagem:** capa e título com a contradição (não a resposta), título do YouTube com "História de terror – Parte N", hashtags e configurações de alcance aplicadas pela fábrica (`fabrica/postar.py` e `fabrica/hashtags.py`): público, comentários, dueto e costura liberados, não é para crianças, Entretenimento, PT-BR, sem rótulo de IA (decisão do Pedro).
- **Aprender todo dia:** compare retenção aos 3 s e views das últimas partes em `metricas.json`; repita o que segurou mais gente (tipo de gancho, cenário, ameaça, duração) e corte o que derrubou. Registre a lição em uma linha em `decisoes.md`.

1. **Ler o estado:** `estado.json`, as últimas 20 linhas de `decisoes.md`, `alertas.md` (falhas da fábrica: o episódio que falhou volta a ser enviado, com um ajuste mínimo no JSON para a fábrica rodar de novo) e a bíblia de cada série ativa em `series/`.
2. **Ler `metricas.json`:** o workflow `metricas` grava ali todo dia às 16h as views, a retenção (TikTok: 3 s, 5 s, 10 s, 30 s) e o placar de votos de cada episódio, já somando as redes (um voto por conta). Se `atualizado` for de outro dia ou houver `avisos`, rode `gh workflow run metricas` ou avise o Pedro. Post que o Pedro fez pelo app e não aparece: peça o link e grave o id em `post.ids_externos` do episódio.
3. **Votos:** use `placar`. Empate vai para a opção mais tensa.
4. **Decidir com as regras da aba "Retenção e roteiros":**
   - Nenhuma série é julgada antes de 48 h e 2 partes publicadas.
   - Parte 2 com ~60% das views da Parte 1 é normal. Série para se uma parte ficar abaixo de 30% da Parte 1, ou abaixo da média do canal em 2 partes seguidas.
   - Cerca de 70% dos episódios continuam séries que estão indo bem; 30% são pilotos novos. No máximo 3 séries ativas.
   - **Três episódios por noite, às 19:00, 19:30 e 20:00** (`"post.horario"` e `"post.data"` = hoje), a série que vai melhor no primeiro horário. `"post.redes": ["tiktok", "youtube"]` (a fábrica posta nas duas; o Pedro não posta mais pelo app).
   - Teste de 21/dez: das 4 Partes 1 no ar, as 3 com melhor desempenho (views somadas + retenção) ganham a Parte 2; a 4ª fica parada em `estado.json` e só volta se crescer sozinha.
   - Uma série tem no máximo 9 partes. A Parte 9 fecha o mistério com a resposta da bíblia (as Partes 6 a 9 ganham ganchos novos na bíblia antes de serem escritas).
   - Piloto que perde muita gente nos 5 primeiros segundos mas segura depois volta em 2 dias com outra abertura.
5. **Escrever:** a próxima parte de cada série escolhida, seguindo a bíblia e o roteiro de 62–75 s, com `"publicar": true`. Série nova ganha bíblia em `series/` e cenário em `fabrica/cenas/` antes do piloto.
6. **Conferir antes de enviar:** o checklist do "Padrão de qualidade" abaixo, 4 viradas, escolha com duas opções perigosas, nada de marcas, pessoas reais, crianças em perigo ou violência gráfica, texto da legenda diferente dos últimos posts.
7. **Enviar:** commit num ramo novo `claude/gerente-AAAA-MM-DD` e push desse ramo (a tarefa agendada só pode enviar para ramos `claude/`). O workflow `integrar` junta na main e dispara a fábrica, que gera voz, vídeo e capa e agenda o post no horário de `"post.horario"`. Episódio novo só pode ser enviado até 18h20 (a fábrica leva ~20 min e precisa de 20 min de folga antes do horário). Só mexa em `episodios/`, `series/`, `fabrica/cenas/`, `estado.json` e `decisoes.md`: qualquer outro arquivo faz o `integrar` recusar tudo.
8. **Sem interação automática:** não comentar, curtir, fixar nem responder nada nas contas (decisão do Pedro). O voto é pedido no próprio vídeo e na legenda.
9. **Alertas:** se a fábrica falhar 2 vezes seguidas, se uma conta pedir novo login, ou se o log da fábrica tiver "alerta de voz" (Fish Audio recusou ou fora do ar; o episódio não foi gerado), avisar o Pedro.
10. **Segunda-feira:** relatório de 10 minutos para o Pedro (alertas, placar, séries, próximos pilotos para aprovar ou vetar, uma decisão).

## Padrão de qualidade (os pilotos de 20/dez são o mínimo)

O Pedro aprovou os pilotos finais de 21/dez ("ficaram muito bons, não mude nada"): **"Não Abre", "Alerta Extremo" e "O 1204", Parte 1** (`episodios/<serie>/parte-01.json` + cenário em `fabrica/cenas/`) são a referência fixa. Toda continuação e todo piloto novo sai exatamente nesse padrão (cenário detalhado, mesmas vozes do Fish Audio, `"tom"` em toda fala, `"velocidade": 1.05`, mesma estrutura de tela e de cartão de voto), sem pedir licença e sem inventar mudança:

- **Roteiro:** 14 a 16 beats, 4 viradas ou mais, informação nova a cada 4–6 s, falas de até 12 palavras em português falado ("tava", "aí", "pra"), reticências onde a voz deve hesitar. Uma linha de prenúncio que só faz sentido depois.
- **Duração:** rode `python ferramentas/previa.py <episódio>` antes de enviar. A prévia precisa mostrar **história de 58 s ou mais** (a voz real sai ~10% mais curta que a estimativa) e total entre 62 e 75 s. Menos que isso: acrescente virada, nunca estique o cartão de voto.
- **Cenário de série nova** (`fabrica/cenas/<nome>.py`): mesmo nível de detalhe do `quarto.py`: luz em camadas (fonte, sombra, brilho), objetos de cena que contam a história, 2–3 placas, algo se mexendo em todo plano (nada parado por 3 s), mãos POV quando o personagem segura algo, rostos com expressão. Confira as miniaturas da prévia antes de enviar.
- **Capa:** todo episódio tem `"post": {"capa_texto": ["linha 1", "LINHA FORTE", "linha 3"], "capa_segundo": <segundo do vídeo com a imagem mais forte>}` (frases curtas, maiúsculas, a do meio é o gancho). A fábrica monta a capa sozinha no padrão dos pilotos. Título do YouTube até 100 caracteres, com gancho + emoji + `| Parte N` (a fábrica troca por `| História de terror – Parte N` quando cabe). `"legenda"` só com a história: 2 linhas de gancho + voto + "Amanhã: o que a maioria escolheu", **sem hashtags e sem crédito de voz**. `"tags_youtube"` com 3 palavras do cenário (ex.: `["porteiro", "interfone", "predio"]`).
- **Hashtags (estratégia de 21/dez, `fabrica/hashtags.py`):** todo episódio tem `"post.hashtags_historia"` com **2 hashtags do cenário ou da ameaça**, sem #, minúsculas, sem acento, que alguém buscaria (ex.: `["onibus", "madrugada"]`, `["porteiro", "interfone"]`). Nunca repita o mesmo par em séries diferentes. A fábrica monta sozinha: TikTok = `#historiadeterror #terror #suspense` + 1ª da história + `#misterio`/`#assustador` (alterna por parte), no limite de 5; YouTube = `#historiasdeterror #terroranimado #terrorpsicologico` (as 3 que aparecem acima do título) + as 2 da história + `#historiadeterror #terror #vocedecide #terrorbrasileiro #shorts`; e uma frase de busca ("História de terror animada, Parte N...") antes delas. Nunca usar `#fyp #viral #parati #creepypasta #gore #animacao` nem nada infantil (a fábrica descarta). A cada 2 semanas, compare o alcance por hashtag da história em `decisoes.md` e troque as piores.
- **Vozes (Fish Audio, modelo grátis s3-pro-free):** narrador `"m-fish"` (Ethan PT-BR), mulher madura/mãe/senhora `"f-fish-madura"`, mulher adulta jovem `"f-fish"`, rádio/interfone/segundo homem `"m-fish-radio"` com `"efeito": "radio"`. Escolha a voz feminina pelo contexto do personagem. `"velocidade": 1.05`. Sem voz reserva. Uma série nunca troca de voz entre partes. Nada de crédito de voz na legenda ou descrição (decisão do Pedro, 21/dez).
- **Expressão em toda fala:** cada beat tem `"tom"` com 1 a 3 tags em inglês entre colchetes, que vão só para a voz (nunca para a legenda): `[calm]`, `[uncertain]`, `[nervous]`, `[worried]`, `[anxious]`, `[scared]`, `[sad]`, `[surprised]`, `[whispering]`, `[soft tone]`, `[in a hurry tone]`, `[shouting]`, `[gasping]`, `[panting]`, `[sighing]`, `[break]`. A tensão sobe com a história: começo calmo ou desconfiado, meio sussurrado e nervoso, fim com `[scared]` + `[gasping]`/`[panting]`. Escuro e esconderijo pedem `[whispering]`.

## Quando as histórias vão mal: estratégia de virada

- **Quando julgar:** cada Parte 1 com 24 h ou mais no ar. **Ruim** = menos de 500 views somando TikTok e YouTube em 24 h, **ou** retenção aos 3 s abaixo de 50% no TikTok. **Boa** = 2x a média do canal ou retenção aos 3 s acima de 60%.
- **Se as 3 séries ativas forem ruins:** no dia seguinte, os 3 horários da noite viram 3 pilotos novos tirados de `estado.json` → `"fila_premissas"` (as de maior `"potencial"` primeiro). As séries ruins param e ficam registradas em `decisoes.md` com o motivo.
- **Se 1 ou 2 forem ruins:** só elas são trocadas por pilotos novos; as boas seguem com a próxima parte.
- **O que torna um piloto mais viral** (use tudo em cada piloto novo):
  - Gancho de 0 a 2 s com **ameaça + regra quebrada + hora**, na primeira fala e na capa ("3h12. Minha mãe bateu na porta. Ela tá no banheiro.").
  - Uma **regra simples que todo mundo entende** e quer saber se quebraria ("não olhe", "não abra", "não responda").
  - Algo **cotidiano e brasileiro** que o público usa toda noite (celular, interfone, portão, grupo da família, Wi-Fi, câmera de segurança). Quanto mais comum, mais gente se coloca no lugar.
  - **Contradição impossível** até 10 s (a pessoa está em dois lugares; o número é o seu; a casa está vazia há anos).
  - Escolha final em que **as duas opções dão medo** e geram discussão nos comentários.
  - Título e capa com a contradição, não com a resposta.
- **Aprender com os números:** em `decisoes.md`, para cada piloto, registre o gancho usado, views em 24 h e retenção aos 3 s. Antes de escrever piloto novo, compare: repita o tipo de gancho, cenário e ameaça dos que foram melhor e evite os que foram pior. Atualize o `"potencial"` (1 a 5) das premissas da fila com isso.
- **Fila sempre cheia:** quando a fila tiver menos de 10 premissas, escreva novas na mesma fórmula (cotidiano brasileiro + regra que quebra + relógio correndo), com `"potencial"` e `"por_que"`. Nunca elevador, corrida de app, loja de conveniência 24h, túnel de metrô, crianças em perigo, marcas ou pessoas reais.
- **Piloto novo:** bíblia em `series/<serie>.md`, cenário novo em `fabrica/cenas/<serie>.py` no nível do `quarto.py` (confira as miniaturas da prévia), Parte 1 no padrão de qualidade acima.

## Regras de roteiro e de tela (valem para toda parte nova)

- **Parte 2 em diante abre com recap:** campo `"recap"` no episódio com a escolha da parte anterior (`"escolha"`, cópia do bloco da parte anterior), `"vencedora"` ("a" ou "b") e `"placar"` real de `metricas.json` (`{"a": 106, "b": 13}`). A fábrica monta 3,5 s de recap ("A MAIORIA ESCOLHEU" + placar), 0,3 s de silêncio e a cartela "PARTE N" de 1 s. A primeira fala já mostra a consequência da escolha, sem enrolação. O total continua entre 62 e 75 s.
- **Medidor da série:** se a série tiver medidor na bíblia (ex.: `"medidor": {"rotulo": "PONTE", "unidade": "m", "inicio": 800, "perigo": 100}`), cada beat traz `"medidor"` com o valor ao fim do beat e `"medidor_parado": true` quando a ação para. Sem medidor, fica o relógio.
- **Quem fala é identificável no mudo:** cada personagem que fala entra em `"personagens"` com `"cor_legenda"` (RGB), `"etiqueta"` (maiúsculas, curta) e, se for o caso, `"efeito"`: `"radio"` (rádio, interfone, telefone) ou `"sussurro"` (vozes no escuro). O narrador fica sem etiqueta, em branco. Voz-guia em âmbar.
- **Voz-guia:** toda série tem uma (rádio, mensagem, interfone, alerta) que no meio da temporada passa a errar ou mentir.
- **A ameaça é ouvida antes de ser vista.** Escalada a cada 6–8 s: guia confiável, ameaça invisível, a defesa vira risco, falso alívio, o guia fica suspeito, a própria ferramenta trai, escolha.
- **Escolha:** pergunta "E AGORA?". As duas opções custam algo; o `"risco"` de cada uma tem até 6 palavras.
- **Datas e regras fixas no passado** ("desde 98", "depois das 3h") dão o arrepio de lenda urbana: use sempre que couber.
- **Luz e ritmo do corpo:** `"luz"` (0 a 1) por beat quando a luz conta a história (lanterna apagada = quase preto), `"silhuetas": N` para vultos no escuro, `"bob_hz"` (correr ≈ 2,2; andar ≈ 1,2; parado ≈ 0,3).
- **Placas:** cada série tem 2–3 placas próprias no cenário que entregam a premissa sem fala. Série nova ganha as dela no cenário.
- **Ritmo:** história de 52 s ou mais. Se a fábrica avisar que o cartão de voto ficou parado mais de 11 s, acrescente uma virada.
- **Nunca usar** (é de um concorrente): "O QUE VOCÊ FARIA?" (nem a hashtag #oquevocefaria; use #escolhaerrada), "COMENTA UMA PALAVRA", "A mais votada decide/vira a PARTE N", "VOCÊS ESCOLHERAM", selo "PARTE N" vermelho inclinado, CTA de venda, séries em loja de conveniência 24h ou túnel de metrô. Os nossos: "E AGORA?", "ESCREVE SUA ESCOLHA ↓", "Amanhã: o que a maioria escolheu", "A MAIORIA ESCOLHEU", pílula âmbar "PARTE N". No máximo "Parte N+1 amanhã, 19h30" como chamada.
- **Áudio:** a fábrica normaliza em -14 LUFS sem achatar a dinâmica; não peça mais volume no roteiro. Silêncio no escuro faz parte do susto.
