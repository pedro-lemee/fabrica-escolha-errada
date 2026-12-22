# Bíblia: Rodoviária

**Gancho testado: passagem com o seu nome (um bilhete que você não comprou, já impresso pra você)**

**Etiquetas:** gancho `passagem-com-seu-nome` · ameaça `viagem-sem-volta` · tela `painel de partidas e passagem` · cenário `rodoviaria` · relação `estranhos-em-publico` · estrutura `embarcar-ou-nao`.

**Premissa (cotidiano + regra que quebra + relógio):** 2h da manhã, rodoviária de cidade média quase vazia. Você perdeu o último ônibus e espera o das 5h15. Você não comprou nada, mas a impressora do Guichê 3 cospe uma passagem com o seu nome. O painel de partidas anuncia: 02:10, destino NENHUM, plataforma 9. A rodoviária só tem 8 plataformas. A data da viagem é hoje, só que de 1994. O relógio é a partida das 2h10: o HUD anda de 02:01 até 02:09 na Parte 1.

**Elenco (máx. 3):**
- Você (POV, adulto, uns 30 anos, jaqueta jeans e mochila). Só aparecem as mãos, a nuca e o ombro.
- Dona Nilza, atendente do Guichê 3 (uns 60 anos, coque grisalho, óculos de armação fina, uniforme azul-marinho da "Viação Vale do Rio" com lenço magenta, crachá). Sempre gentil, sempre "meu bem". É ela quem te entrega a passagem.
- Kátia, moça da lanchonete (uns 25 anos, touca branca, uniforme vermelho). Sabe que "todo ano é alguém" e tem medo de ver.
- (não é personagem) O alto-falante da rodoviária: voz masculina gravada, chiada, que chama o "passageiro da poltrona nove".

**Tela da série:** o painel de partidas de LED (a linha "02:10 NENHUM 09" piscando em magenta) e a passagem matricial de fita roxa (DESTINO: NENHUM, PLAT. 09, POLTRONA 09, PARTIDA 02:10, DATA 23/12/1994, SÓ IDA; no verso, o carimbo TRANSFERIDA e o "titular anterior"). Toda virada passa por um dos dois.

**Medidor:** nenhum. O relógio do HUD conta até as 2h10.

**O mistério e a resposta (decidida, não revelar antes da Parte 5):**
Em 23/12/1994, a cidade de Santa Rita do Vale (fictícia) foi alagada pela represa nova. O último ônibus para lá saiu da plataforma 9 às 2h10, com quem não quis deixar a cidade, e a estrada sumiu debaixo d'água. A plataforma 9 foi emparedada no ano seguinte e a linha saiu do painel (por isso o destino aparece como NENHUM). Desde então, toda madrugada de 23 de dezembro, o ônibus volta para buscar o passageiro que faltou: a poltrona 9 era da Nilza, então com 28 anos, que desistiu de embarcar na hora. **A regra:** a passagem só muda de nome quando passa da mão de alguém para a mão de outra pessoa que aceita pegar. Quem está com ela às 2h10 e não embarca não morre: fica, como a Nilza, preso à rodoviária (toda porta de saída leva de volta ao saguão), trabalhando no guichê e sem envelhecer, até repassar a passagem a outro. A Nilza faz isso há 32 anos, sempre com a última pessoa da noite. Quem embarca vai para Santa Rita, debaixo d'água, e não volta. A mala no armário 9 é sua porque a rodoviária "já" te conta como passageiro: a etiqueta tem a sua letra porque, no fim da temporada, quem escreve é você. O fim da temporada: você descobre que pode devolver a passagem à Nilza (ela aceita pegar) e escolher entre libertá-la, mandando-a para o ônibus, ou ficar no lugar dela.

**Regras que o público vai descobrindo:** a passagem só passa de mão em mão (jogar fora ou esquecer não adianta: ela volta pro seu bolso); quem segura às 2h10 embarca ou fica; o alto-falante e o painel são da rodoviária de 1994 (no meio da temporada passam a mentir a hora para apressar o embarque); os passageiros da fila só aparecem em espelho, vidro e tela apagada; ninguém de fora da rodoviária te ouve depois das 2h.

**Escada de ganchos (finais das 5 primeiras partes):**
1. No verso da passagem, o carimbo TRANSFERIDA e o "titular anterior: Nilza". Ela aparece do seu lado, sorrindo: "Embarca, meu bem. Senão quem fica aqui é você." Escolha: EMBARCAR (pra um destino que não existe) ou RASGAR (e ficar no lugar dela).
2. EMBARCAR: você anda até a porta do ônibus; o motorista não tem rosto refletido no vidro e o ônibus continua parado; os passageiros de 1994 abrem espaço na poltrona 9, e o chão da plataforma está molhado. RASGAR: os pedaços somem; a passagem inteira está de novo no seu bolso e a Nilza, aliviada, tira o crachá e põe no seu peito. Nos dois: o painel pula pra "02:10 — ÚLTIMA CHAMADA" e a porta de saída da rodoviária te leva de volta ao saguão. Escolha: SAIR (correndo pela porta de vidro da rua) ou VOLTAR (ao guichê pra perguntar a verdade).
3. A Kátia, de dentro da lanchonete fechada, mostra pela fresta da porta de ferro uma foto de jornal de 1994: "Represa engole Santa Rita". Na foto, na fila da plataforma 9, a Nilza jovem. E você. Escolha: PROCURAR (seu rosto nas outras fotos) ou QUEIMAR (o jornal, antes que ela veja).
4. O alto-falante anuncia "partida adiada para as 2h40" e o painel confirma: falso alívio. Mas o relógio de estação marca 2h10 parado e o ônibus começa a dar ré pra dentro da plataforma 9 (a voz-guia mentiu). Escolha: ACREDITAR (e esperar no banco) ou DESMENTIR (e correr até a plataforma).
5. A Nilza confessa: "Eu desisti em 94. Ele espera a poltrona nove até hoje." Ela estende a mão aberta pra pegar a passagem de volta. Escolha final da temporada: DEVOLVER (ela embarca e você sai livre, carregando o que fez) ou FICAR (você tira o crachá dela e senta no guichê).

**Os dois caminhos de cada voto levam a uma parte boa.** O gerente escreve a Parte N+1 nas duas versões antes de publicar a Parte N e grava só a mais votada.

**Planos do cenário (`fabrica/cenas/rodoviaria.py`, 12 em 7 espaços):** saguao (geral), painel, relogio, altofalante (saguão); guiche, passagem (guichês); lanchonete; guardavolumes; banheiro; plataformas, ombro (corredor das plataformas); plataforma9. Campos de beat: `"impressora"`, `"fechado"`, `"nilza"`, `"data"`, `"verso"`, `"porta"`, `"armario"`, `"etiqueta"`, `"fila"`, `"nove"`. Cada parte nova acrescenta 2 planos (Parte 2: porta do ônibus e porta de vidro da rua; Parte 3: fresta da lanchonete e foto do jornal).

**Placas próprias:** "PLATAFORMAS 1 A 8 ↑", "ÚLTIMA VENDA NOS GUICHÊS: 1h50", "GUICHÊ 3 · VIAÇÃO VALE DO RIO", "FECHA À MEIA-NOITE" (guarda-volumes), "AGUARDE ATRÁS DA FAIXA", "PLATAFORMA 9" enferrujada.

**Paleta:** pastilha salmão (#D98466), chumbo-azulado do granilite (#3A3F47), verde-bandeira dos bancos de fibra (#1E8C4E), branco-frio do LED (#E8F0FF), magenta do "NENHUM" (#FF3D9A) e neblina lilás da plataforma 9 (#9C93B0).

**Vozes:** narrador = `m-fish`; Dona Nilza = `f-fish-madura`, legenda rosa, etiqueta "DONA NILZA · GUICHÊ 3", sempre calma e doce (`[calm][soft tone]`, `[whispering]` no fim); Kátia = `f-fish`, legenda laranja-claro, etiqueta "MOÇA DA LANCHONETE", apressada e com medo; alto-falante = `m-fish-radio` com `"efeito": "radio"`, legenda âmbar, etiqueta "ALTO-FALANTE", sempre `[calm]` (é a voz-guia). `"velocidade": 1.05`.

**Fica fora:** nome real de empresa de ônibus, rodoviária, cidade ou represa; número de linha real; ônibus andando ou viagem mostrada na Parte 1 (o ônibus só aparece parado, ao longe); afogamento mostrado; corpo; criança em perigo; violência gráfica; familiar.

## Por que é diferente

- **Não Abre:** lá é a mãe na porta e um impostor que imita voz, dentro do quarto. Aqui não tem familiar nem imitação, ninguém quer entrar em lugar nenhum e a cena é pública. A ameaça é um convite gentil para **sair** (embarcar).
- **Grupo da Família:** mensagem do seu próprio número, porta de casa. Aqui não tem celular nem mensagem. A "prova" é um papel impresso: uma passagem que você não comprou.
- **Alerta Extremo:** alerta oficial que manda não olhar pela janela. Aqui a ordem vem de um alto-falante gentil que manda **ir**, e olhar não tem perigo nenhum. O medo é aceitar.
- **O 1204:** porteiro novo com caderno de regras e um morto no interfone. Aqui não tem regra escrita nem emprego. Você é passageiro, a regra nunca foi escrita (a passagem passa de mão em mão) e quem sabe dela mente.
- **Último Ônibus:** último ônibus da noite, com motorista e passageira, preso em movimento. Aqui a Parte 1 inteira acontece na rodoviária e o ônibus nunca anda. A estrutura é "embarcar ou não", não "não pode descer".
- **Câmera da Sala:** câmera mostra alguém no sofá. Aqui não tem câmera nem casa. O que se vê no espelho do banheiro é uma fila de passageiros, não um invasor.
- **Wi-Fi do 302:** nome de rede vira mensagem da avó morta. Aqui não tem tecnologia de casa nem parente. A tela é um painel de LED público, que todo mundo vê.
- **Balsa da Madrugada:** contagem errada e o rio que cobra passagem. Aqui ninguém conta ninguém. O bilhete já tem o seu **nome** e a sua **letra**, e o preço não é ser esquecido: é viajar sem volta ou ficar preso no lugar de outra pessoa (troca de lugar, não sobra na conta).
- **Rádio do Sítio:** o rádio prevê o seu próximo minuto e a ameaça leva quem sai pela porteira. Aqui nada prevê nada. O tempo é um horário de partida fixo (2h10), e a escolha é ativa: pegar ou passar adiante um objeto.
- **Entre os pilotos de 23/dez (Supermercado Fechando, Plantão do Quarto 14, Sessão das 23h, Barbearia):** é o único em terminal de transporte, o único em que a tela é um bilhete de papel e o único com a estrutura embarcar-ou-não.
