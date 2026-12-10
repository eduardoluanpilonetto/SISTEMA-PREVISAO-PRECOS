# Operação no notebook do fundador

**Origem:** resposta do fundador à Q-11: por enquanto o sistema roda **no notebook do fundador** (Windows 11), e não em servidor sempre ligado.
Objetivo: conviver com desligamentos, suspensões e falta de rede **sem contaminar o forward test**. Um sinal só vale como evidência se for comprovadamente gravado antes do prazo; dias perdidos ficam registrados como perdidos.

> Recomendação do consultor: **migrar para um servidor sempre ligado (ex.: VM pequena na nuvem) antes de iniciar o período oficial de forward test que vai sustentar a decisão de vender** (RN-050). O período no notebook serve como forward test **preliminar**.

---

## Regras de negócio

### RN-047 — Janelas de geração e prazos limite
**Descrição:** Cada classe tem um horário agendado, uma janela em que a geração pode ocorrer (inclusive por recuperação ao ligar o computador) e um prazo limite:

| Classe | Dado usado | Agendado | Janela de geração | Prazo limite (`deadline_at`) |
|--------|-----------|----------|-------------------|------------------------------|
| Ações | candle do pregão T | 18:30 BRT de T | 18:30 BRT de T → 09:30 BRT do próximo pregão | **09:30 BRT do próximo pregão** (30 min antes da abertura) |
| Cripto | candle UTC de T (fecha 00:00 UTC = 21:00 BRT) | 00:05 UTC (21:05 BRT) | 00:05 → 03:00 UTC | **03:00 UTC (00:00 BRT)** |

- **Ações:** a janela é longa. Se o notebook estiver desligado à noite, ligá-lo pela manhã antes de 09:30 ainda gera sinais **no prazo**, sem nenhum viés, porque o pregão seguinte ainda não abriu. Sexta-feira ou véspera de feriado: o prazo é a abertura do próximo pregão.
- **Cripto:** o mercado não fecha, então a janela é curta. O notebook precisa estar ligado (ou em suspensão, com permissão para despertar) entre **21:05 e 00:00 de Brasília, todos os dias, inclusive fins de semana**. Como a publicação pode ocorrer até 3 h depois do fechamento do candle, o retorno oficial de cripto parte do preço de publicação (RN-029), e o backtest aplica slippage de atraso (RN-014, RN-045).
- Todos os horários são definidos em UTC no sistema e exibidos em BRT. O Brasil não adota horário de verão desde 2019; se voltar a adotar, os horários em BRT da tabela mudam, mas os prazos em UTC não.
- O prazo limite é gravado em cada sinal (`deadline_at`), para auditoria.
**Critérios de aceite:**
- Dado que o notebook é ligado às 08:40 BRT de uma terça-feira de pregão, quando a geração de ações da segunda-feira roda, então os sinais são gravados como **no prazo**.
- Dado que o notebook é ligado às 09:45 BRT, quando a geração de ações da segunda-feira roda, então **nenhum** sinal é gerado e são gravadas não emissões do tipo `ambiente_indisponivel` (RN-048).
- Dado que o notebook é ligado às 23:30 BRT, quando a geração de cripto do dia UTC anterior roda, então os sinais são gravados no prazo, com preço de publicação capturado às 23:30 BRT.
**Riscos / observações:** se a rotina do fundador não garantir o notebook ligado entre 21:05 e 00:00 BRT, a perda de dias de cripto será frequente (Q-21). Alternativa de maior custo, fora do MVP: mudar o corte do "dia" cripto para um horário mais conveniente (ex.: 12:00 UTC = 09:00 BRT), montando o candle diário a partir de candles de 1 hora.
**Status:** rascunho

### RN-048 — Computador desligado: sem sinal retroativo, com backfill de preços
**Descrição:**
- Ao ligar ou retomar, o sistema compara a **agenda esperada** (cada modelo aprovado ou em sombra × ativo × data) com os registros gravados (RF-059).
- Para cada item cujo **prazo limite já passou** sem registro, grava uma **não emissão** do tipo `ambiente_indisponivel`, com `detected_at` (hora da detecção) e motivo ("computador desligado ou sem rede na janela").
- **É proibido gerar sinais para datas cujo prazo já passou**, nem como "atrasado". Quem quiser saber o que o modelo teria dito nesses dias usa o backtest, rotulado SIMULADO.
- **Backfill de preços é obrigatório:** candles, eventos corporativos e snapshots do agregador faltantes são coletados ao religar, com `available_at` = momento real da coleta. Os dados históricos ficam completos para features futuras, apuração e carteira simulada.
- Itens cuja janela ainda está aberta são gerados normalmente e ficam **no prazo**.
- Sinais abertos são apurados normalmente com os preços recuperados, porque o resultado não depende de o computador estar ligado.
- Na carteira simulada, as fatias dos dias perdidos ficam em caixa (RN-034).
- **Viés de seleção:** a perda de dias só é neutra se o desligamento não tiver relação com o mercado. É proibido desligar, adiar ou pular a geração de forma seletiva (ex.: "hoje o mercado está estranho"). Não existe comando para pular um dia.
**Critérios de aceite:**
- Dado que o notebook ficou desligado de sexta 20:00 a segunda 10:00 BRT, quando religado, então: candles de ações de sexta e de cripto de sábado, domingo e segunda são coletados; não emissões `ambiente_indisponivel` são gravadas para sexta (ações) e para os três dias de cripto; nenhum sinal desses dias é criado.
- Dado qualquer tentativa (CLI ou código) de gerar sinal com `reference_date` cujo `deadline_at` já passou, quando executada, então é recusada com erro.
**Status:** rascunho

### RN-049 — Prova de pontualidade: relógio e âncora externa
**Descrição:** No notebook, o próprio computador marca a hora de gravação. Para que "no prazo" seja verificável por terceiros:
1. **Relógio:** antes de gerar, o sistema compara a hora local com uma fonte de hora externa (NTP ou cabeçalho HTTP de serviço confiável). Se a diferença for maior que 60 s, **não gera**, grava `falha_execucao` ("relógio dessincronizado") e alerta.
2. **Âncora externa por execução:** ao fim de cada geração, o hash do último registro, a quantidade de sinais e o horário são enviados para fora do notebook, para um destino que carimba o tempo de forma independente. Padrão: commit em repositório git **remoto** privado; alternativa: e-mail para o fundador.
3. Um sinal só é **oficial no prazo** se `created_at` ≤ `deadline_at` **e** existir âncora externa, com carimbo ≤ `deadline_at`, cobrindo o seu registro. Se a âncora falhar, o sistema tenta de novo até o prazo; ancorado só depois do prazo, o sinal vira **atrasado (âncora fora do prazo)**.
**Critérios de aceite:**
- Dado relógio local 5 min adiantado, quando a geração vai rodar, então não gera e cria alerta crítico.
- Dado sinais gravados às 23:50 BRT e âncora enviada com sucesso às 23:51 BRT, quando verificados, então são oficiais no prazo.
- Dado sinais gravados às 23:55 BRT, com a rede caindo e a âncora só confirmada às 00:20 BRT, quando verificados, então são marcados atrasados e excluídos das métricas oficiais.
**Status:** rascunho

### RN-050 — Forward test preliminar x oficial e meta de pontualidade
**Descrição:**
- O período rodando no notebook é o **forward test preliminar**. Todas as regras valem (registro imutável, métricas, carteira simulada), e a interface o rotula como **PRELIMINAR (notebook)**.
- O **forward test oficial**, que sustenta a decisão de vender (RN-035), começa em um **marco registrado** pelo fundador (data, ambiente, versões de modelo). RN-035 é avaliada **somente a partir do marco**.
- **Recomendação:** migrar para servidor sempre ligado antes de registrar o marco. Se o fundador registrar o marco ainda no notebook, a regra continua a mesma: C8 exige ≥ 98% dos sinais no prazo.
- **Meta de pontualidade (≥ 98%) mantida, não rebaixada.** Avaliação de realismo no notebook:
  - **ações:** realista (janela de ~15 h, recuperável pela manhã);
  - **cripto:** **pouco realista**. A janela é de 3 h à noite, 7 dias por semana; duas noites com o notebook desligado em um mês já derrubam a taxa para ~93%, e uma semana de viagem para ~77%. Com 98%, o máximo tolerado é **menos de 1 noite perdida por mês**. Por isso a meta fica, mas a interface mostra a pontualidade mensal por classe, e o risco fica registrado.
- Sinais preliminares nunca são apagados; podem ser comparados com os oficiais, sempre rotulados.
**Critérios de aceite:**
- Dado que o marco oficial foi registrado em 2027-03-01, quando avaliada a prontidão (RF-034), então apenas sinais com `reference_date` ≥ 2027-03-01 entram.
- Dado o período preliminar, quando exibido o desempenho, então aparece o rótulo PRELIMINAR e a pontualidade mensal por classe.
**Status:** rascunho

### RN-051 — Backup e resiliência no notebook
**Descrição:** Notebooks podem ser perdidos, roubados ou ter o disco danificado. Regras:
- **Backup automático após cada execução diária** (e no máximo a cada 24 h) para destino **fora do notebook**, como armazenamento em nuvem ou disco externo. Conteúdo: banco (registros imutáveis, métricas, anotações, composições do universo), snapshots referenciados, artefatos de modelo e configuração. O backup é **criptografado**.
- **Retenção:** 30 backups diários e 12 mensais.
- As âncoras externas (RN-049) são independentes do backup e servem para verificar a integridade do que for restaurado.
- **Perda de registros:** se uma restauração não contiver sinais cuja âncora existe, o fato é registrado como incidente ("sinais perdidos após âncora X"). Os sinais **não** são recriados; as datas afetadas entram como não emissão `falha_execucao`.
- O disco do notebook deve ter criptografia habilitada (ex.: BitLocker). Segredos (chaves de API, credenciais de backup e de âncora) não ficam no repositório.
**Critérios de aceite:**
- Dado o fim da execução diária, quando o backup roda, então existe cópia criptografada fora do notebook, com data e hash, e o resultado aparece na tela de saúde.
- Dado uma restauração em outra máquina, quando concluída, então a cadeia de hashes confere com as âncoras externas até o último backup, e qualquer diferença gera incidente.
**Status:** rascunho

---

## Requisitos funcionais

### RF-058 — Agendamento automático no Windows
**Descrição:** Script de instalação e verificação das tarefas no Agendador de Tarefas do Windows (ingestão/geração de ações, ingestão/geração de cripto, apuração e métricas, backup, verificação de integridade), configuradas para:
- executar assim que possível depois de um horário perdido;
- **despertar o computador** para executar (o fundador precisa permitir temporizadores de despertar no plano de energia);
- executar também ao fazer logon ou desbloquear a sessão, e a cada 15 min enquanto houver item pendente dentro da janela;
- impedir execuções simultâneas (trava);
- rodar em segundo plano com prioridade baixa (RNF-018).

A interface mostra o estado das tarefas e o próximo horário de cada uma.
**Regras de negócio relacionadas:** RN-047, RN-048
**Critérios de aceite:**
- Dado o script de verificação, quando executado, então confirma que todas as tarefas existem, estão habilitadas e com "despertar" ativo, ou lista o que falta.
- Dado o notebook em suspensão às 21:05 BRT com temporizador de despertar permitido, quando chega o horário, então a geração de cripto roda.
- Dado duas execuções disparadas ao mesmo tempo, quando rodam, então apenas uma processa e a outra termina sem efeito.
**Status:** rascunho

### RF-059 — Agenda esperada, dias perdidos e pontualidade
**Descrição:** Ao ligar o computador e a cada execução, comparar a agenda esperada com os registros, gravar as não emissões `ambiente_indisponivel` (RN-048) e calcular a pontualidade por classe, mês e modelo. Na interface:
- **calendário** por classe, com dias no prazo, atrasados, perdidos e inelegíveis;
- **faixa de aviso** em todas as telas quando houver dias perdidos não reconhecidos;
- indicador de pontualidade mensal comparado com a meta de 98%.
**Regras de negócio relacionadas:** RN-027, RN-048, RN-050
**Critérios de aceite:**
- Dado 2 dias de cripto perdidos na semana, quando o fundador abre a interface, então vê a faixa "2 dias perdidos (cripto)" com link para o calendário, até reconhecer.
- Dado um mês com 29 de 30 dias de cripto no prazo, quando calculada a pontualidade, então mostra 96,7% em vermelho (abaixo de 98%).
**Status:** rascunho

### RF-060 — Âncora externa e verificação de relógio
**Descrição:** Implementar a verificação de relógio antes da geração e o envio da âncora externa após cada geração (RN-049), com novas tentativas até o prazo. Registrar o carimbo externo devolvido (ex.: hash e data do commit remoto) junto ao lote de sinais. A verificação de integridade (RF-028) confere a cadeia contra as âncoras.
**Regras de negócio relacionadas:** RN-028, RN-049
**Critérios de aceite:**
- Dado falha de rede no envio, quando a rede volta antes do prazo, então a âncora é enviada e os sinais ficam no prazo; quando volta depois, os sinais são marcados atrasados.
- Dado um registro alterado depois de ancorado, quando a verificação roda, então a divergência com a âncora é detectada.
**Status:** rascunho

### RF-061 — Backup automático externo e restauração verificada
**Descrição:** Backup criptografado após cada execução diária, com a retenção da RN-051. Comando de restauração que, ao final, verifica a cadeia de hashes contra as âncoras e recalcula as métricas para comparação.
**Regras de negócio relacionadas:** RN-051
**Critérios de aceite:**
- Dado falha de backup, quando ocorre, então gera alerta de atenção; com 2 dias seguidos sem backup, o alerta passa a crítico.
- Dado o teste mensal de restauração (RNF-005), quando executado, então o relatório indica cadeia íntegra e métricas coincidentes, ou as divergências.
**Status:** rascunho
