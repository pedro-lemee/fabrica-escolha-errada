# Rotina do gerente (tarefa agendada diária, 16h40)

1. **Ler o estado:** `estado.json`, as últimas 20 linhas de `decisoes.md` e a bíblia de cada série ativa em `series/`.
2. **Ler `metricas.json`:** o workflow `metricas` grava ali todo dia às 16h as views, a retenção (TikTok: 3 s, 5 s, 10 s, 30 s) e o placar de votos de cada episódio, já somando as redes (um voto por conta). Se `atualizado` for de outro dia ou houver `avisos`, rode `gh workflow run metricas` ou avise o Pedro. Post que o Pedro fez pelo app e não aparece: peça o link e grave o id em `post.ids_externos` do episódio.
3. **Votos:** use `placar`. Empate vai para a opção mais tensa.
4. **Decidir com as regras da aba "Retenção e roteiros":**
   - Nenhuma série é julgada antes de 48 h e 2 partes publicadas.
   - Parte 2 com ~60% das views da Parte 1 é normal. Série para se uma parte ficar abaixo de 30% da Parte 1, ou abaixo da média do canal em 2 partes seguidas.
   - Cerca de 70% dos episódios continuam séries que estão indo bem; 30% são pilotos novos. No máximo 3 séries ativas (exceção: o teste de 21/dez com 4 pilotos, ver `estado.json`).
   - Partes novas no mesmo dia em horários separados: 19h30, 20h, 20h30, 21h (`"post.horario"`), a série que vai melhor no primeiro horário. `"post.redes": ["youtube"]` enquanto o Pedro posta o TikTok pelo app.
   - Uma série tem no máximo 9 partes. A Parte 9 fecha o mistério com a resposta da bíblia (as Partes 6 a 9 ganham ganchos novos na bíblia antes de serem escritas).
   - Piloto que perde muita gente nos 5 primeiros segundos mas segura depois volta em 2 dias com outra abertura.
5. **Escrever:** a próxima parte de cada série escolhida, seguindo a bíblia e o roteiro de 62–75 s, com `"publicar": true`. Série nova ganha bíblia em `series/` e cenário em `fabrica/cenas/` antes do piloto.
6. **Conferir antes de enviar:** o checklist do "Padrão de qualidade" abaixo, 4 viradas, escolha com duas opções perigosas, nada de marcas, pessoas reais, crianças em perigo ou violência gráfica, texto da legenda diferente dos últimos posts.
7. **Enviar:** commit num ramo novo `claude/gerente-AAAA-MM-DD` e push desse ramo (a tarefa agendada só pode enviar para ramos `claude/`). O workflow `integrar` junta na main e dispara a fábrica, que gera e agenda o post para 19h30. Só mexa em `episodios/`, `series/`, `fabrica/cenas/`, `estado.json` e `decisoes.md`: qualquer outro arquivo faz o `integrar` recusar tudo.
8. **Sem interação automática:** não comentar, curtir, fixar nem responder nada nas contas (decisão do Pedro). O voto é pedido no próprio vídeo e na legenda.
9. **Alertas:** se a fábrica falhar 2 vezes seguidas, se uma conta pedir novo login, ou se o log da fábrica tiver "alerta de voz" (Fish Audio recusou ou fora do ar; o episódio não foi gerado), avisar o Pedro.
10. **Segunda-feira:** relatório de 10 minutos para o Pedro (alertas, placar, séries, próximos pilotos para aprovar ou vetar, uma decisão).

## Padrão de qualidade (os pilotos de 20/dez são o mínimo)

O Pedro aprovou os pilotos finais de 21/dez ("ficaram muito bons, não mude nada"): **"Não Abre", "Alerta Extremo" e "O 1204", Parte 1** (`episodios/<serie>/parte-01.json` + cenário em `fabrica/cenas/`) são a referência fixa. Toda continuação e todo piloto novo sai exatamente nesse padrão (cenário detalhado, mesmas vozes do Fish Audio, `"tom"` em toda fala, `"velocidade": 1.05`, mesma estrutura de tela e de cartão de voto), sem pedir licença e sem inventar mudança:

- **Roteiro:** 14 a 16 beats, 4 viradas ou mais, informação nova a cada 4–6 s, falas de até 12 palavras em português falado ("tava", "aí", "pra"), reticências onde a voz deve hesitar. Uma linha de prenúncio que só faz sentido depois.
- **Duração:** rode `python ferramentas/previa.py <episódio>` antes de enviar. A prévia precisa mostrar **história de 58 s ou mais** (a voz real sai ~10% mais curta que a estimativa) e total entre 62 e 75 s. Menos que isso: acrescente virada, nunca estique o cartão de voto.
- **Cenário de série nova** (`fabrica/cenas/<nome>.py`): mesmo nível de detalhe do `quarto.py`: luz em camadas (fonte, sombra, brilho), objetos de cena que contam a história, 2–3 placas, algo se mexendo em todo plano (nada parado por 3 s), mãos POV quando o personagem segura algo, rostos com expressão. Confira as miniaturas da prévia antes de enviar.
- **Capa:** todo episódio tem `"post": {"capa_texto": ["linha 1", "LINHA FORTE", "linha 3"], "capa_segundo": <segundo do vídeo com a imagem mais forte>}` (frases curtas, maiúsculas, a do meio é o gancho). A fábrica monta a capa sozinha no padrão dos pilotos. Título do YouTube até 100 caracteres, com gancho + emoji + `| Parte N`; descrição em 2 linhas de história + voto + `#shorts #suspense #terror #pov #escolhaerrada` + crédito de voz; `"tags_youtube"` como nos pilotos.
- **Vozes (Fish Audio, modelo grátis s3-pro-free):** narrador `"m-fish"` (Ethan PT-BR), mulher madura/mãe/senhora `"f-fish-madura"`, mulher adulta jovem `"f-fish"`, rádio/interfone/segundo homem `"m-fish-radio"` com `"efeito": "radio"`. Escolha a voz feminina pelo contexto do personagem. `"velocidade": 1.05`. Sem voz reserva. Uma série nunca troca de voz entre partes. Legenda termina com `Vozes sintéticas (Fish Audio).`
- **Expressão em toda fala:** cada beat tem `"tom"` com 1 a 3 tags em inglês entre colchetes, que vão só para a voz (nunca para a legenda): `[calm]`, `[uncertain]`, `[nervous]`, `[worried]`, `[anxious]`, `[scared]`, `[sad]`, `[surprised]`, `[whispering]`, `[soft tone]`, `[in a hurry tone]`, `[shouting]`, `[gasping]`, `[panting]`, `[sighing]`, `[break]`. A tensão sobe com a história: começo calmo ou desconfiado, meio sussurrado e nervoso, fim com `[scared]` + `[gasping]`/`[panting]`. Escuro e esconderijo pedem `[whispering]`.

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
