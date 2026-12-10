# Interface web interna (painel de acompanhamento)

Escopo: aplicação web local, de uso interno do fundador e da equipe, para acompanhar sinais, desempenho real (forward test / paper trading), backtests, modelos e saúde dos dados durante o período de testes que antecede a comercialização.
Sem controle de acesso no MVP (ver RN-036). API REST pública: fora do MVP; a interface pode consumir uma API interna, decisão técnica do engenheiro (ADR).

---

## Regras de negócio

### RN-036 — Uso interno e local
**Descrição:** A interface roda localmente (ou em rede interna) e **não tem autenticação** no MVP. Para que isso seja aceitável:
- o servidor escuta apenas em `localhost` por padrão; expor em outra interface exige configuração explícita e mostra aviso na tela;
- o sistema não armazena dados pessoais de terceiros nem dados de clientes;
- nenhuma tela é publicada na internet.
**Critérios de aceite:**
- Dado a configuração padrão, quando o servidor sobe, então só aceita conexões de `127.0.0.1`/`::1`.
- Dado a configuração para escutar em outra interface, quando o servidor sobe, então registra aviso no log e exibe faixa "acesso sem autenticação habilitado na rede" em todas as telas.
**Riscos / observações:** antes de qualquer acesso externo é obrigatório implementar autenticação (fase de comercialização).
**Status:** rascunho

### RN-037 — Fonte única dos números
**Descrição:** A interface **não calcula métricas próprias**: exibe valores calculados e armazenados pelos jobs (RF-017, RF-030, RF-031, RF-034). Todo número exibido indica natureza (RN-033), período, tamanho da amostra e data/hora do último cálculo. Datas exibidas em horário de Brasília; cripto mostra também UTC.
**Critérios de aceite:**
- Dado a mesma métrica exibida em duas telas, quando comparadas, então os valores são idênticos.
- Dado qualquer bloco de métricas, quando exibido, então mostra "calculado em" e n.
**Status:** rascunho

### RN-038 — Exportação
**Descrição:** Toda tabela relevante pode ser exportada em CSV (UTF-8, separador `;`, decimal `,` para abrir em Excel pt-BR; opção de formato `,`/`.`). O arquivo inclui cabeçalho com: natureza dos dados (SIMULADO/REAL/SOMBRA), filtros aplicados, data de geração, versão(ões) do modelo e o aviso da RN-030. Exportação não expõe séries OHLCV completas de fontes com restrição de redistribuição — irrelevante no uso interno, mas o comportamento já fica parametrizado para a fase comercial.
**Critérios de aceite:**
- Dado a tabela de sinais filtrada por ativo PETR4, quando exportada, então o CSV contém só os sinais de PETR4, o cabeçalho descreve o filtro e o aviso de risco.
**Status:** rascunho

### RN-039 — Diário de anotações
**Descrição:** O fundador pode anotar observações em um sinal, um ativo, uma versão de modelo ou um dia. Anotações:
- são registros separados e **nunca alteram** sinais, métricas ou apurações (RN-028);
- guardam data/hora de criação; edição preserva as versões anteriores;
- indicam automaticamente se foram feitas **antes ou depois** do vencimento do sinal (para não confundir análise prévia com racionalização posterior);
- podem ter etiquetas livres (ex.: "evento macro", "dado suspeito", "concordo", "discordo").
**Critérios de aceite:**
- Dado uma anotação criada antes de `valid_until` do sinal, quando exibida, então mostra o selo "anotada antes do resultado".
- Dado uma anotação editada, quando consultado o histórico, então a versão original continua visível.
**Status:** rascunho

---

## Requisitos funcionais

### RF-035 — Estrutura geral e navegação
**Descrição:** Aplicação web responsiva para desktop com menu: Sinais atuais, Histórico de sinais, Ativos (gráfico), Universo cripto, Desempenho real, Carteira simulada, Calibração, Backtests, Modelos, Saúde dos dados e operação, Alertas, Prontidão comercial, Diário. Em todas as telas:
- faixa de alertas críticos abertos;
- faixa de dias perdidos não reconhecidos (RF-059);
- indicador de "última atualização de dados e sinais";
- rótulo PRELIMINAR (notebook) enquanto não houver marco oficial (RN-050);
- aviso de risco (RN-030).
**Regras de negócio relacionadas:** RN-030, RN-033, RN-036, RN-037, RN-050
**Critérios de aceite:**
- Dado um alerta crítico aberto, quando qualquer tela é aberta, então a faixa aparece com link para o alerta.
- Dado que a última geração de sinais de ações está atrasada em relação ao prazo, quando qualquer tela é aberta, então o indicador fica em vermelho.
**Status:** rascunho

### RF-036 — Painel de sinais atuais
**Descrição:** Tabela dos sinais vigentes (não vencidos) da versão aprovada, um por ativo e data de referência mais recente, com colunas: ativo, classe, direção, probabilidade de alta, confiança, horizonte, preço de referência, último preço conhecido e variação desde a referência, data de referência, validade, versão do modelo, estado (aprovado/sombra). Filtros: classe (ações/cripto), ativo, direção, confiança mínima, incluir sombra (desligado por padrão), incluir sinais vigentes anteriores (horizontes sobrepostos). Para cripto há colunas adicionais (posição no ranking, faixa de capitalização, faixa de liquidez, preço de publicação, spread) e filtros por faixa. Ordenação por qualquer coluna; o padrão é confiança decrescente. No topo, resumo do dia por classe: nº de sinais ALTA/BAIXA/NEUTRO, elegíveis ÷ membros do universo e não emissões por tipo. Ativos sem sinal no dia aparecem com o motivo da não emissão; os inelegíveis ficam recolhidos por padrão.
**Regras de negócio relacionadas:** RN-025, RN-026, RN-027
**Critérios de aceite:**
- Dado o filtro "cripto" e confiança mínima 0,60, quando aplicado, então só aparecem sinais de cripto com confiança ≥ 0,60.
- Dado que VALE3 não teve sinal hoje por dado em quarentena, quando a tela é aberta, então VALE3 aparece com "não emitido: dado em quarentena".
- Dado um clique em um sinal, quando acionado, então abre o detalhe (RF-037).
**Status:** rascunho

### RF-037 — Detalhe do sinal
**Descrição:** Exibe todos os campos da RN-025, a cadeia de verificação (hash válido), status de apuração e resultado (retorno de referência e executável, acerto/erro), erratas, anotações, link para a versão do modelo e para o gráfico do ativo centrado na data. Opcional: principais features que contribuíram para a probabilidade, se o modelo suportar explicação.
**Regras de negócio relacionadas:** RN-025, RN-028, RN-029, RN-039
**Critérios de aceite:**
- Dado um sinal apurado, quando o detalhe é aberto, então mostra resultado, retornos e data de apuração.
- Dado um sinal com errata, quando aberto, então original e errata aparecem juntos e claramente distinguidos.
**Status:** rascunho

### RF-038 — Gráfico de preço por ativo com sinais
**Descrição:** Gráfico de candles D1 (série bruta, com opção de ajustada) com zoom e seleção de período, volume e marcação de eventos corporativos. Sobre o gráfico: marcadores de cada sinal histórico (seta para cima = ALTA, para baixo = BAIXA, ponto = NEUTRO, opcional), na data de referência, com cor do resultado (verde = acerto, vermelho = erro, cinza = pendente/vigente). Ao passar o mouse: probabilidade, horizonte, retorno realizado, versão. Opção de mostrar a janela do horizonte (faixa de T a T+h) e sobrepor a média móvel do baseline. Filtros: versão do modelo, estado (oficial/sombra), direção. Para cripto: faixas sombreadas dos períodos em que a moeda foi membro do universo e esteve elegível, marcador de deslistagem e sinais "encerrados por deslistagem" (RN-044); opção de sobrepor o BTC normalizado para comparação.
**Regras de negócio relacionadas:** RN-003, RN-029, RN-033
**Critérios de aceite:**
- Dado PETR4 nos últimos 6 meses, quando o gráfico é aberto, então todos os sinais oficiais do período aparecem marcados com a cor do resultado.
- Dado um desdobramento no período, quando exibida a série bruta, então o evento aparece marcado no gráfico.
- Dado o modo "sombra" desligado, quando exibido, então sinais sombra não aparecem.
**Status:** rascunho

### RF-039 — Histórico de sinais
**Descrição:** Tabela paginada de todos os registros: sinais (oficiais, sombra, atrasados), não emissões e erratas, com filtros por período, classe, ativo, direção, versão, estado, resultado (acerto/erro/pendente/não apurável) e faixa de probabilidade.
**Regras de negócio relacionadas:** RN-027, RN-028, RN-029
**Critérios de aceite:**
- Dado o filtro "resultado = erro" e "período = último mês", quando aplicado, então lista apenas sinais apurados com erro no período e mostra o total.
**Status:** rascunho

### RF-040 — Desempenho real (forward test)
**Descrição:** Dashboard de desempenho dos sinais oficiais: cartões com acurácia direcional (com IC 95% e p-valor), taxa base, cobertura, Brier, nº de sinais emitidos x apurados x pendentes; gráficos da evolução no tempo (acurácia móvel, Brier móvel, acerto acumulado); tabela por ativo; seletor de recorte por versão de modelo, classe, ativo e período (mês, trimestre, desde aprovação, desde o marco oficial, personalizado). Para cripto, também por faixa de capitalização, faixa de liquidez e regime de mercado. Painel de dependência (RN-046): nº de datas independentes, p-valor por bootstrap em blocos, taxa base condicionada, IC médio e sua evolução, e alfa/beta em relação ao BTC. Comparação lado a lado com o esperado pelo backtest (faixa 5%–95%), com rótulos REAL x SIMULADO. Abas separadas para sombra, atrasados e PRELIMINAR.
**Regras de negócio relacionadas:** RN-031, RN-033, RN-037, RN-046, RN-050
**Critérios de aceite:**
- Dado o recorte "ações, último trimestre", quando aplicado, então todas as métricas e gráficos refletem só esse recorte e mostram n.
- Dado uma métrica real fora da faixa esperada do backtest, quando exibida, então aparece destacada.
**Status:** rascunho

### RF-041 — Carteira simulada vs. baselines
**Descrição:** Curva de capital da carteira simulada (RN-034) contra os baselines da classe (ações: buy & hold e média móvel; cripto: cesta top 100, buy & hold de BTC e média móvel), na mesma escala, a partir da data de aprovação; gráfico de drawdown; tabela com retorno acumulado e anualizado, volatilidade, Sharpe, drawdown máximo, nº de operações, custos pagos e IR estimado; recortes por classe, ativo (contribuição de cada ativo) e período; posições atuais e lista de operações simuladas.
**Regras de negócio relacionadas:** RN-014, RN-016, RN-034
**Critérios de aceite:**
- Dado a tela aberta, quando exibida, então todas as curvas (modelo e baselines) começam no mesmo valor e data e são rotuladas REAL (paper trading) ou PRELIMINAR.
- Dado a tabela, quando exibida, então mostra métricas brutas e líquidas de custos.
**Status:** rascunho

### RF-042 — Calibração
**Descrição:** Gráfico de confiabilidade (probabilidade prevista em 10 faixas x frequência observada de alta, com diagonal ideal e nº de amostras por faixa), histograma das probabilidades emitidas, ECE e Brier com evolução no tempo, para forward test (oficial) e, em comparação, para o backtest da mesma versão. Destaque visual e link para alertas de descalibração (RN-032).
**Regras de negócio relacionadas:** RN-018, RN-031, RN-032, RN-033
**Critérios de aceite:**
- Dado uma faixa com menos de 30 sinais, quando exibida, então aparece marcada "amostra insuficiente".
- Dado um alerta de descalibração aberto, quando a tela é aberta, então o alerta aparece no topo da tela de calibração.
**Status:** rascunho

### RF-043 — Backtests por versão
**Descrição:** Lista de versões com resumo do backtest e resultado do gate; tela de detalhe exibindo o relatório completo (RF-017): janelas walk-forward, métricas do modelo x baselines, curvas, drawdown, calibração, resultados por ativo e por janela, sensibilidade a custos, nº de experimentos e o **quadro de critérios G1–G13** (os aplicáveis à classe) com valor medido, limite e aprovado/reprovado, mais as limitações conhecidas. Tudo rotulado SIMULADO.
**Regras de negócio relacionadas:** RN-013, RN-017, RN-019, RN-033
**Critérios de aceite:**
- Dado uma versão reprovada, quando aberta, então os critérios reprovados aparecem destacados com o motivo.
**Status:** rascunho

### RF-044 — Comparação entre versões
**Descrição:** Selecionar 2 a 4 versões e comparar métricas de backtest (e de forward test, quando houver) em tabela e gráficos sobrepostos, alertando quando os períodos de teste não forem iguais.
**Regras de negócio relacionadas:** RN-017, RN-033
**Critérios de aceite:**
- Dado duas versões com períodos fora da amostra diferentes, quando comparadas, então a tela avisa que a comparação não é direta e mostra também o período comum, se existir.
**Status:** rascunho

### RF-045 — Modelos
**Descrição:** Lista de versões com estado (rascunho, em validação, sombra, aprovado, suspenso, aposentado), datas e histórico de transições com motivos; ficha da versão com metadados da RN-022 (descrição, ativos, horizonte, features, dados, limitações conhecidas). Ações de estado (promover, suspender, reativar, aposentar) permanecem na CLI no MVP; a tela só exibe.
**Regras de negócio relacionadas:** RN-020, RN-022
**Critérios de aceite:**
- Dado uma versão suspensa automaticamente, quando exibida, então mostra o motivo e os valores que dispararam a suspensão.
**Status:** rascunho

### RF-046 — Saúde dos dados e da operação
**Descrição:** Por ativo: última data com candle válido, horário da última ingestão, status (ok / atrasado / falha), lacunas no período, candles em quarentena com motivo, divergências de reconciliação, eventos corporativos recentes, cobertura (% dias válidos) e fonte. Para cripto, há uma visão agregada (100+ pares), com contagem por status, e uma lista apenas dos pares com problema. Operação no notebook:
- estado das tarefas agendadas e próximo horário (RF-058);
- calendário de dias no prazo, atrasados e perdidos, e pontualidade mensal por classe (RF-059);
- último backup e sua verificação (RF-061);
- última âncora externa e verificação de relógio (RF-060);
- consumo de requisições das APIs externas (RNF-016).

Histórico de execuções dos jobs (ingestão, universo, elegibilidade, geração, apuração, métricas, backup) com duração e status.
**Regras de negócio relacionadas:** RN-005, RN-009, RN-047, RN-048, RN-049, RN-051, RF-009, RF-010
**Critérios de aceite:**
- Dado uma ingestão que falhou hoje para BTC/USDT, quando a tela é aberta, então BTC/USDT aparece em vermelho com a mensagem de erro e o horário.
**Status:** rascunho

### RF-047 — Alertas e prontidão comercial
**Descrição:** (a) Tela de alertas (RF-032) com filtros por severidade, origem e status, permitindo reconhecer e resolver com comentário. (b) Tela de prontidão comercial com os critérios C1–C11 aplicáveis (RN-035) por classe de ativo: valor atual, limite, situação, progresso, data do marco oficial (RN-050) e, antes do marco, a simulação "se o marco fosse hoje" rotulada PRELIMINAR.
**Regras de negócio relacionadas:** RN-032, RN-035
**Critérios de aceite:**
- Dado um alerta, quando resolvido sem comentário, então a ação é recusada.
- Dado a tela de prontidão, quando aberta, então cada critério mostra cumprido/não cumprido e a estimativa de data para C1/C2.
**Status:** rascunho

### RF-048 — Diário de anotações
**Descrição:** Criar, editar (com histórico) e listar anotações vinculadas a sinal, ativo, versão ou dia; busca por texto e etiqueta; anotações visíveis no detalhe do sinal e como marcador no gráfico do ativo.
**Regras de negócio relacionadas:** RN-039
**Critérios de aceite:**
- Dado uma anotação vinculada a um sinal, quando o gráfico do ativo é aberto, então há marcador da anotação na data correspondente.
**Status:** rascunho

### RF-049 — Exportação CSV
**Descrição:** Botão de exportação em: sinais atuais, histórico de sinais, desempenho por ativo, operações e patrimônio da carteira simulada, métricas de backtest, alertas, anotações, composição do universo cripto e calendário de pontualidade.
**Regras de negócio relacionadas:** RN-038
**Critérios de aceite:**
- Dado qualquer tabela com botão de exportação, quando exportada, então o CSV respeita filtros, formato e cabeçalho da RN-038.
**Status:** rascunho

### RF-056 — Universo cripto
**Descrição:** Tela com:
- **composição vigente:** posição no ranking, moeda, capitalização, faixa de capitalização, faixa de liquidez, volume mediano de 30 dias, par na referência (sim/não), elegível (sim/não e motivo), data de entrada no universo;
- **histórico:** seletor de mês para ver a composição de qualquer data passada, entradas e saídas por rebalanceamento com motivo, moedas deslistadas ou mortas e lacunas de sobrevivência (RF-051);
- **catálogo de exclusões:** moedas excluídas por categoria, com motivo e vigência (RN-041);
- **indicadores:** nº de elegíveis por dia ao longo do tempo, cobertura de sobrevivência, rotatividade mensal do universo.
**Regras de negócio relacionadas:** RN-040, RN-041, RN-042, RN-043, RN-044, RN-045
**Critérios de aceite:**
- Dado a seleção de 2022-05, quando exibida, então mostra a composição gravada para aquele mês, inclusive moedas hoje deslistadas, identificadas como tal.
- Dado o filtro "inelegíveis", quando aplicado, então lista só as moedas do universo vigente sem sinal hoje, com o motivo.
**Status:** rascunho
