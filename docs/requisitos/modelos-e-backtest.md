# Modelos, features, treino, backtest e critérios de aceitação

Escopo: definição do alvo, features sem look-ahead, treino e validação walk-forward, backtest realista com custos, baselines, métricas, calibração, gate de aceitação e ciclo de vida do modelo.
Versionamento e reprodutibilidade: `versionamento-e-reprodutibilidade.md`. Sinais: `sinais.md`. Desempenho real: `monitoramento-desempenho.md`.

> Estas são regras de negócio sobre **o que** precisa ser garantido. A escolha do algoritmo (regressão logística, gradient boosting etc.) é do engenheiro, registrada em ADR. Recomendação do consultor: começar por modelos simples e interpretáveis; complexidade só entra se passar no gate melhor que o modelo simples.

---

## Regras de negócio

### RN-010 — Alvo da previsão e horizonte
**Descrição:** O modelo estima, no fechamento do período T, a **probabilidade de o retorno do ativo entre o fechamento de T e o fechamento de T+h ser positivo**, calculado sobre a série ajustada (RN-003).
- Horizonte padrão do MVP: **h = 5** (5 pregões para ações; 5 dias corridos para cripto). Horizonte é parâmetro da versão do modelo; um modelo = uma classe de ativo (ações ou cripto) + um horizonte.
- Alvo binário: 1 se retorno > 0, 0 caso contrário (retorno exatamente 0 conta como 0).
**Critérios de aceite:**
- Dado o fechamento ajustado 10,00 em T e 10,20 em T+5, quando calculado o alvo, então alvo = 1.
- Dado um feriado entre T e T+5 para uma ação, quando calculado o alvo, então T+5 é o 5º pregão seguinte (RN-004).
**Riscos / observações:** um movimento previsto de +0,1% tem direção correta mas não cobre custos; por isso o gate exige resultado econômico líquido (RN-019), não só acurácia.
**Status:** rascunho

### RN-011 — Features ponto no tempo (sem look-ahead)
**Descrição:** Toda feature usada para a decisão em T obedece:
1. usa somente dados com `available_at` ≤ momento da decisão em T (RN-006); o candle de T só é usado depois de fechado e validado;
2. janelas móveis olham apenas para trás (nunca centradas ou para frente);
3. normalizações, escalonamentos, seleção de features e imputações são ajustados **apenas com dados do período de treino** da janela corrente e depois aplicados ao teste;
4. features derivadas da série ajustada devem ser **invariantes a escala** (retornos, razões, volatilidades, posições relativas). **É proibido usar o nível de preço ajustado** como feature, pois o ajuste retroativo embute informação de eventos futuros;
5. dados de outros ativos (ex.: Ibovespa, BTC como feature de ETH) seguem as mesmas regras e o mesmo calendário de disponibilidade; para ações, dado de cripto do "dia" T só pode ser usado se fechado antes do momento da decisão;
6. cada feature tem definição registrada (nome, fórmula, janela, fontes, versão).
**Critérios de aceite:**
- Dado o teste de truncamento (RF-012), quando as features de T são calculadas com dados até T e com o histórico completo, então os valores são idênticos.
- Dado uma feature que usa o preço ajustado em nível, quando a validação do catálogo de features roda, então a feature é rejeitada.
- Dado um scaler ajustado em um conjunto que inclui datas de teste, quando o pipeline roda, então falha com erro de vazamento.
**Status:** rascunho

### RN-012 — Separação temporal: walk-forward com purge e holdout final
**Descrição:**
- **Proibida** qualquer divisão aleatória (shuffle) entre treino e teste, inclusive validação cruzada k-fold comum.
- Esquema **walk-forward com janela expansiva**: treino mínimo de 5 anos (ações) e 3 anos (cripto); re-treino a cada 63 pregões (ações) ou 90 dias (cripto); cada bloco de teste usa o modelo treinado só com dados anteriores.
- **Purge/embargo:** entre o fim do treino e o início do teste há intervalo de pelo menos **h** períodos, pois os rótulos dos últimos h exemplos do treino dependem de preços do período de teste.
- **Ajuste de hiperparâmetros e calibração** ocorrem só dentro da janela de treino (validação interna também temporal). Períodos de teste nunca são usados para escolher modelo, features ou limiares.
- **Holdout final ("cofre"):** os últimos 12 meses de dados disponíveis na data de corte ficam fora de todo o desenvolvimento. O holdout é avaliado **uma única vez** por versão candidata, ao final; o número de consultas ao holdout fica registrado. Se a versão for alterada após ver o holdout, ela vira nova versão e o fato é registrado no relatório.
**Critérios de aceite:**
- Dado um treino com último rótulo dependente do fechamento de D, quando a janela de teste é montada, então seu primeiro ponto é posterior a D.
- Dado um relatório de backtest, quando consultado, então lista cada janela (datas de treino, purge e teste) e confirma ausência de sobreposição.
- Dado que o holdout de uma versão já foi consultado, quando alguém tenta consultá-lo de novo para a mesma versão, então o sistema bloqueia ou exige justificativa registrada e o contador aumenta.
**Status:** rascunho

### RN-013 — Registro de experimentos e controle de múltiplos testes
**Descrição:** Todo experimento de treino/backtest (inclusive os descartados) é registrado com configuração e métricas. O relatório da versão candidata informa **quantas configurações foram testadas** até chegar nela. Quanto mais tentativas, maior o risco de resultado bom por acaso (overfitting de backtest); esse número é considerado na decisão de aprovação.
**Critérios de aceite:**
- Dado uma versão candidata, quando o relatório é gerado, então mostra o número de experimentos do mesmo "projeto de modelo" e a distribuição dos Sharpes obtidos.
**Riscos / observações:** métricas mais robustas a múltiplos testes (ex.: Sharpe deflacionado) podem ser adicionadas depois; no MVP, registro e transparência.
**Status:** rascunho

### RN-014 — Execução simulada e custos obrigatórios
**Descrição:** Todo backtest simula execução realista:
- **Momento:** sinal calculado após o fechamento de T; **entrada no preço de abertura de T+1**; saída no **fechamento de T+h**. Nunca se executa no próprio fechamento usado para calcular o sinal.
- Se não houver negociação em T+1 (ativo sem pregão/suspenso), a operação é descartada e contabilizada.
- **Cripto:** o fechamento de T (00:00 UTC) coincide com a abertura de T+1, mas o sinal só fica pronto depois da ingestão e da geração (janela até 03:00 UTC, RN-047). Por isso o backtest de cripto aplica um **slippage adicional de atraso**, por faixa de liquidez (RN-045), sobre a abertura de T+1. No forward test, a entrada é o **preço observado na publicação** (RN-029).
- **Custos por lado (parâmetros, valores padrão):**

| Item | Ações B3 | Cripto |
|------|----------|--------|
| Corretagem | R$ 0,00 (parâmetro) | — |
| Emolumentos + liquidação B3 | 0,03% (a validar com tabela vigente da B3) | — |
| Taxa da exchange | — | 0,10% |
| Spread + slippage | 0,05% | por faixa de liquidez: 0,05% (A), 0,15% (B), 0,40% (C) — RN-045 |
| Atraso de publicação (só entrada) | — | 0,10% (A), 0,20% (B), 0,30% (C) — RN-045 |

- **Deslistagem durante o sinal (cripto):** saída no último fechamento disponível com penalidade adicional (RN-044).

- **Impostos:** métricas são reportadas **antes** e **depois** de uma estimativa de IR. Padrão para ações (operações comuns): 15% sobre ganho líquido mensal, sem aplicar isenção de vendas até R$ 20 mil (conservador). Cripto: alíquota parametrizável, **a validar com contador** (regras tributárias de cripto vêm mudando).
- **Teste de sensibilidade:** todo backtest também roda com custos dobrados.
**Critérios de aceite:**
- Dado um sinal de ALTA em T, quando o backtest simula a operação, então o preço de entrada é a abertura de T+1 acrescida de slippage, e não o fechamento de T.
- Dado uma operação de ida e volta em ação de R$ 10.000, quando calculados custos com os parâmetros padrão, então o custo total é R$ 16,00 (0,08% × 2).
- Dado um relatório de backtest, quando gerado, então contém métricas brutas, líquidas de custos, líquidas de custos e IR estimado, e com custos dobrados.
**Riscos / observações:** valores de custos e impostos são premissas a confirmar (Q-07). Ações líquidas do universo justificam slippage baixo; ao expandir o universo, recalibrar.
**Status:** rascunho

### RN-015 — Estratégia de avaliação econômica
**Descrição:** Para medir valor econômico dos sinais, o backtest usa uma estratégia padrão, simples e fixa:
- **Comprado ou fora (long/flat)**: ALTA → comprado; BAIXA e NEUTRO → fora (caixa). Não há venda a descoberto na estratégia principal. Uma variante comprado/vendido (long/short) é reportada como informativa.
- **Tranches sobrepostas:** como há um sinal por dia com horizonte h, o capital de cada ativo é dividido em h fatias; cada sinal diário controla 1/h do capital do ativo por h períodos.
- **Peso igual entre ativos** da classe; sem alavancagem. Em cripto, o peso igual é entre as moedas **elegíveis na data** (RN-043), recalculado diariamente: novas fatias usam o número de elegíveis do dia, e fatias já abertas não são rebalanceadas.
- **Caixa** rende a taxa livre de risco: CDI diário para ações (série pública do Banco Central); 0 para pares em USDT.
**Critérios de aceite:**
- Dado h = 5 e um ativo com sinais ALTA, ALTA, NEUTRO, ALTA, BAIXA nos últimos 5 dias, quando calculada a exposição do ativo, então ela é 3/5 do capital alocado ao ativo.
- Dado a estratégia principal, quando há sinal de BAIXA, então a exposição daquela fatia é zero (não negativa).
**Status:** rascunho

### RN-016 — Baselines obrigatórios
**Descrição:** Todo relatório de backtest compara o modelo, **no mesmo período, universo, regra de execução e custos**, com:
1. **Comprar e manter (buy & hold)** peso igual da classe de ativo;
2. **Média móvel:** comprado quando o fechamento de T está acima da média móvel simples de 50 períodos; fora caso contrário (mesmas tranches e custos);
3. **Classe majoritária / taxa base** para acurácia e calibração: prever sempre a direção mais frequente no treino, com probabilidade igual à frequência observada de alta no treino.
4. **Somente cripto — buy & hold de BTC** (BTC/USDT na exchange de referência, mesmos custos).
5. **Somente cripto — cesta do top 100:** comprar e manter, com **peso igual**, as moedas elegíveis do universo ponto no tempo, rebalanceada mensalmente com os custos da RN-045. Uma variante **ponderada por capitalização** é reportada como informativa.

No caso de cripto, o item 1 (buy & hold de peso igual da classe) é a própria cesta do item 5.
**Critérios de aceite:**
- Dado um relatório de backtest, quando gerado, então traz as métricas da RN-017 para o modelo e para todos os baselines aplicáveis à classe, lado a lado.
- Dado o baseline da cesta top 100 em 2022, quando calculado, então inclui as moedas que eram membros naquela data, inclusive as que depois foram deslistadas.
- Dado o baseline de média móvel, quando calculado, então usa a mesma regra de execução (abertura de T+1) e os mesmos custos do modelo.
**Status:** rascunho

### RN-017 — Métricas obrigatórias
**Descrição:** Calculadas por classe de ativo, por ativo e por janela walk-forward:
- **Previsão:** acurácia direcional (só sinais não neutros), taxa base do período, cobertura (% de sinais não neutros), Brier score, Brier skill score vs. taxa base, log loss, ECE (RN-018).
- **Econômicas (estratégia RN-015):** retorno acumulado e anualizado, volatilidade anualizada, **Sharpe** anualizado (252 períodos ações; 365 cripto; excesso sobre taxa livre de risco), **drawdown máximo** e duração, taxa de acerto das operações, ganho médio / perda média, número de operações e giro (turnover), custos totais pagos.
- **Significância e dependência:** conforme RN-046 (sinais do mesmo dia são correlacionados; a unidade estatística é a data, não o sinal).
- **Transversais (cross-section):** IC médio (RN-046), acurácia e Sharpe por faixa de capitalização e de liquidez (cripto), alfa e beta em relação ao BTC (cripto) e ao Ibovespa (ações, informativo).
**Critérios de aceite:**
- Dado um conjunto de teste com valores conhecidos (fixture), quando as métricas são calculadas, então coincidem com os valores de referência calculados manualmente (tolerância 1e-6).
- Dado um relatório, quando gerado, então todas as métricas acima estão presentes para modelo e baselines.
**Status:** rascunho

### RN-018 — Calibração das probabilidades
**Descrição:** A probabilidade publicada no sinal deve ser **calibrada**: entre os sinais com probabilidade ~0,60, cerca de 60% devem ter resultado de alta.
- O ajuste de calibração (ex.: Platt, isotônica) é feito somente com dados de validação dentro da janela de treino (RN-012).
- Diagnóstico obrigatório: curva de confiabilidade com 10 faixas, **ECE** (erro de calibração esperado), Brier score e nº de amostras por faixa.
- A calibração é verificada no backtest (fora da amostra) e continuamente em produção (RN-031).
**Critérios de aceite:**
- Dado o teste fora da amostra, quando calculado o ECE com 10 faixas, então o relatório mostra o valor e o gráfico de confiabilidade.
- Dado um modelo cujo calibrador foi ajustado com dados do período de teste, quando o pipeline roda, então falha com erro de vazamento.
**Status:** rascunho

### RN-019 — Critérios mínimos de aceitação do modelo (gate)
**Descrição:** Uma versão de modelo só pode ser promovida a **aprovado** (emitir sinais oficiais) se cumprir **todos** os critérios abaixo, avaliados por classe de ativo, fora da amostra, líquidos de custos (padrão):

| # | Critério | Limite padrão |
|---|----------|---------------|
| G1 | Dados aptos | ações: todos os ativos com ≥ 98% de dias válidos no período (RF-010). Cripto: ≥ 98% de dias válidos entre as moedas elegíveis **e** cobertura de sobrevivência ≥ 95% dos membros-mês com preço disponível (RF-051) |
| G2 | Teste anti-vazamento | RF-012 aprovado (e, em cripto, teste de sobrevivência do RF-051) |
| G3 | Tamanho de amostra | período fora da amostra ≥ 3 anos **e** ≥ 150 datas de decisão independentes (não sobrepostas); ações também ≥ 200 sinais direcionais não sobrepostos |
| G4 | Acurácia direcional | > taxa base, p < 0,05 (unilateral) pelo **bootstrap em blocos por data** (RN-046) |
| G5 | Calibração | Brier skill score > 0 e ECE ≤ 0,05 |
| G6 | Retorno ajustado ao risco | Sharpe líquido > 0 **e** ≥ maior Sharpe líquido entre os baselines econômicos da classe (ações: buy & hold e média móvel; cripto: cesta top 100, buy & hold de BTC e média móvel) |
| G7 | Risco | drawdown máximo ≤ drawdown máximo do buy & hold no mesmo período (cripto: da cesta top 100) |
| G8 | Estabilidade | Sharpe líquido > 0 em ≥ 60% das janelas walk-forward; nenhum ativo responde por > 50% do resultado (cripto: > 20%) |
| G9 | Robustez a custos | Sharpe líquido > 0 com custos dobrados |
| G10 | Holdout final | no holdout: acurácia ≥ taxa base e Sharpe líquido > 0 |
| G11 | Poder de ordenação | IC médio > 0 com p < 0,05 (RN-046) |
| G12 | Consistência por faixa (cripto) | nenhuma faixa de capitalização com acurácia < taxa base da faixa − 3 p.p. (faixas com ≥ 100 datas independentes) |
| G13 | Valor além do mercado (cripto) | alfa anualizado líquido da carteira em relação ao BTC > 0 (informar IC 95%) |

Além disso, a promoção exige **aprovação humana** registrada (responsável, data, justificativa), e o relatório completo anexado. Os limites são parâmetros versionados; mudá-los é decisão do fundador, registrada.
**Critérios de aceite:**
- Dado uma versão que cumpre todos os critérios exceto G10, quando a promoção é solicitada, então é recusada e o relatório indica o critério reprovado.
- Dado uma versão que cumpre todos os critérios, quando promovida sem justificativa humana, então a promoção é recusada.
- Dado uma alteração dos limites do gate, quando salva, então fica registrada com autor, data e motivo, e versões já aprovadas mantêm o registro do gate com que foram aprovadas.
**Riscos / observações:** é provável que os primeiros modelos **não** passem em G6 (superar buy & hold ajustado ao risco é difícil). Isso é uma informação valiosa, não um defeito do processo: **não afrouxar o gate para "fazer passar"** sem decisão explícita do fundador (Q-03).
**Status:** rascunho

### RN-020 — Ciclo de vida do modelo
**Descrição:** Estados e transições permitidas:
`rascunho → em_validacao → sombra → aprovado → suspenso → (aprovado | aposentado)`; qualquer estado → `aposentado`.
- Somente **aprovado** emite sinais oficiais (contam no desempenho real oficial).
- **sombra** emite sinais gravados e apurados da mesma forma, marcados como sombra (RN-021).
- No máximo **uma** versão aprovada por (classe de ativo, horizonte).
- Mudança de fonte de dados, de **parâmetros** do universo (ex.: N, exclusões, limites de liquidez) ou de definição de feature de um modelo aprovado o coloca em **suspenso / exige revalidação**. O rebalanceamento mensal do universo cripto feito pelas regras vigentes (RN-040) **não** é mudança de universo.
- Toda transição registra quem, quando e motivo.
**Critérios de aceite:**
- Dado um modelo em rascunho, quando se tenta movê-lo para aprovado, então a transição é recusada.
- Dado um novo modelo aprovado para (ações, h=5), quando promovido, então o anterior passa automaticamente a aposentado.
**Status:** rascunho

### RN-021 — Período sombra antes da aprovação
**Descrição:** Após passar no gate, a versão roda em **sombra** por pelo menos **40 pregões** (ações) ou **60 dias** (cripto), gerando sinais reais (não simulados) gravados de forma imutável. Só então pode ser aprovada, se o desempenho em sombra não contradizer o backtest: acurácia em sombra não inferior à taxa base em mais de 5 p.p. e nenhuma falha operacional não resolvida.
**Critérios de aceite:**
- Dado uma versão com 20 pregões em sombra, quando se solicita aprovação, então é recusada.
- Dado o fim do período sombra, quando gerado o relatório, então compara métricas sombra vs. backtest (RF-029).
**Riscos / observações:** 40 pregões é pouco para significância estatística; o período sombra detecta principalmente falhas operacionais e vazamentos grosseiros, não prova desempenho.
**Status:** rascunho

### RN-046 — Avaliação com sinais dependentes (correlação com o mercado)
**Descrição:** Sinais emitidos na mesma data para ativos diferentes **não são independentes**. Em cripto, a maior parte das moedas acompanha o BTC; em ações, o Ibovespa. Com ~100 moedas, contar cada sinal como uma observação independente infla artificialmente a significância. Um modelo que apenas "acerta a direção do BTC" pareceria acertar 80 vezes no mesmo dia. Regras, válidas para backtest (RN-017, RN-019) e forward test (RN-031, RN-035), em ambas as classes:
1. **A unidade estatística é a data de decisão.** Os testes de significância usam **bootstrap em blocos de datas**: reamostram datas inteiras, com todos os sinais daquela data, em blocos de comprimento ≥ h, com 10.000 reamostragens. São reportados p-valor e IC 95% de acurácia, Sharpe e IC.
2. **Datas independentes:** o tamanho de amostra é contado em datas de decisão não sobrepostas (uma a cada h períodos), não em número de sinais.
3. **IC (coeficiente de informação):** em cada data, correlação de Spearman entre `prob_up` e o retorno realizado no horizonte, entre os ativos elegíveis (mínimo de 10 ativos na data). Reportar IC médio, desvio, ICIR e p-valor, calculados sobre datas não sobrepostas. O IC mede se o modelo **ordena** bem os ativos, independentemente da direção do mercado.
4. **Desempenho neutro ao mercado (cripto):** alfa e beta da carteira simulada em relação ao BTC, com beta estimado só com dados passados (janela de 90 dias). Variante informativa long/short: comprado no quintil de maior `prob_up` e vendido no de menor.
5. **Recortes obrigatórios:**
   - faixas de capitalização 1–10, 11–30 e 31–100;
   - faixas de liquidez A, B e C;
   - regime de mercado: BTC (cripto) ou Ibovespa (ações) acima ou abaixo da média móvel de 200 dias, definida ponto no tempo.
   Isso mostra se o modelo só funciona em um tipo de mercado ou em um grupo de moedas.
6. **Taxa base condicionada:** a acurácia de cada data é comparada também com a fração de ativos que subiram **naquela data**. Isso evita confundir "o mercado inteiro subiu" com habilidade.
**Critérios de aceite:**
- Dado um conjunto sintético em que todos os ativos repetem a direção do BTC e o modelo acerta só a direção do BTC, quando avaliado, então o IC médio é ≈ 0 e a significância por bootstrap em blocos é muito menor que a de um teste binomial ingênuo sobre todos os sinais.
- Dado um relatório de backtest ou forward test, quando gerado, então traz número de datas independentes, p-valor por bootstrap em blocos, IC médio e os três recortes do item 5.
**Riscos / observações:** com dependência forte, 6 meses de forward test equivalem a cerca de 36 datas independentes com h = 5. Isso é pouco para provar significância, e foi o motivo de o critério de prontidão de cripto ter ficado mais longo (RN-035).
**Status:** rascunho

---

## Requisitos funcionais

### RF-011 — Pipeline de features ponto no tempo
**Descrição:** Calcular features a partir do catálogo de definições versionado, para uma data de decisão, usando somente dados disponíveis naquela data (consulta "as of", RF-008).
**Regras de negócio relacionadas:** RN-006, RN-011
**Critérios de aceite:**
- Dado uma data de decisão D, quando o pipeline roda, então registra a versão de dados (as-of) e a versão do catálogo de features usadas.
- Dado a mesma data, versão de dados e versão do catálogo, quando o pipeline roda duas vezes, então produz features idênticas.
**Status:** rascunho

### RF-012 — Testes automatizados anti-vazamento
**Descrição:** Suíte executada em todo treino/backtest e no CI:
1. **Truncamento:** features de T calculadas com dados cortados em T são idênticas às calculadas com histórico completo;
2. **Perturbação do futuro:** alterar aleatoriamente preços posteriores a T não altera features nem previsões de T;
3. **Datas:** verificar purge entre treino e teste e que nenhum rótulo de treino depende de preço do período de teste;
4. **Ajustes fora do treino:** scaler/calibrador/seleção ajustados apenas com índices do treino.
**Regras de negócio relacionadas:** RN-011, RN-012, RN-018
**Critérios de aceite:**
- Dado uma feature propositalmente com vazamento (ex.: retorno de T+1), quando a suíte roda, então o teste falha e identifica a feature.
- Dado um backtest cuja suíte falhou, quando se tenta gerar relatório para gate, então o relatório é marcado "inválido" (G2 reprovado).
**Status:** rascunho

### RF-013 — Treino walk-forward
**Descrição:** Treinar o modelo em janelas walk-forward conforme RN-012, com ajuste de hiperparâmetros e calibração restritos ao treino, salvando cada modelo de janela com seus metadados.
**Regras de negócio relacionadas:** RN-010, RN-012, RN-018
**Critérios de aceite:**
- Dado a configuração de treino, quando executado, então gera um modelo por janela e um modelo final treinado com todos os dados até a data de corte (excluindo o holdout até a avaliação final).
- Dado uma semente fixa, quando reexecutado com os mesmos dados e configuração, então as previsões coincidem (tolerância definida em RNF-004).
**Status:** rascunho

### RF-014 — Backtest com custos e estratégia padrão
**Descrição:** Simular a estratégia da RN-015 com execução e custos da RN-014 sobre as previsões fora da amostra, incluindo variante de custos dobrados e variante long/short informativa.
**Regras de negócio relacionadas:** RN-014, RN-015, RN-017
**Critérios de aceite:**
- Dado previsões fora da amostra, quando o backtest roda, então produz série diária de patrimônio, posições, operações e custos por ativo.
- Dado um cenário sintético de teste (preço crescente constante, sinal sempre ALTA), quando simulado, então o resultado coincide com o cálculo manual incluindo custos.
**Status:** rascunho

### RF-015 — Cálculo de baselines
**Descrição:** Calcular os baselines da RN-016 no mesmo período, universo, execução e custos do modelo avaliado.
**Regras de negócio relacionadas:** RN-016
**Critérios de aceite:**
- Dado um backtest de modelo, quando concluído, então os três baselines estão calculados e vinculados ao mesmo id de execução.
**Status:** rascunho

### RF-016 — Diagnóstico de calibração
**Descrição:** Calcular curva de confiabilidade, ECE, Brier e log loss, por classe de ativo e por ativo, para backtest e para sinais reais.
**Regras de negócio relacionadas:** RN-018
**Critérios de aceite:**
- Dado um conjunto de probabilidades e resultados de teste (fixture), quando calculado o ECE, então coincide com o valor de referência.
- Dado uma faixa com menos de 30 amostras, quando exibida, então é sinalizada como "amostra insuficiente".
**Status:** rascunho

### RF-017 — Relatório de backtest
**Descrição:** Gerar relatório (HTML ou Markdown + arquivos de dados) contendo: identificação da versão, configuração, janelas walk-forward, métricas da RN-017 para modelo e baselines, curva de patrimônio, drawdown, calibração, resultados por ativo e por janela, sensibilidade a custos, nº de experimentos (RN-013), limitações conhecidas dos dados e resultado de cada critério do gate. Todo resultado de backtest é rotulado **"SIMULADO"**.
**Regras de negócio relacionadas:** RN-013, RN-016, RN-017, RN-018, RN-019
**Critérios de aceite:**
- Dado um backtest concluído, quando o relatório é gerado, então ele é salvo de forma imutável e vinculado à versão do modelo.
- Dado o relatório, quando aberto, então cada critério aplicável (G1–G13) aparece como aprovado/reprovado com o valor medido e o limite.
**Status:** rascunho

### RF-018 — Avaliação do gate e promoção
**Descrição:** Comando que avalia automaticamente os critérios aplicáveis (G1–G13) para uma versão e, se aprovados, permite a transição de estado mediante justificativa humana.
**Regras de negócio relacionadas:** RN-019, RN-020, RN-021
**Critérios de aceite:**
- Dado uma versão com qualquer critério reprovado, quando promovida, então a operação falha e lista os critérios reprovados.
- Dado a promoção bem-sucedida, quando concluída, então o registro de transição contém versão, estado anterior/novo, responsável, data, justificativa e hash do relatório usado.
**Status:** rascunho

### RF-019 — Registro de experimentos
**Descrição:** Registrar automaticamente cada execução de treino/backtest (configuração, versão de código, versão de dados, métricas, artefatos), inclusive as descartadas.
**Regras de negócio relacionadas:** RN-013, RN-022
**Critérios de aceite:**
- Dado qualquer execução de treino ou backtest, quando termina (com sucesso ou falha), então existe registro consultável com id único.
**Status:** rascunho

### RF-020 — Gestão de estados do modelo
**Descrição:** Comandos para suspender, reativar, aposentar e consultar estado e histórico de transições de cada versão.
**Regras de negócio relacionadas:** RN-020, RN-032
**Critérios de aceite:**
- Dado um modelo aprovado, quando suspenso, então a geração de sinais seguinte não emite sinais oficiais para ele e registra "não emitido: modelo suspenso".
- Dado o histórico de uma versão, quando consultado, então lista todas as transições em ordem cronológica.
**Status:** rascunho

### RF-057 — Métricas com dependência entre sinais
**Descrição:** Biblioteca única, usada por backtest (RF-017) e forward test (RF-030), que calcula: bootstrap em blocos de datas, número de datas independentes, IC por data e agregado (média, ICIR, p-valor), alfa e beta em relação ao BTC/Ibovespa com beta ponto no tempo, variante long/short por quintis (informativa), taxa base condicionada por data e recortes por faixa de capitalização, faixa de liquidez e regime de mercado.
**Regras de negócio relacionadas:** RN-016, RN-017, RN-019, RN-031, RN-035, RN-046
**Critérios de aceite:**
- Dado o conjunto sintético da RN-046 (modelo que só acerta a direção do BTC), quando calculado, então IC médio ≈ 0 (|IC| < 0,02) e o p-valor por bootstrap em blocos é maior que o do teste binomial ingênuo.
- Dado uma semente fixa, quando o bootstrap é reexecutado, então os resultados são idênticos (RNF-004).
- Dado uma data com menos de 10 ativos elegíveis, quando calculado o IC, então essa data é excluída do IC e contada no relatório.
**Status:** rascunho
