# Bíblia: Balsa da Madrugada

**Gancho testado: contagem errada (tem alguém a mais e ninguém sabe quem; a suspeita cai em você)**

**Premissa (cotidiano + regra que quebra + relógio):** primeira balsa do dia, 4h50, rio largo, neblina de madrugada. O marinheiro conta os passageiros: 12. Você conta de novo: 13. O painel da catraca e o aviso automático confirmam 12, e o 13º está sentado no seu banco, encharcado. O relógio é a neblina fechando (medidor VISÃO, em metros): quanto menos se enxerga, mais ele se mexe. E o aviso de bordo avisa que a balsa "só desembarca passageiro contado".

**Por que é diferente das outras séries (revisão de 22/dez):**
- Não é "o último transporte da noite" (Último Ônibus): é a primeira travessia do dia, de quem vai trabalhar.
- A voz-guia não é central de rádio nem mensagem no celular: é a gravação automática da catraca, que lê a contagem em voz alta. A máquina é a voz-guia.
- O relógio não é distância até um ponto (a PONTE do Último Ônibus): é a visibilidade caindo.
- A resposta não é fantasma de acidente antigo (Último Ônibus, O 1204) nem parente morto (Wi-Fi do 302): é uma regra de travessia, "o rio cobra passagem".
- Nenhum familiar, nenhuma casa, nenhum impostor que imita voz ou número, nenhum caderno ou bilhete de regras numeradas, nenhuma câmera. A ameaça não imita ninguém: ela sobra na conta, e quem fica sob suspeita é você.

**Elenco (máx. 3):**
- Você (POV, adulto, uns 30 anos, indo pro trabalho na primeira balsa). Só aparecem as mãos, o bilhete e a jaqueta de lona verde-oliva.
- Seu Ivo, o marinheiro (uns 55 anos, boné azul, colete laranja, lanterna). Conta os passageiros apontando o dedo. Balseiro há 30 anos, conhece o que os balseiros antigos dizem do rio.
- O 13º (a ameaça, não fala): homem encharcado, cabelo colado no rosto, colete salva-vidas podre com o estêncil "BALSA 3 · 1958". Nunca se vê o rosto.
- (não é personagem) O aviso de bordo: voz feminina gravada que sai da caixa da catraca e lê a contagem.

**Tela da série:** o painel vermelho "PASSAGEIROS A BORDO" da catraca (12/13), a caixa do aviso automático (visor "AVISO / FALANDO"), a placa "LOTAÇÃO MÁXIMA 40 PASSAGEIROS", a placa "TODO PASSAGEIRO PASSA PELA CATRACA" e a prancheta do Seu Ivo com os 12 risquinhos. Toda virada passa por ali.

**Medidor:** `"medidor": {"rotulo": "VISÃO", "unidade": "m", "inicio": 120, "perigo": 25}`. Cai a cada beat (a neblina fica mais grossa em todos os planos e a luz da outra margem some); para (`"medidor_parado": true`) quando o motor desliga e a neblina "assenta".

**O mistério e a resposta (decidida, não revelar antes da Parte 5):**
O rio cobra passagem. Desde a primeira travessia da Balsa 3, em 1958, em toda madrugada de neblina fechada sobe a bordo um passageiro a mais, saído da água: o Passageiro do Rio. Ele não é alguém que morreu; é o rio querendo um lugar. Na rampa, a balsa só desembarca quem está contado; quem o painel deixar de contar fica na neblina, e ninguém em terra lembra que essa pessoa existiu. A catraca imprime para alguém o bilhete do 13º, e quem segura esse número passa a ser "o que sobra". Por isso o Seu Ivo não te conta. O jeito antigo dos balseiros: o rio se contenta com uma passagem paga. Se o 13º receber o bilhete nº 13 da mão de quem o segura, ele desce de volta na água antes da rampa e todos chegam. O preço: quem entregou desembarca sem bilhete, e o painel passa a mostrar "12" com uma pessoa a menos em terra para lembrar dele. O fim da temporada: você entrega o bilhete e descobre, na margem, que alguém da sua vida não lembra mais de você.

**Regras que o público vai descobrindo:** o painel nunca conta ele e você ao mesmo tempo; ele só se mexe quando a neblina fecha; molhado é ele, seco é quem embarcou de verdade; o aviso de bordo repete o que se fala perto da catraca.

**Escada de ganchos (finais das 5 primeiras partes):**
1. O painel pula para 13, o seu banco fica vazio, pegadas molhadas vêm pelo corredor e o Seu Ivo aponta a lanterna pra você: "Você não passou na catraca. Quem é você?" Escolha: PULAR (no rio, sem enxergar a margem) ou MOSTRAR (o bilhete que diz treze).
2. PULAR: a água é gelada e rasa; uma mão de colete podre te puxa de volta pela borda e, no convés, o painel volta a 12, mas o banco da frente agora está vazio. MOSTRAR: Seu Ivo lê "13", fica branco e desliga o motor no meio do rio ("em neblina assim, não"). Nos dois: a balsa parada, a neblina assenta, e o aviso de bordo começa a chamar os passageiros pelo número do banco. Escolha: SEGUIR (as pegadas até a popa) ou DESLIGAR (o aviso, e a contagem para).
3. O aviso de bordo diz: "Passageiro treze, apresente o bilhete na rampa." Os doze se viram ao mesmo tempo pra você. Escolha: ENTREGAR (o bilhete ao marinheiro) ou RASGAR (o bilhete).
4. Seu Ivo, baixinho: "O rio cobra passagem. Desde cinquenta e oito." O painel desce, 13, 12, e a mulher do banco da frente some na neblina; ninguém lembra dela. Escolha: GRITAR (o nome dela) ou CALAR (e deixar o painel bater).
5. A rampa aparece a poucos metros. Não tem ninguém no porto; só um colete podre pendurado na catraca e um bilhete nº 13 em branco, esperando a próxima travessia. Escolha final da temporada.

**Os dois caminhos de cada voto levam a uma parte boa.** O gerente escreve a Parte N+1 nas duas versões antes de publicar a Parte N e grava só a mais votada.

**Planos do cenário (`fabrica/cenas/balsa.py`):** conves (corredor do convés, 12 pessoas de costas, rampa, holofote, cabine com o mini contador; `"marinheiro": "longe"|"meio"|"perto"`, `"lanterna": true`, `"pegadas": true`), cabine (painel, placas, caixa do aviso automático, prancheta; `"contador": 12|13`), banco (o 13º no seu banco; `"close": true` no estêncil; `"vazio": true` depois que ele levanta), rio (olhando pela borda, luz da outra margem sumindo, colete boiando), bilhete (mãos com o bilhete "PASSAGEIRO Nº 13"). A grossura da neblina e a força das luzes da margem seguem o medidor VISÃO de cada beat.

**Paleta:** barro-noite do rio (#1E1912), creme da neblina (#BDB6A2), ferrugem do casco (#8E3A22), laranja de colete (#FF7A1A), vermelho do contador (#FF3A20).

**Vozes:** narrador = `m-fish`; aviso de bordo = `f-fish` com `"efeito": "radio"`, legenda âmbar, etiqueta "AVISO DE BORDO", sempre `[calm][soft tone]` (é gravação: a calma é o que assusta); Seu Ivo = `m-fish-radio` sem efeito (fala ao vivo), legenda laranja, etiqueta "MARINHEIRO". O 13º não fala.

**Fica fora:** nome real de rio, cidade, empresa de travessia ou porto; afogamento mostrado; corpo; criança a bordo em perigo; violência gráfica.

**Parte 3 (27/dez, escrita):** caminho SEGUIR (0×0, mais tensa). Abre com o 13º de costas na popa; o aviso chama "Passageiro treze, apresente o bilhete na rampa"; os doze se viram; a prancheta do Seu Ivo risca o 13º risquinho sozinha; "quem não está contado não desembarca". Escolha ENTREGAR (o bilhete ao marinheiro) ou RASGAR (e ficar sem passagem). Planos novos no cenário: `risquinhos` (prancheta, `"risca": true`) e `treze_popa` (o 13º de costas na beira da popa, `"vira": true`). Parte 4 (bíblia): nos dois caminhos Seu Ivo diz "O rio cobra passagem. Desde cinquenta e oito."; o painel desce, 13, 12, e a mulher do banco da frente some na neblina sem ninguém lembrar.
