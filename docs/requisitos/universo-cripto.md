# Universo cripto "top 100" (ponto no tempo)

**Origem:** resposta do fundador à Q-02: acompanhar as **100 maiores criptomoedas por capitalização de mercado**.
Escopo: composição histórica do universo sem viés de sobrevivência, exclusões, fontes, elegibilidade para sinal, deslistagem e custos por liquidez.
Regras gerais de dados (D1, qualidade, ponto no tempo) estão em `dados-mercado.md`; avaliação com sinais correlacionados em `modelos-e-backtest.md` (RN-046).

> Por que isso importa: usar a lista **atual** do top 100 para testar o passado é **viés de sobrevivência**. As moedas que hoje estão no top 100 são justamente as que deram certo, e as que morreram somem da amostra. O resultado é um backtest otimista demais. Por isso o universo de cada data passada é a lista **conhecida naquela data**.

---

## Regras de negócio

### RN-040 — Universo cripto ponto no tempo e rebalanceamento
**Descrição:**
- **Composição:** as N = 100 maiores criptomoedas por capitalização de mercado, **depois** das exclusões de categoria (RN-041), conforme o agregador (RN-042).
- **Rebalanceamento mensal:** no 1º dia de cada mês, com dados "as of" 00:00 UTC desse dia. O ranking usa a **média da capitalização dos últimos 7 dias** (reduz o efeito de picos de um dia).
- **Faixa de tolerância (entrada/saída):** um membro atual permanece enquanto estiver entre as 120 maiores. Uma moeda nova só entra se estiver entre as 100 maiores. As vagas são preenchidas pelos melhores não membros até completar 100. Se mais de 100 membros atuais estiverem até a posição 120, ficam os 100 mais bem ranqueados.
- **Registro imutável por mês:** cada composição é gravada com data de vigência, id do snapshot do agregador, ranking, capitalização usada e motivo de cada entrada e saída. Nunca é sobrescrita; correções geram nova versão, com a original preservada.
- **Uso:** backtest, treino, sinais e baselines na data D usam **a composição vigente em D**. Isso inclui moedas que depois saíram do top 100, foram deslistadas ou "morreram". Nenhum processo pode filtrar o histórico pela composição atual.
- A saída do universo não apaga dados nem sinais; sinais abertos seguem até o vencimento (RN-044).
**Critérios de aceite:**
- Dado o backtest de março de 2022, quando listado o universo usado, então é a composição gravada para 2022-03, incluindo moedas que hoje não existem mais.
- Dado um membro na posição 115 no rebalanceamento, quando o universo é reconstituído, então ele permanece; dado um não membro na posição 101, então ele não entra.
- Dado que um processo de treino tenta montar o universo histórico a partir da lista atual, quando o teste de sobrevivência (RF-051) roda, então ele falha.
**Riscos / observações:** o histórico gratuito de capitalização é limitado. O plano gratuito (Demo) da API da CoinGecko restringe dados históricos aos últimos 365 dias. Reconstruir anos de composição exige plano pago, outra fonte ou uma aproximação (Q-18).
**Status:** rascunho

### RN-041 — Exclusões e base de contagem do "top 100"
**Descrição:** São **excluídos** do universo os ativos cujo preço espelha outro ativo ou que não têm risco de preço próprio:
1. **stablecoins** de qualquer tipo: lastreadas em moeda fiduciária, em cripto, algorítmicas ou atreladas a commodities (ex.: tokens de ouro);
2. **tokens wrapped/bridged**, que representam outro ativo em outra rede (ex.: versões "wrapped" de BTC ou ETH);
3. **tokens de staking líquido, restaking e recibos de depósito/rendimento**, que representam outro ativo mais rendimento;
4. **ativos tokenizados do mundo real** que espelham títulos, ações ou fundos;
5. **duplicatas** do mesmo ativo em redes diferentes.

Tokens de exchange, memecoins e tokens de governança **não** são excluídos por categoria; só caem por liquidez (RN-043).

**Base de contagem (padrão proposto):** os 100 são contados **depois** das exclusões de categoria e **antes** dos filtros de negociabilidade (par na exchange de referência, liquidez, histórico). Assim:
- o **universo de acompanhamento** sempre tem 100 moedas economicamente distintas e não depende da exchange escolhida;
- o **subconjunto elegível para sinal** (RN-043) é menor. O tamanho dele é medido e exibido diariamente ("72 de 100 elegíveis"), o que mostra a cobertura real.

A classificação vem das categorias do agregador **mais** um catálogo interno revisado (RF-052). Moeda candidata ainda sem classificação revisada **não entra** até ser classificada (padrão conservador), e isso gera alerta.
**Critérios de aceite:**
- Dado que USDT está na posição 3 do agregador, quando o universo é montado, então USDT é excluído e a moeda da posição 101 bruta pode ocupar a vaga.
- Dado um token de staking líquido de ETH, quando classificado, então é excluído com motivo "espelha outro ativo".
- Dado o universo vigente, quando consultado, então mostra 100 membros e, separadamente, quantos estão elegíveis para sinal na data.
**Riscos / observações:** a classificação tem zona cinzenta (ex.: tokens algorítmicos que perderam a paridade). As decisões ficam registradas com justificativa, e a mudança de classificação vale só dali para a frente (ponto no tempo).
**Status:** rascunho

### RN-042 — Fonte de capitalização x fonte de preço
**Descrição:**
- **Capitalização, ranking e categorias:** vêm de **um agregador** (ex.: CoinGecko ou CoinMarketCap; escolha em ADR, Q-18), com snapshot diário às 00:00 UTC guardado ponto no tempo.
- **Preço, volume e execução simulada:** vêm **somente da exchange de referência** (RN-008), no par /USDT. O volume do agregador não é usado para elegibilidade, porque soma exchanges de qualidade variável e volumes artificiais.
- **Mapeamento** entre o id do agregador e o símbolo na exchange: tabela explícita e versionada. Um mapeamento novo só é aceito se o preço da exchange e o do agregador divergirem menos de 5% no momento do cadastro, porque símbolos iguais podem ser moedas diferentes. Mudança de símbolo (rebranding, migração de token) é tratada como evento, com vigência.
- **Moeda do universo sem par /USDT ativo na exchange de referência:** continua no universo de acompanhamento com status "sem par na referência". **Não recebe sinal** e não entra nos baselines investíveis. No MVP não se usa outra exchange como alternativa, para não misturar fontes de preço.
- **Preço do agregador:** usado só como fonte secundária na reconciliação (RN-009).
**Critérios de aceite:**
- Dado um símbolo da exchange cujo preço diverge 40% do agregador para o id pretendido, quando se tenta mapear, então o mapeamento é recusado e gera alerta.
- Dado uma moeda do top 100 sem par /USDT na referência, quando a geração de sinais roda, então ela aparece como "sem par na referência" e não há sinal.
**Riscos / observações:** termos de uso do agregador (uso comercial, atribuição) devem ser registrados no catálogo de fontes (RN-007).
**Status:** rascunho

### RN-043 — Elegibilidade diária para emitir sinal
**Descrição:** Uma moeda recebe sinal na data T somente se, com dados conhecidos em T, cumprir **todos** os critérios abaixo:
1. é membro do universo vigente (RN-040);
2. tem par /USDT com status "negociando" na exchange de referência;
3. tem **histórico mínimo de 365 candles D1 válidos** na referência e nenhuma lacuna maior que 3 dias nos últimos 90;
4. tem **volume diário mediano dos últimos 30 dias ≥ US$ 5 milhões** na referência;
5. **spread** (somente no forward test): bid-ask relativo capturado na geração ≤ 0,30% (RF-054). No backtest não há histórico de livro de ofertas; o spread é representado pela faixa de liquidez (RN-045). Essa diferença fica registrada nos relatórios;
6. o candle de T é válido (não está em quarentena).

A moeda inelegível recebe registro de **não emissão do tipo "inelegível"** com o motivo. Esse tipo não conta como falha operacional nem afeta a pontualidade (RNF-001).
O **treino** usa a mesma regra de elegibilidade ponto no tempo, para que a distribuição de treino corresponda à de uso.
**Critérios de aceite:**
- Dado uma moeda listada há 200 dias, quando a geração roda, então registra "inelegível: histórico insuficiente".
- Dado volume mediano de US$ 3 milhões, quando a geração roda, então registra "inelegível: liquidez".
- Dado spread capturado de 0,8%, quando a geração roda, então registra "inelegível: spread".
**Status:** rascunho

### RN-044 — Saída do universo, deslistagem e morte com sinal aberto
**Descrição:**
- **Saída do top 100 no rebalanceamento:** não gera novos sinais. Os **sinais abertos seguem até o vencimento** normalmente e os candles continuam sendo coletados.
- **Deslistagem do par na exchange de referência antes de T+h:** o sinal é **encerrado no último fechamento disponível antes da remoção**, com status "encerrado por deslistagem".
  - retorno de referência = último fechamento / preço de entrada − 1;
  - retorno executável e carteira simulada aplicam uma **penalidade adicional de saída de 5%** (parâmetro), porque na prática a liquidez desaparece perto da deslistagem.
- **Deslistagem antes da entrada** (sem preço depois da publicação): operação "não apurável: deslistado antes da entrada". A fatia fica em caixa, e a ocorrência é contada e exibida à parte.
- **"Morte" com par ainda listado** (preço desabando, volume quase zero): apuração normal, sem tratamento especial. A perda é real e fica registrada.
- A detecção de deslistagem usa o status do par na API da exchange (RF-055). A deslistagem **anunciada** torna a moeda inelegível a partir da data do anúncio.
- **Backtest:** mesmas regras. Os dados de pares deslistados precisam existir (RF-004). A falta deles é **lacuna de sobrevivência**, medida e limitada pelo critério G1 (RN-019).
**Critérios de aceite:**
- Dado um sinal ALTA com entrada a 1,00 e par removido em T+3 com último fechamento 0,70, quando apurado, então retorno de referência = −30%, executável ≈ −35% (com penalidade e custos), status "encerrado por deslistagem" e resultado "erro".
- Dado um sinal BAIXA na mesma situação, quando apurado, então resultado = "acerto", e a carteira (long/flat) não tinha exposição.
- Dado uma moeda que sai do top 100 com 3 sinais abertos, quando chega o rebalanceamento, então os 3 sinais são apurados no vencimento normal.
**Status:** rascunho

### RN-045 — Faixas de liquidez e custos diferenciados
**Descrição:** A faixa de liquidez de cada moeda é recalculada diariamente pelo volume mediano de 30 dias na referência (ponto no tempo):

| Faixa | Volume mediano 30d | Taxa (por lado) | Slippage (por lado) | Atraso de publicação (entrada) | Variação suspeita (RN-005) | Tolerância de reconciliação (RN-009) |
|-------|--------------------|-----------------|---------------------|--------------------------------|----------------------------|--------------------------------------|
| A | ≥ US$ 200 mi | 0,10% | 0,05% | 0,10% | > 30% | 1,0% |
| B | US$ 20 mi a < 200 mi | 0,10% | 0,15% | 0,20% | > 50% | 2,0% |
| C | US$ 5 mi a < 20 mi | 0,10% | 0,40% | 0,30% | > 80% | 3,0% |
| — | < US$ 5 mi | inelegível | — | — | — | — |

- No forward test, quando há spread capturado (RF-054), o slippage aplicado é o **maior** entre o da tabela e metade do spread observado.
- Para relatórios, há também **faixas de capitalização** pelo ranking: 1–10, 11–30 e 31–100. Elas não alteram custos, mas são recortes obrigatórios de desempenho (RN-046).
- Os valores são premissas a calibrar (Q-19).
**Critérios de aceite:**
- Dado uma operação de ida e volta de US$ 1.000 em moeda da faixa C, quando calculados os custos no backtest, então o total é US$ 1.000 × (0,10% + 0,40%) × 2 + 0,30% de atraso na entrada = US$ 13,00.
- Dado uma moeda que passa da faixa A para a B, quando calculados os custos do dia seguinte, então usa os parâmetros da faixa B.
**Status:** rascunho

---

## Requisitos funcionais

### RF-050 — Reconstituição mensal do universo cripto
**Descrição:** Job que, no 1º dia de cada mês, monta a composição conforme RN-040 e RN-041 usando o snapshot "as of" 00:00 UTC e grava a composição imutável. Se o notebook estiver desligado no dia 1, o job roda na primeira oportunidade **usando os dados históricos do agregador com corte em 00:00 UTC do dia 1**, nunca dados posteriores. A composição vale a partir do dia 1; sinais de dias perdidos não são recuperados (RN-048).
**Regras de negócio relacionadas:** RN-040, RN-041, RN-042, RN-048
**Critérios de aceite:**
- Dado que o job roda em 3 de maio, quando monta a composição de maio, então usa apenas dados com timestamp ≤ 2026-05-01T00:00Z e registra o horário real de execução.
- Dado a composição gravada, quando se tenta alterá-la, então a operação é recusada; correções geram nova versão com justificativa.
**Status:** rascunho

### RF-051 — Reconstrução da composição histórica e teste de sobrevivência
**Descrição:** Reconstruir as composições mensais desde o início do período de backtest, com as mesmas regras, registrando a fonte e se o ranking é exato (capitalização histórica real) ou **aproximado** (Q-18). Teste automatizado de sobrevivência: o conjunto de moedas usadas em qualquer data passada não pode ser subconjunto restrito ao universo atual; e moedas mortas ou deslistadas devem constar onde foram membros.
**Regras de negócio relacionadas:** RN-040, RN-044
**Critérios de aceite:**
- Dado o histórico reconstruído, quando gerado o relatório, então lista, por mês: membros, entradas, saídas, moedas sem dados de preço e o % de membros-mês com preço disponível (cobertura de sobrevivência).
- Dado um conjunto de teste com uma moeda deslistada em 2022, quando a composição de 2021 é reconstruída, então ela está presente.
**Status:** rascunho

### RF-052 — Catálogo de classificação e mapeamento
**Descrição:** Manter (via CLI) o catálogo de classificação dos tokens (categoria, excluído sim/não, motivo, vigência) e a tabela de mapeamento agregador ↔ símbolo da exchange (RN-042). O catálogo é revisado antes de cada rebalanceamento: candidatos não classificados geram alerta e ficam fora até a classificação.
**Regras de negócio relacionadas:** RN-041, RN-042
**Critérios de aceite:**
- Dado uma moeda nova entre as 100 maiores sem classificação, quando o rebalanceamento roda, então ela fica fora, um alerta é criado e o relatório indica a vaga preenchida pelo próximo candidato.
- Dado uma mudança de classificação, quando salva, então tem data de vigência e não altera composições passadas.
**Status:** rascunho

### RF-053 — Avaliação e registro diário de elegibilidade
**Descrição:** Antes da geração de sinais de cripto, calcular para cada membro a elegibilidade (RN-043) e a faixa de liquidez (RN-045), gravando o resultado e o motivo por moeda e data.
**Regras de negócio relacionadas:** RN-043, RN-045
**Critérios de aceite:**
- Dado o dia T, quando a avaliação termina, então cada um dos 100 membros tem status elegível/inelegível, motivo, faixa de liquidez e faixa de capitalização gravados.
**Status:** rascunho

### RF-054 — Captura de spread e preço de publicação
**Descrição:** No momento da gravação de cada sinal de cripto, capturar da exchange de referência o melhor bid/ask e o último preço. Gravar o **preço de publicação** junto ao sinal (RN-025) e o spread para a elegibilidade e os custos.
**Regras de negócio relacionadas:** RN-029, RN-043, RN-045
**Critérios de aceite:**
- Dado um sinal de cripto gravado, quando consultado, então contém `publication_price`, bid, ask e o timestamp da captura, com diferença ≤ 60 s em relação a `created_at`.
- Dado falha na captura, quando a geração roda, então a moeda recebe não emissão "sem cotação na publicação" (não há sinal sem preço de publicação).
**Status:** rascunho

### RF-055 — Detecção de deslistagem
**Descrição:** Verificar diariamente o status dos pares na exchange de referência (e anúncios disponíveis via API), registrar eventos de suspensão ou deslistagem com data e aplicar a RN-044 aos sinais abertos.
**Regras de negócio relacionadas:** RN-044
**Critérios de aceite:**
- Dado um par cujo status muda para "não negociando", quando a verificação roda, então um evento é registrado, a moeda fica inelegível e os sinais abertos são encerrados conforme RN-044 assim que confirmado o último preço.
**Status:** rascunho
