# Versionamento e reprodutibilidade de modelos e dados

Objetivo: qualquer número exibido (backtest, sinal, desempenho) pode ser rastreado até a versão exata de código, dados, features e parâmetros que o produziu, e reproduzido.

---

## Regras de negócio

### RN-022 — Versão de modelo imutável
**Descrição:** Cada versão de modelo tem identificador único (ex.: `acoes-h5-v1.3.0`) e, uma vez registrada, **não muda**. Contém obrigatoriamente:
- classe de ativo, horizonte, lista de ativos;
- commit do código; versão do catálogo de features (RN-011); configuração de treino e hiperparâmetros; semente aleatória;
- id do snapshot de dados (RN-023) e data de corte;
- limiares de direção (RN-026) e parâmetros de custos usados no backtest;
- hash do artefato do modelo e do calibrador;
- id do relatório de backtest e resultado do gate (RN-019) com a versão dos limites do gate.

Qualquer alteração (inclusive retreino com dados novos, mudança de limiar ou de calibrador) gera **nova versão**, que passa novamente pelo gate. Retreino nunca altera um modelo aprovado em uso.
**Critérios de aceite:**
- Dado uma versão registrada, quando se tenta sobrescrever o artefato ou metadados, então a operação é recusada.
- Dado um sinal, quando consultado, então é possível chegar à versão do modelo e dali a todos os itens acima.
**Status:** rascunho

### RN-023 — Snapshot de dados
**Descrição:** Treinos e backtests usam um **snapshot** de dados identificado por id, data "as of" e hash do conteúdo (candles, eventos corporativos, série ajustada, CDI). O snapshot é imutável e retido enquanto houver versão de modelo, relatório ou sinal que o referencie.
**Critérios de aceite:**
- Dado um snapshot, quando seu conteúdo é recarregado, então o hash coincide com o registrado.
- Dado um snapshot referenciado por um modelo, quando se tenta apagá-lo, então a operação é recusada.
**Status:** rascunho

### RN-024 — Reprodutibilidade
**Descrição:** Reexecutar um treino ou backtest com mesma versão de código, configuração, snapshot e semente reproduz previsões e métricas dentro da tolerância da RNF-004. Dependências de software são fixadas (lockfile) e registradas na execução. Sinais diários também são reproduzíveis: dado o sinal, é possível recalcular features e probabilidade a partir dos dados "as of" do momento da emissão.
**Critérios de aceite:**
- Dado um relatório de backtest antigo, quando o comando de reprodução roda, então as métricas principais (acurácia, Brier, Sharpe, drawdown) coincidem dentro da tolerância e o resultado é registrado.
- Dado um sinal emitido, quando recalculado a partir dos dados "as of" de sua emissão, então a probabilidade coincide (tolerância RNF-004); divergência gera alerta.
**Status:** rascunho

---

## Requisitos funcionais

### RF-021 — Registro de modelos (model registry)
**Descrição:** Armazenar versões de modelo com os metadados da RN-022, estados (RN-020) e histórico de transições; consultar por id, classe, horizonte e estado.
**Regras de negócio relacionadas:** RN-020, RN-022
**Critérios de aceite:**
- Dado o registro, quando consultado o modelo aprovado de (ações, h=5), então retorna no máximo uma versão.
- Dado uma versão, quando consultada, então exibe todos os metadados obrigatórios; se algum faltar, a versão não pode sair de rascunho.
**Status:** rascunho

### RF-022 — Criação e verificação de snapshots
**Descrição:** Comando para criar snapshot "as of" uma data, calcular hash e verificar integridade de snapshots existentes.
**Regras de negócio relacionadas:** RN-006, RN-023
**Critérios de aceite:**
- Dado um snapshot alterado indevidamente, quando a verificação roda, então reporta divergência de hash.
**Status:** rascunho

### RF-023 — Reprodução de execuções e de sinais
**Descrição:** Comando que reexecuta um treino/backtest ou recalcula um sinal a partir de seus registros e compara com o resultado original. Verificação amostral automática semanal: recalcular 10 sinais aleatórios da semana.
**Regras de negócio relacionadas:** RN-024
**Critérios de aceite:**
- Dado a verificação semanal, quando algum sinal não é reproduzido dentro da tolerância, então é gerado alerta de saúde (RF-032) com o id do sinal.
**Status:** rascunho
