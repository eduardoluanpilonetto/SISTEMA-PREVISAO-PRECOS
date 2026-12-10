# Dados de mercado

Escopo: universo de ativos, ingestão D1, eventos corporativos, calendário, qualidade, ponto no tempo e licenciamento.
Veja premissas e glossário em `00-visao-mvp.md`.

---

## Regras de negócio

### RN-001 — Universo de ativos do MVP
**Descrição:** O MVP opera sobre dois universos:
- **Ações B3: universo fixo** (15, lista sugerida, a confirmar com o fundador): PETR4, VALE3, ITUB4, BBDC4, BBAS3, B3SA3, ABEV3, WEGE3, SUZB3, PRIO3, RENT3, ITSA4, GGBR4, RADL3, EQTL3. Inclusão ou remoção só por mudança no arquivo de configuração versionado (com histórico de alterações).
- **Cripto: universo dinâmico "top 100"** por capitalização de mercado, reconstituído mensalmente e guardado ponto no tempo (RN-040 a RN-045). *(Decisão do fundador em resposta à Q-02; substitui os 2 pares fixos da versão anterior.)*

Cada ativo tem um **identificador interno estável** (não o ticker); o ticker/símbolo é atributo com período de vigência, pois tickers podem mudar (fusões, mudança de nome, rebranding de tokens). Ativo que sai do universo mantém histórico de dados e de sinais.
**Critérios de aceite:**
- Dado o universo de ações configurado, quando o sistema lista ações ativas, então retorna exatamente as 15 da versão vigente da configuração.
- Dado uma data D, quando o sistema lista o universo cripto, então retorna a composição vigente em D conforme RN-040 (não a composição atual).
- Dado que um ativo é removido do universo, quando a geração de sinais roda, então nenhum sinal novo é gerado para ele e os sinais antigos continuam consultáveis.
- Dado que um ticker muda, quando o novo ticker é cadastrado com data de vigência, então o histórico do ativo permanece contínuo sob o mesmo identificador interno.
**Status:** rascunho

### RN-002 — Definição do candle diário (D1) e fuso horário
**Descrição:**
- **Ações:** candle D1 = sessão regular do pregão da B3 na data local (America/Sao_Paulo), incluindo o leilão de fechamento. After-market não entra.
- **Cripto:** candle D1 = 00:00:00 a 23:59:59 **UTC**, da fonte de referência (RN-008).
- Todos os timestamps são armazenados em UTC (ISO-8601); exibição ao usuário em horário de Brasília.
**Critérios de aceite:**
- Dado um candle de cripto do dia 2026-03-10, quando consultado, então seu intervalo é 2026-03-10T00:00:00Z a 2026-03-10T23:59:59Z.
- Dado um candle de ação, quando armazenado, então contém data do pregão, OHLCV, timestamp UTC de disponibilidade e fonte.
**Status:** rascunho

### RN-003 — Ajuste por eventos corporativos
**Descrição:** Para ações, o sistema mantém **duas séries**: (a) **bruta** (preços negociados de fato) e (b) **ajustada** por proventos (dividendos, JCP), desdobramentos, grupamentos e bonificações. Modelos e backtests usam a série **ajustada**; o **preço de referência** do sinal usa a série **bruta** (preço que o operador vê na tela). A série ajustada é recalculada quando surge evento novo, mas **isso nunca altera sinais já gravados** (RN-028). Features derivadas da série ajustada devem ser invariantes a escala (RN-011).
Para cálculo de retorno de proventos em dinheiro, o critério é data "ex" (primeiro pregão sem direito).
**Critérios de aceite:**
- Dado um desdobramento 1:2 em D, quando a série ajustada é recalculada, então os preços anteriores a D ficam divididos por 2 e o retorno diário em D não apresenta queda artificial de ~50%.
- Dado um dividendo com data ex em D, quando calculado o retorno ajustado entre D-1 e D, então o provento é incorporado ao retorno.
- Dado um sinal gravado antes de um novo evento corporativo, quando a série ajustada é recalculada, então o preço de referência e demais campos do sinal permanecem inalterados.
**Riscos / observações:** fonte gratuita de eventos corporativos costuma ter falhas; erro de ajuste distorce backtest e apuração.
**Status:** rascunho

### RN-004 — Calendário de negociação
**Descrição:** Ações só têm candle e sinal em dias de pregão da B3 (exclui fins de semana, feriados nacionais e de São Paulo e dias sem pregão definidos pela B3). Cripto tem candle e sinal todos os dias. Horizontes de ações contam **pregões**; horizontes de cripto contam **dias corridos**.
**Critérios de aceite:**
- Dado um feriado da B3, quando a ingestão de ações roda, então não cria candle e não registra o dia como "dado faltante".
- Dado um sinal de ação com horizonte 5 emitido numa quinta-feira antes de um feriado na segunda, quando calculada a validade, então ela termina no 5º pregão seguinte (pulando o feriado).
**Status:** rascunho

### RN-005 — Qualidade de dados e quarentena
**Descrição:** Todo candle passa por validações antes de ser usado:
1. high ≥ max(open, close) e low ≤ min(open, close); high ≥ low;
2. preços > 0; volume ≥ 0;
3. variação absoluta do fechamento bruto > 25% (ações) em um dia **sem evento corporativo** registrado → suspeito; para cripto, limite por faixa de liquidez (RN-045): > 30% (faixa A), > 50% (faixa B), > 80% (faixa C) → suspeito;
4. data duplicada ou fora do calendário (RN-004) → inválido.

Candle inválido ou suspeito vai para **quarentena**: não é usado em modelo, sinal ou apuração até revisão manual (aprovar ou corrigir). **Exceção para cripto (volume de ~100 pares):** candle apenas *suspeito* por variação grande é **aprovado automaticamente** se a fonte secundária (RN-009) confirmar o fechamento dentro da tolerância; a aprovação automática fica registrada com motivo "confirmado por fonte secundária". **Dados faltantes não são interpolados** nem preenchidos com o último valor para fins de sinal; a lacuna é registrada. Dados de preço faltantes podem ser recuperados depois (backfill), mas isso nunca gera sinal retroativo (RN-048).
**Critérios de aceite:**
- Dado um candle com high < low, quando ingerido, então é marcado como quarentena com motivo e não aparece nas consultas de dados válidos.
- Dado um candle de ação com queda de 40% sem evento registrado, quando ingerido, então vai para quarentena como suspeito.
- Dado um dia de pregão sem candle após o prazo de ingestão, quando a validação roda, então a lacuna é registrada e o sinal daquele ativo/dia não é emitido (RN-027).
**Status:** rascunho

### RN-006 — Dados ponto no tempo (point-in-time)
**Descrição:** Todo dado (candle, evento corporativo, correção) registra `available_at`: momento em que o sistema passou a conhecê-lo. Qualquer cálculo para uma decisão no instante *t* (feature, sinal, simulação de backtest) usa somente dados com `available_at ≤ t` na versão vigente em *t*. Correções posteriores geram nova versão do dado, sem sobrescrever a anterior.
**Critérios de aceite:**
- Dado um candle corrigido em D+3, quando reconstruídas as features usadas no sinal de D, então o sistema consegue reproduzir as features com a versão original do candle.
- Dado um evento corporativo anunciado em D+10 com data ex em D+20, quando calculadas features para D+5, então o evento não é usado.
**Riscos / observações:** fontes gratuitas raramente fornecem histórico point-in-time; para o histórico de backfill, `available_at` é aproximado (fechamento + margem). Registrar essa limitação nos relatórios de backtest.
**Status:** rascunho

### RN-007 — Fonte de dados e licenciamento
**Descrição:** Cada série registra fonte, data de coleta e **termos de uso** aplicáveis. Regras:
- No MVP (uso **interno**, pesquisa) é permitido usar fontes gratuitas ou de baixo custo (ex.: arquivos de séries históricas publicados pela B3, APIs públicas de exchanges, agregadores) desde que os termos permitam esse uso.
- Cada fonte tem um registro no catálogo de fontes: nome, URL/endpoint, termos de uso (link e data da leitura), restrições conhecidas (ex.: "uso não comercial").
- Nenhum dado ou sinal é exposto fora da equipe interna no MVP.
**Critérios de aceite:**
- Dado uma série sem fonte registrada no catálogo, quando um job de treino, backtest ou sinal tenta usá-la, então a execução falha com erro explícito.
- Dado o catálogo de fontes, quando gerado o relatório de qualidade (RF-010), então lista as fontes em uso e suas restrições.
**Riscos / observações:** passar à fase de comercialização exige licença de market data da B3. A B3 mantém a "Política de Consumo de Market Data" e a "Política Comercial de Market Data", que tratam de uso display/não-display e de dados de fim de dia (a partir de 15 min após o fechamento). Custo e enquadramento **a validar com jurídico e com a B3** antes de qualquer uso externo. Agregadores gratuitos (ex.: Yahoo Finance) costumam proibir uso comercial: um modelo treinado só com eles pode precisar ser revalidado com a fonte licenciada (diferenças de ajuste e de dados).
**Status:** rascunho (licença comercial: a validar com jurídico)

### RN-009 — Reconciliação com fonte secundária
**Descrição:** Para medir a confiabilidade da fonte primária, o sistema compara diariamente o **fechamento bruto** de cada ativo com uma **fonte secundária** independente (quando disponível gratuitamente). Divergência acima da tolerância marca o candle como suspeito (quarentena, RN-005).
- Tolerância padrão: 0,5% (ações); cripto, por faixa de liquidez (RN-045): 1,0% (A), 2,0% (B), 3,0% (C), pois exchanges e agregadores têm preços diferentes e moedas menores divergem mais.
- Para cripto, a fonte secundária padrão é o preço do agregador de capitalização (RN-042), comparado no mesmo instante de corte (00:00 UTC).
- Para o histórico (backfill), a reconciliação gera relatório de divergências, sem bloquear automaticamente.
**Critérios de aceite:**
- Dado o fechamento de PETR4 de 30,00 na primária e 30,40 na secundária (1,3%), quando a reconciliação roda, então o candle vai para quarentena com motivo "divergência entre fontes".
- Dado que a fonte secundária está indisponível, quando a reconciliação roda, então o candle segue as demais validações e o relatório registra "não reconciliado".
**Riscos / observações:** fonte secundária gratuita pode ter a mesma origem da primária (falsa independência); registrar a origem de cada uma.
**Status:** rascunho

### RN-008 — Fonte de referência e par de cotação de cripto
**Descrição:** Todas as criptomoedas usam **uma única exchange de referência** para preço (modelo, sinal e apuração), sempre no par **<moeda>/USDT**. Preços de outras exchanges não são misturados na mesma série. Moeda do universo sem par /USDT na exchange de referência não recebe sinal (RN-042). Trocar a exchange de referência é mudança de configuração registrada e exige novo backtest da versão do modelo.
**Critérios de aceite:**
- Dado qualquer moeda do universo cripto, quando consultado o metadado, então informa exatamente uma fonte de preço de referência e o símbolo do par nela.
- Dado que a exchange de referência é alterada, quando um modelo aprovado de cripto existe, então o modelo é marcado como "exige revalidação" e não emite sinais oficiais até nova aprovação (RN-020).
**Riscos / observações:** corretoras brasileiras podem preferir cotação em BRL (Q-05). Indisponibilidade da exchange interrompe todos os sinais de cripto. A exchange de referência deve ter muitos pares /USDT e **histórico de pares já deslistados** (necessário contra viés de sobrevivência, RN-040) — critério de escolha a registrar em ADR (Q-17).
**Status:** rascunho

---

## Requisitos funcionais

### RF-001 — Configurar universo de ativos
**Descrição:** Manter cadastro dos ativos (id interno, classe, ticker com vigência, mercado, moeda de cotação, fonte primária, fonte secundária, ativo/inativo). Ações: arquivo de configuração versionado junto com o código. Cripto: cadastro gerado pelo processo de universo (RF-050 a RF-052); o arquivo de configuração guarda apenas os **parâmetros** do universo cripto (tamanho N = 100, frequência de rebalanceamento, exclusões, limites de liquidez e histórico, exchange de referência, agregador).
**Regras de negócio relacionadas:** RN-001, RN-008, RN-009, RN-040
**Critérios de aceite:**
- Dado o arquivo de configuração, quando carregado, então é validado contra um schema (campos obrigatórios, ids únicos, fonte existente no catálogo) e a execução falha se inválido.
- Dado uma execução de job, quando registrada, então guarda a versão (hash) da configuração de universo usada.
**Fora de escopo:** universo customizado por cliente; tela de edição.
**Status:** rascunho

### RF-002 — Ingestão diária D1 de ações
**Descrição:** Job agendado após o fechamento do pregão (padrão: 18:30 horário de Brasília) que coleta OHLCV bruto do dia para o universo, idempotente. Como o ambiente é o notebook do fundador (RN-047), o job também roda ao ligar/retomar o computador e tenta novamente até a janela de geração de ações se encerrar; depois disso, a coleta de preços continua permitida (backfill), mas sem gerar sinal retroativo (RN-048).
**Regras de negócio relacionadas:** RN-002, RN-004, RN-005, RN-006, RN-007
**Critérios de aceite:**
- Dado um dia de pregão, quando o job roda, então grava um candle por ação com `available_at` e fonte.
- Dado que o job roda duas vezes no mesmo dia, quando termina, então não há candles duplicados.
- Dado falha da fonte, quando esgotadas as tentativas, então o sistema registra lacuna e dispara alerta (RF-009).
**Status:** rascunho

### RF-003 — Ingestão diária D1 de cripto
**Descrição:** Job agendado após 00:00 UTC (padrão: 00:05 UTC = 21:05 BRT, com novas tentativas e execução ao ligar o computador dentro da janela da RN-047) que coleta o candle D1 do dia UTC anterior para: (a) todas as moedas do universo vigente com par na exchange de referência; (b) moedas fora do universo com sinal ainda aberto; (c) moedas de referência para baselines (BTC). Também coleta, no mesmo instante, o snapshot do agregador (capitalização, volume, preço) usado na reconciliação e no universo. Idempotente e respeitando limites de requisição (RNF-016).
**Regras de negócio relacionadas:** RN-002, RN-005, RN-006, RN-008, RN-040, RN-042, RN-047
**Critérios de aceite:**
- Dado o dia UTC encerrado, quando o job roda, então grava um candle fechado por par (nunca um candle em formação).
- Dado reexecução, quando termina, então não há duplicidade.
- Dado uma moeda que saiu do universo com sinal aberto, quando o job roda, então seu candle continua sendo coletado até a apuração do último sinal.
**Status:** rascunho

### RF-004 — Carga histórica (backfill)
**Descrição:** Carga inicial de histórico: ações desde 2010-01-01 (ou desde a listagem, se posterior); cripto: candles de **todas as moedas que pertenceram ao universo em qualquer data histórica** (RN-040), inclusive pares já deslistados na exchange de referência, desde o início disponível. Mesmas validações da ingestão diária.
**Regras de negócio relacionadas:** RN-003, RN-005, RN-006, RN-040
**Critérios de aceite:**
- Dado o backfill concluído, quando gerado o relatório de cobertura, então informa por ativo: primeira e última data, nº de candles, nº de lacunas e nº em quarentena.
- Dado o backfill, quando registrados os candles, então `available_at` é preenchido com a convenção documentada (data do candle + fechamento + margem) e marcado como "aproximado".
- Dado uma moeda que pertenceu ao universo histórico e cujo par foi deslistado, quando o backfill termina, então seus candles até a deslistagem estão carregados ou a ausência está registrada como lacuna de sobrevivência no relatório.
**Status:** rascunho

### RF-005 — Ingerir eventos corporativos e gerar série ajustada
**Descrição:** Coletar proventos (dividendos, JCP), desdobramentos, grupamentos e bonificações das ações do universo; gerar a série ajustada a partir da bruta.
**Regras de negócio relacionadas:** RN-003, RN-006
**Critérios de aceite:**
- Dado um evento novo, quando ingerido, então a série ajustada é recalculada e versionada, e a série bruta permanece intacta.
- Dado um conjunto de eventos conhecidos de teste (ao menos um desdobramento, um grupamento e um dividendo), quando a série ajustada é gerada, então confere com valores calculados manualmente (tolerância 0,01%).
**Status:** rascunho

### RF-006 — Validação de qualidade e fila de quarentena
**Descrição:** Aplicar as validações da RN-005 e RN-009, manter fila de quarentena e permitir ao operador interno (via CLI) aprovar, corrigir (nova versão) ou descartar candles, com justificativa obrigatória.
**Regras de negócio relacionadas:** RN-005, RN-006, RN-009
**Critérios de aceite:**
- Dado um candle em quarentena, quando o operador aprova com justificativa, então ele passa a valer e a decisão fica registrada (quem, quando, motivo) no log de decisões de dados.
- Dado uma tentativa de aprovar sem justificativa, quando executada, então é rejeitada.
- Dado uma correção manual, quando salva, então a versão original continua armazenada.
**Status:** rascunho

### RF-007 — Calendário de pregão B3
**Descrição:** Manter calendário de pregões (carga anual + atualizações), usado por ingestão, sinais, validade e apuração.
**Regras de negócio relacionadas:** RN-004
**Critérios de aceite:**
- Dado o calendário do ano corrente, quando consultado um feriado nacional, então o dia aparece como sem pregão.
- Dado que o calendário do ano seguinte não está carregado até 1º de dezembro, quando a verificação diária roda, então dispara alerta.
**Status:** rascunho

### RF-008 — Versionamento e reprocessamento de dados
**Descrição:** Toda alteração de dado (correção, evento novo, recálculo de série ajustada) gera nova versão; é possível consultar o estado dos dados "como conhecido em" uma data.
**Regras de negócio relacionadas:** RN-006
**Critérios de aceite:**
- Dado uma consulta "as of" para a data X, quando executada, então retorna exatamente as versões com `available_at ≤ X`.
**Status:** rascunho

### RF-009 — Alertas de falha de ingestão
**Descrição:** Alertar a operação (e-mail/canal interno) quando: ingestão falhar, dados do dia não estiverem disponíveis no prazo, houver candles em quarentena ou o calendário estiver desatualizado.
**Regras de negócio relacionadas:** RN-005
**Critérios de aceite:**
- Dado que às 20:00 BRT de um dia de pregão faltam candles de ações, quando a verificação roda, então um alerta é enviado listando os ativos faltantes.
**Status:** rascunho

### RF-010 — Relatório de qualidade de dados
**Descrição:** Gerar relatório (diário e sob demanda) por ativo: cobertura (primeira/última data), % de dias com dado válido, lacunas, candles em quarentena e motivo, divergências de reconciliação, eventos corporativos aplicados, fontes e restrições de uso.
**Regras de negócio relacionadas:** RN-005, RN-007, RN-009
**Critérios de aceite:**
- Dado o comando de relatório, quando executado para um período, então produz arquivo (HTML ou Markdown) e saída resumida no terminal com os indicadores acima.
- Dado um ativo com cobertura de dias válidos abaixo de 98% no período de treino, quando o relatório é gerado, então o ativo é destacado como "inapto para treino" (usado no gate da RN-019).
**Status:** rascunho
