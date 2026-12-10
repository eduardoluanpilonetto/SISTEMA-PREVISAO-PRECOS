# Visão do MVP — Previsão confiável e comprovada

**Versão:** 0.2 (rascunho) — 2026-12-10
**Autor:** consultor de negócio
**Histórico:** v0.1 — versão inicial. v0.2 — respostas do fundador à Q-02 (cripto = top 100 por capitalização, ponto no tempo) e à Q-11 (execução no notebook do fundador); novos arquivos `universo-cripto.md` e `operacao-notebook.md`; critérios de aprovação (RN-019) e de prontidão (RN-035) revistos para sinais correlacionados.
**Decisão do fundador que orienta este documento:** o MVP **não** tem nada voltado à comercialização (sem controle de acesso, multi-tenant, billing). Foco total em uma **previsão confiável e medida com honestidade**, acompanhada pelo fundador em uma interface web interna durante alguns meses de paper trading antes de vender.

---

## 1. Visão

Construir um motor de previsão que emite diariamente **sinais probabilísticos** de alta/baixa para um pequeno universo de ações da B3 e criptomoedas, **grava cada sinal de forma imutável antes de o resultado existir** e mede continuamente previsto x realizado contra baselines simples, com custos. O produto só passa à fase de venda quando um critério objetivo de confiabilidade (RN-035) for cumprido em forward test.

## 2. Objetivos do MVP (mensuráveis)

| # | Objetivo | Como se mede |
|---|----------|--------------|
| O1 | Dados confiáveis e rastreáveis | ≥ 98% de dias válidos por ativo; quarentena e reconciliação ativas (RN-005, RN-009) |
| O2 | Modelo validado sem vazamento nem viés de sobrevivência | gate G1–G13 aprovado em backtest walk-forward com custos (RN-019) |
| O3 | Medição honesta em tempo real | 100% dos sinais gravados de forma imutável e ancorados antes do prazo, ou registrados como não emitidos; todos apurados (RN-027 a RN-029, RN-048, RN-049) |
| O4 | Evidência de confiabilidade | critérios C1–C11 de prontidão comercial no forward test oficial (RN-035, RN-050) |
| O5 | Visibilidade para o fundador | interface web com sinais, gráficos, universo cripto, desempenho real x backtest, calibração e saúde (RF-035 a RF-049, RF-056, RF-059) |

## 3. Personas

- **Fundador (usuário principal):** acompanha diariamente sinais e desempenho, faz anotações, decide sobre aprovação de modelos e sobre a ida ao mercado.
- **Engenheiro / cientista de dados:** opera a CLI (dados, treino, backtest, promoção de modelos), responde a alertas.
- **Futuro cliente (corretora) — fora do MVP:** considerado apenas para que as decisões de hoje não bloqueiem a comercialização.

## 4. Fluxo diário (visão geral)

0. Mensal (dia 1): reconstituição do universo cripto top 100 (RN-040).
1. Ingestão D1 (ações a partir de 18:30 BRT; cripto a partir de 21:05 BRT) → validação, reconciliação, quarentena. Roda no notebook do fundador, agendada no Windows, com recuperação ao ligar (RN-047, RN-048).
2. Elegibilidade cripto → geração de sinais (modelos aprovados e em sombra) → gravação imutável ou não emissão → âncora externa, tudo antes do prazo limite (ações: 09:30 BRT do pregão seguinte; cripto: 00:00 BRT).
3. Apuração dos sinais vencidos → métricas de forward test → carteira simulada e baselines → verificação de degradação/descalibração → alertas → backup externo.
4. Fundador consulta a interface; anota; engenheiro trata alertas.

## 5. Escopo

### 5.1 Dentro do MVP
- Universo: 15 ações líquidas da B3 (fixo) + **top 100 criptomoedas por capitalização**, ponto no tempo, rebalanceado mensalmente, cotadas em /USDT em uma exchange de referência (RN-001, RN-008, RN-040 a RN-045).
- Operação no notebook do fundador com agendamento, recuperação sem sinal retroativo, âncora externa e backup (RN-047 a RN-051).
- Dados diários (D1), séries bruta e ajustada por eventos corporativos, calendário B3, qualidade, quarentena, reconciliação, dados ponto no tempo.
- Features sem look-ahead, treino walk-forward com purge e holdout, backtest com custos e impostos estimados, baselines, métricas, calibração, gate de aceitação, ciclo de vida do modelo com período sombra.
- Versionamento e reprodutibilidade de dados, features e modelos.
- Sinais probabilísticos com registro imutável (cadeia de hashes), apuração, forward test, carteira simulada (paper trading), alertas e suspensão automática.
- Critério objetivo de prontidão comercial.
- Interface web interna local, sem autenticação; CLI para operações críticas; exportação CSV.

### 5.2 Fora do MVP (sem previsão de data)
- Execução automática de ordens ou integração com home broker / OMS.
- Investidor final como usuário.
- Dados intradiários, livro de ofertas, leilões em detalhe.
- Notícias, sentimento, redes sociais, dados fundamentalistas, dados macro além do CDI.
- Opções, futuros, BDRs, ETFs, renda fixa, ações do exterior; ativos fora do universo definido; cripto em pares BRL; uso de mais de uma exchange de preço.
- Servidor sempre ligado (recomendado antes do forward test oficial, RN-050, mas não é entrega do MVP).
- Venda a descoberto real, alavancagem, otimização de carteira, gestão de risco por cliente.
- Retreino automático contínuo sem passar pelo gate.
- Aplicativo móvel; notificações para terceiros.
- API REST externa (a interface pode usar API interna, decisão técnica).

### 5.3 Fase de comercialização (fora do MVP; apenas listado)
Só depois de cumprida a RN-035 e de validação jurídica:
- Multi-tenant e isolamento de dados por corretora.
- Autenticação (incluindo MFA/SSO), papéis e perfis de acesso.
- Trilha de auditoria de acessos e ações de usuários.
- API REST externa versionada, limites de uso, documentação para clientes.
- Billing / cobrança, contratos, termos de uso, SLA.
- Licença de market data da B3 compatível com exibição/distribuição a terceiros (RN-007).
- Programa de conformidade (regulatório e LGPD, ver seção 6).

## 6. Nota regulatória e de LGPD (riscos para a fase de comercialização)

O MVP é interno, sem usuários externos e sem dados pessoais de terceiros; por isso **não** há requisitos regulatórios ou de LGPD implementáveis agora. Pontos que **devem ser validados com jurídico antes de vender** (status: **a validar com jurídico**):

- **Analista de valores mobiliários — Resolução CVM 20/2021:** sinais sobre ativos específicos, distribuídos a terceiros, podem ser equiparados a relatório de análise, atividade privativa de analista credenciado, com deveres de independência e vedações de negociação. Definir quem responde pela recomendação: o produto ou a corretora cliente.
- **Consultoria de valores mobiliários — Resolução CVM 19/2021:** orientação individualizada, inclusive por sistemas automatizados/algoritmos, pode configurar consultoria. Vender apenas a profissionais de corretoras (B2B), sem recomendação personalizada ao investidor, tende a reduzir esse risco — a confirmar.
- **Suitability — Resolução CVM 30/2021:** se os sinais chegarem a investidores, a corretora precisa verificar a adequação ao perfil; o produto não tem dados de perfil.
- **Criptoativos:** marco legal na Lei 14.478/2022, regulamentado pelo Banco Central nas Resoluções BCB 519, 520 e 521/2025 (prestadoras de serviços de ativos virtuais). Confirmar vigência e impactos para a corretora cliente que oferecer cripto.
- **LGPD — Lei 13.709/2018:** na comercialização haverá dados de usuários das corretoras (e possivelmente de investidores); definir papel (controlador/operador), base legal, retenção, direitos dos titulares, incidentes e transferência internacional.
- **Market data da B3:** licença paga para exibição/distribuição; políticas de consumo e comercial de market data da B3.
- **Avisos ao público:** rentabilidade passada não garante futura; risco de perda; caráter probabilístico (já exibidos internamente, RN-030).
- **Conflito de interesses:** caso o fundador ou a equipe negociem os ativos do universo durante o paper trading, registrar isso; na fase comercial será necessária política de negociação pessoal.

Fontes consultadas: [Resolução CVM 20 consolidada](https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol020consolid.pdf), [Resolução CVM 19 consolidada](https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol019consolid.pdf), [Resolução CVM 30 (tradução oficial CVM)](https://www.gov.br/cvm/en/foreign-investors/regulation-files/RESOLUTIONCVM30_.pdf), [Agência Brasil — BC estabelece regras para criptoativos (nov/2025)](https://agenciabrasil.ebc.com.br/economia/noticia/2025-11/banco-central-estabelece-regras-para-o-mercado-de-criptoativos), [B3 — Política de Consumo de Market Data](https://www.b3.com.br/data/files/66/82/D8/17/973699100A29E189AC094EA8/Politica%20de%20Consumo%20Market%20Data%20B3.pdf).

## 7. Premissas adotadas

| ID | Premissa | Justificativa |
|----|----------|---------------|
| P-01 | MVP de uso interno, um operador (fundador), sem usuários externos | decisão do fundador |
| P-02 | Universo: 15 ações líquidas da B3 + top 100 cripto ponto no tempo (decisão do fundador, Q-02) | ações: liquidez reduz slippage. Cripto: amostra ampla, mas sinais correlacionados (RN-046) |
| P-03 | Dados D1 para todas as classes | simplicidade; fontes gratuitas confiáveis |
| P-04 | Horizonte padrão h = 5 (pregões/dias corridos) | equilíbrio entre ruído (h=1) e amostra pequena (h=20) |
| P-05 | Pares cripto em USDT, uma exchange de referência | maior liquidez e histórico; evita misturar preços |
| P-06 | Fontes gratuitas no MVP, com termos registrados | custo; licença B3 só na comercialização |
| P-07 | Sinal após o fechamento; execução simulada na abertura seguinte | evita look-ahead; executável na prática |
| P-08 | Estratégia de avaliação long/flat, tranches sobrepostas, peso igual | simples, sem venda a descoberto, comparável aos baselines |
| P-09 | Gate rigoroso: superar buy & hold e média móvel em Sharpe líquido | o produto só tem valor se superar alternativas triviais |
| P-10 | Forward test com período sombra antes da aprovação | detecta falhas operacionais e vazamentos |
| P-11 | Operações críticas (promover/suspender modelo, quarentena, errata) via CLI | deliberação explícita; interface focada em acompanhamento |
| P-12 | Sem autenticação, servidor só em localhost | uso interno; risco aceitável sem dados pessoais |
| P-13 | Top 100 contado depois das exclusões de categoria e antes dos filtros de negociabilidade; rebalanceamento mensal com faixa 100/120 | universo econômico estável; cobertura real visível (RN-040, RN-041) |
| P-14 | Execução no notebook do fundador; período no notebook = forward test **preliminar** | decisão do fundador (Q-11); evidência oficial exige pontualidade ≥ 98% (RN-050) |
| P-15 | Significância medida por datas (bootstrap em blocos), não por número de sinais | sinais do mesmo dia são correlacionados (RN-046) |

## 8. Perguntas em aberto (com resposta padrão adotada)

| ID | Pergunta | Padrão adotado | Prioridade |
|----|----------|----------------|------------|
| Q-01 | Duração mínima e amostra do forward test oficial para declarar "pronto para vender" | **Revisado (v0.2):** ações: 6 meses, 250 sinais não sobrepostos e 25 datas independentes; cripto: **9 meses** e 50 datas independentes, com média ≥ 30 elegíveis por data (RN-035) | Alta |
| Q-02 | ~~Universo cripto~~ | **RESPONDIDA pelo fundador:** top 100 por capitalização de mercado, ponto no tempo, sem viés de sobrevivência → RN-040 a RN-046, RF-050 a RF-057 | — |
| Q-03 | O gate deve exigir superar buy & hold em Sharpe líquido (G6/C5)? | Sim, rigoroso; afrouxar só por decisão explícita registrada | Alta |
| Q-04 | Horizonte do sinal | 5 pregões/dias; outros horizontes como novos modelos depois | Alta |
| Q-05 | Cripto cotada em USDT ou BRL? | USDT; BRL como conversão de exibição futura | Média |
| Q-06 | Lista de ações do universo | PETR4, VALE3, ITUB4, BBDC4, BBAS3, B3SA3, ABEV3, WEGE3, SUZB3, PRIO3, RENT3, ITSA4, GGBR4, RADL3, EQTL3 | Média |
| Q-07 | Custos e impostos usados (tabela da RN-014) | Valores da RN-014; IR 15% ações sem isenção; cripto a validar com contador | Média |
| Q-08 | Estratégia de avaliação long/flat ou long/short | Long/flat principal; long/short informativo | Média |
| Q-09 | Limiares de direção | ALTA ≥ 0,55; BAIXA ≤ 0,45 | Média |
| Q-10 | Teto de custo mensal de infraestrutura | até R$ 300/mês | Baixa |
| Q-11 | ~~Onde roda o forward test~~ | **RESPONDIDA pelo fundador:** no notebook do fundador, por enquanto → RN-047 a RN-051, RF-058 a RF-061, RNF-002 revisado. Recomendação registrada: migrar para servidor sempre ligado antes do marco oficial | — |
| Q-12 | Ações de estado de modelo e quarentena também pela interface? | Não no MVP; só CLI | Baixa |
| Q-13 | Duração do período sombra | 40 pregões (ações) / 60 dias (cripto) | Média |
| Q-14 | Fontes de dados primária e secundária | Ações: arquivos de séries históricas da B3 para preço bruto + agregador gratuito para eventos e reconciliação; cripto: API pública e arquivos históricos da exchange de referência para preço + agregador para capitalização e reconciliação. Termos de uso a conferir (ADR do engenheiro) | Alta |
| Q-15 | O top 100 é contado antes ou depois das exclusões? | Depois das exclusões de categoria (stablecoins, wrapped, staking etc.) e antes dos filtros de negociabilidade; sinal só para os elegíveis (RN-041) | Média |
| Q-16 | Frequência e regra de rebalanceamento do universo cripto | Mensal, dia 1, média de 7 dias de capitalização, faixa de tolerância 100/120 (RN-040) | Média |
| Q-17 | Qual exchange de referência para cripto? | Escolher em ADR a exchange com mais pares /USDT líquidos, **arquivo histórico que inclua pares deslistados** e termos de uso compatíveis; acessível do Brasil | Alta |
| Q-18 | Fonte de capitalização **histórica** para reconstruir o top 100 de anos passados | O plano gratuito (Demo) da CoinGecko só dá 365 dias de histórico. Padrão: contratar o plano pago de entrada por 1–2 meses apenas para a carga histórica (custo a cotar; pode exceder a Q-10 no mês). Alternativa: aproximar o ranking pelo volume na exchange de referência, rotulando o backtest como "universo aproximado" | **Alta** |
| Q-19 | Limites de elegibilidade e custos por faixa de liquidez | Volume mediano 30d ≥ US$ 5 mi; spread ≤ 0,30%; 365 dias de histórico; custos da RN-045 | Média |
| Q-20 | Penalidade de saída em deslistagem | 5% adicional sobre o último fechamento (RN-044) | Baixa |
| Q-21 | O notebook ficará ligado (ou em suspensão com despertar automático) entre 21:05 e 00:00 BRT **todos os dias**, inclusive fins de semana? | Sim, com despertar automático. Se não for viável, antecipar a migração para servidor ou mudar o corte diário de cripto para 12:00 UTC (exige candles de 1 h) | **Alta** |
| Q-22 | Quando registrar o marco do forward test oficial? | Depois de migrar para servidor sempre ligado, com período sombra concluído e ≥ 1 mês sem dias perdidos (RN-050) | Alta |
| Q-23 | Destino da âncora externa e do backup | Âncora: commit em repositório git remoto privado. Backup: armazenamento em nuvem pessoal, criptografado (RN-049, RN-051) | Média |

## 9. Glossário

- **As of / ponto no tempo:** estado dos dados como era conhecido em um instante.
- **Baseline:** estratégia trivial de comparação (buy & hold, média móvel, taxa base).
- **Brier score / Brier skill score:** erro quadrático médio da probabilidade; skill > 0 significa melhor que prever a taxa base.
- **Calibração / ECE:** concordância entre probabilidade prevista e frequência observada; ECE é o erro médio ponderado entre faixas.
- **Data leakage / look-ahead bias:** uso de informação que não estaria disponível no momento da decisão.
- **Drawdown máximo:** maior queda do patrimônio a partir de um pico.
- **Errata:** registro que corrige/anota um sinal sem alterá-lo.
- **Forward test / paper trading:** acompanhamento de sinais reais, gravados antes do resultado, com carteira simulada.
- **Âncora externa:** hash do registro de sinais enviado para fora do notebook, com carimbo de tempo independente; prova que o sinal existia antes do prazo.
- **Bootstrap em blocos de datas:** teste estatístico que reamostra datas inteiras, respeitando a correlação entre sinais do mesmo dia.
- **Datas independentes:** datas de decisão não sobrepostas (uma a cada h períodos); medem a amostra efetiva.
- **Elegível:** moeda do universo que cumpre os requisitos de par, liquidez, spread e histórico para receber sinal na data.
- **Forward test preliminar / oficial:** período no notebook, antes do marco / período a partir do marco registrado, que vale para a RN-035.
- **Gate:** critérios mínimos (G1–G13) para um modelo emitir sinais oficiais.
- **IC (coeficiente de informação):** correlação, em cada data, entre a probabilidade prevista e o retorno realizado entre os ativos; mede a capacidade de ordenar ativos independentemente da direção do mercado.
- **Holdout ("cofre"):** período final reservado, avaliado uma única vez.
- **Não emissão:** registro explícito de que um sinal esperado não foi gerado, com motivo.
- **Purge/embargo:** intervalo entre treino e teste para que rótulos do treino não dependam do período de teste.
- **Série bruta / ajustada:** preços negociados x preços corrigidos por proventos e eventos corporativos.
- **Sharpe:** retorno em excesso à taxa livre de risco dividido pela volatilidade, anualizado.
- **Sinal oficial / sombra / atrasado:** de modelo aprovado no prazo / de modelo em observação / gravado após o prazo limite.
- **Taxa base:** frequência de altas no período; acurácia útil precisa superá-la. **Taxa base condicionada:** a mesma frequência calculada data a data.
- **Viés de sobrevivência:** distorção causada por testar o passado só com os ativos que existem hoje, ignorando os que morreram ou saíram.
- **Walk-forward:** treinar com o passado, testar no bloco seguinte, avançar e repetir.

## 10. Arquivos de requisitos

| Arquivo | Conteúdo |
|---------|----------|
| `dados-mercado.md` | universo, D1, eventos corporativos, calendário, qualidade, reconciliação, ponto no tempo, fontes |
| `universo-cripto.md` | top 100 ponto no tempo, exclusões, fontes de capitalização x preço, elegibilidade, deslistagem, custos por liquidez |
| `operacao-notebook.md` | janelas e prazos, desligamentos sem sinal retroativo, âncora externa, preliminar x oficial, backup |
| `modelos-e-backtest.md` | alvo, features, walk-forward, custos, estratégia, baselines, métricas, calibração, gate, ciclo de vida, sombra |
| `versionamento-e-reprodutibilidade.md` | versões de modelo, snapshots, reprodução |
| `sinais.md` | conteúdo, limiares, emissão, prazo, imutabilidade, apuração, avisos |
| `monitoramento-desempenho.md` | forward test, degradação, carteira simulada, prontidão comercial |
| `interface-web.md` | telas do painel interno |
| `requisitos-nao-funcionais.md` | operação, integridade, reprodutibilidade, desempenho, implantação |

## 11. Índice de IDs

**Próximos IDs livres:** RN-052, RF-062, RNF-019. IDs nunca são reaproveitados.

### Regras de negócio (51)
| ID | Título | Arquivo |
|----|--------|---------|
| RN-001 | Universo de ativos | dados-mercado |
| RN-002 | Candle D1 e fuso horário | dados-mercado |
| RN-003 | Ajuste por eventos corporativos | dados-mercado |
| RN-004 | Calendário de negociação | dados-mercado |
| RN-005 | Qualidade de dados e quarentena | dados-mercado |
| RN-006 | Dados ponto no tempo | dados-mercado |
| RN-007 | Fonte de dados e licenciamento | dados-mercado |
| RN-008 | Fonte de referência e par de cripto | dados-mercado |
| RN-009 | Reconciliação com fonte secundária | dados-mercado |
| RN-010 | Alvo da previsão e horizonte | modelos-e-backtest |
| RN-011 | Features ponto no tempo | modelos-e-backtest |
| RN-012 | Walk-forward com purge e holdout | modelos-e-backtest |
| RN-013 | Registro de experimentos | modelos-e-backtest |
| RN-014 | Execução simulada e custos | modelos-e-backtest |
| RN-015 | Estratégia de avaliação econômica | modelos-e-backtest |
| RN-016 | Baselines obrigatórios | modelos-e-backtest |
| RN-017 | Métricas obrigatórias | modelos-e-backtest |
| RN-018 | Calibração das probabilidades | modelos-e-backtest |
| RN-019 | Gate de aceitação do modelo | modelos-e-backtest |
| RN-020 | Ciclo de vida do modelo | modelos-e-backtest |
| RN-021 | Período sombra | modelos-e-backtest |
| RN-022 | Versão de modelo imutável | versionamento-e-reprodutibilidade |
| RN-023 | Snapshot de dados | versionamento-e-reprodutibilidade |
| RN-024 | Reprodutibilidade | versionamento-e-reprodutibilidade |
| RN-025 | Conteúdo do sinal | sinais |
| RN-026 | Limiares de direção | sinais |
| RN-027 | Elegibilidade, frequência, prazo e não emissão | sinais |
| RN-028 | Registro imutável dos sinais | sinais |
| RN-029 | Apuração do resultado | sinais |
| RN-030 | Linguagem e avisos | sinais |
| RN-031 | Métricas de forward test | monitoramento-desempenho |
| RN-032 | Degradação e descalibração | monitoramento-desempenho |
| RN-033 | Separação backtest x forward test | monitoramento-desempenho |
| RN-034 | Carteira simulada | monitoramento-desempenho |
| RN-035 | Prontidão para comercialização | monitoramento-desempenho |
| RN-036 | Uso interno e local | interface-web |
| RN-037 | Fonte única dos números | interface-web |
| RN-038 | Exportação | interface-web |
| RN-039 | Diário de anotações | interface-web |
| RN-040 | Universo cripto ponto no tempo e rebalanceamento | universo-cripto |
| RN-041 | Exclusões e base de contagem do top 100 | universo-cripto |
| RN-042 | Fonte de capitalização x fonte de preço | universo-cripto |
| RN-043 | Elegibilidade diária para sinal | universo-cripto |
| RN-044 | Saída, deslistagem e morte com sinal aberto | universo-cripto |
| RN-045 | Faixas de liquidez e custos diferenciados | universo-cripto |
| RN-046 | Avaliação com sinais dependentes | modelos-e-backtest |
| RN-047 | Janelas de geração e prazos limite | operacao-notebook |
| RN-048 | Computador desligado: sem sinal retroativo | operacao-notebook |
| RN-049 | Prova de pontualidade: relógio e âncora externa | operacao-notebook |
| RN-050 | Forward test preliminar x oficial | operacao-notebook |
| RN-051 | Backup e resiliência no notebook | operacao-notebook |

### Requisitos funcionais (61)
| ID | Título | Arquivo |
|----|--------|---------|
| RF-001 | Configurar universo de ativos | dados-mercado |
| RF-002 | Ingestão D1 de ações | dados-mercado |
| RF-003 | Ingestão D1 de cripto | dados-mercado |
| RF-004 | Carga histórica | dados-mercado |
| RF-005 | Eventos corporativos e série ajustada | dados-mercado |
| RF-006 | Validação e quarentena | dados-mercado |
| RF-007 | Calendário de pregão B3 | dados-mercado |
| RF-008 | Versionamento e reprocessamento de dados | dados-mercado |
| RF-009 | Alertas de falha de ingestão | dados-mercado |
| RF-010 | Relatório de qualidade de dados | dados-mercado |
| RF-011 | Pipeline de features ponto no tempo | modelos-e-backtest |
| RF-012 | Testes anti-vazamento | modelos-e-backtest |
| RF-013 | Treino walk-forward | modelos-e-backtest |
| RF-014 | Backtest com custos | modelos-e-backtest |
| RF-015 | Cálculo de baselines | modelos-e-backtest |
| RF-016 | Diagnóstico de calibração | modelos-e-backtest |
| RF-017 | Relatório de backtest | modelos-e-backtest |
| RF-018 | Avaliação do gate e promoção | modelos-e-backtest |
| RF-019 | Registro de experimentos | modelos-e-backtest |
| RF-020 | Gestão de estados do modelo | modelos-e-backtest |
| RF-021 | Registro de modelos | versionamento-e-reprodutibilidade |
| RF-022 | Snapshots de dados | versionamento-e-reprodutibilidade |
| RF-023 | Reprodução de execuções e sinais | versionamento-e-reprodutibilidade |
| RF-024 | Gerar sinais diários | sinais |
| RF-025 | Gravação imutável com cadeia de hashes | sinais |
| RF-026 | Apurar sinais vencidos | sinais |
| RF-027 | Registrar errata | sinais |
| RF-028 | Verificação de integridade | sinais |
| RF-029 | Relatório sombra x backtest | monitoramento-desempenho |
| RF-030 | Métricas diárias de forward test | monitoramento-desempenho |
| RF-031 | Carteira simulada e baselines | monitoramento-desempenho |
| RF-032 | Central de alertas | monitoramento-desempenho |
| RF-033 | Suspensão automática | monitoramento-desempenho |
| RF-034 | Avaliação de prontidão comercial | monitoramento-desempenho |
| RF-035 | Estrutura geral e navegação | interface-web |
| RF-036 | Painel de sinais atuais | interface-web |
| RF-037 | Detalhe do sinal | interface-web |
| RF-038 | Gráfico de preço com sinais | interface-web |
| RF-039 | Histórico de sinais | interface-web |
| RF-040 | Desempenho real | interface-web |
| RF-041 | Carteira simulada x baselines | interface-web |
| RF-042 | Calibração | interface-web |
| RF-043 | Backtests por versão | interface-web |
| RF-044 | Comparação entre versões | interface-web |
| RF-045 | Modelos | interface-web |
| RF-046 | Saúde dos dados | interface-web |
| RF-047 | Alertas e prontidão comercial | interface-web |
| RF-048 | Diário de anotações | interface-web |
| RF-049 | Exportação CSV | interface-web |
| RF-050 | Reconstituição mensal do universo cripto | universo-cripto |
| RF-051 | Composição histórica e teste de sobrevivência | universo-cripto |
| RF-052 | Catálogo de classificação e mapeamento | universo-cripto |
| RF-053 | Elegibilidade diária | universo-cripto |
| RF-054 | Captura de spread e preço de publicação | universo-cripto |
| RF-055 | Detecção de deslistagem | universo-cripto |
| RF-056 | Tela do universo cripto | interface-web |
| RF-057 | Métricas com dependência entre sinais | modelos-e-backtest |
| RF-058 | Agendamento automático no Windows | operacao-notebook |
| RF-059 | Agenda esperada, dias perdidos e pontualidade | operacao-notebook |
| RF-060 | Âncora externa e verificação de relógio | operacao-notebook |
| RF-061 | Backup externo e restauração verificada | operacao-notebook |

### Requisitos não funcionais (18)
| ID | Título |
|----|--------|
| RNF-001 | Pontualidade e confiabilidade dos jobs |
| RNF-002 | Ambiente de execução (notebook; migração recomendada) |
| RNF-003 | Imutabilidade no armazenamento |
| RNF-004 | Determinismo e tolerância de reprodução |
| RNF-005 | Backup e recuperação |
| RNF-006 | Tempo e calendário |
| RNF-007 | Precisão numérica |
| RNF-008 | Qualidade e testes das regras |
| RNF-009 | Observabilidade |
| RNF-010 | Desempenho |
| RNF-011 | Implantação simples |
| RNF-012 | Usabilidade e idioma |
| RNF-013 | Retenção |
| RNF-014 | Documentação técnica mínima |
| RNF-015 | Custo de operação |
| RNF-016 | Limites de requisição das APIs externas |
| RNF-017 | Armazenamento |
| RNF-018 | Convivência com o uso pessoal do notebook |

## 12. Riscos principais

1. **Modelo não supera baselines** (provável no primeiro ciclo). Mitigação: gate rigoroso e honesto; tratar como resultado, não como falha do processo.
2. **Overfitting de backtest** por muitas tentativas. Mitigação: holdout único, registro de experimentos, forward test obrigatório.
3. **Vazamento sutil** (ajuste retroativo de preços, scaler, limiar escolhido no teste). Mitigação: RN-011, RF-012.
4. **Qualidade/termos de fontes gratuitas** (eventos corporativos falhos, proibição de uso comercial). Mitigação: reconciliação, quarentena; revalidar com fonte licenciada antes de vender.
5. **Falsa significância em cripto:** ~100 sinais por dia muito correlacionados com o BTC. Contar sinais em vez de datas faria um modelo que só acompanha o BTC parecer excelente. Mitigação: bootstrap em blocos de datas, IC, alfa em relação ao BTC, recortes por faixa (RN-046) e forward test de cripto de 9 meses (RN-035).
6. **Viés de sobrevivência e histórico de capitalização:** o histórico gratuito de capitalização é limitado (365 dias no plano Demo da CoinGecko), e dados de pares deslistados podem faltar. Mitigação: composição ponto no tempo, teste de sobrevivência, cobertura mínima de 95% (G1), compra pontual de histórico ou universo aproximado rotulado (Q-18).
7. **Operação no notebook:** a janela de cripto é curta e noturna (21:05–00:00 BRT, 7 dias por semana), e a meta de 98% de pontualidade dificilmente será atingida no notebook. Mitigação: sem sinal retroativo, âncora externa, calendário de dias perdidos, forward test preliminar x oficial e migração para servidor antes do marco (RN-047 a RN-050; Q-21, Q-22).
8. **Perda do notebook ou dos dados:** mitigação com backup externo criptografado após cada execução e âncoras independentes (RN-051).
9. **Custos subestimados em moedas pequenas:** spread e slippage altos nas faixas B e C. Mitigação: custos por faixa, spread capturado no forward test e teste com custos dobrados (RN-045, G9).
7. **Enquadramento regulatório** na comercialização (CVM 19/20/30, cripto, LGPD) e custo da licença B3 podem mudar o modelo de negócio — validar com jurídico em paralelo ao período de testes.
