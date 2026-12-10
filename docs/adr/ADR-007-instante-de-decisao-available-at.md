# ADR-007 — Instante de decisão e `available_at` no backtest

**Status:** proposto (para decisão do consultor de negócio e do PO antes da US-013 e da US-018)
**Data:** 2026-12-10
**Origem:** achado 4 (importante) do parecer `docs/reviews/2026-12-10-M1A.md`
**Relacionados:** RN-006, RN-047, RF-003, ADR-006 (convenção de `available_at`), US-009, US-013, US-018, US-020

> Este ADR **não muda nada no código**. Ele registra o problema e as opções. A convenção do
> ADR-006 continua valendo até haver decisão.

## Contexto

A camada ponto no tempo (US-008) responde "o que se sabia em X" usando `available_at`. Nas
coletas feitas depois do dia (carga histórica, reprocessamentos), o ADR-006 usa uma convenção
**aproximada**:

- ações (pregão B3): 00:00 de Brasília do dia seguinte ao pregão;
- cripto (dia UTC): 00:05 UTC do dia seguinte.

Essa convenção é **conservadora**: nunca torna um dado visível antes de ele existir. Por isso,
hoje, ela não causa *look-ahead*.

O problema aparece quando o backtest (M2) escolher o **instante de decisão** de cada dia:

- Pela visão do MVP e pela RN-047, a ingestão diária de ações começa por volta de 18:30 de Brasília
  e o sinal de D é gerado na noite de D. A publicação do COTAHIST observada no ADR-006 foi
  perto de 21:00 de Brasília.
- Se o backtest decidir, por exemplo, às 21:40 de D, a consulta `valid_as_of(21:40 de D)`
  **não** devolve o candle de D em todo o histórico aproximado, porque ele só fica disponível
  às 00:00 de D+1.
- Na operação ao vivo, o candle de D foi coletado no mesmo dia, com `available_at` real
  (por exemplo 21:10), e **é** usado.

O resultado é uma diferença sistemática de um pregão entre o backtest e o forward test. A
"correção" mais provável, feita por quem estiver no M2 sob pressão, é ignorar `available_at` ou
filtrar por `session_date`. Isso abre *look-ahead* de verdade, incluindo as correções que o
achado 1 acabou de proteger.

Para cripto há o mesmo risco, menor: o instante de decisão padrão (00:05 UTC, RF-003) coincide
com a convenção.

## Pergunta a decidir

1. Qual é o **instante de decisão** por classe de ativo, usado igualmente no backtest e na
   operação? (Ações: um horário fixo de Brasília em D? Cripto: 00:05 UTC de D+1?)
2. Como a convenção de `available_at` aproximado se relaciona com esse instante, sem nunca
   tornar visível um dado antes da publicação real?

## Opções

### A. Manter a convenção do ADR-006 e decidir em D+1 (ações: 00:00 de Brasília de D+1)

- O sinal de D usa o candle de D e é registrado na madrugada de D+1, antes da abertura.
- Prós: nenhuma mudança na camada de dados; continua conservador.
- Contras: o sinal sai depois do que a visão do MVP descreve ("noite de D"). Não mexe no
  instante real de publicação ao cliente, que continua antes do pregão de D+1. Precisa
  confirmar com o negócio se isso muda algo para o usuário.

### B. Instante de decisão em D (ex.: 21:40 de Brasília) e convenção aproximada alinhada a ele

- Exemplo: `available_at` aproximado = **publicação observada da fonte + margem**, sempre
  ≤ instante de decisão e nunca antes da publicação real. Para o COTAHIST: 21:30 de Brasília
  de D, se a série histórica de publicações confirmar que a B3 publica até 21:00.
- Prós: backtest e operação usam o mesmo instante; o candle de D entra no sinal de D.
- Contras: exige medir a publicação real (os horários variam; feriados e atrasos da B3). Se
  a B3 atrasar num dia, o histórico aproximado afirmaria disponibilidade que não houve.
  Precisa de regra para esses dias (por exemplo: dia sem coleta real até o instante de
  decisão = sem sinal, RN de não emissão).

### C. Instante de decisão em D, mas só com dados coletados de fato (sem convenção para o passado)

- O histórico aproximado serve para treino. O backtest usa a mesma regra de visibilidade
  "candle de D disponível no instante de decisão de D" como **hipótese explícita**, registrada no
  relatório, e só o forward test mede a pontualidade real.
- Prós: simples e honesto sobre a hipótese.
- Contras: a hipótese fica fora da camada ponto no tempo. É preciso garantir por teste que ela
  só antecipa o candle do próprio dia D (nunca correções, versões > 1 ou dados de D+1).

## Recomendação técnica (para discussão, não decidida)

A opção B, com teste que fixe a relação "aproximado ≤ instante de decisão" e "aproximado ≥
publicação observada", deixa backtest e operação no mesmo instante, sem atalhos no M2. A
opção A é a mais segura se o negócio aceitar decidir em D+1. Em qualquer opção:

- correções (versão > 1) continuam visíveis só a partir da coleta (ADR-006, achado 1);
- o instante de decisão fica em configuração versionada e vai para o registro de cada sinal e
  de cada backtest;
- um teste anti-vazamento (US-021) falha se alguma consulta do backtest usar `session_date`
  em vez de `available_at`.

## Consequências (quando decidido)

- Ajustar `marketdata/availability.py` e o ADR-006, se a convenção mudar. Como a tabela é
  somente-inserção, mudar a convenção **não reescreve** o histórico já gravado: valores novos
  exigem uma regra de leitura documentada ou versões corretivas, a definir aqui.
- A US-013 (carga histórica) e a US-018 (snapshots) só começam depois desta decisão.
