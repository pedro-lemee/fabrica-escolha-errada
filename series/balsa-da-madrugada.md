# Bíblia: Balsa da Madrugada

**Gancho testado: contagem errada (tem alguém a mais e ninguém sabe quem)**

**Premissa (cotidiano + regra que quebra + relógio):** última travessia da balsa, 0h40, rio largo e neblina. O marinheiro conta os passageiros: 12. Você conta de novo: 13. O rádio do porto confirma que a catraca registrou 12, e o 13º está sentado no seu banco, encharcado. O relógio é a distância até a outra margem (medidor MARGEM, em metros): a balsa "só chega com quem saiu".

**Por que é diferente das outras séries:** cenário externo (água, neblina, luz de proa), nenhum familiar, nenhuma casa, nenhuma mensagem no celular, nenhum impostor que imita voz. A ameaça não imita ninguém: ela sobra na conta. A dúvida que gera comentário é "quem é o 13º?" (pode ser você).

**Elenco (máx. 3):**
- Você (POV, adulto, uns 30 anos, voltando do trabalho na última balsa). Só aparecem as mãos, o bilhete e a jaqueta de lona verde-oliva.
- Seu Ivo, o marinheiro (uns 55 anos, boné azul, colete laranja, lanterna). Conta os passageiros apontando o dedo. Trabalha na Balsa 3 desde 1997.
- Dona Cida, do rádio do porto (só voz, pelo rádio VHF no canal 16). Voz-guia: confiável no começo, a partir da Parte 3 passa a ler coisas que o porto não tinha como saber.
- O 13º (a ameaça, não fala): homem encharcado, cabelo colado no rosto, colete salva-vidas laranja desbotado com o estêncil "BALSA 3 · 1997". Nunca se vê o rosto.

**Tela da série:** o painel vermelho "PASSAGEIROS A BORDO" da catraca (12/13), a placa "LOTAÇÃO MÁXIMA 40 PASSAGEIROS", o rádio da balsa (visor "CH 16 / PORTO / RX") e a prancheta do Seu Ivo com os 12 risquinhos. Toda virada passa por ali.

**Medidor:** `"medidor": {"rotulo": "MARGEM", "unidade": "m", "inicio": 820, "perigo": 200}`. Cai a cada beat; para (`"medidor_parado": true`) quando o motor desliga.

**O mistério e a resposta (decidida, não revelar antes da Parte 5):**
Em 1997, numa noite de neblina, a Balsa 3 fez a última travessia com 13 pessoas. Um rapaz, o Toninho (24 anos, ajudante de feira), pulou a catraca sem bilhete. Seu Ivo, novato, contou 12 e passou 12 pelo rádio. No meio do rio o Toninho caiu na água; como a lista dizia 12 e chegaram 12, ninguém deu falta e ele nunca foi procurado. Desde então, em noite de neblina, ele embarca de novo para terminar a travessia. A regra: a balsa só chega com o número que saiu no rádio. Se tem um a mais, um fica no rio. O Toninho tenta ser contado; quem não for contado no lugar dele fica. Seu Ivo sabe e nunca contou ao porto. O fim: alguém diz "treze" no rádio antes da rampa e conta o Toninho; aí todos chegam e ele finalmente desce.

**Regras que o público vai descobrindo:** o painel e o marinheiro nunca contam ele e você ao mesmo tempo; ele só se mexe quando a neblina fica mais forte; molhado é ele, seco é quem embarcou de verdade; o rádio do porto escuta tudo que se fala perto do microfone.

**Escada de ganchos (finais das 5 primeiras partes):**
1. O painel pula para 13, o seu banco fica vazio, pegadas molhadas vêm pelo corredor e o Seu Ivo aponta a lanterna pra você: "Você não passou na catraca. Quem é você?" Escolha: PULAR (no rio escuro, a 150 metros) ou MOSTRAR (o bilhete que diz treze).
2. PULAR: a água é rasa e gelada; você ouve a balsa parar e, na neblina, um colete laranja boia do seu lado, com alguém dentro, segurando seu braço de volta pra borda. MOSTRAR: Seu Ivo lê "13", fica branco e desliga o motor no meio do rio ("de novo não"). Nos dois: a balsa parada na neblina, o rádio do porto cai. Escolha: SEGUIR (as pegadas até a popa) ou CHAMAR (no canal 16, sem o porto responder).
3. No canal 16 responde a Dona Cida, mas lendo a lista de 1997: doze nomes... e o seu nome em 13º. Escolha: RESPONDER (dizer que é você) ou DESLIGAR (o rádio e ficar sem porto).
4. Seu Ivo confessa pela metade: "Em 97 eu contei doze." O painel começa a contar para trás: 13, 12... e uma pessoa some do banco da frente. Escolha: CONTAR (todo mundo em voz alta) ou ESCONDER (o bilhete no colete velho).
5. A rampa da outra margem aparece a 20 metros. Não tem ninguém no porto; só um colete laranja pendurado na catraca, com o seu bilhete preso nele. Escolha final da temporada.

**Os dois caminhos de cada voto levam a uma parte boa.** O gerente escreve a Parte N+1 nas duas versões antes de publicar a Parte N e grava só a mais votada.

**Planos do cenário (`fabrica/cenas/balsa.py`):** conves (corredor do convés, 12 pessoas de costas, rampa, holofote, cabine com o mini contador; `"marinheiro": "longe"|"meio"|"perto"`, `"lanterna": true`, `"pegadas": true`), cabine (painel, placas, rádio, prancheta; `"contador": 12|13`), banco (o 13º no seu banco; `"close": true` no estêncil; `"vazio": true` depois que ele levanta), rio (olhando pela borda, outra margem chegando, colete vazio boiando), bilhete (mãos com o bilhete "PASSAGEIRO Nº 13").

**Paleta:** barro-noite do rio (#1E1912), creme da neblina (#BDB6A2), ferrugem do casco (#8E3A22), laranja de colete (#FF7A1A), vermelho do contador (#FF3A20).

**Vozes:** narrador = `m-fish`; Dona Cida (rádio do porto) = `f-fish-madura` com `"efeito": "radio"`, legenda âmbar, etiqueta "RÁDIO · PORTO"; Seu Ivo = `m-fish-radio` sem efeito (fala ao vivo), legenda laranja, etiqueta "MARINHEIRO". O 13º não fala.

**Fica fora:** nome real de rio, cidade, empresa de travessia ou porto; afogamento mostrado; corpo; criança a bordo em perigo; violência gráfica.
