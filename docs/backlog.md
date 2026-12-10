# Backlog — MVP "Previsão confiável e comprovada"

**Versão:** 1.1 — 2026-12-10 (repriorização: fatia M1A "Primeira tela com dados reais", pedido do fundador; ver 2.6)
**Responsável:** product-owner
**Base:** requisitos v0.2 (`docs/requisitos/`, 51 RN, 61 RF, 18 RNF)
**Contexto:** MVP interno, sem controle de acesso nem nada comercial. Roda no notebook Windows do fundador. Objetivo: provar, com forward test de meses acompanhado por interface web, se a previsão é confiável (RN-035) antes de vender.

---

## 1. Como ler este backlog

- A **ordem das histórias é a prioridade global**. Marcos (M1 a M6) agrupam histórias com um objetivo comum.
- Nenhuma história é G. Histórias grandes já foram quebradas em P ou M.
- **Em andamento** fica vazio até o engenheiro pegar a próxima. No máximo 2 histórias em andamento ao mesmo tempo.
- Spikes têm prazo fixo (timebox). O resultado é um ADR e um parecer, não código de produção.
- Dúvidas de regra de negócio vão para a seção 7. Nenhuma história inventa regra.

### 1.1 Definição de pronto (DoP padrão, vale para todas as histórias)

1. Critérios de aceite atendidos e cobertos por **testes automatizados** (pytest) passando.
2. Regras de negócio testadas com **fixtures calculadas à mão**; cobertura ≥ 90% nos módulos de regras (RNF-008).
3. Suíte anti-vazamento verde no CI, quando a história toca features, treino, backtest ou sinais (RF-012).
4. Timestamps em UTC com fuso explícito; logs estruturados com `run_id` (RNF-006, RNF-009).
5. Sem segredos no repositório; configuração por arquivo versionado e variáveis de ambiente (RNF-011).
6. README e documentação técnica atualizados; ADR registrado quando houver decisão técnica (RNF-014).
7. Parecer do `revisor-codigo` em `docs/reviews/` com resultado **APROVADO** e sem achados bloqueantes.
8. Aceite do PO registrado neste arquivo (move para "Concluídas" com data).

Quando uma história tem DoP específica, ela **soma** à DoP padrão.

---

## 2. Decisões de priorização

### 2.1 Ações primeiro, cripto depois (concordo com a recomendação)

Entregamos primeiro a **fatia vertical completa para ações** (dados → features sem vazamento → backtest com baselines e gate → sinais imutáveis → forward test → telas) e depois estendemos para cripto top 100. Motivos:

1. **O relógio do forward test é o recurso mais escasso.** Ações exigem 40 pregões de sombra (RN-021) e depois 6 meses de forward test oficial (RN-035). Cada semana sem sinais gravados atrasa a decisão de vender. A fatia de ações chega ao forward test muito antes que a de cripto.
2. **Ações não dependem de nenhuma pergunta em aberto.** Cripto depende de Q-17 (exchange, resolvida por spike), Q-18 (histórico de capitalização, decisão de custo do fundador) e Q-21 (notebook ligado à noite). Ações têm janela de ~15 h, recuperável pela manhã (RN-047), compatível com o notebook.
3. **Toda a infraestrutura de medição é reaproveitada por cripto:** registro imutável, âncora, apuração, métricas com dependência, carteira simulada, gate e interface. Cripto entra como extensão, com risco menor.
4. **Cripto não acelera a prova estatística.** Com 100 moedas o número de sinais cresce, mas a amostra efetiva é o número de datas independentes (RN-046), que é igual para as duas classes. E cripto exige 9 meses (RN-035).
5. **O pipeline de cripto é bem mais pesado e arriscado** (universo ponto no tempo, exclusões, mapeamento, deslistagem, elegibilidade, viés de sobrevivência). Descobrir esses riscos cedo é feito pelo spike US-003, sem bloquear ações.

### 2.2 Spikes de risco no início

Três spikes curtos logo após a fundação: fontes de ações (Q-14), exchange e agregador de cripto (Q-17 e insumo de custo para Q-18) e agendamento com despertar no Windows (insumo para Q-21). Os dois últimos não bloqueiam ações, mas dão ao fundador a informação de que ele precisa para responder Q-18 e Q-21 enquanto o time avança.

### 2.3 Forward test antes da interface completa

O M3 coloca o forward test de ações para rodar (pela CLI e por relatórios) **antes** das telas. A interface só lê valores já calculados e armazenados (RN-037), então nada se perde: quando as telas ficarem prontas, já haverá semanas de sinais para mostrar. Os itens de proteção do registro (âncora, backup, bloqueio de sinal retroativo, integridade) vêm **antes** de começar a gravar sinais de verdade.

### 2.4 Ponto de decisão honesto no fim do M2

US-035 executa a primeira avaliação completa do modelo de ações contra baselines, com gate. É provável que o primeiro modelo **não** passe (risco 1 da visão). Esse resultado vale mais que qualquer tela e será apresentado ao fundador sem afrouxar o gate (Q-03). O que acontece com o forward test se o modelo reprovar é a dúvida **D-01** (seção 7), que precisa de resposta do consultor antes do fim do M2.

### 2.5 Pontuação por marco (valor × urgência × redução de risco ÷ esforço)

| Marco | Valor | Urgência | Redução de risco | Esforço | Leitura |
|-------|-------|----------|------------------|---------|---------|
| M1 Fundação e dados de ações | Alto (pré-requisito de tudo) | Alta | Alta (dados e fontes) | Médio | Primeiro: sem dado confiável nada tem valor |
| M2 Backtest honesto de ações | Muito alto (responde "funciona?") | Alta | Muito alta (vazamento, overfitting) | Alto | Segundo: prova ou refuta valor cedo |
| M3 Sinais e forward test de ações | Muito alto (evidência real) | Muito alta (relógio) | Alta (integridade, pontualidade) | Alto | Terceiro: começa a contar o tempo |
| M4 Interface web | Alto (visibilidade do fundador) | Média | Baixa | Alto | Quarto: lê o que já está sendo gravado |
| M5 Cripto top 100 | Alto | Média (depende de Q-18/Q-21) | Alta, mas só depois das respostas | Muito alto | Quinto: extensão sobre base pronta |
| M6 Operação e robustez | Médio | Baixa a média | Média | Baixo | Sexto: fecha lacunas antes do marco oficial |

### 2.6 Repriorização v1.1: primeira tela com dados reais (M1A), antes do resto do M1

**Pedido do fundador (2026-12-10), depois de testar a US-001:** "preciso de tela, quero uma pra ver as coisas, já pode implementar uma interface bem feita com base em outros sistemas semelhantes do mercado".

**Decisão:** aceito antecipar uma **fatia vertical pequena** (M1A, US-091 a US-099 mais US-005 e US-008 trazidas para cima), e **não** o M4 inteiro. Motivos:
1. **Honestidade é inegociável.** Não há dados de mercado, modelo nem sinais. A interface só pode mostrar o que existe de verdade: preços reais coletados, com a origem visível, e execuções de jobs. Tudo o que depende de modelo (sinais, desempenho, calibração, backtest, carteira, prontidão) aparece em **estado vazio honesto**, explicando o que falta. **Nenhum dado fictício, de exemplo ou aleatório** é exibido, nem esmaecido ou rotulado "exemplo" (regra da fatia, coberta por teste automatizado nas US-092 e US-099).
2. **Pouco desperdício.** US-005 e US-008 já eram as próximas do M1 e são a base de qualquer dado; a coleta (US-094) antecipa partes de US-009 e US-013 sem duplicar; o esqueleto (US-092), o gráfico (US-097) e a saúde (US-098) absorvem partes de US-050, US-056 e US-053. O trabalho realmente novo é o mini-spike (US-093), a coleta provisória de BTC/ETH (US-095), a lista de ativos (US-096) e os estados vazios (US-099).
3. **Ganho real de produto:** o fundador passa a ver os dados que alimentarão o modelo, e a decisão de stack de interface (ADR-005) sai cedo, quando é barata.
4. **Custo assumido:** o início do M2 e, portanto, do relógio do forward test (2.1) atrasa pelo tamanho do trabalho novo (aprox. 1 M + 3 P). O resto da interface continua depois do M3 (2.3 permanece válido).

**Pré-requisitos técnicos (achados do re-review da US-001):** N3 (redator de segredos) antes da primeira chamada a API externa e N1 (classificação total de tabelas) antes da primeira tabela imutável (a tabela versionada de candles da US-008). Os dois entram na **US-091**, primeira história da fatia.

**Pontuação (valor × urgência × redução de risco ÷ esforço):** US-091 (valor médio, urgência alta, risco alto, esforço P) → primeiro; US-092/US-093 (valor alto para o fundador, decisão de stack e de fonte cedo, P/M) → em paralelo logo depois; US-005/US-008/US-094 (pré-requisito de qualquer preço real) → em sequência; telas com dados (US-096 a US-098) → depois; US-095 (cripto provisório) e US-099 (estados vazios) → menor valor marginal, podem ser cortadas sem quebrar a fatia.

---

## 3. Marcos (incrementos)

| Marco | Objetivo | Histórias | Qtde | Critério de saída |
|-------|----------|-----------|------|-------------------|
| **M1A — Primeira tela com dados reais** (antecipado na v1.1) | Interface local no ar com preços D1 reais das 15 ações (e BTC/ETH provisórios), origem do dado visível, saúde das execuções e telas de modelo em estado vazio honesto | US-091 a US-099, mais US-005 e US-008 (vindas do M1) | 9 novas + 2 movidas | Fundador abre a interface em localhost e vê lista de ativos, gráfico de candles e saúde com dados reais; nenhuma tela mostra dado fictício (teste) |
| **M1 — Fundação e dados de ações** | Projeto de pé, decisões de risco tomadas em ADR e 15 ações da B3 com dados D1 confiáveis, ponto no tempo, versionados, desde 2010 | US-001 a US-017 (US-005 e US-008 executadas no M1A) | 17 | Relatório de qualidade mostra ≥ 98% de dias válidos por ação; quarentena e reconciliação ativas (O1) |
| **M2 — Backtest honesto de ações** | Saber, com walk-forward sem vazamento, custos e baselines, se o modelo de ações supera alternativas triviais | US-018 a US-035 | 18 | Relatório SIMULADO completo com gate G1–G11 avaliado e decisão do fundador registrada (O2) |
| **M3 — Sinais e forward test de ações** | Gravar sinais diários de forma imutável, ancorada e pontual no notebook, apurar e medir (forward test PRELIMINAR) | US-036 a US-049 | 14 | Geração diária agendada rodando, sinais ancorados, apurados, métricas e carteira calculadas; backup externo ativo (O3) |
| **M4 — Interface web interna** | O fundador acompanha sinais, desempenho real x backtest, calibração, saúde e prontidão pela interface | US-050 a US-066 | 17 | Todas as telas de ações no ar em localhost, com rótulos e aviso de risco (O5); prontidão C1–C11 calculada (O4) |
| **M5 — Cripto top 100** | Estender a fatia vertical para o top 100 cripto ponto no tempo, sem viés de sobrevivência | US-067 a US-085 | 19 | Backtest de cripto com gate G1–G13; sinais diários de cripto gravados no prazo (se Q-21 permitir); tela do universo |
| **M6 — Operação e robustez** | Proteções automáticas, revalidação, migração testada, desempenho medido e documentação | US-086 a US-090 | 5 | Suspensão automática ativa; restauração em VM Linux comprovada; RNF-010 medido |
| **Total** | | | **99** | |

**Dependências externas por marco:**
- M1 a M4: nenhuma pergunta do fundador bloqueia. Q-06 (lista de ações) e Q-23 (destino da âncora e do backup) seguem o padrão adotado.
- M2/M3: D-01 precisa de resposta do consultor antes de US-035 terminar, porque define se o forward test começa mesmo com o modelo reprovado.
- M5: US-071 depende de Q-18 (com alternativa explícita). US-082 depende de Q-21 (bloqueada se a resposta for "não"; o resto do M5 segue).

---

## 4. Em andamento

- **US-001 — Fundação do projeto e ADR de stack** — engenheiro-software, iniciada em 2026-12-10. Parecer `docs/reviews/2026-12-10-US-001.md`: **APROVADO COM RESSALVAS**, sem bloqueantes no código (re-review b07c56b). **Não aceita ainda** pelo PO (DoP item 7): faltam os achados **5** (bootstrap em clone limpo com Docker, executado pelo fundador ou pelo engenheiro com Docker aberto) e **6** (remoto, CI verde, *branch protection* e PR que falha de propósito), que dependem do fundador. N1 e N3 saíram desta história e viraram a **US-091**. Com o adendo APROVADO, a US-001 vai para "Concluídas".
- **US-091 a US-099 (fatia M1A)** — engenheiro-software, iniciadas em 2026-12-10, implementadas em sequência (um commit por história), aguardando parecer do revisor. Não concluídas: aceite é do PO.
- **Próxima para o engenheiro: US-091** (ver M1A). Em seguida, US-092 e depois US-093. Enquanto a US-001 ocupar uma vaga esperando o fundador, o engenheiro pega uma história por vez; depois do aceite da US-001, US-092 e US-093 podem andar em paralelo (limite de 2 em andamento).

---

## 5. Próximas (ordem de prioridade)

---

### M1 — Fundação e dados de ações

### US-001 — Fundação do projeto e ADR de stack
**Como** engenheiro, **quero** um repositório estruturado, com stack definida em ADR, banco, migrações, testes, CI e um executor de jobs, **para** que todas as histórias seguintes tenham uma base comum, reproduzível e fácil de migrar.
**Requisitos:** RNF-002 (documentação do ambiente), RNF-004 (lockfile, runtime registrado), RNF-006, RNF-008 (CI), RNF-009, RNF-011, RNF-014 (README), RNF-015
**Critérios de aceite:**
- Dado o ADR-001, quando lido, então registra linguagem, banco de dados (PostgreSQL/TimescaleDB ou alternativa justificada, considerando Windows 11 nativo x contêiner e a futura migração para Linux), framework web/API interna, gerenciador de dependências com lockfile e estimativa de custo mensal abaixo do teto da Q-10 (R$ 300).
- Dado uma máquina Windows 11 limpa com os pré-requisitos do README, quando as instruções são seguidas, então o banco sobe, as migrações rodam e `pytest` passa em até 30 min de trabalho.
- Dado um job de exemplo executado pelo executor de jobs, quando termina, então existe log estruturado com `run_id`, início, fim, duração, status e nº de itens, e um registro da execução no banco.
- Dado duas execuções simultâneas do mesmo job, quando disparadas, então apenas uma processa e a outra termina sem efeito (trava).
- Dado qualquer timestamp gravado, quando lido, então está em UTC com fuso explícito (teste automatizado).
- Dado o repositório, quando varrido pelo detector de segredos do CI/pre-commit, então nenhum segredo é encontrado.
- Dado o CI, quando um teste falha, então a mudança não é integrada.
**Definição de pronto:** DoP padrão + ADR-001 aprovado pelo revisor.
**Estimativa:** M
**Justificativa da prioridade:** pré-requisito de todas as histórias; decisões de stack e de banco são caras de mudar depois e afetam a imutabilidade (RNF-003) e a migração (RNF-002).

---

### M1A — Primeira tela com dados reais (antecipado na v1.1, ver 2.6)

**Ordem da fatia:** US-091 → US-092 → US-093 → US-005 → US-008 → US-094 → US-095 → US-096 → US-097 → US-098 → US-099.
US-092 não depende de dados e pode andar em paralelo com US-093/US-005/US-008. US-096 a US-098 dependem de US-094. US-095 e US-099 podem ser cortadas sem quebrar a fatia.

**Regra da fatia (vale para todas as histórias M1A):** nenhum dado fictício, de exemplo, aleatório ou "ilustrativo" é exibido na interface ou gravado no banco oficial. Fixtures existem só nos testes. Todo preço exibido mostra a origem (fonte e data/hora da coleta) e o estado de validação ("não validado" até a US-010; "provisória" para BTC/ETH).

**DoP adicional para histórias de tela (US-092, US-096 a US-099):** capturas de tela de cada tela entregue anexadas ao parecer do revisor; conferência em Chrome, Edge e Firefox recentes com largura ≥ 1366 px (RNF-012); teste automatizado de renderização com banco vazio e com fixture.

### US-091 — Pendências da fundação antes de dados externos: classificação total de tabelas (N1) e redator de segredos (N3)
**Como** fundador, **quero** que nenhuma tabela nova fique sem classificação de imutabilidade e que nenhuma credencial de API vaze em logs ou no banco, **para** começar a coletar dados externos e gravar séries versionadas sem abrir brechas na imutabilidade e no sigilo.
**Requisitos:** RNF-003, RNF-011, RNF-009; achados **N1** e **N3** do parecer `docs/reviews/2026-12-10-US-001.md` (adendo b07c56b)
**Critérios de aceite:**
- Dado o schema `public`, quando o teste permanente roda, então toda tabela (exceto `alembic_version`) está em `IMMUTABLE_TABLES` ou em `MUTABLE_TABLES` com justificativa escrita (hoje: `job_runs`); uma tabela não classificada deixa o teste vermelho (controle negativo).
- Dado uma tabela fora de `MUTABLE_TABLES`, quando o papel da aplicação tem UPDATE ou DELETE nela, inclusive por coluna (`GRANT UPDATE (coluna)`), então o teste fica vermelho (controle negativo).
- Dado cada caso de falso negativo do achado N3 — campo de log com nome sensível (`api_key=...` e aninhado `{"token": ...}`), chave entre aspas em repr ou JSON (`{'api_key': ...}`, `{"apikey": ...}`, `{'X-API-Key': ...}`), `bearer` em minúsculas, forma codificada (`client_secret%3D...`) e senha com `@` em URL —, quando passa pelo log ou por `job_runs.error_message`, então o valor sai mascarado (um teste por caso).
- Dado texto comum (`items_processed=5`, mensagens do PostgreSQL de chave duplicada e de autenticação), quando passa pelo redator, então continua legível.
**Fora do escopo:** N2, N4 e N5 (MENOR) podem entrar se couberem no tamanho P; não são condição de aceite. N5 e o achado 7 continuam ligados à história de RF-059 (US-039/US-053).
**Definição de pronto:** DoP padrão + parecer do revisor marcando N1 e N3 como resolvidos.
**Estimativa:** P
**Justificativa da prioridade:** pré-requisito duro da fatia: N3 antes da primeira chamada a API externa (US-093 em diante) e N1 antes da primeira tabela imutável (candles versionados, US-008). Barato (o revisor estima ~15 linhas para N1) e fecha a dívida da fundação enquanto o fundador resolve os achados 5 e 6 da US-001.

### US-092 — ADR-005 da interface e esqueleto da aplicação web (leiaute, navegação, tema, componentes)
**Como** fundador, **quero** uma aplicação web local com leiaute, navegação, tema e componentes padronizados, inspirada em padrões consagrados de plataformas de análise de mercado, **para** ter desde já um lugar único para acompanhar o sistema, sobre o qual todas as telas serão construídas.
**Requisitos:** RF-035, RN-030, RN-033, RN-036, RN-037, RN-050, RNF-006, RNF-012, RNF-014; ADR-001 (FastAPI + Uvicorn em 127.0.0.1)
**Critérios de aceite:**
- Dado o ADR-005, quando lido, então registra e justifica: tecnologia de telas (templates no servidor x SPA, considerando time de uma pessoa, notebook Windows e migração para Linux), biblioteca de gráfico de candles e de tabelas com **licença registrada** (compatível com uso comercial futuro; obrigações de atribuição anotadas), custo dentro do teto da Q-10 e o quadro de **padrões de mercado adotados** (lista de ativos com último preço e variação, gráfico de candles com volume, painel de sinais, cartões de métricas, quadro de critérios), descritos como padrões genéricos, **sem** reproduzir marca, logotipo, nome, paleta ou leiaute de um produto específico.
- Dado a configuração padrão, quando o servidor sobe, então só aceita conexões de 127.0.0.1 e ::1; se configurado para outra interface, registra aviso no log e exibe a faixa "acesso sem autenticação habilitado na rede" em todas as telas (teste automatizado).
- Dado o menu, quando aberto, então tem todas as seções do RF-035 na ordem do requisito; a seção sem conteúdo abre uma tela "em construção" que informa qual história a entrega (substituída pelos estados vazios da US-099).
- Dado qualquer tela, quando aberta, então mostra o rótulo **PRELIMINAR (notebook)** (não há marco oficial, RN-050), o aviso de risco da RN-030 e o indicador "última atualização de dados", que mostra "nenhum dado coletado ainda" enquanto não houver coleta.
- Dado o guia de componentes (rota interna documentada), quando aberto, então mostra os componentes padrão: tabela ordenável e filtrável, cartão de métrica, selo de natureza (SIMULADO, REAL, SOMBRA, PRELIMINAR), selo de origem do dado (fonte e data/hora da coleta), selo de validação, estado vazio, estado de erro e faixa global. O guia usa só textos de placeholder sem números de preço ou métrica.
- Dado o cartão de métrica, quando chamado sem natureza, período, n ou "calculado em", então não renderiza o valor e mostra erro de uso (teste; RN-033, RN-037).
- Dado o tema, quando documentado, então tem tokens de cor, tipografia e espaçamento, contraste mínimo WCAG AA e cores de positivo/negativo e acerto/erro sempre acompanhadas de ícone ou texto (RNF-012).
- Dado datas e números, quando exibidos, então estão em pt-BR e horário de Brasília (cripto também em UTC); a interface não calcula métricas (RN-037).
- Dado o banco vazio, quando todas as telas são abertas, então nenhuma mostra valor numérico de preço, métrica ou sinal (teste automatizado; regra da fatia).
- Dado o README, quando seguido, então um comando único sobe a interface e o endereço local é informado.
**Absorve da US-050:** ADR da stack de interface, escuta só local e faixa de rede, menu completo, PRELIMINAR, aviso de risco, pt-BR/horário e "não calcula métricas". **Fica na US-050:** faixa de alertas críticos, faixa de dias perdidos e indicador vermelho de geração atrasada.
**Definição de pronto:** DoP padrão + DoP de telas do M1A + ADR-005 aprovado pelo revisor.
**Estimativa:** M
**Justificativa da prioridade:** é o pedido direto do fundador e a base de todas as telas; a decisão de stack de interface é barata agora e cara depois. Não depende de dados, por isso vem antes da coleta.

### US-093 — Mini-spike: fonte provisória de preços D1 para visualização (15 ações e BTC/ETH)
**Como** PO, **quero** escolher, em timebox curto, uma fonte gratuita cujos termos permitam uso interno, para OHLCV D1 **bruto** das 15 ações e para BTC/USDT e ETH/USDT, **para** começar a mostrar preços reais sem esperar os spikes completos (US-002 e US-003).
**Requisitos:** RN-007, RN-002, RN-008 (sem decidir a exchange de referência), Q-14 (parcial), Q-17 (não decide)
**Critérios de aceite:**
- Dado o ADR-006, quando lido, então registra para ações uma fonte candidata e uma alternativa, com URL/endpoint, termos de uso (link e data da leitura), restrições (uso não comercial, redistribuição), horário típico de disponibilidade após o fechamento, se o OHLCV é bruto ou ajustado (exigido: bruto), limites de requisição e se exige chave.
- Dado BTC/USDT e ETH/USDT, quando avaliados, então o ADR-006 registra uma fonte pública com os mesmos itens e declara explicitamente que a escolha **não** decide a Q-17 nem a exchange de referência da RN-008.
- Dado uma amostra de 1 mês de 3 ações e dos 2 pares, quando comparada com um segundo site público, então as divergências estão anexadas ao ADR.
- Dado o fim do timebox (1 dia), quando o spike termina, então riscos e novas dúvidas são repassados ao PO, sem código de produção e sem chave no repositório.
**Relação com outras histórias:** antecipa a parte "OHLCV bruto de ações" da US-002, que continua necessária (secundária, eventos, CDI, Ibovespa, calendário, divergências em eventos) e **confirma ou substitui** a fonte do ADR-006. Não antecipa a US-003.
**Definição de pronto:** ADR-006 aprovado pelo revisor; dúvidas registradas na seção 7.
**Estimativa:** P (timebox 1 dia)
**Justificativa da prioridade:** sem fonte escolhida não há dado real para mostrar; o timebox curto limita o risco de escolher às pressas, e a US-002 revisa a escolha antes de qualquer modelo.

### US-005 — Catálogo de fontes e universo de ações configurável *(movida do M1 na v1.1)*
**Como** engenheiro, **quero** um catálogo de fontes e um arquivo versionado com o universo de ações validado por schema, **para** que todo dado tenha origem e termos conhecidos e o universo seja rastreável.
**Requisitos:** RN-001 (ações), RN-007, RF-001 (ações)
**Critérios de aceite:**
- Dado o arquivo de configuração, quando carregado, então é validado contra schema (campos obrigatórios, ids únicos, fonte existente no catálogo) e a execução falha se for inválido.
- Dado o universo configurado, quando o sistema lista ações ativas, então retorna exatamente as 15 da versão vigente (lista padrão da Q-06).
- Dado que um ticker muda com data de vigência, quando cadastrado, então o histórico permanece contínuo sob o mesmo id interno.
- Dado que um ativo é removido do universo, quando a função de universo ativo é consultada, então ele não aparece entre os ativos que recebem sinal e seu histórico continua consultável.
- Dado uma série sem fonte registrada no catálogo, quando um job tenta usá-la, então falha com erro explícito.
- Dado uma execução de job, quando registrada, então guarda o hash da configuração de universo usada.
- *(v1.1)* Dado a fonte do ADR-006, quando cadastrada no catálogo, então tem nome, URL/endpoint, termos (link e data da leitura), restrições e a marca "provisória" quando aplicável, para ser exibida na interface.
**Estimativa:** P
**Justificativa da prioridade:** base de identificação de ativos e fontes para toda a ingestão; trazida para o M1A porque a origem visível do dado depende dela.

### US-008 — Armazenamento ponto no tempo de candles com versões e consulta "as of" *(movida do M1 na v1.1)*
**Como** engenheiro, **quero** armazenar candles com `available_at`, fonte e versões, e consultar o estado "como conhecido em" uma data, **para** garantir que nenhuma decisão use dado do futuro.
**Requisitos:** RN-002, RN-006, RF-008, RNF-007, RNF-003
**Critérios de aceite:**
- Dado um candle de ação, quando armazenado, então contém data do pregão, OHLCV com a precisão da fonte, `available_at` em UTC, fonte e versão.
- Dado uma correção de candle, quando gravada, então gera nova versão e a original continua armazenada.
- Dado uma consulta "as of" para a data X, quando executada, então retorna exatamente as versões com `available_at ≤ X`.
- Dado um candle corrigido em D+3, quando consultado "as of" D, então retorna a versão original.
- *(v1.1)* Dado a tabela de versões de candles, quando criada, então está registrada em `IMMUTABLE_TABLES` (somente inclusão) e coberta pelo teste permanente da US-091.
- *(v1.1)* Dado um candle de cripto, quando armazenado, então o mesmo modelo comporta o dia UTC (RN-002) sem mudança de schema.
- *(v1.1)* Dado um candle, quando armazenado, então tem estado de validação; enquanto a US-010 não existir, todo candle fica "não validado" e a consulta de dados válidos (a que features, treino e sinais vão usar) não o retorna.
**Estimativa:** M
**Justificativa da prioridade:** núcleo da proteção contra look-ahead (RN-006); tudo que vem depois lê daqui. Trazida para o M1A para que os primeiros preços reais já nasçam no armazenamento definitivo, sem tabela descartável.

### US-094 — Coleta de preços D1 de ações sob demanda, com origem registrada
**Como** fundador, **quero** rodar pela CLI a coleta do OHLCV bruto D1 das 15 ações para um período, gravando fonte e momento da coleta, **para** ver preços reais na interface e iniciar a base que a ingestão diária vai completar.
**Requisitos:** RF-002 (parcial), RF-004 (parcial), RN-002, RN-006, RN-007, RF-009; ADR-006
**Critérios de aceite:**
- Dado o comando com período (padrão documentado no README), quando executado, então grava pela camada da US-008 um candle por ação e pregão retornado pela fonte, com OHLCV na precisão da fonte, fonte do catálogo e `available_at`.
- Dado um candle do dia coletado no próprio dia, quando gravado, então `available_at` é o momento real da coleta; dado candles de dias anteriores, então `available_at` segue a convenção documentada (data do candle + fechamento + margem) e fica marcado "aproximado" (a mesma convenção que a US-013 usará).
- Dado a reexecução para o mesmo período, quando termina, então não há duplicidade (chave natural com `ON CONFLICT DO NOTHING`, ADR-001); dado um valor alterado pela fonte, então gera nova versão e a original é preservada.
- Dado falha da fonte, quando esgotadas as tentativas com recuo, então a execução registra os ativos com falha, a mensagem redigida (US-091) em `job_runs`, e os ativos coletados com sucesso ficam gravados.
- Dado cada execução, quando registrada em `job_runs`, então tem `run_id`, nº de candles novos, nº de versões novas, ativos com falha e hash da configuração do universo.
- Dado os candles gravados, quando consultados, então nada foi interpolado, preenchido com valor anterior ou ajustado por proventos.
**Fora do escopo (fica onde está):** calendário e feriados, registro de lacunas e alerta das 20:00 BRT (US-009); histórico desde 2010, retomada após interrupção e relatório de cobertura (US-013); validação e quarentena (US-010); agendamento (US-040).
**Estimativa:** M
**Justificativa da prioridade:** primeiro dado real do produto; sem ela as telas M1A ficariam vazias.

### US-095 — Coleta provisória de BTC/USDT e ETH/USDT D1 para visualização
**Como** fundador, **quero** ver BTC e ETH com dados reais na interface, claramente marcados como fonte provisória, **para** acompanhar cripto desde já sem antecipar a decisão da exchange de referência.
**Requisitos:** RN-002 (cripto), RN-007, RN-008, RF-003 (parcial), RNF-016 (parcial); ADR-006
**Critérios de aceite:**
- Dado um candle de 2026-03-10, quando consultado, então seu intervalo é 2026-03-10T00:00:00Z a 2026-03-10T23:59:59Z; só candles fechados são gravados, nunca o candle em formação.
- Dado BTC e ETH, quando cadastrados, então são "ativos de visualização": não pertencem ao universo de ações nem ao universo cripto top 100 e não aparecem em nenhuma lista de ativos que recebem sinal (teste).
- Dado a fonte, quando exibida em qualquer tela, então aparece o rótulo "fonte provisória — exchange de referência ainda não definida (Q-17)".
- Dado a futura definição da exchange de referência (US-003), quando ela entrar, então a série provisória não é misturada nem renomeada como série de referência (RN-008); a referência entra como fonte própria.
- Dado reexecução, quando termina, então não há duplicidade; os limites da fonte são respeitados com margem de 20% e recuo exponencial (sem antecipar o controle central da US-067).
**Relação com outras histórias:** reaproveita o mecanismo da US-094; não absorve a US-073, que trata da exchange de referência e do universo.
**Estimativa:** P
**Justificativa da prioridade:** pedido do fundador de ver cripto; custo baixo sobre a US-094. Pode ser cortada sem quebrar a fatia.

### US-096 — Tela Ativos: lista com último preço, variação e origem do dado
**Como** fundador, **quero** uma lista dos ativos com último preço, variação e origem do dado, **para** ver de relance o que o sistema já coletou.
**Requisitos:** RF-035 (seção Ativos), RN-007, RN-037, RNF-012
**Critérios de aceite:**
- Dado os ativos cadastrados, quando a tela é aberta, então há uma linha por ativo (15 ações e, se a US-095 estiver pronta, BTC/ETH em grupo separado), com ticker, classe, último fechamento bruto, data do pregão (cripto: dia UTC), variação do último fechamento sobre o anterior rotulada "bruta, sem ajuste de proventos", fonte, data/hora da coleta e selo "não validado" ou "provisória" quando aplicável.
- Dado a variação, quando exibida, então foi calculada no servidor a partir dos candles armazenados (não no navegador), é idêntica em qualquer tela que a mostre e confere com fixture calculada à mão (ver D-08).
- Dado um ativo sem candle, quando exibido, então mostra "sem dados coletados", nunca zero nem valor que pareça preço.
- Dado a tabela, quando usada, então ordena por qualquer coluna e filtra por classe; o clique no ativo abre o gráfico (US-097).
- Dado a lista, quando inspecionada, então não é editável pelo usuário (lista de acompanhamento personalizável não está nos requisitos; ver 7.1).
**Estimativa:** P
**Justificativa da prioridade:** é a "tela para ver as coisas" mais direta; depende só da US-094.

### US-097 — Gráfico de candles por ativo (base)
**Como** fundador, **quero** o gráfico de candles D1 de cada ativo com volume, zoom e seleção de período, **para** analisar visualmente os preços reais coletados.
**Requisitos:** RF-038 (parte base), RNF-010, RNF-012, RN-007
**Critérios de aceite:**
- Dado um ativo com candles, quando o gráfico é aberto, então mostra candles D1 brutos, volume, zoom e seletor de período (1M, 6M, 1A, tudo); a dica ao passar o mouse mostra data, OHLCV, fonte, `available_at` e a marca "aproximado" quando houver.
- Dado o gráfico, quando exibido, então a legenda informa a origem e "série bruta: sem ajuste de proventos e desdobramentos; eventos corporativos ainda não carregados".
- Dado um dia sem candle, quando exibido, então aparece como ausência, sem interpolação.
- Dado BTC ou ETH, quando exibidos, então o eixo de datas indica UTC e o rótulo "provisória" aparece.
- Dado que não há sinais, quando o gráfico é aberto, então a área de legenda dos sinais diz "nenhum sinal registrado" e nada é desenhado no lugar.
- Dado todo o histórico carregado de um ativo, quando o gráfico é aberto, então carrega em ≤ 3 s (a medição com 10 anos e sinais fica na US-056).
**Absorve da US-056:** candles D1 brutos, volume, zoom, seleção de período. **Fica na US-056:** marcadores de sinais com resultado, eventos corporativos, série ajustada, janela do horizonte, média móvel do baseline, filtros de versão/estado/direção, escala de cinza dos marcadores, ≤ 3 s com 10 anos.
**Estimativa:** M
**Justificativa da prioridade:** o gráfico de candles é o padrão central de qualquer plataforma de análise e o primeiro lugar onde os sinais vão aparecer.

### US-098 — Saúde dos dados e execuções de jobs (versão inicial)
**Como** fundador, **quero** ver por ativo quando e de onde veio o último dado, e o histórico de execuções dos jobs, **para** saber se a coleta está funcionando.
**Requisitos:** RF-046 (parte), RF-009, RNF-009
**Critérios de aceite:**
- Dado cada ativo, quando exibido, então mostra última data com candle, horário da última coleta, fonte e status da última tentativa (ok ou falha); dado uma falha hoje, então o ativo aparece em vermelho com ícone, mensagem redigida e horário.
- Dado o histórico de execuções (`job_runs`), quando exibido, então mostra job, `run_id`, início, fim, duração, status, nº de itens e erro redigido, com filtro por job e status e paginação.
- Dado uma execução com status `running`, quando exibida, então mostra há quanto tempo está em andamento, sem classificá-la como abandonada (isso depende da história de RF-059; achado 7 da US-001).
- Dado os blocos ainda não disponíveis (lacunas, quarentena, divergências, eventos, cobertura, tarefas agendadas, pontualidade, backup, âncora, relógio, disco, consumo de API), quando a tela é aberta, então aparecem em estado vazio dizendo qual história os entrega.
- Dado o status "atrasado", quando inspecionada a tela, então ele não é exibido nesta versão (depende do calendário B3 e da regra das 20:00 BRT da US-009).
**Absorve da US-053:** última data, horário da última coleta, fonte, falha em vermelho com mensagem e horário, histórico de execuções com `run_id`. **Fica na US-053:** "atrasado", lacunas, quarentena, divergências, eventos, cobertura, operação (tarefas, calendário, pontualidade, backup, âncora, relógio), disco e consumo de API.
**Estimativa:** M
**Justificativa da prioridade:** dá ao fundador a primeira visão de confiabilidade (o dado chegou? de onde?), coerente com o objetivo de provar confiabilidade.

### US-099 — Telas de sinais, desempenho, modelos e afins com estado vazio honesto
**Como** fundador, **quero** que as seções Sinais atuais, Histórico de sinais, Desempenho real, Carteira simulada, Calibração, Backtests, Modelos, Alertas, Prontidão comercial, Diário e Universo cripto já existam com o leiaute de referência e expliquem o que falta, **para** enxergar o caminho até a prova sem ver números que ainda não existem.
**Requisitos:** RF-036, RF-039, RF-040, RF-041, RF-042, RF-043, RF-044, RF-045, RF-047, RF-048, RF-056 (só leiaute e estado vazio), RN-030, RN-033, RN-037, RN-050
**Critérios de aceite:**
- Dado cada tela, quando aberta, então tem o leiaute de referência (blocos, colunas e cartões nomeados como no RF correspondente, sem valores) e um estado vazio que diz o que a tela vai mostrar, por que está vazia e quais histórias faltam (IDs do backlog). Exemplo para Sinais atuais: "Nenhum modelo foi treinado nem avaliado ainda. Pelas regras atuais, sinais só são gerados por um modelo que passou no gate de aceitação (em sombra ou aprovado)."
- Dado qualquer uma dessas telas, quando renderizada, então não aparece nenhum número de métrica, probabilidade, sinal, curva ou gráfico com eixos que sugiram valor zero; não há dado de exemplo, nem esmaecido nem rotulado "exemplo" (teste automatizado).
- Dado os blocos onde a natureza será exigida, quando exibidos, então os rótulos SIMULADO, REAL, SOMBRA e PRELIMINAR já aparecem nos cabeçalhos (RN-033, RN-050).
- Dado as telas de sinais e desempenho, quando abertas, então mostram o aviso da RN-030.
- Dado as histórias que trarão os dados (US-051, US-054, US-055, US-057 a US-061, US-063, US-066, US-084), quando entregues, então substituem o estado vazio e podem ajustar o leiaute.
**Absorve da US-050:** as telas "em construção" das seções do RF-035 (passam a ser estados vazios explicativos). Não absorve critérios de dados de nenhuma história do M4.
**Estimativa:** M
**Justificativa da prioridade:** atende o pedido de "ver as telas" sem inventar números e mostra ao fundador, em cada tela, o que falta para a prova. Último da fatia porque não traz dado novo.

---

### M1 — Fundação e dados de ações (continuação)

### US-002 — Spike: fontes de dados de ações, eventos, CDI, Ibovespa e calendário (Q-14)
**Como** PO, **quero** saber quais fontes gratuitas fornecem OHLCV bruto, eventos corporativos, CDI, Ibovespa e calendário B3, com termos de uso, horário de disponibilidade e qualidade, **para** construir o pipeline de ações sem retrabalho.
**Requisitos:** RN-007, RN-009, RN-003, RN-004, RN-015 (CDI), Q-14
**Critérios de aceite:**
- Dado o spike concluído, quando lido o ADR-002, então para cada tipo de dado há fonte primária e secundária, URL/endpoint, termos de uso (link e data da leitura), restrições conhecidas, horário típico de disponibilidade após o fechamento e origem dos dados (para avaliar falsa independência, RN-009).
- Dado 3 ações com desdobramento, grupamento ou dividendo conhecidos, quando comparadas primária e secundária em uma amostra de 3 meses, então o relatório de divergências está anexado ao ADR.
- Dado o fim do timebox (2 dias úteis), quando o spike termina, então riscos e novas dúvidas estão listados e repassados ao PO (sem código de produção).
**Definição de pronto:** ADR-002 aprovado pelo revisor; dúvidas registradas na seção 7.
**Estimativa:** P (timebox 2 dias)
**Justificativa da prioridade:** risco de dados alto (risco 4 da visão); define US-009, US-012, US-013, US-014 e US-016.
**Nota v1.1:** recebe o ADR-006 (US-093) como insumo e deve **confirmar ou substituir** a fonte provisória de OHLCV de ações. Se substituir, a troca é mudança de catálogo registrada (sem modelo afetado, pois nenhum existe ainda), e os candles da fonte anterior continuam armazenados com a fonte original.

### US-003 — Spike: exchange de referência e agregador de capitalização cripto (Q-17; insumo para Q-18)
**Como** fundador, **quero** uma comparação objetiva de exchanges e agregadores, com o custo cotado do histórico de capitalização, **para** decidir a Q-18 com informação e destravar o M5.
**Requisitos:** RN-008, RN-042, RN-040 (histórico), RN-007, RNF-016, Q-17, Q-18
**Critérios de aceite:**
- Dado ao menos 2 exchanges acessíveis do Brasil, quando comparadas no ADR-003, então o ADR mostra: nº de pares /USDT líquidos, existência de arquivo histórico que inclua pares deslistados (verificado em amostra de ≥ 5 pares deslistados conhecidos), endpoints de status de par e de bid/ask, limites de requisição e termos de uso.
- Dado o agregador, quando avaliado, então o ADR registra limites do plano gratuito (histórico, cota mensal), categorias disponíveis para as exclusões da RN-041, **custo cotado** do plano pago de entrada por 1–2 meses e o que se perde com a alternativa "universo aproximado por volume".
- Dado o resultado, quando entregue ao fundador, então ele tem o insumo para responder a Q-18 (custo x alternativa).
**Definição de pronto:** ADR-003 aprovado pelo revisor; resumo para o fundador registrado na seção 7 (Q-18).
**Estimativa:** P (timebox 2 dias)
**Justificativa da prioridade:** maior risco de dados do MVP (viés de sobrevivência, risco 6). Não bloqueia ações, mas a resposta do fundador à Q-18 depende do custo cotado; quanto antes, melhor.

### US-004 — Spike: agendamento e despertar no Windows (insumo para Q-21)
**Como** fundador, **quero** saber se o meu notebook acorda da suspensão e executa uma tarefa às 21:05 BRT de forma confiável, **para** responder a Q-21 com base em teste real.
**Requisitos:** RF-058, RN-047, RNF-018, Q-21
**Critérios de aceite:**
- Dado o notebook em suspensão com temporizadores de despertar permitidos, quando uma tarefa de teste é agendada para 21:05 BRT, então o registro mostra se o computador despertou e executou, em pelo menos 3 noites (incluindo cenário com tampa fechada e na bateria, se aplicável).
- Dado o fim do spike, quando lido o documento, então lista as configurações necessárias (plano de energia, "executar assim que possível", gatilho ao logon/desbloqueio, repetição a cada 15 min, prioridade baixa) e as limitações (hibernação, desligado, Modern Standby).
**Definição de pronto:** relatório do spike em `docs/adr/` (ADR-004) aprovado pelo revisor; resumo para o fundador registrado na seção 7 (Q-21).
**Estimativa:** P (timebox 1 dia de esforço, distribuído em 3 noites)
**Justificativa da prioridade:** a Q-21 é de prioridade alta e define se o forward test de cripto é viável no notebook. Custo baixo, informação valiosa.

> **US-005 — movida para o M1A (v1.1).**

### US-006 — Registro de alertas (base)
**Como** engenheiro, **quero** um registro central de alertas com severidade e status, operável pela CLI, **para** que falhas de dados e de operação nunca fiquem silenciosas.
**Requisitos:** RF-032 (criação, listagem, reconhecimento e resolução), RF-009 (infraestrutura)
**Critérios de aceite:**
- Dado um componente que cria um alerta, quando gravado, então tem severidade (info, atenção, crítico), origem, data, descrição e status "aberto".
- Dado um alerta, quando reconhecido ou resolvido pela CLI, então o registro guarda quem, quando e, na resolução, o comentário.
- Dado uma tentativa de resolver sem comentário, quando executada, então é recusada.
**Estimativa:** P
**Justificativa da prioridade:** quase todas as histórias seguintes geram alertas. O envio externo fica em US-045.

### US-007 — Calendário de pregões B3
**Como** engenheiro, **quero** o calendário de pregões da B3 com funções de "n-ésimo pregão seguinte" e "próximo pregão", **para** que ingestão, prazos, validade e apuração respeitem feriados.
**Requisitos:** RN-004, RF-007, RNF-006
**Critérios de aceite:**
- Dado o calendário do ano corrente, quando consultado um feriado nacional ou de São Paulo, então o dia aparece como sem pregão.
- Dado um sinal de ação com h = 5 emitido numa quinta-feira antes de feriado na segunda, quando calculada a validade, então termina no 5º pregão seguinte, pulando o feriado.
- Dado uma sexta-feira ou véspera de feriado, quando consultado o "próximo pregão", então retorna o pregão correto (base do prazo da RN-047).
- Dado que o calendário do ano seguinte não está carregado até 1º de dezembro, quando a verificação diária roda, então cria alerta (US-006).
**Estimativa:** P
**Justificativa da prioridade:** usado por ingestão, alvo, prazos e apuração; barato e fundamental.

> **US-008 — movida para o M1A (v1.1).**

### US-009 — Ingestão diária D1 de ações
**Como** engenheiro, **quero** um job idempotente que colete o OHLCV bruto do dia para as 15 ações, com novas tentativas e registro de lacunas, **para** ter os dados do pregão disponíveis para a geração de sinais.
**Requisitos:** RF-002, RN-002, RN-005 (lacunas), RN-048 (backfill sem sinal), RF-009
**Já entregue pela US-094 (v1.1, não repetir):** coleta do OHLCV bruto com fonte e `available_at`, idempotência por chave natural, novas tentativas com recuo, `available_at` = momento real da coleta. Esta história reaproveita aquele coletor e acrescenta o comportamento diário.
**Critérios de aceite:**
- Dado um dia de pregão, quando o job diário roda, então grava um candle por ação com `available_at` e fonte (via coletor da US-094).
- Dado um feriado da B3, quando o job roda, então não cria candle e não registra lacuna.
- Dado falha da fonte, quando esgotadas as tentativas, então registra a lacuna e cria alerta.
- Dado que às 20:00 BRT de um dia de pregão faltam candles, quando a verificação roda, então cria alerta listando os ativos faltantes.
- Dado que o job roda depois de a janela de geração terminar, quando coleta o candle, então grava com `available_at` igual ao momento real da coleta (backfill permitido, sem sinal retroativo).
**Estimativa:** P *(era M; parte absorvida pela US-094)*
**Justificativa da prioridade:** pré-requisito da geração diária.

### US-010 — Validação de qualidade e quarentena automática (ações)
**Como** engenheiro, **quero** que todo candle de ação passe pelas validações da RN-005 e vá para quarentena quando inválido ou suspeito, **para** que dado ruim nunca chegue a modelo, sinal ou apuração.
**Requisitos:** RN-005 (regras 1 a 4 para ações), RF-006 (parte automática)
**Critérios de aceite:**
- Dado um candle com high < low, quando ingerido, então vai para quarentena com motivo e não aparece nas consultas de dados válidos.
- Dado um candle com preço ≤ 0 ou volume < 0, quando ingerido, então vai para quarentena.
- Dado uma queda de 40% sem evento corporativo registrado, quando ingerido, então vai para quarentena como suspeito.
- Dado uma queda de 40% em dia com evento corporativo registrado, quando ingerido, então não é marcado como suspeito por variação.
- Dado data duplicada ou fora do calendário, quando ingerido, então é marcado como inválido.
- Dado um dia de pregão sem candle, quando a validação roda, então a lacuna é registrada e nada é interpolado nem preenchido com o último valor.
**Estimativa:** M
**Justificativa da prioridade:** objetivo O1 (dados confiáveis); bloqueia o uso dos dados em modelos.

### US-011 — Decisões de quarentena via CLI
**Como** engenheiro, **quero** aprovar, corrigir ou descartar candles em quarentena pela CLI, com justificativa obrigatória, **para** liberar dados revisados mantendo trilha de decisão.
**Requisitos:** RF-006, RN-006, RNF-003 (decisões sobre dados imutáveis)
**Critérios de aceite:**
- Dado um candle em quarentena, quando aprovado com justificativa, então passa a valer e a decisão fica registrada (quem, quando, motivo) no log de decisões de dados.
- Dado uma tentativa de aprovar sem justificativa, quando executada, então é recusada.
- Dado uma correção manual, quando salva, então gera nova versão e a original continua armazenada.
- Dado o log de decisões de dados, quando se tenta alterar ou apagar um registro, então a operação é recusada.
**Estimativa:** P
**Justificativa da prioridade:** sem saída da quarentena, a carga histórica (US-013) ficaria travada.

### US-012 — Reconciliação com fonte secundária (ações)
**Como** engenheiro, **quero** comparar diariamente o fechamento bruto de cada ação com uma fonte secundária, **para** medir a confiabilidade da fonte primária e barrar divergências.
**Requisitos:** RN-009 (ações)
**Critérios de aceite:**
- Dado o fechamento de PETR4 de 30,00 na primária e 30,40 na secundária (1,3%), quando a reconciliação roda, então o candle vai para quarentena com motivo "divergência entre fontes".
- Dado que a fonte secundária está indisponível, quando a reconciliação roda, então o candle segue as demais validações e o registro indica "não reconciliado".
- Dado o histórico (backfill), quando reconciliado, então gera relatório de divergências sem bloquear automaticamente.
- Dado o catálogo de fontes, quando consultado, então registra a origem de cada fonte.
**Estimativa:** P
**Justificativa da prioridade:** completa a qualidade de dados de ações (O1). Depende do ADR-002 (US-002).

### US-013 — Carga histórica de ações desde 2010 com relatório de cobertura
**Como** engenheiro, **quero** carregar o histórico das 15 ações desde 2010-01-01 (ou da listagem), com as mesmas validações da ingestão diária, **para** ter base suficiente para treino walk-forward e backtest.
**Requisitos:** RF-004 (ações), RN-005, RN-006, RN-009
**Critérios de aceite:**
- Dado o backfill concluído, quando gerado o relatório de cobertura, então informa por ativo primeira e última data, nº de candles, nº de lacunas e nº em quarentena.
- Dado os candles históricos, quando registrados, então `available_at` segue a convenção documentada (data do candle + fechamento + margem) e está marcado como "aproximado".
- Dado uma interrupção no meio da carga, quando reexecutada, então continua sem duplicidade.
**Nota v1.1:** a convenção de `available_at` "aproximado" e a coleta por período já existem desde a US-094; esta história estende o período até 2010-01-01 (ou a listagem), aplica as validações (US-010/US-011/US-012) e entrega retomada e relatório de cobertura.
**Estimativa:** M
**Justificativa da prioridade:** sem histórico não há backtest (M2).

### US-014 — Eventos corporativos ponto no tempo
**Como** engenheiro, **quero** ingerir proventos, desdobramentos, grupamentos e bonificações com `available_at`, **para** ajustar séries e apurar retornos sem usar eventos ainda não conhecidos.
**Requisitos:** RF-005 (ingestão), RN-003, RN-006
**Critérios de aceite:**
- Dado um evento, quando ingerido, então registra tipo, data ex, fator ou valor, `available_at` e fonte.
- Dado um evento anunciado em D+10 com data ex em D+20, quando consultado "as of" D+5, então o evento não aparece.
- Dado um evento novo, quando ingerido, então a série bruta permanece intacta.
- Dado uma correção de evento, quando gravada, então gera nova versão e preserva a original.
**Estimativa:** M
**Justificativa da prioridade:** pré-requisito da série ajustada, que é a base de modelos, backtest e apuração.

### US-015 — Série ajustada versionada
**Como** engenheiro, **quero** gerar e versionar a série ajustada a partir da bruta e dos eventos, **para** que modelos, backtests e apuração usem retornos corretos.
**Requisitos:** RF-005, RN-003, RN-006
**Critérios de aceite:**
- Dado um desdobramento 1:2 em D, quando a série ajustada é recalculada, então os preços anteriores a D ficam divididos por 2 e o retorno em D não mostra queda artificial de ~50%.
- Dado um dividendo com data ex em D, quando calculado o retorno ajustado entre D-1 e D, então o provento está incorporado.
- Dado um conjunto de teste com ao menos um desdobramento, um grupamento e um dividendo, quando a série é gerada, então confere com os valores calculados à mão (tolerância 0,01%).
- Dado um evento novo, quando a série é recalculada, então gera nova versão e a anterior continua consultável "as of".
**Estimativa:** M
**Justificativa da prioridade:** erro de ajuste distorce backtest e apuração (risco da RN-003).

### US-016 — Séries de referência: CDI e Ibovespa
**Como** engenheiro, **quero** armazenar o CDI diário e o Ibovespa D1 ponto no tempo, com fonte no catálogo, **para** remunerar o caixa da estratégia e calcular regime de mercado e beta.
**Requisitos:** RN-015 (caixa a CDI), RN-017 e RN-046 (Ibovespa: regime e beta), RN-023 (CDI no snapshot)
**Critérios de aceite:**
- Dado o CDI diário da fonte pública do Banco Central, quando ingerido, então fica armazenado com `available_at` e fonte registrada no catálogo.
- Dado o Ibovespa, quando ingerido, então fica armazenado como série de referência, que não recebe sinal.
- Dado uma reexecução, quando termina, então não há duplicidade.
**Estimativa:** P
**Justificativa da prioridade:** necessário para o backtest (M2). Ver dúvida D-02 sobre o Ibovespa.

### US-017 — Relatório de qualidade de dados
**Como** fundador, **quero** um relatório de qualidade por ativo, **para** saber se os dados estão aptos para treino e quais fontes e restrições estão em uso.
**Requisitos:** RF-010, RN-005, RN-007, RN-009
**Critérios de aceite:**
- Dado o comando de relatório para um período, quando executado, então produz arquivo (HTML ou Markdown) e resumo no terminal com cobertura, % de dias válidos, lacunas, quarentena e motivo, divergências de reconciliação, eventos aplicados, fontes e restrições de uso.
- Dado um ativo com menos de 98% de dias válidos no período, quando o relatório é gerado, então ele aparece como "inapto para treino".
**Estimativa:** P
**Justificativa da prioridade:** fecha o M1 com evidência objetiva do O1 e alimenta o critério G1 do gate.

---

### M2 — Backtest honesto de ações

### US-018 — Snapshots de dados imutáveis
**Como** engenheiro, **quero** criar snapshots "as of" uma data, com id e hash do conteúdo, **para** que todo treino e backtest seja rastreável e reproduzível.
**Requisitos:** RN-023, RF-022, RNF-017 (deduplicação)
**Critérios de aceite:**
- Dado o comando de snapshot para uma data, quando executado, então cria id, data "as of" e hash do conteúdo (candles, eventos, série ajustada, CDI).
- Dado um snapshot, quando seu conteúdo é recarregado, então o hash coincide com o registrado.
- Dado um snapshot alterado indevidamente, quando a verificação roda, então reporta divergência de hash.
- Dado um snapshot referenciado por modelo, relatório ou sinal, quando se tenta apagá-lo, então a operação é recusada.
- Dado dois snapshots consecutivos, quando armazenados, então não há cópia integral duplicada (deduplicação medida e registrada).
**Estimativa:** M
**Justificativa da prioridade:** reprodutibilidade (RN-024) depende disso; precisa existir antes do primeiro treino.

### US-019 — Catálogo de features e pipeline ponto no tempo
**Como** cientista de dados, **quero** um catálogo versionado de features e um pipeline que as calcule para uma data de decisão só com dados disponíveis naquela data, **para** evitar look-ahead.
**Requisitos:** RN-011, RF-011
**Critérios de aceite:**
- Dado cada feature, quando registrada no catálogo, então tem nome, fórmula, janela, fontes e versão.
- Dado uma feature que usa o nível de preço ajustado, quando o catálogo é validado, então a feature é rejeitada.
- Dado uma data de decisão D, quando o pipeline roda, então registra a versão dos dados ("as of") e a versão do catálogo usadas.
- Dado a mesma data, versão de dados e versão de catálogo, quando o pipeline roda duas vezes, então produz features idênticas.
- Dado o conjunto inicial de features (escolha do engenheiro, invariante a escala, documentada), quando revisado, então todas as janelas olham só para trás.
**Estimativa:** M
**Justificativa da prioridade:** núcleo do modelo; regra inegociável de ausência de look-ahead.

### US-020 — Alvo e divisão walk-forward com purge e holdout
**Como** cientista de dados, **quero** o cálculo do alvo e um divisor walk-forward com purge e holdout, **para** que treino e teste nunca se contaminem.
**Requisitos:** RN-010, RN-012
**Critérios de aceite:**
- Dado fechamento ajustado 10,00 em T e 10,20 em T+5, quando calculado o alvo, então alvo = 1; dado retorno exatamente 0, então alvo = 0.
- Dado um feriado entre T e T+5, quando calculado o alvo, então T+5 é o 5º pregão seguinte.
- Dado a configuração de ações, quando o divisor gera as janelas, então usa janela expansiva com treino mínimo de 5 anos, retreino a cada 63 pregões e purge de pelo menos h períodos.
- Dado um treino cujo último rótulo depende do fechamento de D, quando a janela de teste é montada, então seu primeiro ponto é posterior a D.
- Dado a data de corte, quando o divisor roda, então os últimos 12 meses ficam como holdout, fora de todas as janelas.
- Dado a lista de janelas, quando exportada, então mostra datas de treino, purge e teste sem sobreposição.
- Dado qualquer tentativa de divisão aleatória (shuffle ou k-fold comum), quando executada, então falha.
**Estimativa:** M
**Justificativa da prioridade:** proteção central contra vazamento e overfitting (riscos 2 e 3 da visão).

### US-021 — Suíte automatizada anti-vazamento
**Como** cientista de dados, **quero** uma suíte que rode em todo treino, backtest e no CI, **para** detectar vazamento temporal automaticamente.
**Requisitos:** RF-012, RN-011, RN-012, RN-018
**Critérios de aceite:**
- Dado o teste de truncamento, quando as features de T são calculadas com dados até T e com o histórico completo, então são idênticas.
- Dado o teste de perturbação do futuro, quando preços posteriores a T são alterados aleatoriamente, então features e previsões de T não mudam.
- Dado uma feature propositalmente com vazamento (retorno de T+1), quando a suíte roda, então falha e identifica a feature.
- Dado um scaler ou calibrador ajustado com datas de teste, quando o pipeline roda, então falha com erro de vazamento.
- Dado a verificação de datas, quando roda, então confirma o purge e que nenhum rótulo de treino depende de preço do período de teste.
- Dado um backtest cuja suíte falhou, quando executado, então o resultado fica marcado "inválido (G2 reprovado)".
**Estimativa:** M
**Justificativa da prioridade:** precisa existir antes do primeiro treino para que nenhum resultado seja contaminado.

### US-022 — Registro de experimentos
**Como** fundador, **quero** que toda execução de treino ou backtest seja registrada, inclusive as descartadas, **para** saber quantas tentativas levaram ao modelo e julgar o risco de overfitting.
**Requisitos:** RF-019, RN-013
**Critérios de aceite:**
- Dado qualquer execução de treino ou backtest, quando termina com sucesso ou falha, então existe registro com id único, configuração, commit, versão dos dados, métricas e artefatos.
- Dado um "projeto de modelo", quando consultado, então mostra o número de experimentos e a distribuição dos Sharpes obtidos.
**Estimativa:** P
**Justificativa da prioridade:** precisa estar ativo antes dos primeiros experimentos, senão a contagem fica incompleta.

### US-023 — Treino walk-forward do modelo inicial com calibração
**Como** cientista de dados, **quero** treinar o modelo em janelas walk-forward, com hiperparâmetros e calibração ajustados só no treino, **para** obter previsões fora da amostra honestas.
**Requisitos:** RF-013, RN-010, RN-012, RN-018, RN-026 (limiares fixos da versão), RNF-004
**Critérios de aceite:**
- Dado o ADR do algoritmo, quando lido, então justifica a escolha de um modelo inicial simples e interpretável.
- Dado a configuração de treino, quando executada, então gera um modelo por janela e um modelo final treinado com todos os dados até a data de corte, excluindo o holdout.
- Dado hiperparâmetros e calibrador, quando ajustados, então usam apenas validação temporal dentro da janela de treino.
- Dado uma semente fixa, quando o treino é reexecutado com os mesmos dados e configuração, então as previsões coincidem (diferença ≤ 1e-6).
- Dado o fim do treino, quando consultado, então as previsões fora da amostra (data, ativo, `prob_up`) estão salvas e vinculadas ao experimento.
**Estimativa:** M
**Justificativa da prioridade:** primeiro modelo; insumo do backtest. Ver D-04 sobre o modelo final e o holdout.

### US-024 — Simulador de execução, custos e estratégia long/flat (ações)
**Como** fundador, **quero** um backtest que simule execução realista com custos e a estratégia padrão, **para** medir o valor econômico dos sinais.
**Requisitos:** RN-014 (ações), RN-015, RF-014, RNF-007
**Critérios de aceite:**
- Dado um sinal de ALTA em T, quando simulada a operação, então a entrada é a abertura de T+1 acrescida de slippage e a saída é o fechamento de T+h (nunca o fechamento de T).
- Dado uma ida e volta em ação de R$ 10.000 com os parâmetros padrão, quando calculados os custos, então o total é R$ 16,00.
- Dado um ativo sem negociação em T+1, quando simulado, então a operação é descartada e contabilizada.
- Dado h = 5 e sinais ALTA, ALTA, NEUTRO, ALTA, BAIXA, quando calculada a exposição, então é 3/5 do capital do ativo; sinal BAIXA gera exposição zero.
- Dado caixa não alocado, quando simulado, então rende o CDI diário.
- Dado o cenário sintético de preço crescente constante com sinal sempre ALTA, quando simulado, então coincide com o cálculo manual, custos incluídos.
- Dado o backtest, quando concluído, então produz série diária de patrimônio, posições, operações e custos por ativo.
**Estimativa:** M
**Justificativa da prioridade:** sem custos realistas o resultado é enganoso (P-09 da visão).

### US-025 — Variantes do backtest: custos dobrados, IR estimado e long/short informativo
**Como** fundador, **quero** ver o resultado também com custos dobrados, depois de IR estimado e na variante long/short, **para** avaliar a robustez do resultado.
**Requisitos:** RN-014 (impostos e sensibilidade), RN-015 (variante long/short), RF-014
**Critérios de aceite:**
- Dado um backtest, quando concluído, então traz métricas brutas, líquidas de custos, líquidas de custos e IR estimado (15% sobre ganho líquido mensal, sem isenção) e com custos dobrados.
- Dado a variante long/short, quando calculada, então aparece marcada como "informativa" e separada da estratégia principal.
**Estimativa:** P
**Justificativa da prioridade:** necessária para o critério G9 do gate.

### US-026 — Baselines de ações
**Como** fundador, **quero** comparar o modelo com buy & hold, média móvel de 50 períodos e taxa base, nas mesmas condições, **para** saber se o modelo supera alternativas triviais.
**Requisitos:** RN-016 (itens 1 a 3), RF-015
**Critérios de aceite:**
- Dado um backtest de modelo, quando concluído, então os três baselines estão calculados no mesmo período, universo, execução e custos, vinculados ao mesmo id de execução.
- Dado o baseline de média móvel, quando calculado, então usa a abertura de T+1 e os mesmos custos e tranches do modelo.
- Dado o baseline de taxa base, quando calculado, então prevê sempre a direção mais frequente no treino com probabilidade igual à frequência de alta do treino.
**Estimativa:** P
**Justificativa da prioridade:** o produto só tem valor se superar baselines (P-09).

### US-027 — Métricas de previsão e diagnóstico de calibração
**Como** cientista de dados, **quero** calcular as métricas de previsão e o diagnóstico de calibração por classe, ativo e janela, **para** avaliar acerto e confiabilidade das probabilidades.
**Requisitos:** RN-017 (previsão), RN-018, RF-016
**Critérios de aceite:**
- Dado uma fixture com valores conhecidos, quando calculadas acurácia direcional (só não neutros), taxa base, cobertura, Brier, Brier skill score, log loss e ECE com 10 faixas, então coincidem com os valores de referência (tolerância 1e-6).
- Dado a curva de confiabilidade, quando gerada, então mostra as 10 faixas e o nº de amostras por faixa.
- Dado uma faixa com menos de 30 amostras, quando exibida, então é sinalizada "amostra insuficiente".
**Estimativa:** M
**Justificativa da prioridade:** critérios G4 e G5 do gate.

### US-028 — Métricas econômicas
**Como** fundador, **quero** as métricas econômicas da estratégia por classe, ativo e janela, **para** comparar retorno e risco com os baselines.
**Requisitos:** RN-017 (econômicas)
**Critérios de aceite:**
- Dado uma fixture conhecida, quando calculados retorno acumulado e anualizado, volatilidade, Sharpe anualizado (252 períodos, excesso sobre o CDI), drawdown máximo e duração, taxa de acerto, ganho médio e perda média, nº de operações, giro e custos totais, então coincidem com a referência (tolerância 1e-6).
- Dado um backtest, quando concluído, então as métricas existem por classe, por ativo e por janela walk-forward.
**Estimativa:** P
**Justificativa da prioridade:** critérios G6, G7, G8 e G9 do gate.

### US-029 — Métricas com dependência entre sinais (núcleo)
**Como** fundador, **quero** que a significância seja medida por datas (bootstrap em blocos) e que o poder de ordenação (IC) seja medido, **para** não confundir acompanhar o mercado com habilidade.
**Requisitos:** RN-046 (itens 1, 2, 3, 5 regime e 6), RF-057 (núcleo), RN-017 (transversais de ações)
**Critérios de aceite:**
- Dado o conjunto sintético da RN-046 (modelo que só acerta a direção do índice), quando avaliado, então |IC médio| < 0,02 e o p-valor por bootstrap em blocos é maior que o do teste binomial ingênuo.
- Dado um conjunto de sinais, quando calculado, então reporta nº de datas independentes, p-valor e IC 95% por bootstrap em blocos de datas (blocos ≥ h, 10.000 reamostragens) para acurácia, Sharpe e IC.
- Dado uma data com menos de 10 ativos, quando calculado o IC, então a data é excluída do IC e contada no relatório.
- Dado cada data, quando calculada, então existe a taxa base condicionada (fração de ativos que subiram naquela data).
- Dado o recorte de regime, quando calculado, então usa Ibovespa acima ou abaixo da média móvel de 200 dias ponto no tempo; alfa e beta em relação ao Ibovespa são calculados como informativos, com beta de 90 dias só com dados passados.
- Dado uma semente fixa, quando o bootstrap é reexecutado, então os resultados são idênticos.
- Dado a biblioteca, quando usada pelo backtest e pelo forward test, então é a mesma implementação.
**Estimativa:** M
**Justificativa da prioridade:** critérios G3, G4 e G11; evita falsa significância (risco 5). Recortes específicos de cripto ficam em US-079.

### US-030 — Registro de modelos e versões imutáveis
**Como** engenheiro, **quero** registrar cada versão de modelo com todos os metadados obrigatórios de forma imutável, **para** rastrear qualquer sinal até código, dados, features e parâmetros.
**Requisitos:** RN-022, RF-021
**Critérios de aceite:**
- Dado uma versão, quando registrada, então tem id único e todos os metadados da RN-022 (classe, horizonte, ativos, commit, versão do catálogo de features, configuração, semente, snapshot e data de corte, limiares, custos, hashes do artefato e do calibrador, relatório e gate).
- Dado uma versão com metadado faltando, quando se tenta tirá-la de rascunho, então a operação é recusada.
- Dado uma versão registrada, quando se tenta sobrescrever artefato ou metadados, então a operação é recusada.
- Dado o registro, quando consultado por id, classe, horizonte e estado, então retorna as versões correspondentes.
**Estimativa:** M
**Justificativa da prioridade:** base do relatório, do gate e dos sinais.

### US-031 — Ciclo de vida do modelo e transições via CLI
**Como** engenheiro, **quero** gerenciar os estados do modelo pela CLI com transições validadas e registradas, **para** que só versões autorizadas emitam sinais oficiais.
**Requisitos:** RN-020 (estados e transições), RF-020, RNF-003 (transições imutáveis)
**Critérios de aceite:**
- Dado um modelo em rascunho, quando se tenta movê-lo para aprovado, então a transição é recusada.
- Dado um novo modelo aprovado para (ações, h = 5), quando promovido, então o anterior passa automaticamente a aposentado; nunca há mais de um aprovado por (classe, horizonte).
- Dado qualquer transição, quando registrada, então guarda quem, quando e motivo; o histórico é listado em ordem cronológica e não pode ser alterado.
- Dado um modelo suspenso, quando reativado sem justificativa, então a operação é recusada.
**Estimativa:** P
**Justificativa da prioridade:** necessário para promoção (US-033) e para a geração de sinais (US-037).

### US-032 — Relatório de backtest
**Como** fundador, **quero** um relatório completo e imutável do backtest de cada versão, rotulado SIMULADO, **para** decidir sobre o modelo com todas as evidências.
**Requisitos:** RF-017, RN-013, RN-016, RN-017, RN-018, RN-033, RN-046, RN-006 (limitação do histórico aproximado)
**Critérios de aceite:**
- Dado um backtest concluído, quando o relatório é gerado, então contém versão, configuração, janelas walk-forward, métricas do modelo e dos baselines lado a lado, curva de patrimônio, drawdown, calibração, resultados por ativo e por janela, sensibilidade a custos, nº de experimentos e distribuição dos Sharpes, nº de datas independentes, p-valor por bootstrap, IC, recorte por regime e limitações dos dados (ex.: `available_at` aproximado, fontes gratuitas).
- Dado o relatório, quando aberto, então está rotulado "SIMULADO" e cada critério aplicável do gate aparece com valor medido, limite e aprovado/reprovado.
- Dado o relatório, quando salvo, então é imutável e vinculado à versão do modelo.
- Dado um backtest cuja suíte anti-vazamento falhou, quando o relatório é gerado, então aparece como "inválido".
**Estimativa:** M
**Justificativa da prioridade:** é o artefato que responde "o modelo funciona?".

### US-033 — Gate de aceitação, holdout e promoção
**Como** fundador, **quero** que o gate G1–G13 aplicável seja avaliado automaticamente e que a promoção exija minha justificativa, **para** que nenhum modelo vá a sinal oficial sem cumprir os critérios.
**Requisitos:** RN-019 (G1–G11 para ações), RF-018, RN-012 (holdout único), RN-020, RN-021 (bloqueio de aprovação sem sombra)
**Critérios de aceite:**
- Dado uma versão que cumpre todos os critérios exceto G10, quando a promoção é solicitada, então é recusada e o resultado indica G10.
- Dado uma versão que cumpre todos os critérios, quando promovida sem justificativa humana, então a promoção é recusada.
- Dado uma alteração dos limites do gate, quando salva, então fica registrada com autor, data e motivo, e versões já aprovadas mantêm a versão de limites com que foram aprovadas.
- Dado que o holdout de uma versão já foi consultado, quando se tenta consultá-lo de novo, então o sistema bloqueia ou exige justificativa registrada, e o contador aumenta.
- Dado uma promoção bem-sucedida, quando concluída, então o registro tem versão, estado anterior e novo, responsável, data, justificativa e hash do relatório.
- Dado uma versão em_validacao, quando promovida a sombra, então o gate precisa estar aprovado; a passagem de sombra a aprovado é bloqueada até a regra da US-048 ser cumprida.
**Estimativa:** M
**Justificativa da prioridade:** sem o gate o processo não é honesto (O2).

### US-034 — Reprodução de treino e backtest
**Como** engenheiro, **quero** reexecutar um treino ou backtest a partir dos seus registros e comparar com o original, **para** provar que os números são reproduzíveis.
**Requisitos:** RN-024, RF-023 (treino e backtest), RNF-004
**Critérios de aceite:**
- Dado um relatório de backtest antigo, quando o comando de reprodução roda na mesma máquina, então acurácia, Brier, Sharpe e drawdown coincidem dentro de 1e-6 e o resultado da reprodução é registrado.
- Dado uma execução, quando registrada, então guarda versão do runtime e hash do lockfile.
**Estimativa:** P
**Justificativa da prioridade:** credibilidade dos resultados antes de decidir sobre o modelo.

### US-035 — Primeira avaliação honesta da versão candidata de ações
**Como** fundador, **quero** o primeiro relatório completo da versão candidata de ações, com gate e holdout avaliados uma única vez, **para** decidir com evidência se o modelo supera os baselines.
**Requisitos:** RN-019, RN-013, RN-033, RN-012 (holdout)
**Critérios de aceite:**
- Dado o relatório de qualidade de dados, quando consultado, então as 15 ações estão aptas (G1) ou a inaptidão está explicada.
- Dado a versão candidata, quando avaliada, então o relatório SIMULADO completo existe, o gate está avaliado e o holdout foi consultado uma única vez.
- Dado o resultado, quando apresentado ao fundador, então a decisão (promover a sombra, nova iteração ou encerrar a linha) fica registrada com justificativa.
- Dado um resultado reprovado, quando registrado, então os limites do gate não são alterados para "fazer passar" (Q-03) e os próximos experimentos ficam registrados (RN-013).
**Definição de pronto:** DoP padrão + parecer do PO registrado nesta seção com o resultado do gate.
**Estimativa:** P
**Justificativa da prioridade:** ponto de decisão do MVP. Depende da resposta à D-01 para saber se o M3 opera com modelo em sombra.

---

### M3 — Sinais e forward test de ações (PRELIMINAR, notebook)

### US-036 — Registro append-only com cadeia de hashes
**Como** fundador, **quero** que sinais, não emissões, erratas e apurações fiquem num registro somente de inclusão, encadeado por hashes e protegido no banco, **para** que adulterações sejam impossíveis ou detectáveis.
**Requisitos:** RN-028, RF-025, RNF-003, RNF-013
**Critérios de aceite:**
- Dado um sinal gravado, quando se executa UPDATE ou DELETE com o usuário da aplicação, então o banco recusa (teste automatizado para sinais, não emissões, erratas, apurações, transições de modelo, decisões de dados e versões de modelo).
- Dado cada registro, quando gravado, então contém `prev_hash` e `hash`.
- Dado gravações concorrentes, quando ocorrem, então a cadeia permanece linear e válida.
- Dado um registro alterado diretamente no armazenamento, quando a verificação roda, então aponta o primeiro registro inconsistente.
- Dado qualquer rotina de limpeza, quando executada, então não remove registros retidos indefinidamente (teste automatizado).
**Estimativa:** M
**Justificativa da prioridade:** precisa existir antes do primeiro sinal real (O3).

### US-037 — Geração diária de sinais de ações com prazo e não emissão
**Como** fundador, **quero** que, após a ingestão validada, cada modelo aprovado ou em sombra gere um sinal por ação ou um registro de não emissão com motivo, **para** medir o modelo sem lacunas silenciosas.
**Requisitos:** RF-024 (ações), RN-025, RN-026, RN-027, RN-047 (ações)
**Critérios de aceite:**
- Dado um dia de pregão com dados válidos e um modelo aprovado ou em sombra, quando o job roda, então grava 15 sinais com todos os campos da RN-025 e `deadline_at` = 09:30 BRT do próximo pregão.
- Dado um sinal sem campo obrigatório, quando se tenta gravá-lo, então a gravação é recusada.
- Dado `prob_up` = 0,62, quando classificado, então `confidence` = 0,62 e direção ALTA; dado 0,55 → ALTA, 0,5499 → NEUTRO, 0,45 → BAIXA.
- Dado o candle de VALE3 em quarentena, quando a geração roda, então grava não emissão `dado_invalido` para VALE3 e emite normalmente os demais.
- Dado falha em um ativo, quando o job termina, então os demais têm sinal e o ativo com falha tem não emissão `falha_execucao`.
- Dado um modelo suspenso, quando a geração roda, então grava não emissão `modelo_suspenso`.
- Dado reexecução no mesmo dia, quando termina, então não há sinal duplicado.
- Dado um sinal gravado após `deadline_at`, quando registrado, então é marcado "atrasado".
**Estimativa:** M
**Justificativa da prioridade:** coração do forward test.

### US-038 — Verificação de relógio e âncora externa
**Como** fundador, **quero** que a hora do notebook seja verificada antes de gerar e que o hash de cada lote seja enviado para fora do notebook, **para** provar que os sinais existiam antes do prazo.
**Requisitos:** RN-049, RF-060, RN-028 (âncora por execução), RN-027 (no prazo exige âncora); destino padrão da Q-23 (repositório git remoto privado)
**Critérios de aceite:**
- Dado relógio local 5 min adiantado, quando a geração vai rodar, então não gera, grava `falha_execucao` ("relógio dessincronizado") e cria alerta crítico.
- Dado o fim de cada geração, quando a âncora é enviada, então o hash do último registro, a quantidade de sinais e o horário ficam no destino externo, e o carimbo devolvido é gravado com o lote.
- Dado sinais gravados às 23:50 e âncora confirmada às 23:51 antes do prazo, quando verificados, então são "no prazo".
- Dado falha de rede, quando a rede volta antes do prazo, então a âncora é enviada e os sinais ficam no prazo; quando volta depois, os sinais são marcados "atrasado (âncora fora do prazo)".
- Dado o fim do dia, quando consultado, então existe o arquivo de âncora do dia.
**Estimativa:** M
**Justificativa da prioridade:** sem âncora, nenhum sinal do notebook vale como evidência (RN-049).

### US-039 — Agenda esperada, dias perdidos e bloqueio de sinal retroativo
**Como** fundador, **quero** que, ao ligar o notebook, o sistema registre como perdidos os itens cujo prazo passou e nunca gere sinal retroativo, **para** que desligamentos não contaminem o forward test.
**Requisitos:** RN-048, RF-059 (cálculo), RN-027, RN-047, RNF-001
**Critérios de aceite:**
- Dado o notebook ligado às 08:40 BRT de uma terça de pregão, quando a geração de segunda roda, então os sinais são gravados no prazo.
- Dado o notebook ligado às 09:45 BRT, quando a recuperação roda, então nenhum sinal de segunda é gerado e são gravadas não emissões `ambiente_indisponivel` com `detected_at` e motivo.
- Dado qualquer tentativa, pela CLI ou por código, de gerar sinal com `deadline_at` passado, quando executada, então é recusada com erro.
- Dado o notebook desligado de sexta 20:00 a segunda 10:00 BRT, quando religado, então os candles de sexta são coletados, a não emissão de sexta é gravada e nenhum sinal de sexta é criado.
- Dado um mês de operação, quando calculada a pontualidade por classe, mês e modelo, então `inelegivel` fica fora do cálculo e `ambiente_indisponivel` e `falha_execucao` contam como fora do prazo.
- Dado dias perdidos, quando registrados, então ficam "não reconhecidos" até o reconhecimento pela CLI (a faixa na interface vem na US-050).
- Dado a CLI, quando inspecionada, então não existe comando para pular um dia.
**Estimativa:** M
**Justificativa da prioridade:** protege a honestidade do forward test no notebook (P-14).

### US-040 — Agendamento automático no Windows (jobs de ações e diários)
**Como** fundador, **quero** que as tarefas diárias sejam instaladas e verificadas no Agendador de Tarefas, com recuperação e baixa prioridade, **para** que o sistema rode sozinho sem atrapalhar meu uso do notebook.
**Requisitos:** RF-058, RN-047, RN-048, RNF-001, RNF-018
**Critérios de aceite:**
- Dado o script de instalação, quando executado, então cria as tarefas de ingestão e geração de ações, apuração e métricas, backup e verificação de integridade, com "executar assim que possível", despertar, gatilho ao logon/desbloqueio, repetição a cada 15 min enquanto houver pendência na janela, trava e prioridade baixa de CPU e disco. (As tarefas de cripto entram na US-082.)
- Dado o script de verificação, quando executado, então confirma que todas as tarefas existem, estão habilitadas e com despertar ativo, ou lista o que falta.
- Dado duas execuções disparadas ao mesmo tempo, quando rodam, então apenas uma processa.
- Dado uma suspensão no meio da ingestão, quando o notebook acorda, então a ingestão continua sem duplicidade.
- Dado treino ou backtest, quando inspecionadas as tarefas, então nenhum está agendado.
**Estimativa:** M
**Justificativa da prioridade:** sem agendamento, a pontualidade depende de memória humana. Usa o aprendizado da US-004.

### US-041 — Apuração de sinais vencidos (ações)
**Como** fundador, **quero** que todo sinal vencido seja apurado com retorno de referência e executável, **para** medir previsto x realizado.
**Requisitos:** RN-029 (ações), RF-026
**Critérios de aceite:**
- Dado sinal ALTA com fechamento ajustado 20,00 em T e 19,90 em T+h, quando apurado, então retorno = −0,5% e resultado = erro.
- Dado um dividendo com data ex no horizonte, quando apurado, então o retorno inclui o provento.
- Dado um sinal apurado, quando consultado, então mostra retorno de referência, retorno executável (abertura de T+1, custos) e data da apuração, em registro separado do sinal.
- Dado candle de T+h ausente ou em quarentena, quando a apuração roda, então o sinal fica "pendente" e é reprocessado depois.
- Dado ativo suspenso por todo o período, quando apurado, então fica "não apurável" com motivo.
- Dado sinais vencidos ontem, quando o job roda, então todos ficam apurados, pendentes ou não apuráveis.
- Dado um sinal NEUTRO, quando apurado, então não conta para acerto, mas o resultado fica registrado para a calibração.
**Estimativa:** M
**Justificativa da prioridade:** sem apuração não há métrica real.

### US-042 — Errata de sinais (CLI)
**Como** engenheiro, **quero** registrar errata em um sinal com tipo e motivo, **para** corrigir informação sem alterar o original.
**Requisitos:** RF-027, RN-028
**Critérios de aceite:**
- Dado uma errata sem motivo ou sem tipo, quando submetida, então é recusada.
- Dado uma errata, quando o sinal é consultado, então mostra o original e a errata vinculada.
- Dado uma errata do tipo "erro de dados de entrada comprovado", quando as métricas são calculadas, então ficam disponíveis com e sem esses sinais.
**Estimativa:** P
**Justificativa da prioridade:** única forma permitida de corrigir; precisa existir logo que houver sinais reais.

### US-043 — Verificação de integridade da cadeia contra as âncoras
**Como** fundador, **quero** uma verificação diária da cadeia de hashes contra as âncoras externas, **para** detectar qualquer adulteração ou perda.
**Requisitos:** RF-028, RN-028, RF-060
**Critérios de aceite:**
- Dado uma cadeia íntegra, quando verificada, então o resultado é "OK" com o nº de registros verificados.
- Dado um registro alterado depois de ancorado, quando a verificação roda, então a divergência é detectada, um alerta crítico é criado e as métricas ficam marcadas "sob verificação".
- Dado o agendamento, quando o dia termina, então a verificação rodou; também pode ser executada sob demanda.
**Estimativa:** P
**Justificativa da prioridade:** critério C8 e proteção do registro.

### US-044 — Backup externo criptografado e restauração verificada
**Como** fundador, **quero** backup criptografado fora do notebook após cada execução diária e uma restauração que confira a cadeia, **para** não perder meses de forward test.
**Requisitos:** RN-051, RF-061, RNF-005; destino padrão da Q-23 (nuvem pessoal, criptografado)
**Critérios de aceite:**
- Dado o fim da execução diária, quando o backup roda, então existe cópia criptografada fora do notebook com data e hash, e o resultado fica registrado para a tela de saúde.
- Dado a retenção, quando aplicada, então mantém 30 backups diários e 12 mensais.
- Dado falha de backup, quando ocorre, então cria alerta de atenção; com 2 dias seguidos sem backup, alerta crítico.
- Dado uma restauração em outra pasta ou máquina, quando concluída, então a cadeia confere com as âncoras; qualquer diferença gera incidente, os sinais não são recriados e as datas afetadas entram como `falha_execucao`.
- Dado a documentação, quando lida, então orienta habilitar a criptografia de disco (BitLocker) e manter segredos fora do repositório.
**Estimativa:** M
**Justificativa da prioridade:** perda do notebook destruiria a evidência (risco 8). Precisa estar ativa antes de os sinais reais começarem a se acumular.

### US-045 — Notificação externa de alertas críticos
**Como** fundador, **quero** receber alertas críticos fora do sistema, **para** agir mesmo sem abrir a interface.
**Requisitos:** RF-032 (envio pelo canal configurado), RF-009
**Critérios de aceite:**
- Dado um alerta crítico novo, quando criado, então é enviado pelo canal configurado (padrão: e-mail; canal configurável).
- Dado falha de envio, quando ocorre, então é registrada e reenviada.
**Estimativa:** P
**Justificativa da prioridade:** com o forward test rodando e ainda sem interface, este é o único meio de o fundador saber de uma falha a tempo.

### US-046 — Métricas diárias de forward test (ações)
**Como** fundador, **quero** as métricas do forward test calculadas diariamente, separando oficial, sombra, atrasado e preliminar, **para** acompanhar a evidência real com honestidade.
**Requisitos:** RN-031 (ações), RF-030, RN-033, RN-050 (rótulo PRELIMINAR), RN-046 (via US-029)
**Critérios de aceite:**
- Dado 10 sinais oficiais apurados (7 acertos) e 3 em sombra, quando calculada a acurácia oficial, então usa só os 10 e exibe n = 10.
- Dado uma métrica com n < 30, quando armazenada, então fica marcada "amostra insuficiente".
- Dado as métricas, quando calculadas, então existem por classe, ativo, versão, período e janela móvel de 60 pregões, com n em sinais e em datas independentes, IC 95% e p-valor por bootstrap em blocos, taxa base do período e taxa base condicionada e IC médio.
- Dado sinais anteriores ao marco oficial, quando calculados, então ficam rotulados PRELIMINAR.
- Dado o job diário, quando concluído, então a série histórica de cada métrica ganha um ponto; um recálculo completo a partir do registro reproduz os valores armazenados.
**Estimativa:** M
**Justificativa da prioridade:** transforma sinais em evidência (O3, O4).

### US-047 — Carteira simulada e baselines em paralelo (ações)
**Como** fundador, **quero** uma carteira simulada que siga os sinais com custos, ao lado dos baselines, **para** ver o resultado econômico real do modelo.
**Requisitos:** RN-034 (ações), RF-031, RN-014, RN-015, RN-016, RNF-007
**Critérios de aceite:**
- Dado a versão aprovada, quando a carteira é iniciada, então começa com 100.000 BRL na data de aprovação; versões em sombra têm carteira separada (ver D-07).
- Dado o fechamento do dia, quando o job roda, então patrimônio do modelo, do buy & hold e da média móvel estão atualizados com a mesma data de referência, mesmo capital e custos.
- Dado um dia com não emissão para um ativo, quando a carteira é atualizada, então a fatia fica em caixa.
- Dado os sinais e preços de um período, quando a carteira é recalculada do zero, então a diferença de patrimônio em relação ao armazenado é ≤ 0,01.
**Estimativa:** M
**Justificativa da prioridade:** critérios C5 e C6 da prontidão.

### US-048 — Período sombra e relatório sombra x backtest
**Como** fundador, **quero** que a versão fique em sombra por 40 pregões e que um relatório compare sombra com backtest, **para** só aprovar quando o comportamento real não contradisser o simulado.
**Requisitos:** RN-021, RF-029, RN-033
**Critérios de aceite:**
- Dado uma versão com 20 pregões em sombra, quando se solicita aprovação, então é recusada.
- Dado o fim do período sombra, quando o relatório é gerado, então mostra lado a lado métricas SOMBRA e SIMULADO e o resultado da regra (acurácia em sombra não inferior à taxa base em mais de 5 p.p. e nenhuma falha operacional não resolvida).
**Estimativa:** P
**Justificativa da prioridade:** etapa obrigatória entre gate e aprovação.

### US-049 — Reprodução de sinais e verificação semanal
**Como** engenheiro, **quero** recalcular sinais a partir dos dados "as of" da emissão, com verificação semanal automática, **para** garantir que cada sinal é reproduzível.
**Requisitos:** RN-024, RF-023 (sinais)
**Critérios de aceite:**
- Dado um sinal emitido, quando recalculado a partir dos dados "as of" da emissão, então a probabilidade coincide dentro de 1e-6; divergência gera alerta com o id do sinal.
- Dado a verificação semanal, quando roda, então recalcula 10 sinais aleatórios da semana e registra o resultado.
**Estimativa:** P
**Justificativa da prioridade:** parte do critério C8; barato depois do M2.

---

### M4 — Interface web interna

**Nota v1.1:** o esqueleto, o tema, os componentes, a lista de ativos, o gráfico base, a saúde inicial e os estados vazios foram antecipados no M1A (US-092, US-096 a US-099). As histórias abaixo **preenchem** as telas com dados reais e trazem apenas o que ainda falta; o leiaute base e o estado vazio de US-051, US-054, US-055, US-057 a US-061, US-063 e US-066 já existem (US-099).

### US-050 — Faixas globais de alertas, dias perdidos e atraso da geração
**Como** fundador, **quero** as faixas de alerta crítico e de dias perdidos e o indicador vermelho de atraso em todas as telas, **para** nunca deixar passar uma falha da operação.
**Requisitos:** RF-035 (faixas), RF-059 (faixa de dias perdidos), RN-047
**Já entregue pela US-092 (v1.1, não repetir):** ADR da stack de interface, escuta só local e faixa de rede, menu completo, PRELIMINAR, aviso de risco, pt-BR/horário de Brasília, "interface não calcula métricas".
**Critérios de aceite:**
- Dado um alerta crítico aberto, quando qualquer tela é aberta, então a faixa aparece com link para o alerta.
- Dado dias perdidos não reconhecidos, quando qualquer tela é aberta, então aparece a faixa com link para o calendário.
- Dado a última geração de ações atrasada em relação ao prazo, quando qualquer tela é aberta, então o indicador de última atualização fica vermelho.
**Estimativa:** P *(era M; parte absorvida pela US-092)*
**Justificativa da prioridade:** completa as proteções globais da interface. Pode ser puxada para logo depois da US-006 (faixa de alertas) se houver folga.

### US-051 — Painel de sinais atuais (ações)
**Como** fundador, **quero** ver os sinais vigentes do dia com filtros e o resumo por classe, **para** acompanhar o que o modelo está dizendo agora.
**Requisitos:** RF-036 (parte de ações), RN-025, RN-026, RN-027, RN-030
**Critérios de aceite:**
- Dado a tela, quando aberta, então mostra as colunas do RF-036, ordenadas por confiança decrescente, com filtros de classe, ativo, direção, confiança mínima, incluir sombra (desligado) e incluir sinais vigentes anteriores.
- Dado o topo da tela, quando exibido, então mostra o resumo do dia: nº de ALTA, BAIXA e NEUTRO e não emissões por tipo.
- Dado que VALE3 não teve sinal hoje por dado em quarentena, quando a tela é aberta, então VALE3 aparece com "não emitido: dado em quarentena".
- Dado um clique em um sinal, quando acionado, então abre o detalhe.
- Dado a tabela do dia, quando carregada, então leva ≤ 1 s.
**Estimativa:** M
**Justificativa da prioridade:** tela mais usada no dia a dia.

### US-052 — Detalhe do sinal
**Como** fundador, **quero** ver todos os dados de um sinal, sua verificação, resultado, erratas e anotações, **para** entender e auditar cada previsão.
**Requisitos:** RF-037, RN-025, RN-028, RN-029, RN-039
**Critérios de aceite:**
- Dado um sinal apurado, quando o detalhe é aberto, então mostra todos os campos da RN-025, a verificação do hash, o resultado, os dois retornos e a data de apuração.
- Dado um sinal com errata, quando aberto, então original e errata aparecem juntos e claramente distinguidos.
- Dado o detalhe, quando aberto, então tem links para a versão do modelo e para o gráfico do ativo centrado na data.
**Estimativa:** P
**Justificativa da prioridade:** complementa o painel. A explicação por features (opcional no RF-037) fica adiada.

### US-053 — Saúde dos dados e da operação
**Como** fundador, **quero** uma tela com a saúde dos dados, das tarefas agendadas, da pontualidade, do backup e da âncora, **para** saber se o forward test está sendo medido corretamente.
**Requisitos:** RF-046 (ações e operação), RF-059 (calendário e pontualidade), RF-058 (estado das tarefas), RF-060, RF-061, RNF-001, RNF-009, RNF-017 (espaço em disco)
**Já entregue pela US-098 (v1.1, não repetir):** última data, horário da última coleta, fonte, falha em vermelho com mensagem e horário, histórico de execuções com duração, status e `run_id`.
**Critérios de aceite:**
- Dado cada ação, quando exibida, então acrescenta à visão da US-098: última data **válida**, status "atrasado", lacunas, quarentena com motivo, divergências, eventos recentes e cobertura.
- Dado a operação, quando exibida, então mostra estado e próximo horário das tarefas, calendário de dias no prazo, atrasados, perdidos e inelegíveis, pontualidade mensal por classe contra a meta de 98% (ex.: 29 de 30 → 96,7% em vermelho), último backup, última âncora e verificação de relógio.
- Dado o histórico de execuções dos jobs, quando exibido, então execuções abandonadas (status criado na história de RF-059, achado 7 da US-001) e perda de trava (achado N5) aparecem identificadas.
- Dado o espaço em disco, quando exibido, então mostra uso por categoria e alerta quando o disco livre fica abaixo de 10 GB.
**Estimativa:** M
**Justificativa da prioridade:** com o forward test rodando, a saúde da operação é a segunda informação mais importante.

### US-054 — Tela de alertas
**Como** fundador, **quero** ver, reconhecer e resolver alertas pela interface, **para** tratar problemas sem usar a CLI.
**Requisitos:** RF-047 (parte a), RF-032, RF-059 (reconhecer dias perdidos)
**Critérios de aceite:**
- Dado a tela, quando aberta, então lista alertas com filtros por severidade, origem e status.
- Dado um alerta, quando resolvido sem comentário, então a ação é recusada; com comentário, o histórico mostra quem, quando e o comentário.
- Dado dias perdidos não reconhecidos, quando reconhecidos pela tela, então a faixa global some.
**Estimativa:** P
**Justificativa da prioridade:** fecha o ciclo de alertas na interface.

### US-055 — Histórico de sinais
**Como** fundador, **quero** consultar todos os registros (sinais, não emissões e erratas) com filtros, **para** analisar o comportamento do modelo no tempo.
**Requisitos:** RF-039, RN-027, RN-028, RN-029
**Critérios de aceite:**
- Dado a tabela paginada, quando aberta, então lista sinais oficiais, sombra e atrasados, não emissões e erratas, com filtros por período, classe, ativo, direção, versão, estado, resultado e faixa de probabilidade.
- Dado o filtro "resultado = erro" e "período = último mês", quando aplicado, então lista apenas os sinais apurados com erro no período e mostra o total.
**Estimativa:** P
**Justificativa da prioridade:** análise retrospectiva básica.

### US-056 — Gráfico de preço com sinais
**Como** fundador, **quero** ver o gráfico de candles de cada ação com os sinais e seus resultados, **para** avaliar visualmente o comportamento do modelo.
**Requisitos:** RF-038 (ações), RN-003, RN-029, RN-033, RNF-012
**Já entregue pela US-097 (v1.1, não repetir):** candles D1 brutos, volume, zoom e seleção de período.
**Critérios de aceite:**
- Dado PETR4 nos últimos 6 meses, quando o gráfico é aberto, então todos os sinais oficiais aparecem com seta ou ponto por direção e cor do resultado, sempre acompanhada de ícone ou texto (distinguível em escala de cinza).
- Dado um desdobramento no período, quando exibida a série bruta, então o evento aparece marcado; há opção de série ajustada, janela do horizonte e média móvel do baseline.
- Dado o modo "sombra" desligado, quando exibido, então sinais sombra não aparecem; filtros de versão e direção funcionam.
- Dado 10 anos de D1 com sinais, quando o gráfico é carregado, então leva ≤ 3 s.
**Estimativa:** M *(mantida: marcadores, eventos e série ajustada concentram o esforço)*
**Justificativa da prioridade:** visão mais intuitiva para o fundador.

### US-057 — Desempenho real (forward test)
**Como** fundador, **quero** um painel do desempenho real com significância, dependência e comparação com o backtest, **para** acompanhar a evidência de confiabilidade.
**Requisitos:** RF-040 (ações), RN-031, RN-033, RN-037, RN-046, RN-050
**Critérios de aceite:**
- Dado o painel, quando aberto, então mostra cartões de acurácia (IC 95% e p-valor), taxa base, cobertura, Brier e emitidos x apurados x pendentes, com "calculado em" e n.
- Dado o recorte "ações, último trimestre", quando aplicado, então todas as métricas e gráficos refletem só esse recorte e mostram n.
- Dado o painel de dependência, quando exibido, então mostra datas independentes, p-valor por bootstrap, taxa base condicionada e IC médio.
- Dado uma métrica real fora da faixa 5%–95% do backtest, quando exibida, então aparece destacada, com rótulos REAL x SIMULADO.
- Dado as abas, quando navegadas, então sombra, atrasados e PRELIMINAR ficam separados dos oficiais.
**Estimativa:** M
**Justificativa da prioridade:** tela central do objetivo O4.

### US-058 — Carteira simulada x baselines
**Como** fundador, **quero** ver a curva da carteira simulada contra os baselines, **para** avaliar o resultado econômico real.
**Requisitos:** RF-041, RN-014, RN-016, RN-034
**Critérios de aceite:**
- Dado a tela, quando aberta, então todas as curvas começam no mesmo valor e data e são rotuladas REAL (paper trading) ou PRELIMINAR.
- Dado a tabela, quando exibida, então mostra métricas brutas e líquidas de custos, IR estimado, drawdown, contribuição por ativo, posições atuais e operações simuladas.
**Estimativa:** P
**Justificativa da prioridade:** critério C5 visível.

### US-059 — Calibração
**Como** fundador, **quero** ver a calibração das probabilidades reais em comparação com o backtest, **para** saber se "62%" significa mesmo 62%.
**Requisitos:** RF-042, RN-018, RN-031, RN-032, RN-033
**Critérios de aceite:**
- Dado o gráfico de confiabilidade, quando exibido, então mostra 10 faixas, a diagonal ideal, o nº de amostras por faixa, o histograma das probabilidades, ECE e Brier ao longo do tempo, REAL e SIMULADO lado a lado.
- Dado uma faixa com menos de 30 sinais, quando exibida, então aparece "amostra insuficiente".
- Dado um alerta de descalibração aberto, quando a tela é aberta, então o alerta aparece no topo (efetivo após US-086).
**Estimativa:** P
**Justificativa da prioridade:** critério C4 visível.

### US-060 — Modelos
**Como** fundador, **quero** ver as versões de modelo, seus estados e histórico, **para** saber o que está gerando sinais e por quê.
**Requisitos:** RF-045, RN-020, RN-022
**Critérios de aceite:**
- Dado a lista, quando aberta, então mostra estado, datas e histórico de transições com motivos; a ficha mostra os metadados da RN-022.
- Dado uma versão suspensa automaticamente, quando exibida, então mostra o motivo e os valores que dispararam a suspensão.
- Dado a tela, quando inspecionada, então não oferece ações de estado (ficam na CLI).
**Estimativa:** P
**Justificativa da prioridade:** transparência do ciclo de vida.

### US-061 — Backtests por versão
**Como** fundador, **quero** navegar pelos relatórios de backtest e pelo quadro do gate de cada versão, **para** revisar a evidência simulada.
**Requisitos:** RF-043, RN-013, RN-017, RN-019, RN-033
**Critérios de aceite:**
- Dado a lista de versões, quando aberta, então mostra o resumo do backtest e o resultado do gate.
- Dado uma versão reprovada, quando aberta, então os critérios reprovados aparecem destacados com valor, limite e motivo; tudo rotulado SIMULADO.
**Estimativa:** M
**Justificativa da prioridade:** completa a visão "backtest x real".

### US-062 — Comparação entre versões
**Como** fundador, **quero** comparar de 2 a 4 versões, **para** escolher com base em evidência comparável.
**Requisitos:** RF-044, RN-017, RN-033
**Critérios de aceite:**
- Dado duas versões com períodos fora da amostra diferentes, quando comparadas, então a tela avisa que a comparação não é direta e mostra também o período comum, se existir.
**Estimativa:** P
**Justificativa da prioridade:** útil a partir da segunda versão; baixa urgência.

### US-063 — Diário de anotações
**Como** fundador, **quero** anotar observações em sinais, ativos, versões ou dias, **para** registrar minha leitura sem alterar os dados.
**Requisitos:** RF-048, RN-039, RN-028
**Critérios de aceite:**
- Dado uma anotação criada antes de `valid_until` do sinal, quando exibida, então mostra o selo "anotada antes do resultado".
- Dado uma anotação editada, quando consultado o histórico, então a versão original continua visível.
- Dado uma anotação vinculada a um sinal, quando o gráfico do ativo é aberto, então há marcador na data correspondente.
- Dado a lista, quando usada, então permite busca por texto e etiqueta; nenhuma anotação altera sinal, métrica ou apuração.
**Estimativa:** M
**Justificativa da prioridade:** pedido explícito do fundador para acompanhar o período de testes.

### US-064 — Exportação CSV
**Como** fundador, **quero** exportar as tabelas em CSV compatível com Excel pt-BR, com cabeçalho e aviso, **para** analisar os dados fora do sistema.
**Requisitos:** RF-049, RN-038, RN-030
**Critérios de aceite:**
- Dado a tabela de sinais filtrada por PETR4, quando exportada, então o CSV contém só os sinais de PETR4, com cabeçalho de natureza, filtro, data de geração, versões e o aviso de risco.
- Dado o formato padrão, quando gerado, então usa UTF-8, separador `;` e decimal `,`, com opção `,`/`.`.
- Dado as tabelas já existentes (sinais atuais, histórico, desempenho por ativo, carteira, métricas de backtest, alertas, anotações, calendário de pontualidade), quando abertas, então todas têm o botão de exportação. A tabela do universo cripto entra na US-084.
- Dado o parâmetro de restrição de redistribuição de OHLCV, quando ativado, então a exportação omite séries completas.
**Estimativa:** M
**Justificativa da prioridade:** útil, mas não bloqueia o acompanhamento.

### US-065 — Avaliação de prontidão comercial e marco oficial
**Como** fundador, **quero** registrar o marco do forward test oficial e acompanhar diariamente os critérios C1–C11, **para** saber objetivamente quando a previsão está pronta para vender.
**Requisitos:** RF-034, RN-035, RN-050
**Critérios de aceite:**
- Dado o comando CLI de marco, quando executado com data, ambiente, versões e justificativa, então o marco é gravado de forma imutável; só pode ser substituído por um marco posterior, com motivo.
- Dado o marco em 2027-03-01, quando avaliada a prontidão, então só entram sinais com `reference_date` ≥ 2027-03-01.
- Dado uma classe com 7 meses, 260 sinais não sobrepostos e tudo cumprido exceto C5, quando avaliada, então o status é "não pronta" e indica C5.
- Dado uma troca de versão no mês 5, quando avaliada a nova versão, então C1 conta a partir da aprovação da nova versão.
- Dado cada critério aplicável, quando avaliado, então mostra valor atual, limite, situação e, para C1/C2, a estimativa de data no ritmo atual.
- Dado que não há marco, quando a avaliação roda, então calcula a simulação "se o marco fosse hoje" rotulada PRELIMINAR.
**Estimativa:** M
**Justificativa da prioridade:** objetivo O4. Fica no M4 porque só tem significado depois de semanas de sinais.

### US-066 — Tela de prontidão comercial
**Como** fundador, **quero** ver os critérios de prontidão por classe, **para** acompanhar o progresso até a decisão de vender.
**Requisitos:** RF-047 (parte b), RN-035, RN-050
**Critérios de aceite:**
- Dado a tela, quando aberta, então cada critério aplicável mostra cumprido ou não, valor, limite, progresso, data do marco e a estimativa de data para C1/C2; antes do marco aparece a simulação PRELIMINAR.
**Estimativa:** P
**Justificativa da prioridade:** fecha o M4.

---

### M5 — Cripto top 100

Pré-condições do marco: ADR-003 aprovado (US-003). US-071 usa o modo definido pela Q-18 (com alternativa explícita). US-082 depende da Q-21.

### US-067 — Controle central de requisições e cache de respostas
**Como** engenheiro, **quero** controle de taxa por fonte, recuo exponencial, coleta incremental e cache das respostas brutas, **para** respeitar os limites das APIs com ~120 pares e um agregador.
**Requisitos:** RNF-016
**Critérios de aceite:**
- Dado um limite simulado de 10 requisições/min, quando o pipeline cripto roda, então nenhuma requisição é recusada por excesso e o pipeline termina, mais lento.
- Dado os limites configurados, quando aplicados, então ficam 20% abaixo do publicado; respostas de excesso geram recuo exponencial.
- Dado as chamadas, quando contadas, então há total por dia e por mês por fonte; ao passar de 80% da cota mensal, cria alerta de atenção.
- Dado uma resposta bruta, quando recebida, então fica em cache local com data, para reprocessar sem nova chamada.
**Estimativa:** P
**Justificativa da prioridade:** pré-requisito de todas as coletas de cripto.

### US-068 — Catálogo de classificação e mapeamento agregador ↔ exchange
**Como** engenheiro, **quero** manter pela CLI a classificação dos tokens e o mapeamento entre agregador e exchange, **para** aplicar as exclusões e não confundir moedas com o mesmo símbolo.
**Requisitos:** RF-052, RN-041, RN-042 (mapeamento)
**Critérios de aceite:**
- Dado um token de staking líquido de ETH, quando classificado, então é excluído com motivo "espelha outro ativo".
- Dado uma mudança de classificação, quando salva, então tem data de vigência e não altera composições passadas.
- Dado um símbolo cujo preço na exchange diverge 40% do agregador, quando se tenta mapear, então o mapeamento é recusado e gera alerta; o limite de aceitação é divergência < 5%.
- Dado uma mudança de símbolo (rebranding, migração), quando registrada, então é tratada como evento com vigência.
**Estimativa:** M
**Justificativa da prioridade:** sem classificação, o universo não pode ser montado (RN-041).

### US-069 — Snapshot diário do agregador ponto no tempo
**Como** engenheiro, **quero** guardar diariamente, às 00:00 UTC, o snapshot do agregador (capitalização, volume, preço, ranking e categorias), **para** montar o universo e reconciliar preços sem viés.
**Requisitos:** RN-042, RF-003 (snapshot), RN-006, RNF-016
**Critérios de aceite:**
- Dado o corte de 00:00 UTC, quando o snapshot é coletado, então fica gravado com `available_at` e fonte, sem sobrescrever snapshots anteriores.
- Dado o pipeline diário, quando medido, então usa no máximo uma chamada por página de ranking, mais as novas tentativas.
- Dado o notebook desligado, quando religado, então os snapshots faltantes são recuperados com `available_at` igual ao momento real da coleta.
**Estimativa:** P
**Justificativa da prioridade:** base do universo. **Observação:** é barata e independente de Q-18 e Q-21; pode ser antecipada para logo depois do M3 se houver folga, para começar a acumular histórico ponto no tempo próprio, já que o plano gratuito só guarda 365 dias.

### US-070 — Carga histórica de candles cripto, incluindo pares deslistados
**Como** engenheiro, **quero** carregar o histórico D1 de todos os pares /USDT da exchange de referência, inclusive os deslistados, preferencialmente por arquivos históricos, **para** evitar viés de sobrevivência.
**Requisitos:** RF-004 (cripto), RN-044 (dados de deslistados), RN-005, RN-006, RNF-016
**Critérios de aceite:**
- Dado a carga, quando concluída, então o relatório informa por par primeira e última data, nº de candles, lacunas e quarentena.
- Dado uma moeda que pertenceu ao universo histórico e cujo par foi deslistado, quando a carga termina, então seus candles até a deslistagem estão carregados ou a ausência aparece como lacuna de sobrevivência.
- Dado os candles históricos, quando registrados, então `available_at` segue a convenção documentada e é marcado "aproximado".
- Dado a fonte, quando possível, então a carga usa arquivos históricos da exchange em vez da API de consulta.
**Estimativa:** M
**Justificativa da prioridade:** sem candles de deslistados, o critério G1 de cripto não é atingível.

### US-071 — Reconstrução histórica do universo e teste de sobrevivência
**Como** fundador, **quero** reconstruir as composições mensais do top 100 desde o início do backtest com as mesmas regras, **para** testar o passado com o universo conhecido em cada data.
**Requisitos:** RF-051, RN-040, RN-041, RN-044; depende de Q-18
**Critérios de aceite:**
- Dado o histórico reconstruído, quando gerado o relatório, então lista por mês membros, entradas, saídas, moedas sem preço e o % de membros-mês com preço disponível (cobertura de sobrevivência).
- Dado um conjunto de teste com uma moeda deslistada em 2022, quando a composição de 2021 é reconstruída, então ela está presente.
- Dado um processo que monta o universo histórico a partir da lista atual, quando o teste de sobrevivência roda, então ele falha.
- Dado cada composição, quando gravada, então registra a fonte e se o ranking é **exato** (capitalização histórica real) ou **aproximado**.
- **Alternativa explícita (Q-18):** se o fundador contratar o plano pago, o modo é "exato" para todo o período. Se não, o modo é "aproximado" (ranking pelo volume na exchange de referência) para o período sem capitalização disponível, e "exato" só para os últimos 365 dias; o rótulo "universo aproximado" aparece em todo relatório que o usar (ver D-03).
**Estimativa:** M
**Justificativa da prioridade:** ponto crítico contra viés de sobrevivência (risco 6). Colocada depois das coletas para dar tempo à resposta da Q-18.

### US-072 — Reconstituição mensal do universo cripto
**Como** engenheiro, **quero** um job que no dia 1 de cada mês monte e grave a composição do top 100 conforme as regras, **para** manter o universo ponto no tempo daqui para a frente.
**Requisitos:** RF-050, RN-040, RN-041, RF-001 (parâmetros do universo cripto), RN-001 (cripto)
**Critérios de aceite:**
- Dado o arquivo de configuração, quando carregado, então contém N = 100, frequência, exclusões, limites de liquidez e histórico, exchange de referência e agregador, validados por schema.
- Dado USDT na posição 3 do agregador, quando o universo é montado, então USDT é excluído e a vaga é preenchida pelo próximo candidato.
- Dado um membro na posição 115, quando reconstituído, então permanece; dado um não membro na posição 101, então não entra.
- Dado uma moeda nova entre as 100 maiores sem classificação, quando o job roda, então ela fica fora, um alerta é criado e o relatório indica a vaga preenchida.
- Dado que o job roda em 3 de maio, quando monta a composição de maio, então usa só dados com timestamp ≤ 2026-05-01T00:00Z (média de 7 dias) e registra o horário real de execução.
- Dado a composição gravada, quando se tenta alterá-la, então a operação é recusada; correções geram nova versão com justificativa.
- Dado uma data D, quando consultado o universo, então retorna a composição vigente em D, não a atual.
**Estimativa:** M
**Justificativa da prioridade:** pré-requisito da elegibilidade e da geração de cripto.

### US-073 — Ingestão diária D1 de cripto
**Como** engenheiro, **quero** coletar após 00:00 UTC o candle fechado do dia UTC anterior para o universo, para moedas com sinal aberto e para o BTC, **para** alimentar a geração de cripto.
**Requisitos:** RF-003, RN-002 (cripto), RN-008, RN-047 (cripto), RN-048 (backfill)
**Critérios de aceite:**
- Dado um candle de cripto de 2026-03-10, quando consultado, então seu intervalo é 2026-03-10T00:00:00Z a 2026-03-10T23:59:59Z.
- Dado o dia UTC encerrado, quando o job roda, então grava um candle fechado por par, nunca um candle em formação.
- Dado reexecução, quando termina, então não há duplicidade.
- Dado uma moeda que saiu do universo com sinal aberto, quando o job roda, então seu candle continua sendo coletado até a apuração do último sinal.
- Dado qualquer moeda do universo, quando consultado o metadado, então informa exatamente uma fonte de preço de referência e o símbolo do par.
**Estimativa:** M
**Justificativa da prioridade:** dado diário de cripto.

### US-074 — Validação, quarentena e reconciliação de cripto por faixa de liquidez
**Como** engenheiro, **quero** aplicar limites de variação e tolerâncias de reconciliação por faixa, com aprovação automática quando a fonte secundária confirma, **para** manter qualidade em ~100 pares sem revisão manual impraticável.
**Requisitos:** RN-005 (cripto), RN-009 (cripto), RN-045 (limites por faixa)
**Critérios de aceite:**
- Dado variação de 40% em moeda da faixa A, quando validada, então é suspeita; na faixa B, não (limites 30%, 50% e 80%).
- Dado candle suspeito por variação e confirmado pela fonte secundária dentro da tolerância da faixa (1%, 2%, 3%), quando validado, então é aprovado automaticamente com motivo "confirmado por fonte secundária".
- Dado divergência acima da tolerância, quando reconciliado com o preço do agregador no mesmo corte de 00:00 UTC, então vai para quarentena com motivo "divergência entre fontes".
**Estimativa:** M
**Justificativa da prioridade:** qualidade de dados de cripto (O1).

### US-075 — Elegibilidade diária e faixas de liquidez
**Como** engenheiro, **quero** calcular e gravar diariamente a elegibilidade, a faixa de liquidez e a faixa de capitalização de cada membro, **para** emitir sinal só para moedas negociáveis e aplicar os custos certos.
**Requisitos:** RF-053, RN-043, RN-045, RN-042 (sem par na referência)
**Critérios de aceite:**
- Dado o dia T, quando a avaliação termina, então cada um dos 100 membros tem status, motivo, faixa de liquidez e faixa de capitalização gravados.
- Dado uma moeda listada há 200 dias, quando avaliada, então "inelegível: histórico insuficiente"; dado volume mediano de US$ 3 milhões, então "inelegível: liquidez"; dado lacuna de mais de 3 dias nos últimos 90, então inelegível; dado sem par /USDT ativo, então "sem par na referência".
- Dado uma moeda que passa da faixa A para a B, quando calculados os custos do dia seguinte, então usa os parâmetros da faixa B.
- Dado o treino e o backtest, quando montam o conjunto, então usam a mesma regra de elegibilidade ponto no tempo (o critério de spread só vale no forward test, US-081).
**Estimativa:** M
**Justificativa da prioridade:** pré-requisito de backtest, treino e sinais de cripto.

### US-076 — Detecção de deslistagem
**Como** engenheiro, **quero** verificar diariamente o status dos pares e registrar suspensões e deslistagens, **para** tratar sinais abertos conforme a RN-044.
**Requisitos:** RF-055, RN-044
**Critérios de aceite:**
- Dado um par cujo status muda para "não negociando", quando a verificação roda, então um evento é registrado, a moeda fica inelegível e os sinais abertos são encerrados conforme RN-044 quando o último preço é confirmado.
- Dado uma deslistagem anunciada, quando registrada, então a moeda fica inelegível a partir da data do anúncio.
**Estimativa:** P
**Justificativa da prioridade:** necessária antes de gerar sinais de cripto.

### US-077 — Backtest de cripto: custos por faixa, atraso, peso entre elegíveis e deslistagem
**Como** fundador, **quero** que o backtest de cripto simule custos por faixa, atraso de publicação, peso igual entre elegíveis e deslistagens, **para** não superestimar o resultado em moedas pequenas.
**Requisitos:** RN-014 (cripto), RN-015 (cripto), RN-044 (backtest), RN-045, RN-012 (parâmetros de cripto), RN-010 (dias corridos)
**Critérios de aceite:**
- Dado uma ida e volta de US$ 1.000 na faixa C, quando calculados os custos, então o total é US$ 13,00.
- Dado um sinal de ALTA, quando simulado, então a entrada é a abertura de T+1 mais slippage e atraso da faixa.
- Dado o peso igual entre elegíveis, quando recalculado no dia, então novas fatias usam o nº de elegíveis do dia e fatias abertas não são rebalanceadas; o caixa rende 0.
- Dado sinal ALTA com entrada 1,00 e par removido em T+3 com último fechamento 0,70, quando simulado, então retorno de referência = −30%, executável ≈ −35% e status "encerrado por deslistagem"; dado deslistagem antes da entrada, então "não apurável: deslistado antes da entrada", com a fatia em caixa.
- Dado o divisor walk-forward de cripto, quando gera janelas, então usa treino mínimo de 3 anos e retreino a cada 90 dias.
- Dado o IR de cripto, quando aplicado, então a alíquota é parâmetro (a validar com contador, Q-07).
**Estimativa:** M
**Justificativa da prioridade:** base do gate de cripto.

### US-078 — Baselines de cripto
**Como** fundador, **quero** comparar o modelo de cripto com a cesta top 100 de peso igual, o buy & hold de BTC e a média móvel, **para** saber se ele supera o mercado cripto.
**Requisitos:** RN-016 (itens 4 e 5), RF-015 (cripto)
**Critérios de aceite:**
- Dado o baseline da cesta top 100 em 2022, quando calculado, então inclui as moedas que eram membros naquela data, inclusive as depois deslistadas, rebalanceado mensalmente com os custos da RN-045.
- Dado a variante ponderada por capitalização, quando calculada, então aparece como informativa.
- Dado o buy & hold de BTC/USDT e a média móvel, quando calculados, então usam os mesmos custos e regra de execução do modelo.
**Estimativa:** M
**Justificativa da prioridade:** critérios G6 e G7 de cripto.

### US-079 — Métricas e gate específicos de cripto
**Como** fundador, **quero** os recortes por faixa, alfa e beta em relação ao BTC e os critérios de gate exclusivos de cripto, **para** não aprovar um modelo que só acompanha o BTC.
**Requisitos:** RF-057 (recortes de cripto), RN-046 (itens 4 e 5), RN-017 (transversais de cripto), RN-019 (G1 e G2 de cripto, G6–G8 de cripto, G12, G13)
**Critérios de aceite:**
- Dado um backtest de cripto, quando avaliado, então reporta recortes por capitalização (1–10, 11–30, 31–100), liquidez (A, B, C) e regime (BTC acima ou abaixo da média de 200 dias, ponto no tempo).
- Dado a carteira, quando avaliada, então reporta alfa e beta em relação ao BTC (beta de 90 dias com dados passados, IC 95% do alfa) e a variante long/short por quintis como informativa.
- Dado o gate de cripto, quando avaliado, então inclui G1 (98% de dias válidos e cobertura de sobrevivência ≥ 95%), G2 com o teste de sobrevivência, G8 com limite de 20% por ativo, G12 (faixas com ≥ 100 datas independentes) e G13.
**Estimativa:** M
**Justificativa da prioridade:** mitiga a falsa significância em cripto (risco 5).

### US-080 — Features, treino e primeira avaliação da versão candidata de cripto
**Como** fundador, **quero** treinar e avaliar a primeira versão candidata de cripto com gate completo, **para** decidir com evidência se ela segue para sombra.
**Requisitos:** RN-011 (item 5: dados de outros ativos), RN-043 (elegibilidade no treino), RN-010, RN-019, RN-013
**Critérios de aceite:**
- Dado features que usam o BTC para outras moedas, quando calculadas, então seguem as mesmas regras de disponibilidade e passam na suíte anti-vazamento.
- Dado o treino, quando monta o conjunto, então usa a elegibilidade ponto no tempo.
- Dado a versão candidata, quando avaliada, então o relatório SIMULADO completo existe, o gate G1–G13 está avaliado, o holdout foi consultado uma única vez e a decisão do fundador está registrada.
- Dado um universo histórico "aproximado" (Q-18), quando usado, então o relatório mostra esse rótulo e a limitação.
**Estimativa:** M
**Justificativa da prioridade:** ponto de decisão de cripto.

### US-081 — Captura de spread e preço de publicação
**Como** engenheiro, **quero** capturar bid, ask e último preço da exchange no momento da gravação de cada sinal de cripto, **para** apurar a partir do preço de publicação e aplicar o filtro de spread.
**Requisitos:** RF-054, RN-043 (spread), RN-045 (slippage pelo spread), RN-029
**Critérios de aceite:**
- Dado um sinal de cripto gravado, quando consultado, então contém `publication_price`, bid, ask e timestamp da captura, com diferença ≤ 60 s em relação a `created_at`.
- Dado falha na captura, quando a geração roda, então a moeda recebe não emissão "sem cotação na publicação".
- Dado spread capturado de 0,8%, quando a geração roda, então registra "inelegível: spread".
**Estimativa:** P
**Justificativa da prioridade:** pré-requisito da geração de cripto.

### US-082 — Geração diária de sinais de cripto na janela curta
**Como** fundador, **quero** que os sinais de cripto sejam gerados entre 00:05 e 03:00 UTC, ancorados e com agenda esperada, **para** iniciar o forward test de cripto.
**Requisitos:** RF-024 (cripto), RN-025 (campos de cripto), RN-027, RN-047 (cripto), RN-048, RF-058 (tarefas de cripto), RNF-010 (≤ 20 min); depende de Q-21
**Critérios de aceite:**
- Dado um dia UTC encerrado e um modelo aprovado ou em sombra de cripto, quando o job roda na janela, então cada um dos 100 membros tem um sinal (se elegível) ou uma não emissão com motivo, com `deadline_at` = 03:00 UTC e campos `universe_version`, `cap_rank` e `liquidity_band`.
- Dado o notebook ligado às 23:30 BRT, quando a geração do dia UTC anterior roda, então os sinais são gravados no prazo, com preço de publicação capturado às 23:30 BRT.
- Dado as tarefas de cripto, quando instaladas, então disparam às 21:05 BRT com despertar, e o script de verificação as inclui.
- Dado o pipeline diário de cripto, quando medido no notebook, então leva ≤ 20 min.
- **Alternativa explícita (Q-21):** se a resposta for "não", a história fica bloqueada até o fundador escolher entre antecipar a migração para servidor ou mudar o corte diário para 12:00 UTC (o que exige nova regra do consultor e candles de 1 h). Dados, backtest e universo de cripto (US-067 a US-080) seguem normalmente.
**Estimativa:** M
**Justificativa da prioridade:** inicia o relógio de 9 meses de cripto (RN-035).

### US-083 — Apuração, métricas e carteira simulada de cripto
**Como** fundador, **quero** a apuração, as métricas de forward test e a carteira simulada de cripto com as regras próprias, **para** medir a evidência real de cripto.
**Requisitos:** RN-029 (cripto), RN-031 (cripto), RN-034 (cripto), RN-044, RN-045 (slippage pelo spread), RF-026, RF-030, RF-031 (cripto)
**Critérios de aceite:**
- Dado um sinal de cripto, quando apurado, então o retorno oficial parte do `publication_price` e o retorno a partir do fechamento de T fica guardado como informativo.
- Dado sinal ALTA com par removido em T+3 (entrada 1,00, último fechamento 0,70), quando apurado, então referência −30%, executável ≈ −35%, "encerrado por deslistagem" e "erro"; dado BAIXA na mesma situação, então "acerto" sem exposição na carteira.
- Dado uma moeda que sai do top 100 com 3 sinais abertos, quando chega o rebalanceamento, então os 3 são apurados no vencimento normal.
- Dado as métricas de cripto, quando calculadas, então incluem os recortes por faixa e regime, alfa e beta em relação ao BTC e cobertura (elegíveis ÷ membros).
- Dado a carteira de cripto, quando iniciada, então começa com 100.000 USDT, peso igual entre elegíveis do dia, slippage = maior entre a tabela e metade do spread, e baselines cesta top 100, BTC e média móvel em paralelo.
**Estimativa:** M
**Justificativa da prioridade:** fecha a fatia vertical de cripto.

### US-084 — Tela do universo cripto
**Como** fundador, **quero** ver a composição vigente e histórica do top 100, exclusões e indicadores, **para** entender a cobertura real e a ausência de viés de sobrevivência.
**Requisitos:** RF-056, RN-040, RN-041, RN-042, RN-043, RN-044, RN-045, RF-049 (exportação da composição)
**Critérios de aceite:**
- Dado a seleção de 2022-05, quando exibida, então mostra a composição gravada naquele mês, inclusive moedas hoje deslistadas, identificadas como tal.
- Dado o filtro "inelegíveis", quando aplicado, então lista só as moedas do universo vigente sem sinal hoje, com o motivo.
- Dado a tela, quando aberta, então mostra catálogo de exclusões, nº de elegíveis por dia, cobertura de sobrevivência e rotatividade mensal; a composição pode ser exportada em CSV.
**Estimativa:** M
**Justificativa da prioridade:** visibilidade do universo cripto (O5).

### US-085 — Extensões de cripto nas telas existentes
**Como** fundador, **quero** que as telas de sinais, gráfico, desempenho e saúde mostrem as informações próprias de cripto, **para** acompanhar as duas classes no mesmo lugar.
**Requisitos:** RF-036 (cripto), RF-038 (cripto), RF-040 (cripto), RF-046 (cripto), RNF-010 (tabela de ~120 linhas ≤ 1 s)
**Critérios de aceite:**
- Dado o filtro "cripto" e confiança mínima 0,60, quando aplicado no painel, então só aparecem sinais de cripto com confiança ≥ 0,60, com colunas de ranking, faixas, preço de publicação e spread, e resumo "elegíveis ÷ membros".
- Dado o gráfico de uma moeda, quando aberto, então mostra os períodos como membro e elegível, o marcador de deslistagem e a opção de sobrepor o BTC normalizado.
- Dado o desempenho real, quando filtrado por cripto, então oferece recortes por faixa de capitalização, liquidez e regime, e o alfa e o beta em relação ao BTC.
- Dado uma ingestão que falhou hoje para BTC/USDT, quando a tela de saúde é aberta, então aparece em vermelho com erro e horário; a visão agregada mostra contagem por status e lista só os pares com problema.
**Estimativa:** M
**Justificativa da prioridade:** completa a interface para cripto.

---

### M6 — Operação e robustez

### US-086 — Degradação, descalibração e suspensão automática
**Como** fundador, **quero** que o sistema detecte degradação, descalibração, perda de ordenação e divergência do backtest, e suspenda automaticamente nos casos graves, **para** não seguir medindo um modelo quebrado como oficial.
**Requisitos:** RN-032, RF-033, RF-032, RN-020
**Critérios de aceite:**
- Dado acurácia móvel de 41%, taxa base condicionada de 52% e limite superior do IC 95% de 47%, quando a verificação roda, então o modelo é suspenso antes da próxima geração e um alerta crítico aparece.
- Dado acurácia móvel de 41% com IC 95% de 30% a 55%, quando a verificação roda, então há alerta de degradação, sem suspensão.
- Dado ECE móvel de 0,09 (com ≥ 200 sinais), quando a verificação roda, então cria alerta "descalibração" sem suspensão.
- Dado drawdown da carteira > 1,5 × drawdown máximo do backtest, quando a verificação roda, então o modelo é suspenso.
- Dado um modelo suspenso, quando a geração roda, então emite apenas sinais sombra; reativação exige justificativa.
**Estimativa:** M
**Justificativa da prioridade:** as regras só disparam com janela móvel de 60 períodos de sinais oficiais. **Precisa estar concluída antes de a primeira versão aprovada completar 60 pregões de sinais oficiais.** Se o calendário apertar, sobe de prioridade.

### US-087 — Revalidação obrigatória após mudança de fonte, universo ou features
**Como** fundador, **quero** que mudanças de fonte, de parâmetros do universo ou de definição de feature suspendam o modelo aprovado afetado, **para** que nenhum sinal oficial venha de condições diferentes das aprovadas.
**Requisitos:** RN-020 (mudanças que exigem revalidação), RN-008 (troca da exchange), RN-001 (alteração do universo de ações)
**Critérios de aceite:**
- Dado a troca da exchange de referência, quando existe modelo aprovado de cripto, então ele é marcado "exige revalidação" e não emite sinais oficiais até nova aprovação.
- Dado mudança de fonte, de parâmetros do universo ou de definição de feature usada por modelo aprovado, quando aplicada, então o modelo passa a suspenso com motivo registrado.
- Dado o rebalanceamento mensal pelas regras vigentes, quando ocorre, então não dispara suspensão.
**Estimativa:** P
**Justificativa da prioridade:** proteção relevante quando houver mudanças de configuração, o que é raro no início.

### US-088 — Teste de migração e restauração em VM Linux
**Como** fundador, **quero** comprovar que o backup do notebook sobe numa VM Linux sem ajustes de código, **para** que a migração para servidor antes do marco oficial seja só uma reimplantação.
**Requisitos:** RNF-002, RNF-005, RNF-011, RNF-004 (tolerância entre plataformas)
**Critérios de aceite:**
- Dado o backup do notebook restaurado em uma VM Linux, quando o sistema sobe, então a cadeia de hashes confere com as âncoras e a geração do dia seguinte roda sem ajuste de código.
- Dado a restauração, quando as métricas são recalculadas, então coincidem; a reprodução de um backtest entre Windows e Linux fica dentro de 1e-4.
- Dado o procedimento, quando documentado, então descreve o teste mensal de restauração.
**Estimativa:** M
**Justificativa da prioridade:** pré-requisito prático da recomendação de migrar antes do marco oficial (RN-050, Q-22).

### US-089 — Desempenho e armazenamento medidos
**Como** engenheiro, **quero** medir os tempos e o espaço com o volume de referência, **para** confirmar que o notebook dá conta da operação.
**Requisitos:** RNF-010, RNF-017
**Critérios de aceite:**
- Dado o volume de referência (15 ações, 120 pares, 5 anos de sinais de 3 versões, ~700 mil sinais), quando medido no notebook, então pipeline de cripto ≤ 20 min, ações ≤ 10 min, recuperação de 7 dias ≤ 30 min, backtest de cripto ≤ 4 h, backtest de ações ≤ 2 h, telas ≤ 2 s, gráfico ≤ 3 s e tabela do dia ≤ 1 s; desvios viram itens de backlog.
- Dado a estimativa de armazenamento, quando calculada, então o primeiro ano fica em ≤ 20 GB, sem contar os backups.
**Estimativa:** P
**Justificativa da prioridade:** confirmação; os limites críticos já estão nos critérios das histórias.

### US-090 — Documentação técnica completa
**Como** engenheiro novo, **quero** README, dicionário de dados, catálogo de features, descrição dos jobs e ADRs atualizados, **para** rodar um backtest e a geração de um dia sem ajuda.
**Requisitos:** RNF-014
**Critérios de aceite:**
- Dado um engenheiro novo, quando lê a documentação, então consegue rodar um backtest e a geração de sinais de um dia sem ajuda (teste com pessoa ou agente que não participou).
**Estimativa:** P
**Justificativa da prioridade:** a documentação é atualizada a cada história (DoP); esta história só consolida e testa.

---

## 6. Concluídas

_(nenhuma)_

---

## 7. Dúvidas em aberto

### 7.1 Perguntas ao fundador ainda sem resposta (via consultor)

| ID | Pergunta | Impacto no backlog | Como o backlog lida enquanto não há resposta |
|----|----------|--------------------|----------------------------------------------|
| **Q-21** (Alta) | O notebook ficará ligado, ou suspenso com despertar automático, das 21:05 às 00:00 BRT todos os dias, inclusive fins de semana? | US-082 (geração de cripto) e tarefas de cripto do agendador | O spike US-004 testa o despertar no notebook e entrega evidência ao fundador. Nada antes de US-082 depende disso. Se a resposta for "não", US-082 fica bloqueada até escolher entre servidor antecipado e corte às 12:00 UTC (este último exige nova regra do consultor). |
| **Q-18** (Alta) | Pagar 1–2 meses do plano pago da CoinGecko para o histórico de capitalização? | US-071 (modo exato x aproximado), US-079 e US-080 (rótulo e G1) | O spike US-003 entrega o custo cotado. US-071 tem alternativa explícita (universo aproximado rotulado). Ver também D-03. |
| Q-06 (Média) | Confirmar a lista das 15 ações. | US-005 | Usa a lista padrão; trocar depois é só mudança de configuração versionada (antes do treino, sem custo). |
| Q-23 (Média) | Destino da âncora e do backup. | US-038, US-044 | Usa o padrão (git remoto privado; nuvem pessoal criptografada). Confirmar antes de US-038. |
| — (Baixa) | Canal preferido para alertas críticos (e-mail, mensageiro). | US-045 | Padrão e-mail, canal configurável. |
| — (Baixa, v1.1) | O fundador quer uma **lista de acompanhamento personalizável** (escolher, ordenar e agrupar ativos), além da lista dos ativos configurados? Não está nos requisitos. | US-096 | A US-096 mostra só os ativos configurados, sem edição. Se a resposta for "sim", o consultor escreve a regra e entra como história nova. |
| — (Média, v1.1) | Ações do fundador para fechar a US-001: achado **5** (bootstrap em clone limpo com Docker) e achado **6** (remoto, CI verde, *branch protection*, PR que falha de propósito). | US-001 (aceite) | A US-001 fica em andamento esperando; a fatia M1A segue sobre o código já aprovado com ressalvas. Sem o achado 6, nada impede integrar código com teste falhando: o engenheiro roda `scripts/check.ps1` antes de cada entrega até o CI existir. |

### 7.2 Dúvidas de regra de negócio para o consultor

| ID | Dúvida | Histórias afetadas | Prioridade |
|----|--------|--------------------|------------|
| **D-01** | **Modelo reprovado no gate pode rodar em sombra (ou em estado equivalente sem valor de evidência) para exercitar a operação e acumular forward test preliminar?** Pela RN-021, só entra em sombra quem passou no gate. Se o primeiro modelo de ações reprovar (provável, risco 1), não haverá sinais, forward test nem uso real da interface por meses, e a operação no notebook (âncora, pontualidade, recuperação) não será testada com dados reais. O PO **não** propõe afrouxar o gate; pede uma regra sobre o que roda enquanto não há modelo aprovado. | US-033, US-035, US-037, US-046, US-048, todo o M3 e M4 | **Alta** (resposta necessária antes do fim do M2) |
| D-02 | O Ibovespa é usado em RN-017 (beta, informativo) e RN-046 (regime), mas não está em RN-001 nem no catálogo de dados. Confirmar que é uma série de referência (sem sinal), com as mesmas regras de ponto no tempo e qualidade, e qual tratamento se faltar. | US-016, US-029 | Média |
| D-03 | Com universo **aproximado** (se a Q-18 for "não"), uma versão de cripto pode ser aprovada no gate? Como medir G1 (cobertura de sobrevivência) e G2 nesse modo? | US-071, US-079, US-080 | Alta (depende de Q-18) |
| D-04 | Holdout x modelo final: RF-013 fala em modelo final "excluindo o holdout até a avaliação final". Depois de avaliar o holdout, o modelo que vai para sombra é o treinado sem o holdout, ou é retreinado com ele? Pela RN-022, retreinar gera nova versão, que não teria holdout limpo para G10. | US-023, US-033, US-035 | Média |
| D-05 | Quarentena na carga histórica: RF-004 aplica as mesmas validações da ingestão diária, então candles antigos suspeitos exigiriam revisão manual um a um. É permitida aprovação em lote, com justificativa única, para o backfill? | US-011, US-013, US-070 | Média |
| D-06 | Evento corporativo conhecido depois do candle: se uma queda de 40% vai para quarentena porque o evento ainda não foi ingerido, a chegada do evento libera o candle automaticamente ou exige revisão manual? | US-010, US-014 | Média |
| D-07 | Carteira simulada da versão em sombra: a RN-034 começa "a partir da data de aprovação", mas o RF-031 também cita carteira das versões em sombra, em separado. Confirmar que a sombra tem carteira própria desde a entrada em sombra, rotulada SOMBRA. | US-047, US-058 | Baixa |
| D-08 (v1.1) | A **variação diária de preço** exibida na lista de ativos (fechamento bruto sobre o anterior) é uma "métrica" no sentido da RN-037, que precisa ser calculada e armazenada por job, ou pode ser calculada pelo servidor na leitura, a partir dos candles armazenados? E deve usar a série bruta (rotulada) ou só aparecer depois da série ajustada (US-015)? | US-096 | Média. Enquanto não houver resposta: cálculo no servidor (nunca no navegador), série bruta com rótulo "bruta, sem ajuste de proventos". |
| D-09 (v1.1) | A interface interna pode exibir preços ainda **não validados** (antes da US-010), desde que rotulados "não validado"? A RN-005 proíbe o uso em modelo, sinal e apuração, mas não trata de exibição. | US-094, US-096, US-097 | Média. Enquanto não houver resposta: exibe com rótulo; a consulta de dados válidos não os retorna. |
| D-10 (v1.1) | BTC/ETH de uma **fonte provisória** que pode não ser a futura exchange de referência podem ser exibidos (só visualização, série separada, sem uso em modelo)? Isso é compatível com a RN-008 ("preços de outras exchanges não são misturados na mesma série")? | US-095 | Baixa. Enquanto não houver resposta: série separada, rotulada "provisória", nunca usada por modelo. Se a resposta for "não", a US-095 é cortada sem afetar o resto da fatia. |

### 7.3 Pendências técnicas registradas (pareceres do revisor)

| Origem | Achado | Prazo | História |
|--------|--------|-------|----------|
| Parecer US-001, adendo b07c56b | **N1** (IMPORTANTE): classificação total de tabelas em `IMMUTABLE_TABLES`/`MUTABLE_TABLES`, com teste que falha para tabela não classificada ou com UPDATE/DELETE indevido | Antes da primeira tabela imutável (US-008) | **US-091** |
| Parecer US-001, adendo b07c56b | **N3** (IMPORTANTE): redator de segredos por nome de campo, chave entre aspas, `bearer` minúsculo, `%3D` e `@` em senha de URL | Antes da primeira chamada a API externa (US-093) | **US-091** |
| Parecer US-001 | Achados **5** e **6** (fundador) | Antes do aceite da US-001 | US-001 |
| Parecer US-001 | Achado **7** (execuções órfãs `running`) e **N5** (perda de trava não gravada) | Antes de qualquer métrica sobre `job_runs` | US-039 / US-053 (a US-098 exibe `running` sem classificar) |
| Parecer US-001, adendo b07c56b | **N2** (gatilhos que não disparam, UPDATE por coluna) e **N4** (`git_dirty` ignora arquivos não versionados) | N2 antes da US-036; N4 antes do primeiro treino (US-023) | Opcionais na US-091; senão US-036 e US-022 (engenheiro: N2 e N4 implementados na US-091, aguardam parecer) |
| Spike US-093 (ADR-006), engenheiro | **Riscos e dúvidas novas:** (1) termos da Binance para dados públicos não confirmados por escrito (aceitável só para visualização interna); (2) Yahoo Finance não serve nem como secundária automática (termos proíbem coleta automatizada; série ajustada por desdobramentos) — a RN-009 precisa de outra secundária; (3) carga desde 2010 pela B3 = ~17 arquivos anuais (~1,5 GB, uma vez, com cache); (4) confirmar se o modelo usa volume em quantidade (`QUATOT`) ou financeiro (`VOLTOT`); ambos são gravados | Antes da US-002/US-003 terminarem | US-002, US-003 |

---

## 8. Rastreabilidade requisito → história

Legenda: todas as RN, RF e RNF do MVP estão cobertas. Partes adiadas aparecem na coluna "Observação". Na v1.1, as histórias do M1A (US-091 a US-099) foram acrescentadas às linhas que tocam; "(parcial)" indica a parte antecipada, e o restante continua na história original.

### 8.1 Regras de negócio (51)

| RN | História(s) | Observação |
|----|-------------|------------|
| RN-001 | US-005, US-072, US-087 | ações em M1; cripto em M5 |
| RN-002 | US-008, US-009, US-073, US-094, US-095 | US-095: BTC/ETH provisórios, só visualização |
| RN-003 | US-014, US-015, US-041, US-056 | |
| RN-004 | US-007, US-009, US-020 | |
| RN-005 | US-010, US-011, US-013, US-074 | |
| RN-006 | US-008, US-011, US-014, US-015, US-069, US-094 | |
| RN-007 | US-002, US-003, US-005, US-017, US-093, US-094, US-095, US-096, US-097 | licença comercial B3: fora do MVP; origem visível na interface desde o M1A |
| RN-008 | US-003, US-073, US-087, US-095 | US-095 não decide a exchange de referência (D-10) |
| RN-009 | US-002, US-012, US-074 | |
| RN-010 | US-020, US-077, US-080 | |
| RN-011 | US-019, US-021, US-080 | |
| RN-012 | US-020, US-021, US-023, US-033, US-077 | |
| RN-013 | US-022, US-032, US-035, US-080 | |
| RN-014 | US-024, US-025, US-041, US-047, US-077 | |
| RN-015 | US-016, US-024, US-025, US-047, US-077 | |
| RN-016 | US-026, US-047, US-078 | |
| RN-017 | US-027, US-028, US-029, US-079 | |
| RN-018 | US-021, US-023, US-027, US-059 | |
| RN-019 | US-033, US-035, US-079, US-080 | |
| RN-020 | US-031, US-033, US-086, US-087 | |
| RN-021 | US-033, US-048 | |
| RN-022 | US-030, US-060 | |
| RN-023 | US-016, US-018 | |
| RN-024 | US-034, US-049 | |
| RN-025 | US-037, US-052, US-082 | |
| RN-026 | US-023, US-037 | |
| RN-027 | US-037, US-039, US-082 | |
| RN-028 | US-036, US-038, US-042, US-043 | |
| RN-029 | US-041, US-081, US-083 | |
| RN-030 | US-092, US-099, US-051, US-064 | US-050 v1.1 não trata mais do aviso (absorvido pela US-092) |
| RN-031 | US-046, US-083 | |
| RN-032 | US-086 | |
| RN-033 | US-032, US-046, US-092, US-099, US-057 | US-092: componente que exige natureza; US-099: rótulos nos estados vazios |
| RN-034 | US-047, US-083 | |
| RN-035 | US-065, US-066 | marco oficial recomendado só após migrar para servidor (fora do MVP) |
| RN-036 | US-092 | absorvido da US-050 |
| RN-037 | US-092, US-096, US-099, US-057 | variação diária: ver D-08 |
| RN-038 | US-064 | |
| RN-039 | US-052, US-063 | |
| RN-040 | US-071, US-072 | |
| RN-041 | US-068, US-071, US-072 | |
| RN-042 | US-068, US-069, US-075 | |
| RN-043 | US-075, US-080, US-081 | |
| RN-044 | US-070, US-076, US-077, US-083 | |
| RN-045 | US-074, US-075, US-077, US-081, US-083 | |
| RN-046 | US-029, US-079 | |
| RN-047 | US-004, US-037, US-039, US-040, US-082 | |
| RN-048 | US-009, US-039, US-040, US-082 | |
| RN-049 | US-038 | |
| RN-050 | US-046, US-092, US-099, US-065 | rótulo PRELIMINAR absorvido da US-050 pela US-092 |
| RN-051 | US-044 | |

### 8.2 Requisitos funcionais (61)

| RF | História(s) | Observação |
|----|-------------|------------|
| RF-001 | US-005, US-072 | |
| RF-002 | US-094 (parcial), US-009 | |
| RF-003 | US-069, US-073, US-095 (parcial) | US-095: fonte provisória, só BTC/ETH |
| RF-004 | US-094 (parcial), US-013, US-070 | |
| RF-005 | US-014, US-015 | |
| RF-006 | US-010, US-011 | |
| RF-007 | US-007 | |
| RF-008 | US-008 | |
| RF-009 | US-006, US-009, US-045, US-094, US-098 | |
| RF-010 | US-017 | |
| RF-011 | US-019 | |
| RF-012 | US-021 | |
| RF-013 | US-023 | |
| RF-014 | US-024, US-025 | |
| RF-015 | US-026, US-078 | |
| RF-016 | US-027 | |
| RF-017 | US-032 | |
| RF-018 | US-033 | |
| RF-019 | US-022 | |
| RF-020 | US-031 | |
| RF-021 | US-030 | |
| RF-022 | US-018 | |
| RF-023 | US-034, US-049 | |
| RF-024 | US-037, US-082 | |
| RF-025 | US-036 | |
| RF-026 | US-041, US-083 | |
| RF-027 | US-042 | |
| RF-028 | US-043 | |
| RF-029 | US-048 | |
| RF-030 | US-046, US-083 | |
| RF-031 | US-047, US-083 | |
| RF-032 | US-006, US-045, US-054, US-086 | |
| RF-033 | US-086 | |
| RF-034 | US-065 | |
| RF-035 | US-092, US-096, US-050 | US-092: menu, leiaute e rótulos; US-050: faixas de alertas, dias perdidos e atraso |
| RF-036 | US-099 (estado vazio), US-051, US-085 | |
| RF-037 | US-052 | **adiado:** explicação por features (opcional no próprio RF) |
| RF-038 | US-097 (base), US-056, US-085 | |
| RF-039 | US-099 (estado vazio), US-055 | |
| RF-040 | US-099 (estado vazio), US-057, US-085 | |
| RF-041 | US-099 (estado vazio), US-058 | |
| RF-042 | US-099 (estado vazio), US-059 | |
| RF-043 | US-099 (estado vazio), US-061 | |
| RF-044 | US-099 (estado vazio), US-062 | |
| RF-045 | US-099 (estado vazio), US-060 | |
| RF-046 | US-098 (parcial), US-053, US-085 | |
| RF-047 | US-099 (estado vazio), US-054, US-066 | |
| RF-048 | US-099 (estado vazio), US-063 | |
| RF-049 | US-064, US-084 | |
| RF-050 | US-072 | |
| RF-051 | US-071 | |
| RF-052 | US-068 | |
| RF-053 | US-075 | |
| RF-054 | US-081 | |
| RF-055 | US-076 | |
| RF-056 | US-099 (estado vazio), US-084 | |
| RF-057 | US-029, US-079 | |
| RF-058 | US-004, US-040, US-082 | |
| RF-059 | US-039, US-050, US-053, US-054 | |
| RF-060 | US-038, US-043 | |
| RF-061 | US-044 | |

### 8.3 Requisitos não funcionais (18)

| RNF | História(s) | Observação |
|-----|-------------|------------|
| RNF-001 | US-039, US-040, US-053 | meta de 98% em cripto no notebook: risco registrado (RN-050) |
| RNF-002 | US-001, US-088 | **adiado:** a migração efetiva para servidor está fora do MVP; o MVP entrega o teste de migração |
| RNF-003 | US-091 (N1), US-008, US-011, US-031, US-036 | |
| RNF-004 | US-001, US-023, US-034, US-088 | |
| RNF-005 | US-044, US-088 | |
| RNF-006 | US-001, US-007, US-092 | absorvido da US-050 |
| RNF-007 | US-008, US-024, US-047 | |
| RNF-008 | US-001 + DoP padrão | |
| RNF-009 | US-001, US-091 (N3), US-098, US-053 | |
| RNF-010 | US-097, US-051, US-056, US-082, US-085, US-089 | |
| RNF-011 | US-001, US-091 (N3), US-088 | |
| RNF-012 | US-092, US-096, US-097, US-056 | |
| RNF-013 | US-036 | |
| RNF-014 | US-001, US-092 (ADR-005), US-093 (ADR-006), US-090 + DoP padrão | |
| RNF-015 | US-001 | |
| RNF-016 | US-003, US-095 (parcial), US-067, US-069, US-070 | US-095: margem de 20% e recuo, sem controle central |
| RNF-017 | US-018, US-053, US-089 | |
| RNF-018 | US-004, US-040 | |
