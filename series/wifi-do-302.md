# Bíblia: Wi-Fi do 302

**Premissa (cotidiano + regra que quebra + relógio):** 1h04 da manhã. Aparece uma rede Wi-Fi nova no seu celular: "EU TE VEJO DO 302". Você mora no 301, e o 302 tá vazio e sem luz desde março, quando a sua vó morreu. A cada minuto o nome da rede muda e chega mais perto. O dia nasce às 5h40.

**Elenco (máx. 3):**
- Você (POV, adulto, uns 25 anos, mora sozinho no 301, do lado do apartamento da vó). Só aparecem as mãos e o celular. A vó te chamava de "Bibo".
- A Mãe, que mora em outra cidade e só existe por mensagem de voz (voz-guia). Sabe mais do que conta.
- A Rede: fala pelo nome do Wi-Fi e, a partir da Parte 1, com a voz da vó, de dentro da parede. Nunca aparece inteira: só no reflexo de telas apagadas.

**Tela da série:** a lista de redes Wi-Fi do celular (Configurações > Wi-Fi). A rede do 302 fica sempre no topo, em vermelho, com sinal cheio; toda virada chega pela troca do nome dela. As mensagens de voz da Mãe descem como notificação por cima da lista.

**O mistério e a resposta (decidida, não revelar antes da Parte 5):**
A coisa é o Ruído. Mora na fiação do prédio desde a reforma elétrica de 1998 e anda por onde tiver sinal, um cômodo por minuto. Fala com o nome e a voz de quem morreu perto dela, e só alcança quem **conecta** nela (conectar é convidar). A vó descobriu em 1998 e passou 28 anos com um roteador velho ligado no 302 e outro no 301 (o do bilhete "NÃO DESLIGA NUNCA!"): o chiado dos dois na mesma frequência deixava o Ruído surdo e cego. Quando cortaram a energia do 302 em março, ficou só o roteador do 301. Na Parte 1 o Ruído apaga esse também. A vó deixou uma carta e um rádio de pilha no 302, na gaveta da cozinha; a Mãe sabe da carta e nunca abriu.

**Regras que o público vai descobrindo:** não conecta (ela só entra em quem conecta); ela anda um cômodo por minuto; ela só se vê no reflexo de tela apagada; ela fica cega onde tem chiado (rádio, roteador velho, TV fora do ar); a chave do 302 fica no porta-chaves do 301 (prenúncio: na Parte 3 a chave não tá mais lá).

**Escada de ganchos (finais das 5 primeiras partes):**
1. A tela apaga e reflete alguém sentada no sofá, atrás de você, do jeito que a vó sentava. Escolha: OLHAR (pra trás, pra quem tá sentada) ou FUGIR (pro 302, de onde vem tudo).
2. OLHAR: o sofá tá vazio, mas afundado; a rede muda pra "TÔ NO SEU QUARTO" e a porta do quarto fecha sozinha. FUGIR: o corredor apaga; a porta do 302 tá destrancada por dentro e um LED azul pisca lá dentro, num apartamento sem luz. Escolha: DESLIGAR (o disjuntor do 301 e ficar no escuro total) ou RESPONDER (mandar uma mensagem pela rede, já conectado).
3. A Mãe manda áudio: "chegando aí, abre o portão". A lista mostra uma rede nova: "MÃE CHEGOU". O porta-chaves tá sem a chave do 302. Escolha: ACREDITAR (descer e abrir o portão) ou TESTAR (perguntar algo que só a Mãe sabe, pela rede).
4. No 302, a carta da vó de 1998: "ela só pega quem conecta. Liga o rádio". O rádio tá sem pilha. Escolha: PILHA (tirar a do controle e voltar pro escuro do 301) ou CHIADO (ligar a TV do 302 fora do ar, que faz barulho e acende tudo).
5. 4h59. A Mãe chega de verdade e o celular dela conecta sozinho; a rede vira "EU TE VEJO DA MÃE". Escolha final da temporada: TROCAR (você conecta no lugar dela) ou CORTAR (arrancar o fio do quadro de luz do prédio).

**Os dois caminhos de cada voto levam a uma parte boa.** O gerente escreve a Parte N+1 nas duas versões antes de publicar a Parte N e grava só a mais votada.

**Escada de nomes da rede (relógio da série):** 01:04 "EU TE VEJO DO 302" → 01:05 "EU TE VEJO DO CORREDOR" → 01:06 "OI, BIBO" → 01:07 "EU TE VEJO DA SALA" → 01:08 "TÔ ATRÁS DE VOCÊ". Toda parte nova continua a escada (um nome por minuto, sempre mais perto ou mais pessoal).

**Paleta:** bordô de parede (#1E0D12 / #3A1A24), azul-elétrico dos LEDs do roteador (#2FA8FF), branco-gelo da tela e da luz de sensor (#DCEBFF), verde-limão do "conectado" (#AAFF5A) e vermelho da rede do 302 (#FF5460).

**Cenário (`fabrica/cenas/wifi.py`):** planos `celular` (lista de redes, notificação de áudio da Mãe), `sala` (porta com olho mágico, parede do 302 com rachadura, retrato da vó, calendário de MARÇO, porta-chaves 301/302, rack com roteador e bilhete, sofá), `olho` (corredor pelo olho mágico: porta do 302 com "DESOCUPADO · ENERGIA CORTADA DESDE 14/03", placa "LUZ COM SENSOR DE PRESENÇA", LED azul piscando embaixo da porta do 302), `roteador` (close com o bilhete "NÃO DESLIGA NUNCA! — vó") e `reflexo` (tela apagada refletindo a figura no sofá). Campos de beat: `tela.rede` (troca o nome com glitch), `tela.conectado`, `acende_luz`, `corredor` (0 a 1), `apaga_roteador` + `roteador: false`, `parede_viva` (tomada e rachadura acendem em azul quando a voz vem da parede).

**Placas:** "DESOCUPADO · ENERGIA CORTADA DESDE 14/03 · chave c/ 301" (porta do 302), "LUZ COM SENSOR DE PRESENÇA" (corredor), "NÃO DESLIGA NUNCA! — vó" (bilhete no roteador).

**Vozes:** narrador = `m-fish`; Mãe = `f-fish-madura` com `"efeito": "radio"` (mensagem de voz), etiqueta "ÁUDIO DA MÃE"; a Rede com a voz da vó = `f-fish-madura` com `"efeito": "sussurro"`, etiqueta "DE DENTRO DA PAREDE" (a mesma voz da família, de propósito). Nunca trocar entre partes.

**Medidor:** sem medidor; o relógio é o ponteiro da série (um nome de rede por minuto).

**Fica fora:** nome real de operadora, de app ou de marca de roteador; pessoas reais; criança em perigo; corpo, sangue ou ferimento mostrado (a vó só aparece no retrato e em silhueta no reflexo).
