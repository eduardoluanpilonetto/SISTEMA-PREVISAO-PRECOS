# Requisitos não funcionais

Contexto do MVP: uso interno, um operador (o fundador), execução local ou em uma VM simples, foco em **confiabilidade da previsão e da medição**. Sem requisitos de multi-tenant, autenticação ou escala comercial (fase posterior).

Formato: cada RNF tem descrição, critério de aceite verificável e status.

---

### RNF-001 — Pontualidade e confiabilidade dos jobs diários
**Descrição:** Ingestão, geração de sinais, apuração e métricas rodam de forma agendada, idempotente e com novas tentativas automáticas. Meta: **≥ 98% dos sinais dentro do prazo limite** (RN-027, com âncora RN-049) em cada mês, por classe. Não emissões do tipo `inelegivel` não entram no cálculo; `ambiente_indisponivel` e `falha_execucao` contam como fora do prazo. No notebook, a meta é medida e exibida, mas há risco alto de não ser cumprida em cripto (RN-050).
**Critérios de aceite:**
- Dado um mês de operação, quando calculada a pontualidade, então ≥ 98% dos sinais esperados foram gravados no prazo; o indicador é exibido na tela de saúde.
- Dado a reexecução de qualquer job para a mesma data, quando concluída, então não há duplicidade nem alteração de registros imutáveis.
**Status:** rascunho

### RNF-002 — Ambiente de execução
**Descrição:** *(Revisado após a resposta à Q-11.)* No MVP, o sistema roda no **notebook do fundador** (Windows 11), com as regras de `operacao-notebook.md` (RN-047 a RN-051). Os jobs precisam rodar todos os dias: ações entre 18:30 BRT e 09:30 BRT do pregão seguinte; cripto entre 21:05 e 00:00 BRT, inclusive fins de semana. **Recomendação registrada:** antes de registrar o marco do forward test oficial (RN-050), migrar para um ambiente sempre ligado (VM pequena na nuvem ou máquina dedicada). A arquitetura não pode depender de nada exclusivo do notebook, para que a migração seja só uma reimplantação (RNF-011).
**Critérios de aceite:**
- Dado o ambiente em uso, quando documentado, então há descrição de onde roda, como os jobs são agendados e retomados após desligamento e como fazer backup e restauração.
- Dado um teste de migração (restaurar o backup do notebook em uma VM Linux), quando executado, então o sistema sobe, a cadeia de hashes confere e a geração do dia seguinte roda sem ajustes de código.
**Status:** rascunho

### RNF-003 — Imutabilidade garantida no armazenamento
**Descrição:** Sinais, não emissões, erratas, apurações, transições de estado de modelo, decisões sobre dados e versões de modelo são protegidos contra alteração no nível do armazenamento (permissões sem UPDATE/DELETE para o usuário da aplicação, ou mecanismo equivalente), além da cadeia de hashes (RN-028).
**Critérios de aceite:**
- Dado o usuário da aplicação, quando tenta UPDATE/DELETE nessas tabelas, então a operação falha (teste automatizado).
**Status:** rascunho

### RNF-004 — Determinismo e tolerância de reprodução
**Descrição:** Sementes aleatórias fixas e registradas; dependências travadas (lockfile); versão do runtime registrada. Tolerâncias de reprodução: probabilidades e métricas com diferença absoluta ≤ 1e-6 em execuções na mesma plataforma; ≤ 1e-4 entre plataformas diferentes (ex.: Windows x Linux).
**Critérios de aceite:**
- Dado um backtest reexecutado na mesma máquina, quando comparado ao original, então as diferenças respeitam 1e-6.
**Status:** rascunho

### RNF-005 — Backup e recuperação
**Descrição:** Backup automático após cada execução diária (RN-051) do banco (registros imutáveis, métricas, anotações, composições do universo), dos snapshots de dados e dos artefatos de modelo, criptografado, com cópia fora do notebook. RPO ≤ 1 execução diária (máx. 24 h); RTO ≤ 1 dia. Teste de restauração mensal, incluindo verificação da cadeia de hashes contra as âncoras externas.
**Critérios de aceite:**
- Dado um teste de restauração, quando executado em ambiente limpo, então a cadeia de sinais restaurada é verificada como íntegra e as métricas recalculadas coincidem.
**Status:** rascunho

### RNF-006 — Tempo e calendário
**Descrição:** Armazenamento em UTC (ISO-8601); exibição em America/Sao_Paulo (cripto também em UTC); relógio do servidor sincronizado por NTP; uso de base de fusos horários atualizada.
**Critérios de aceite:**
- Dado um sinal de cripto gravado às 00:40 UTC, quando exibido, então mostra 21:40 do dia anterior em BRT e 00:40 UTC.
**Status:** rascunho

### RNF-007 — Precisão numérica
**Descrição:** Preços armazenados com a precisão da fonte (sem arredondar); cálculos de custos e patrimônio com precisão suficiente para que o recálculo integral da carteira coincida com o armazenado até 0,01 da moeda; probabilidades com 4 casas na exibição e precisão total no armazenamento.
**Critérios de aceite:**
- Dado o recálculo completo da carteira simulada, quando comparado ao armazenado, então a diferença de patrimônio é ≤ 0,01.
**Status:** rascunho

### RNF-008 — Qualidade e testes das regras de negócio
**Descrição:** Módulos de regras (calendário, ajuste por eventos, custos, execução simulada, métricas, calibração, gate, apuração, carteira, critérios de prontidão) têm testes automatizados com fixtures calculadas à mão; cobertura de linhas ≥ 90% nesses módulos. A suíte anti-vazamento (RF-012) roda no CI a cada mudança.
**Critérios de aceite:**
- Dado um pull request, quando o CI roda, então testes de regras e anti-vazamento passam, senão a mudança não é integrada.
**Status:** rascunho

### RNF-009 — Observabilidade
**Descrição:** Logs estruturados com `run_id`; para cada job: início, fim, duração, status, nº de itens processados e erros. Métricas de execução visíveis na tela de saúde (RF-046) e alertas via RF-032.
**Critérios de aceite:**
- Dado um sinal, quando consultado seu `run_id`, então é possível localizar os logs da execução que o gerou.
**Status:** rascunho

### RNF-010 — Desempenho
**Descrição:** No notebook do fundador:
- pipeline diário de **cripto** (ingestão de ~120 pares, snapshot do agregador, elegibilidade, geração com captura de cotações, âncora) em **≤ 20 min**, para caber com folga na janela de 3 h, mesmo com novas tentativas;
- pipeline diário de **ações** em ≤ 10 min;
- recuperação após 7 dias desligado (backfill de preços e não emissões) em ≤ 30 min;
- backtest walk-forward completo de uma versão de cripto (top 100 ponto no tempo, bootstrap) em ≤ 4 h, e de ações em ≤ 2 h;
- telas principais da interface em ≤ 2 s; gráfico com 10 anos de D1 e sinais em ≤ 3 s; tabela de sinais do dia (~120 linhas) em ≤ 1 s.
**Critérios de aceite:**
- Dado o volume de referência (15 ações + 120 pares cripto, 5 anos de sinais diários de 3 versões, ~700 mil sinais), quando medido no notebook, então os tempos acima são atendidos.
**Status:** rascunho

### RNF-011 — Implantação simples
**Descrição:** O sistema sobe com um comando documentado (ex.: contêineres ou script), em Windows 11 ou Linux; configuração por arquivos versionados e variáveis de ambiente; segredos (chaves de APIs de dados, canal de alerta) fora do código e do repositório.
**Critérios de aceite:**
- Dado uma máquina limpa com os pré-requisitos do README, quando seguidas as instruções, então o sistema sobe e a interface abre em até 30 min de trabalho.
- Dado o repositório, quando varrido por ferramenta de detecção de segredos, então nenhum segredo é encontrado.
**Status:** rascunho

### RNF-012 — Usabilidade e idioma
**Descrição:** Interface em português (pt-BR), números e datas no formato brasileiro; otimizada para desktop (≥ 1366 px de largura); versões recentes de Chrome, Edge e Firefox; cores de acerto/erro sempre acompanhadas de ícone ou texto (acessibilidade para daltonismo).
**Critérios de aceite:**
- Dado o gráfico de sinais, quando visto em escala de cinza, então acertos e erros continuam distinguíveis.
**Status:** rascunho

### RNF-013 — Retenção
**Descrição:** No MVP, sinais, apurações, métricas históricas, relatórios, versões de modelo e snapshots referenciados são retidos **indefinidamente**. Logs operacionais: mínimo 12 meses.
**Critérios de aceite:**
- Dado qualquer rotina de limpeza, quando executada, então não remove registros listados acima (teste automatizado).
**Status:** rascunho

### RNF-014 — Documentação técnica mínima
**Descrição:** README de instalação e operação; dicionário de dados (tabelas e campos dos sinais e apurações); catálogo de features; descrição dos jobs e horários; ADRs das decisões técnicas (algoritmo, armazenamento, stack da interface).
**Critérios de aceite:**
- Dado um engenheiro novo, quando lê a documentação, então consegue rodar um backtest e a geração de sinais de um dia sem ajuda.
**Status:** rascunho

### RNF-015 — Custo de operação
**Descrição:** No MVP, dados de fontes gratuitas (respeitando termos, RN-007) e infraestrutura de baixo custo. Teto mensal a definir pelo fundador (Q-10; padrão proposto: até R$ 300/mês).
**Critérios de aceite:**
- Dado a arquitetura proposta em ADR, quando estimado o custo mensal, então fica abaixo do teto definido.
**Status:** rascunho

### RNF-016 — Limites de requisição das APIs externas
**Descrição:** Com ~120 pares cripto e um agregador, o sistema precisa respeitar os limites das APIs:
- controle centralizado de taxa por fonte (limites configuráveis, com margem de 20% abaixo do limite publicado);
- recuo exponencial em respostas de excesso de requisições ou erro;
- coleta **incremental** (só o que falta) e uso de endpoints em lote quando existirem;
- cache local das respostas brutas, com data, para reprocessar sem chamar a API de novo;
- carga histórica (backfill) preferencialmente por **arquivos de dados históricos** da exchange, quando disponíveis, em vez da API de consulta;
- contagem de chamadas por dia e por mês por fonte, exibida na tela de saúde, com alerta a 80% de qualquer cota mensal (ex.: o plano gratuito do agregador tem cota mensal de chamadas).
**Critérios de aceite:**
- Dado um limite simulado de 10 requisições/min, quando o pipeline cripto roda, então nenhuma requisição é recusada por excesso e o pipeline termina, mais lento.
- Dado o consumo mensal do agregador a 80% da cota, quando ultrapassado, então é criado um alerta de atenção.
- Dado o pipeline diário de cripto, quando medido, então usa no máximo uma chamada ao agregador por página de ranking e uma chamada de candles por par, mais as novas tentativas.
**Status:** rascunho

### RNF-017 — Armazenamento
**Descrição:** Estimativa de referência para o MVP: candles D1 de ~500 moedas históricas × ~8 anos, mais 15 ações × 16 anos (< 1 GB); snapshots diários do agregador (top ~250 moedas, < 1 MB/dia, < 0,5 GB/ano); ~250 mil sinais/ano por versão de cripto, mais apurações e métricas (< 1 GB/ano); artefatos de modelo e relatórios (< 5 GB). Meta: **≤ 20 GB no primeiro ano** no notebook, sem contar os backups. Snapshots de dados usados por modelos são guardados com deduplicação (sem cópia integral a cada snapshot).
**Critérios de aceite:**
- Dado o sistema em operação, quando a tela de saúde é aberta, então mostra o espaço usado por categoria e alerta quando o disco livre fica abaixo de 10 GB.
**Status:** rascunho

### RNF-018 — Convivência com o uso pessoal do notebook
**Descrição:** Os jobs agendados não podem atrapalhar o uso normal do notebook: rodam com prioridade baixa de CPU e de disco; tarefas pesadas (treino, backtest) só rodam sob comando manual, nunca agendadas na janela de geração; a interface roda localmente (RN-036) e não precisa ficar aberta para os jobs funcionarem. Se o notebook entrar em suspensão durante um job, o job é retomado ou refeito de forma idempotente ao acordar.
**Critérios de aceite:**
- Dado um backtest manual em andamento às 21:05 BRT, quando a geração de cripto dispara, então a geração tem prioridade (o backtest é pausado ou roda em paralelo) e termina dentro da janela.
- Dado uma suspensão no meio da ingestão, quando o notebook acorda, então a ingestão continua sem duplicidades.
**Status:** rascunho
