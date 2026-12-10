# Monitoramento de desempenho real (forward test / paper trading)

Escopo: medir os sinais efetivamente emitidos contra o que aconteceu, detectar degradação e descalibração, simular carteira seguindo os sinais e definir o critério objetivo de "produto confiável para vender".

> Princípio: **backtest é hipótese; forward test é evidência.** Só sinais gravados antes de o resultado existir provam confiabilidade.

---

## Regras de negócio

### RN-031 — Métricas de forward test
**Descrição:** As métricas da RN-017 (acurácia direcional, taxa base, cobertura, Brier, ECE, retorno, Sharpe, drawdown, taxa de acerto etc.) são calculadas diariamente sobre os **sinais reais apurados** (RN-029), com estas regras:
- **Oficiais:** apenas sinais de modelo **aprovado**, gravados **dentro do prazo** (RN-027) e sem errata de exclusão.
- **Sombra** e **atrasados** são calculados em separado e nunca somados aos oficiais.
- **Preliminar x oficial:** sinais anteriores ao marco do forward test oficial (RN-050) são rotulados PRELIMINAR (notebook).
- Recortes: por classe de ativo, por ativo, por versão de modelo, por período (mês, trimestre, desde a aprovação, desde o marco oficial) e janela móvel de 60 períodos (pregões ou dias). Para cripto também por faixa de capitalização, faixa de liquidez e regime de mercado (RN-046).
- Cada métrica mostra o **tamanho da amostra em sinais e em datas independentes**. Para acurácia, Sharpe e IC: intervalo de confiança de 95% e p-valor pelo bootstrap em blocos de datas (RN-046).
- Taxa base do forward test = frequência de alta observada no próprio período (não a do treino); também é exibida a taxa base condicionada por data (RN-046).
- Métricas adicionais: IC médio, alfa/beta em relação ao BTC (cripto) e cobertura (elegíveis ÷ membros do universo).
**Critérios de aceite:**
- Dado 10 sinais oficiais apurados (7 acertos) e 3 em sombra, quando calculada a acurácia oficial, então usa só os 10 e exibe n = 10.
- Dado uma métrica com n < 30, quando exibida, então aparece marcada "amostra insuficiente".
**Status:** rascunho

### RN-032 — Detecção de degradação e descalibração
**Descrição:** Avaliado diariamente por (versão de modelo, classe de ativo), sobre sinais oficiais:

| Condição | Ação |
|----------|------|
| Acurácia na janela móvel de 60 períodos < taxa base condicionada − 5 p.p. | alerta **degradação** |
| ECE na janela móvel de 60 períodos (inclui neutros; mínimo de 200 sinais) > 0,08 | alerta **descalibração** |
| IC médio na janela móvel de 60 períodos < 0 | alerta **perda de ordenação** |
| Métrica móvel (acurácia, IC, Sharpe 90d, Brier) fora do intervalo 5%–95% observado nas janelas equivalentes do backtest | alerta **divergência do backtest** |
| Acurácia na janela móvel de 60 períodos < taxa base condicionada − 10 p.p. **e** limite superior do IC 95% (bootstrap em blocos) abaixo da taxa base | **suspensão automática** |
| Drawdown da carteira simulada (RN-034) > 1,5 × drawdown máximo do backtest | **suspensão automática** |
| Falha de integridade do registro (RF-028) | alerta crítico; geração continua, métricas marcadas "sob verificação" |

Suspensão automática interrompe sinais oficiais da versão (RN-020); reativação é manual, com justificativa. A versão suspensa continua gerando sinais em **sombra** para permitir diagnóstico.
**Critérios de aceite:**
- Dado acurácia móvel de 41% com taxa base condicionada de 52% e IC 95% com limite superior de 47%, quando a verificação roda, então o modelo é suspenso e um alerta crítico é exibido no painel.
- Dado acurácia móvel de 41% com IC 95% de 30% a 55% (amostra pequena), quando a verificação roda, então há alerta de degradação, mas não suspensão.
- Dado ECE móvel de 0,09, quando a verificação roda, então alerta "descalibração" é criado sem suspensão.
- Dado um modelo suspenso, quando reativado sem justificativa, então a operação é recusada.
**Status:** rascunho

### RN-033 — Separação entre backtest e forward test
**Descrição:** Resultados **simulados** (backtest, inclusive holdout) e **reais** (forward test) nunca são somados, concatenados numa mesma curva sem marcação, ou apresentados com o mesmo rótulo. Na interface, todo número indica sua natureza: **SIMULADO (backtest)**, **REAL (forward test)** ou **SOMBRA**. Comparações lado a lado são permitidas e incentivadas, sempre com rótulo e período.
**Critérios de aceite:**
- Dado qualquer gráfico ou tabela de desempenho, quando exibido, então apresenta rótulo de natureza e período.
- Dado um gráfico com curva de backtest e curva real, quando exibido, então as curvas têm estilos distintos e a data de início do forward test é marcada.
**Status:** rascunho

### RN-034 — Carteira simulada (paper trading)
**Descrição:** Para cada versão aprovada, o sistema mantém uma carteira simulada que segue os sinais oficiais com a estratégia da RN-015 e os custos da RN-014:
- Capital nocional inicial: 100.000 na moeda da classe (BRL para ações; USDT para cripto), a partir da data de aprovação.
- Execução com preços reais posteriores à publicação (abertura de T+1; cripto: preço observado na publicação).
- **Baselines em paralelo** desde a mesma data, com mesmo capital e custos (RN-016): ações — buy & hold e média móvel; cripto — cesta top 100 de peso igual (elegíveis, ponto no tempo), buy & hold de BTC e média móvel.
- Cripto: peso igual entre elegíveis do dia; custos por faixa de liquidez (RN-045); deslistagem conforme RN-044.
- Nenhuma intervenção manual altera posições; a carteira é determinística a partir dos sinais.
**Critérios de aceite:**
- Dado os sinais e preços de um período, quando a carteira é recalculada do zero, então o resultado coincide com o valor armazenado.
- Dado um dia com sinal não emitido para um ativo, quando a carteira é atualizada, então a fatia correspondente fica em caixa.
**Status:** rascunho

### RN-035 — Critério de prontidão para comercialização ("produto confiável para vender")
**Descrição:** Uma classe de ativo (ações ou cripto) só é considerada **pronta para venda**, do ponto de vista de previsão, quando a versão aprovada cumprir **todos** os critérios abaixo no **forward test oficial** (a partir do marco da RN-050). Valores são padrão proposto (Q-01, revisada após a decisão do top 100):

| # | Critério | Ações (padrão) | Cripto top 100 (padrão) |
|---|----------|----------------|-------------------------|
| C1 | Duração do forward test oficial da mesma versão | ≥ 6 meses | **≥ 9 meses** |
| C2 | Amostra | ≥ 250 sinais direcionais não sobrepostos **e** ≥ 25 datas independentes | ≥ 50 datas independentes (h = 5) **e** média ≥ 30 moedas elegíveis por data |
| C3 | Acurácia direcional | > taxa base condicionada, p < 0,05 (bootstrap em blocos de datas, RN-046) | idem |
| C4 | Calibração | ECE ≤ 0,05 e Brier skill score > 0 | idem, e ECE ≤ 0,08 em cada faixa de capitalização |
| C5 | Resultado econômico | Sharpe líquido > 0 **e** ≥ Sharpe líquido de buy & hold e de média móvel | Sharpe líquido > 0 **e** ≥ Sharpe líquido da cesta top 100, do buy & hold de BTC e da média móvel |
| C6 | Risco | drawdown da carteira ≤ drawdown máximo do backtest × 1,25 | idem |
| C7 | Coerência com o backtest | acurácia, IC e Sharpe dentro do intervalo 5%–95% esperado pelo backtest | idem |
| C8 | Operação | ≥ 98% dos sinais no prazo (com âncora, RN-049); 100% apurados ou com status; zero falhas de integridade não resolvidas; reprodução semanal sem divergência (RF-023) | idem |
| C9 | Estabilidade | nenhuma suspensão automática nos últimos 60 dias | idem |
| C10 | Poder de ordenação (IC) | IC médio > 0 (informativo, sem exigência de significância: só 15 ativos) | IC médio > 0 com p < 0,05 (bootstrap em blocos) |
| C11 | Valor além do mercado | — | alfa líquido em relação ao BTC > 0; nenhuma faixa de capitalização com acurácia < taxa base da faixa − 3 p.p. |

Regras adicionais:
- **Troca de versão reinicia a contagem** de C1/C2 para a nova versão (o resultado da versão anterior continua registrado, mas não prova a nova).
- Sinais do forward test **preliminar** (notebook, antes do marco) não contam (RN-050).
- O critério avalia **apenas a qualidade da previsão**; a venda depende também dos requisitos de comercialização (licença de dados, enquadramento regulatório, LGPD, controle de acesso), listados em `00-visao-mvp.md`.
**Critérios de aceite:**
- Dado uma classe com 7 meses de forward test, 260 sinais não sobrepostos e todos os demais critérios cumpridos exceto C5, quando avaliada, então o status é "não pronta" e indica C5.
- Dado uma troca de versão no mês 5, quando avaliada a nova versão, então C1 conta a partir da aprovação da nova versão.
- Dado cripto com 9 meses, 55 datas independentes e acurácia de 54% contra taxa base condicionada de 51%, mas p = 0,12 no bootstrap em blocos, quando avaliada, então C3 = não cumprido, mesmo que um teste binomial ingênuo sobre ~15.000 sinais desse p < 0,001.
**Riscos / observações:**
- Com ~100 moedas, o **número de sinais** deixa de ser problema. A **dependência entre eles**, porém, faz a amostra efetiva ser o número de datas: 9 meses ≈ 55 datas independentes com h = 5. Só um modelo com vantagem real e consistente atinge p < 0,05; é possível que cripto precise de 12 meses ou mais. **Não trocar o bootstrap em blocos por testes ingênuos para "passar"**.
- Ações (15 ativos) somam ~375 sinais não sobrepostos em 6 meses antes de descontar neutros, mas apenas ~25 datas independentes. A significância de ações também é difícil em 6 meses.
**Status:** rascunho

---

## Requisitos funcionais

### RF-029 — Relatório sombra vs. backtest
**Descrição:** Ao final do período sombra (RN-021) ou sob demanda, comparar métricas da versão em sombra com as do backtest e indicar se a aprovação é recomendada.
**Regras de negócio relacionadas:** RN-021, RN-033
**Critérios de aceite:**
- Dado o fim do período sombra, quando o relatório é gerado, então mostra lado a lado métricas SOMBRA e SIMULADO e o resultado da regra da RN-021.
**Status:** rascunho

### RF-030 — Cálculo diário das métricas de forward test
**Descrição:** Após a apuração diária (RF-026), recalcular e armazenar as métricas da RN-031 em todos os recortes, com histórico (série temporal das métricas).
**Regras de negócio relacionadas:** RN-031
**Critérios de aceite:**
- Dado o job diário, quando concluído, então as métricas do dia estão disponíveis para a interface e a série histórica de cada métrica ganha um ponto novo.
- Dado um recálculo completo a partir do registro de sinais, quando executado, então reproduz os valores armazenados.
**Status:** rascunho

### RF-031 — Carteira simulada e baselines em paralelo
**Descrição:** Atualizar diariamente a carteira simulada de cada versão aprovada (e de versões em sombra, separadamente) e as carteiras de baseline, armazenando patrimônio, posições, operações e custos.
**Regras de negócio relacionadas:** RN-014, RN-015, RN-016, RN-034
**Critérios de aceite:**
- Dado o fechamento do dia, quando o job roda, então patrimônio do modelo e dos baselines estão atualizados com a mesma data de referência.
**Status:** rascunho

### RF-032 — Central de alertas
**Descrição:** Criar, listar e encerrar alertas de: dados (RF-009), degradação/descalibração/divergência (RN-032), integridade (RF-028), reprodutibilidade (RF-023), atraso de publicação (RN-027). Cada alerta tem severidade (info, atenção, crítico), origem, data, descrição e status (aberto, reconhecido, resolvido com comentário). Alertas críticos também são enviados por e-mail ou mensagem ao fundador (canal configurável).
**Regras de negócio relacionadas:** RN-027, RN-028, RN-032
**Critérios de aceite:**
- Dado um alerta crítico novo, quando criado, então aparece no topo de todas as telas até ser reconhecido e é enviado pelo canal configurado.
- Dado um alerta resolvido, quando consultado o histórico, então mostra quem resolveu, quando e o comentário.
**Status:** rascunho

### RF-033 — Suspensão automática
**Descrição:** Aplicar automaticamente as suspensões previstas na RN-032, registrando a transição de estado com motivo "automático" e os valores que a dispararam.
**Regras de negócio relacionadas:** RN-020, RN-032
**Critérios de aceite:**
- Dado uma condição de suspensão atingida, quando a verificação roda, então a versão passa a suspensa antes da próxima geração de sinais e passa a gerar apenas sinais sombra.
**Status:** rascunho

### RF-034 — Avaliação de prontidão comercial
**Descrição:** Calcular diariamente o status de cada critério C1–C11 aplicável (RN-035), por classe de ativo, considerando só o período a partir do marco oficial (RN-050), e exibir o progresso (ex.: "C2: 31/50 datas independentes"). Inclui o comando CLI para registrar o **marco do forward test oficial** (data, ambiente de execução, versões de modelo, justificativa). O registro é imutável: só pode ser substituído por um novo marco posterior, com motivo.
**Regras de negócio relacionadas:** RN-035
**Critérios de aceite:**
- Dado o estado atual do forward test, quando a avaliação roda, então cada critério mostra valor atual, limite, situação (cumprido/não cumprido) e, para C1/C2, estimativa de data para atingir o limite no ritmo atual.
**Status:** rascunho
