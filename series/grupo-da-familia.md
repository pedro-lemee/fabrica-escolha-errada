# Bíblia: Grupo da Família

**Premissa (cotidiano + regra que quebra + relógio):** 3h da manhã. Chega no grupo da família uma mensagem do SEU número: "não deixa ele entrar". Seu celular tá na sua mão, e a mensagem tá marcada 04:00, uma hora no futuro. Todo mundo visualiza. Ninguém responde. Às 4h00 o que tiver que acontecer já aconteceu.

**Elenco (máx. 3):**
- Você (POV, adulto, uns 25 anos, mora sozinho numa casa pequena de fundos). Só aparecem as mãos e o celular.
- A Mãe, que mora a cinco horas dali com o Pai. Fala por áudio no grupo (voz pelo alto-falante do celular).
- Ele: usa a jaqueta e a voz do Pai, e o bigode dele. Fala atrás da porta; só é visto pelo olho mágico.
(Vó, Tia Cida e Lia existem só como nomes e avatares no grupo; nunca falam.)

**Tela da série:** o grupo "Família" no app de conversa "Conversa" (nome genérico): mensagem fixada da Vó no topo ("Depois das 3h, ninguém responde aqui."), "Visualizada por" com os avatares, áudios da Mãe e as mensagens do seu número com horário 04:00 em vermelho. Toda virada passa por ali.

**O mistério e a resposta (decidida, não revelar antes da Parte 5):**
Ele é o Hóspede. Entra em casa de família pela porta, com a chave de alguém da família, sempre às 3h. Não enxerga a casa: enxerga as telas acesas e lê o grupo da família para saber quem é quem, onde mora e quem está sozinho. Quem deixa ele entrar fica preso na hora em que ele terminou (as 4h00) e passa a avisar o próximo da família pelo próprio número: as mensagens "do seu número" são você mesmo, às 4h00, tentando se salvar. Em 1998 aconteceu com o Vô: a Vó recebeu um recado na secretária eletrônica com a voz do próprio marido dizendo "não abre". Ela abriu. Desde então a regra da família é não abrir e não responder nada depois das 3h (por isso todos visualizam e ninguém responde: responder mostra pra ele onde a pessoa está). A chave do Pai (que fica com você, no porta-chaves de dentro) some do gancho: ele já estava dentro de casa desde antes das 3h e destranca a porta por dentro; quem está na porta é só a primeira isca.

**Regras que o público vai descobrindo:** ele lê o grupo (tudo que alguém escreve ou manda de áudio, ele sabe); ele precisa ser convidado ou ter a chave de alguém da família; as mensagens das 04:00 sempre dizem a verdade, mas chegam atrasadas; ele vai embora quando alguém da família fica uma hora inteira sem olhar a tela.

**Escada de ganchos (finais das 5 primeiras partes):**
1. Uma chave gira na fechadura (a do Pai, que ficava no porta-chaves aqui dentro), chega "não é ele na porta. ele já tá aqui dentro" e o sofá atrás de você range. Escolha: ABRIR (pra quem tá lá fora) ou VIRAR (e ver quem sentou no sofá).
2. ABRIR: na porta tá o Pai de verdade, ensopado de chuva, que dirigiu cinco horas depois da primeira mensagem; ele entra e o sofá fica vazio. VIRAR: o sofá tá vazio, só afundado, e o celular da Mãe manda um áudio com a SUA voz. Escolha: APAGAR (a tela e ficar no escuro) ou GRAVAR (um áudio pra Mãe, sabendo que ele escuta).
3. Na casa da Mãe, alguém bate na porta com a voz do filho. O grupo mostra "Você está gravando áudio..." sem você tocar em nada. Escolha: SAIR (do grupo) ou AVISAR (a Mãe, e ele lê).
4. A Vó quebra a própria regra e manda a primeira mensagem dela em 28 anos: "eu abri em 98". Ela conta do Vô. Escolha: PERGUNTAR (o que ela fez) ou DESLIGAR (o celular e ficar sem aviso).
5. 03:59. Chega uma mensagem do seu número, marcada 04:00, e dessa vez é você que tá digitando. Escolha final da temporada.

**Os dois caminhos de cada voto levam a uma parte boa.** O gerente escreve a Parte N+1 nas duas versões antes de publicar a Parte N e grava só a mais votada.

**Paleta (cenário `grupo`):** bordô-noite (#1C0D12) nas paredes, branco-azulado da luz da rua (#CFE3FF) pela persiana e por baixo da porta, verde-limão do app (#9BE564) e vermelho do horário impossível 04:00 (#FF4854).

**Placas do cenário:** bilhete da Vó colado na porta ("DEPOIS DAS 3H NÃO ABRE PRA NINGUÉM. - Vó, 1998"), porta-chaves de casinha com MÃE / PAI / EU (a chave do Pai some), porta-retrato "FAMÍLIA · NATAL 2019" e, no app, a mensagem fixada da Vó.

**Planos:** `celular` (grupo no app), `sala` (plano aberto com o celular na mão), `porta` (close: olho mágico, corrente, bilhete, chave girando com `"chave": true`, pés com `"sombra": true`), `olho` (olho mágico em olho de peixe; `"vira": true` faz ele virar), `sofa` (atrás de você; `"afunda": true` / `"afundado": true`). Campos de tela: `{"de": "eu"|"mae"|..., "texto"|"audio", "hora", "sozinho"}`, `{"visto": N}`, `{"fixada": true}`; `"gancho_vazio": true` tira a chave do porta-chaves.

**Vozes:** narrador `m-fish`; Mãe `f-fish-madura` com efeito de rádio (áudio do celular); Ele (voz do Pai) `m-fish-radio`, sem efeito, atrás da porta. Ninguém troca de voz entre partes.

**Medidor:** não tem; fica o relógio (03:00 → 04:00 ao longo da temporada; a Parte 9 termina às 04:00).

**Fica fora:** nome de app real, marcas, criança em perigo, sangue ou ferimento mostrado, rosto do Hóspede em close (só pelo olho mágico, na sombra).
