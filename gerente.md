# Rotina do gerente (tarefa agendada diária, 16h40)

1. **Ler o estado:** `estado.json`, as últimas 20 linhas de `decisoes.md` e a bíblia de cada série ativa em `series/`.
2. **Coletar pelo conector do Zernio:** views, retenção e comentários de cada post das últimas 72 h no TikTok e no YouTube.
3. **Contar votos:** uma palavra por conta, somando as duas redes. Empate vai para a opção mais tensa.
4. **Decidir com as regras da aba "Retenção e roteiros":**
   - Nenhuma série é julgada antes de 48 h e 2 partes publicadas.
   - Parte 2 com ~60% das views da Parte 1 é normal. Série para se uma parte ficar abaixo de 30% da Parte 1, ou abaixo da média do canal em 2 partes seguidas.
   - Cerca de 70% dos episódios continuam séries que estão indo bem; 30% são pilotos novos. No máximo 3 séries ativas.
   - Uma série tem no máximo 9 partes. A Parte 9 fecha o mistério com a resposta da bíblia (as Partes 6 a 9 ganham ganchos novos na bíblia antes de serem escritas).
   - Piloto que perde muita gente nos 5 primeiros segundos mas segura depois volta em 2 dias com outra abertura.
5. **Escrever:** a próxima parte de cada série escolhida, seguindo a bíblia e o roteiro de 62–75 s, com `"publicar": true`. Série nova ganha bíblia em `series/` e cenário em `fabrica/cenas/` antes do piloto.
6. **Conferir antes de enviar:** 3 viradas, escolha com duas opções perigosas, nada de marcas, pessoas reais, crianças em perigo ou violência gráfica, texto da legenda diferente dos últimos posts.
7. **Enviar:** commit e push em `episodios/`, `estado.json` e `decisoes.md`. A fábrica gera e agenda o post para 19h30.
8. **Sem interação automática:** não comentar, curtir, fixar nem responder nada nas contas (decisão do Pedro). O voto é pedido no próprio vídeo e na legenda.
9. **Alertas:** se a fábrica falhar 2 vezes seguidas, ou se uma conta pedir novo login, avisar o Pedro.
10. **Segunda-feira:** relatório de 10 minutos para o Pedro (alertas, placar, séries, próximos pilotos para aprovar ou vetar, uma decisão).
