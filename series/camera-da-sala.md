# Bíblia: Câmera da Sala

**Premissa (cotidiano + regra que quebra + relógio):** 23h50. O app da câmera de segurança avisa: "pessoa detectada: SALA". Você tá sozinho no sofá, a sua mãe tá de plantão no hospital. Na imagem, tem alguém sentado do seu lado. No sofá de verdade, só a almofada afundada. À meia-noite o app atualiza os rostos salvos.

**Elenco (máx. 3):**
- Você (POV, uns 25 anos, mora com a mãe num apartamento pequeno). Só aparecem as mãos, o colo com a manta de crochê e o celular. Na câmera, aparece sentado no canto direito do sofá.
- A Mãe, técnica de enfermagem, de plantão das 19h às 7h. Na Parte 1 só existe como voz no alto-falante da câmera e como "Mãe está assistindo ao vivo" no app.
- A Moça do Sofá: mulher magra de camisola clara e cabelo comprido escuro, olhos que brilham no infravermelho. Só existe na imagem da câmera (ou em qualquer lente). No mundo real, só o peso: almofada afundando, frio, respiração fazendo fumaça.

**Tela da série:** o app de câmera "Câmera Casa" (nome genérico): imagem ao vivo noturna da sala, notificações ("Pessoa detectada", "Rosto reconhecido"), marcação de rostos, lista de eventos e o selo de quem está assistindo junto. Toda virada chega por ali ou pelo alto-falante da câmera.

**O mistério e a resposta (decidida, não revelar antes da Parte 5):**
A Moça veio com o sofá. A Mãe comprou o sofá usado num grupo de desapego em março; ele era de um apartamento no mesmo prédio, onde uma moça morou sozinha até 1991 e passou anos sem visita nenhuma. Ela quer uma casa com alguém esperando por ela. Ela só pode ser vista por lente e só se mexe quando ninguém está vendo (imagem travada, tela apagada, gravação parada). Ela fala por qualquer alto-falante ligado no Wi-Fi da casa, imitando a voz de quem você mais confia. À meia-noite o app salva os rostos da casa: se ela estiver no seu lugar, marcada como "VOCÊ", a casa passa a ser dela e você vira o que só aparece na câmera. A Mãe instalou a câmera em março porque via o sofá afundar sozinho e achou que era coisa da cabeça dela; o bilhete "NÃO DESLIGA A CÂMERA" é porque ela percebeu que, filmada, a Moça fica parada. A voz no alto-falante na Parte 1 nunca foi a Mãe (ela estava offline desde 23h40, no meio de uma emergência no plantão).

**Regras que o público vai descobrindo:** ela só aparece na lente; ela anda quando a imagem trava; ela fala pelos alto-falantes da casa; o app já está confundindo vocês dois; à meia-noite o rosto salvo fica.

**Voz-guia:** a "Mãe" no alto-falante da câmera. Parte 1 parece confiável e acerta ("ela anda quando trava"); no fim descobre-se que a Mãe estava offline. Daí em diante a voz mente ou mistura verdade e mentira.

**Escada de ganchos (finais das 5 primeiras partes):**
1. 23h59. A câmera gira sozinha e aponta pra você; o app mostra a Mãe offline há 20 minutos. Escolha: LEVANTAR (fazer o que a voz mandou) ou DESLIGAR (a câmera, e não ver mais onde ela está).
2. LEVANTAR: você levanta; na imagem, ela escorrega pro seu lugar e pega um celular igual ao seu; o app marca "VOCÊ" nela. O seu celular toca: Mãe, do hospital, de verdade. DESLIGAR: você puxa o fio; breu; o roteador continua piscando e o app abre sozinho com uma câmera nova: "CAM 02 · QUARTO DA MÃE", com alguém deitado na cama dela. Escolha: ATENDER (a Mãe, sem saber se é ela) ou OLHAR (as gravações de março).
3. As gravações: desde março, toda noite, ela aparece um passo mais perto do sofá; na primeira noite estava parada na porta. 00h00 o app salva os rostos. Escolha: APAGAR (o rosto salvo, e o seu junto) ou TROCAR (sentar onde ela estava sentada).
4. A Mãe chega do plantão de madrugada. Na porta, o app marca a Mãe como "desconhecida" e abre a fechadura pra Moça. Escolha: AVISAR (a Mãe, com a Moça ouvindo pelos alto-falantes) ou ESCONDER (as duas no banheiro, sem lente nenhuma).
5. 5h59. O app pergunta: "Excluir rosto: VOCÊ?". A Mãe e a Moça chamam o seu nome com a mesma voz, uma de cada cômodo. Escolha final da temporada.

**Os dois caminhos de cada voto levam a uma parte boa.** O gerente escreve a Parte N+1 nas duas versões antes de publicar a Parte N e grava só a mais votada. As Partes 6 a 9 ganham ganchos novos aqui antes de serem escritas.

**Placas do cenário (entregam a premissa sem fala):** placa amarela "SORRIA, VOCÊ ESTÁ SENDO FILMADO" na prateleira da câmera; bilhete da Mãe "NÃO DESLIGA A CÂMERA! — Mãe"; calendário de dezembro com o dia 22 circulado e "PLANTÃO MÃE".

**Planos (`fabrica/cenas/sala.py`):** `app` (celular nas mãos com a imagem ao vivo, notificação, marcações e eventos; `"carregando": true` trava a imagem; `"offline": true` mostra a Mãe offline), `tela_cheia` (imagem noturna com zoom; `"figura": "frente" | "virando" | "ombro"`), `sofa` (POV do lugar vazio; `"afunda": true`, `"frio": true`), `camera` (a câmera na prateleira; ondas no alto-falante quando a Mãe fala; `"girando": true` vira a lente pra você). `"rotulo": "pessoa" | "voce" | "ambos"` marca os rostos no app.

**Paleta:** vinho-noite da sala (#1C0E15), vermelho dos LEDs infravermelhos (#FF2D55), cinza-lilás da imagem noturna (#CFC4DC) e o azul "SEM SINAL" da TV (#3A48D8). Diferente do roxo/laranja do Não Abre, do azul-gelo/vermelho do Alerta Extremo e do verde de CCTV do O 1204.

**Medidor:** não tem; o relógio correndo até 00h00 (hora em que o app salva os rostos) é o medidor da série.

**Vozes:** narrador = `m-fish` (Ethan PT-BR); Mãe e a voz no alto-falante = `f-fish-madura` com `"efeito": "radio"` (a mesma, de propósito), etiqueta "CÂMERA · MÃE", legenda lilás. Nunca trocar entre partes.

**Fica fora:** marca real de câmera, app ou operadora (o app é "Câmera Casa"), hospital real, criança em perigo, sangue ou ferimento mostrado, rosto da Moça de perto com detalhe gráfico.

**Atualização (27/dez, Parte 3):** a Parte 3 saiu pelo caminho OLHAR (0×0, mais tensa). Planos novos no cenário: `cam_entrada` (CAM 04, câmera do teto olhando a porta da rua até o sofá; `"passo"` 0 a 4 = onde a Moça está, da porta ao sofá; `"gravacao": true`, `"hora_cam"`, `"data_cam"`) e `gravacoes` (lista de gravações do app, `"passo"` destaca a linha; faixa "00:00 · salvar rostos da casa"). Fim da Parte 3: APAGAR (o rosto salvo, e o seu junto) ou TROCAR (sentar onde ela sentava).
