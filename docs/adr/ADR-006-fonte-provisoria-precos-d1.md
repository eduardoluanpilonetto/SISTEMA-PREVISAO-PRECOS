# ADR-006 — Fonte provisória de preços D1 para visualização (mini-spike US-093)

- **Status:** proposto (aguarda parecer do `revisor-codigo`)
- **Data:** 2026-12-10 (timebox: 1 dia, cumprido no mesmo dia)
- **História:** US-093 (fatia M1A)
- **Requisitos:** RN-002, RN-006, RN-007, RN-008 (sem decidir a exchange de referência), RNF-016; Q-14 (parcial), Q-17 (não decide)
- **Revisado por:** US-002 (confirma ou substitui a fonte de ações) e US-003 (exchange de referência)

## Contexto

A fatia M1A precisa mostrar preços **reais** das 15 ações do universo (RN-001) e de BTC/USDT e
ETH/USDT sem esperar os spikes completos US-002 e US-003. Exigências: OHLCV D1 **bruto**
(sem ajuste), gratuito, sem chave paga, com termos que permitam uso **interno** (RN-007).

## Decisão

### Ações B3 — fonte escolhida: B3, arquivos "Séries Históricas" (COTAHIST)

| Item | Registro |
|------|----------|
| Fonte | B3 S.A. — Cotações históricas (arquivos COTAHIST), a fonte oficial da bolsa |
| Endpoint | `https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_D{DDMMAAAA}.ZIP` (diário), `..._M{MMAAAA}.ZIP` (mensal, desde 2024 aprox.; `M012010` responde 404), `..._A{AAAA}.ZIP` (anual, desde 1986). Página: <https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/series-historicas/> |
| Leiaute | Texto de largura fixa (245 colunas, latin-1), documento oficial `SeriesHistoricas_Layout.pdf` (B3). Registro `01`; filtros usados: `CODBDI = 02` (lote padrão) e `TPMERC = 010` (mercado à vista). Preços com 2 casas implícitas; `QUATOT` = quantidade negociada; `VOLTOT` = volume financeiro (2 casas); `FATCOT` = fator de cotação |
| Bruto ou ajustado | **Bruto.** A página informa: valores "na moeda e forma de cotação da época, sem nenhum ajuste para a inflação ou proventos" |
| Termos de uso | <https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso> (lidos em 2026-12-10, por resumo de busca da página): reprodução, publicação ou distribuição dependem de autorização prévia e por escrito; **vedado uso para fins comerciais** sem autorização. FAQ de distribuidores (<https://b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/distribuidores/perguntas-frequentes/>): dados de fim de dia e históricos a partir de D-1 podem ser distribuídos sem custo, quando obtidos pelas plataformas de Market Data B3 — **a validar com jurídico** antes de qualquer uso externo (RN-007) |
| Restrições | Uso **interno** de pesquisa (permitido no MVP pela RN-007). Nada é exposto fora da equipe. Uso comercial exige licença de market data da B3 (já registrado na RN-007) |
| Disponibilidade após o fechamento | Observado: `COTAHIST_D09122026.ZIP` com `Last-Modified` 2026-12-10 00:01 UTC (= 09/12 21:01 em Brasília). O arquivo do dia corrente responde 404 até a publicação. O anual do ano corrente é atualizado diariamente (`Last-Modified` 2026-12-10 00:06 UTC) |
| Limites de requisição | Não publicados. Política adotada: 1 download por arquivo, **cache local dos arquivos brutos** em `var/cache/raw/` (RNF-016), pausa de 1 s entre downloads, até 3 tentativas com recuo exponencial. Tamanhos: diário ~0,5 MB, mensal ~8,5 MB, anual ~90–100 MB |
| Exige chave | Não |

**Alternativa registrada — Yahoo Finance (API de gráfico não documentada)**
`https://query1.finance.yahoo.com/v8/finance/chart/{TICKER}.SA?interval=1d`. Sem chave. Limites
não publicados. **Não atende** o requisito de série bruta: o fechamento vem ajustado por
desdobramentos (há um campo `adjclose` separado para proventos). **Termos**
(<https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html>, lidos em 2026-12-10): proíbem
coletar dados "por meios automatizados" sem permissão (seção 2(d)(9)) e uso comercial (2(e)).
Conclusão: **não usar** como fonte, nem primária nem secundária automática. Serviu só para a
comparação pontual desta amostra (3 chamadas manuais); a US-002 deve escolher outra secundária.
Outra opção avaliada e descartada: brapi.dev (exige chave para a maioria dos tickers).

### BTC/USDT e ETH/USDT — fonte provisória: Binance, endpoint público de dados de mercado

| Item | Registro |
|------|----------|
| Fonte | Binance — API Spot, endpoint só de dados de mercado |
| Endpoint | `https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&startTime=...&endTime=...&limit=1000` (documentação: <https://developers.binance.com/docs/binance-spot-api-docs/faqs/market_data_only>) |
| Dia do candle | Candle `1d` abre 00:00:00.000 UTC e fecha 23:59:59.999 UTC (RN-002). Só candles com fechamento no passado são gravados |
| Bruto ou ajustado | Bruto (preços negociados no par) |
| Termos de uso | Termos gerais <https://www.binance.com/en/terms> e da Binance Vision <https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf> (consulta em 2026-12-10). A página de termos não carregou sem JavaScript e o PDF foi lido só em trecho; **não foi encontrada cláusula oficial sobre uso ou redistribuição de dados públicos de mercado**. Risco aceito apenas para **visualização interna**; a US-003 deve confirmar por escrito |
| Restrições | Uso interno de visualização; nunca usado por modelo (D-10). Acesso pode ser bloqueado por jurisdição em `api.binance.com`; `data-api.binance.vision` respondeu normalmente do Brasil |
| Disponibilidade | Imediata após 00:00 UTC |
| Limites | `REQUEST_WEIGHT` 6.000/min por IP (consultado em `/api/v3/exchangeInfo` em 2026-12-10). Política adotada: margem de 20% (≤ 4.800 de peso/min; a coleta usa 2 chamadas por execução), recuo exponencial em 429/418/5xx respeitando `Retry-After` |
| Exige chave | Não |

**Declaração explícita:** esta escolha **não** decide a Q-17 nem a exchange de referência da
RN-008. A série é **separada**, rotulada "fonte provisória — exchange de referência ainda não
definida (Q-17)" e **não** pertence ao universo de ações nem ao universo cripto top 100. Quando
a US-003 definir a referência, ela entra como **fonte própria** no catálogo, sem misturar nem
renomear a série provisória.

### Convenção de `available_at` (RN-006), usada pela US-094 e pela futura US-013

- Coleta no próprio dia em que o dado ficou disponível (ações: data local do pregão; cripto: dia
  UTC seguinte ao candle): `available_at` = momento real da coleta, `approximate = false`.
- Coleta posterior (carga histórica): `available_at` = **fechamento + margem**, marcado
  `approximate = true`:
  - ações (COTAHIST): **00:00 de Brasília do dia seguinte ao pregão** (fechamento ~17:00 +
    margem de 7 h). Conservador: a publicação observada foi ~21:00 de Brasília; preferimos
    errar para depois, nunca para antes (sem *look-ahead*);
  - cripto (Binance): **00:05 UTC do dia seguinte** (fechamento 23:59:59 UTC + 5 min), mesmo
    horário da ingestão diária padrão (RF-003).
- Nunca é posterior ao momento real da coleta.
- **"Aproximado" vale só para a 1ª versão de um dia.** Uma correção (versão > 1, valor diferente
  do já gravado) só é conhecida quando coletada: `available_at = collected_at`,
  `approximate = false`. O `CandleStore` aplica a regra e o banco recusa qualquer versão nova
  aproximada, anterior à própria coleta ou anterior ao `available_at` da versão anterior
  (migração 0005). Motivo: achado 1 (bloqueante) do parecer `docs/reviews/2026-12-10-M1A.md` —
  sem a regra, uma correção coletada em D+30 herdava o instante de D+1 e ficava visível
  "as of" datas em que ainda não existia (*look-ahead*, RN-006).
- O instante de decisão do backtest e o alinhamento desta convenção com ele estão em discussão
  no [ADR-007](ADR-007-instante-de-decisao-available-at.md) (proposto).

## Amostra comparada (novembro/2026)

Saída completa: [anexos/ADR-006-amostra-2026-11.txt](anexos/ADR-006-amostra-2026-11.txt);
script: [anexos/ADR-006-script-comparacao.py.txt](anexos/ADR-006-script-comparacao.py.txt).

| Ativo | Comparação | Pregões/dias | Fechamentos divergentes | Maior divergência | Volume divergente |
|-------|-----------|-------------|--------------------------|-------------------|-------------------|
| PETR4 | COTAHIST × Yahoo | 19 | 1 (06/11: 45,36 × 45,30) | 0,13% | 4 dias (06/11: Yahoo 1,23% menor; demais: Yahoo até 0,10% maior) |
| VALE3 | COTAHIST × Yahoo | 19 | 0 | 0,00% | 4 dias (Yahoo até 0,14% maior) |
| ITUB4 | COTAHIST × Yahoo | 19 | 0 | 0,00% | 4 dias (Yahoo até 0,11% maior) |
| BTC/USDT | Binance × OKX (`1Dutc`) | 30 | 30 (exchanges diferentes) | 0,015% | não comparado |
| ETH/USDT | Binance × OKX (`1Dutc`) | 30 | 30 | 0,013% | não comparado |

Leitura: COTAHIST e Yahoo concordam no fechamento em 56 de 57 pregões; a única divergência
(0,13%) fica abaixo da tolerância de 0,5% da RN-009. As diferenças de volume ocorrem nos mesmos
4 pregões (06, 13, 19 e 27/11) para as três ações; em 06/11 o Yahoo tem fechamento e volume
menores em PETR4 (provável falta de parte do leilão de fechamento), e nos outros dias volume
ligeiramente maior (provável inclusão de negócios fora do lote padrão). A B3 é a fonte oficial;
a causa não foi investigada além disso. Feriado de
20/11 ausente nas duas fontes. Entre exchanges cripto, divergências ≤ 0,015%.

## Riscos e novas dúvidas (repassados ao PO, backlog seção 7.3)

1. **Termos da B3 para uso comercial** (já conhecido, RN-007): validar com jurídico antes de
   qualquer uso externo.
2. **Termos da Binance para dados públicos**: não confirmados por escrito; aceitável só para
   visualização interna. A US-003 deve decidir com termos lidos por completo.
3. **Yahoo não serve nem como secundária automática** (termos proíbem coleta automatizada e a
   série não é bruta). A US-002 precisa de outra fonte secundária para a RN-009.
4. **Arquivo anual grande** (~100 MB por ano): a carga desde 2010 (US-013) deve baixar ~17
   arquivos anuais (~1,5 GB), uma vez, com cache.
5. **Definição de volume**: gravamos `volume` = quantidade negociada (`QUATOT`) e
   `quote_volume` = volume financeiro (`VOLTOT`). Confirmar na US-002 qual o modelo usará.

## Consequências

- A US-094 coleta ações da B3 (COTAHIST) e a US-095 coleta BTC/ETH da Binance, ambas cadastradas
  no catálogo de fontes (US-005) com termos, restrições e a marca "provisória".
- Nenhuma chave de API é necessária; nada sensível vai para o repositório.
