# Sinais

Escopo: o que é um sinal, quando é emitido, como é gravado de forma imutável e como seu resultado é apurado.
O registro imutável existe para **medir a confiabilidade real** do produto (previsto x realizado), não por exigência comercial.

---

## Regras de negócio

### RN-025 — Conteúdo obrigatório de um sinal
**Descrição:** Um sinal é uma **estimativa probabilística**, nunca uma promessa de resultado. Campos obrigatórios:

| Campo | Descrição |
|-------|-----------|
| `signal_id` | identificador único |
| `asset_id` / ticker | ativo (RN-001) |
| `reference_date` | data do candle T usado na decisão |
| `horizon` | h períodos (pregões ou dias corridos) |
| `prob_up` | probabilidade calibrada de alta no horizonte (0–1, 4 casas) |
| `direction` | ALTA, BAIXA ou NEUTRO (RN-026) |
| `confidence` | max(prob_up, 1 − prob_up) |
| `reference_price` | fechamento **bruto** de T (RN-003) |
| `publication_price`, `bid`, `ask` | somente cripto: preço e cotação capturados na gravação (RF-054) |
| `universe_version`, `cap_rank`, `liquidity_band` | somente cripto: composição vigente (RN-040), posição no ranking e faixa de liquidez (RN-045) |
| `deadline_at` | prazo limite de publicação para aquele sinal (RN-047) |
| `valid_until` | data do fechamento de T+h |
| `model_version` | versão do modelo (RN-022) |
| `model_state` | aprovado ou sombra |
| `data_asof` / `features_hash` | versão dos dados e hash do vetor de features |
| `created_at` | timestamp UTC da gravação |
| `run_id` | execução que gerou o sinal |
| `prev_hash` / `hash` | encadeamento (RN-028) |

**Critérios de aceite:**
- Dado um sinal sem qualquer campo obrigatório, quando se tenta gravá-lo, então a gravação é recusada.
- Dado prob_up = 0,62, quando gravado, então confidence = 0,62 e direction = ALTA (com limiares padrão).
**Status:** rascunho

### RN-026 — Limiares de direção
**Descrição:** ALTA se prob_up ≥ 0,55; BAIXA se prob_up ≤ 0,45; NEUTRO caso contrário. Os limiares fazem parte da versão do modelo (RN-022) e não podem ser alterados em execução. Sinais NEUTRO também são gravados (necessários para calibração e cobertura).
**Critérios de aceite:**
- Dado prob_up = 0,55, quando classificado, então direction = ALTA; dado 0,5499, então NEUTRO; dado 0,45, então BAIXA.
**Riscos / observações:** limiares devem ser escolhidos no treino, nunca otimizados no período de teste (RN-012).
**Status:** rascunho

### RN-027 — Elegibilidade, frequência e não emissão
**Descrição:**
- Um sinal por (ativo, horizonte, data de referência, versão de modelo), para cada versão em estado **aprovado** ou **sombra**. Em cripto, só para moedas **elegíveis** na data (RN-043).
- Gerado somente após a ingestão do dia concluída e validada. Se o candle do dia estiver ausente ou em quarentena, se o modelo estiver suspenso, se a moeda for inelegível, se o ambiente estiver indisponível ou se a geração falhar, o sistema grava um **registro de não emissão** com tipo e motivo (nunca silêncio). Tipos: `inelegivel`, `dado_invalido`, `modelo_suspenso`, `falha_execucao`, `ambiente_indisponivel` (RN-048).
- **Janelas e prazos de publicação** (o sinal precisa existir antes de o mercado poder reagir): definidos na RN-047. Resumo:
  - Ações: janela das 18:30 BRT de T até o **prazo limite de 09:30 BRT de T+1** (30 min antes da abertura).
  - Cripto: janela das 00:05 UTC até o **prazo limite de 03:00 UTC de T+1** (00:00 BRT).
- Sinal gravado após o prazo limite é marcado **atrasado** e **excluído das métricas oficiais** de forward test (é exibido, mas separado). **Nunca** se gera sinal de uma data cujo prazo já passou como se estivesse no prazo (RN-048).
- Um sinal só é considerado **no prazo** se o seu hash tiver sido ancorado fora do computador antes do prazo limite (RN-049).
- Sinais diários do mesmo ativo coexistem (horizontes sobrepostos); um sinal novo não cancela o anterior.
**Critérios de aceite:**
- Dado que o candle de VALE3 de T está em quarentena, quando a geração roda, então grava não emissão "dado em quarentena" para VALE3 e emite normalmente os demais ativos.
- Dado um sinal de ação gravado às 10:05 BRT de T+1, quando computadas as métricas oficiais, então ele não entra e aparece como "atrasado".
- Dado reexecução da geração para o mesmo dia, quando termina, então não há sinal duplicado.
**Status:** rascunho

### RN-028 — Registro imutável dos sinais
**Descrição:** O registro de sinais é **somente inclusão** (append-only):
- Nenhum sinal é alterado ou apagado, nem pela aplicação nem por scripts de manutenção.
- Cada registro contém o hash do anterior (cadeia de hashes) para tornar adulterações detectáveis.
- Erros são tratados por **errata**: novo registro que referencia o sinal original, com motivo; o original continua visível. Sinal com errata permanece nas métricas oficiais, a menos que a errata seja do tipo "erro de dados de entrada comprovado" — e mesmo nesse caso o painel mostra a métrica com e sem esses sinais.
- Resultados de apuração (RN-029) e anotações (RN-039) são registros separados ligados ao sinal, nunca campos sobrescritos nele.
- Ao fim de **cada execução** de geração (e, no mínimo, uma vez por dia), o hash do último registro é enviado para **fora do notebook** (RN-049): por exemplo, um commit em repositório remoto ou uma mensagem para o e-mail do fundador. O carimbo de tempo externo prova que o sinal existia antes do prazo.
**Critérios de aceite:**
- Dado um sinal gravado, quando se executa UPDATE ou DELETE com o usuário da aplicação, então o banco recusa.
- Dado um registro alterado diretamente no armazenamento, quando a verificação de integridade roda (RF-028), então aponta o primeiro registro inconsistente.
- Dado uma errata, quando o sinal é consultado, então mostra o sinal original e a errata vinculada.
**Status:** rascunho

### RN-029 — Apuração do resultado
**Descrição:** Ao fim do horizonte (após a ingestão do candle de T+h), o sistema apura:
- **Retorno realizado de referência** = fechamento ajustado de T+h / fechamento ajustado de T − 1 (inclui proventos do período; para ações, ajuste conhecido no momento da apuração).
- **Cripto:** como a publicação pode ocorrer até 3 horas depois do fechamento de T (RN-047), o retorno de referência **oficial** de cripto parte do **preço de publicação** (`publication_price`), não do fechamento de T. Assim, o movimento entre 00:00 UTC e a publicação, que já era observável, não conta a favor nem contra o modelo. O retorno a partir do fechamento de T também é guardado, como informativo.
- **Acerto direcional:** ALTA acerta se retorno > 0; BAIXA acerta se retorno ≤ 0. NEUTRO não conta para acerto, mas sua probabilidade entra na calibração.
- **Retorno executável** (como na RN-014): entrada na abertura de T+1 (cripto: preço de publicação) e saída no fechamento de T+h, com custos da classe e da faixa de liquidez.
- Se o candle de T+h estiver ausente/quarentena, a apuração fica **pendente** até a resolução; ativo suspenso por todo o período → "não apurável" com motivo (contabilizado à parte, nunca descartado em silêncio). **Deslistagem de cripto durante o sinal:** RN-044.
**Critérios de aceite:**
- Dado sinal ALTA com fechamento ajustado 20,00 em T e 19,90 em T+h, quando apurado, então retorno = −0,5% e resultado = erro.
- Dado um dividendo com data ex dentro do horizonte, quando apurado, então o retorno inclui o provento.
- Dado um sinal com resultado apurado, quando consultado, então mostra os dois retornos (referência e executável) e a data da apuração.
**Status:** rascunho

### RN-030 — Linguagem e avisos
**Descrição:** Mesmo no uso interno, telas e exportações apresentam o sinal como probabilidade ("probabilidade estimada de alta: 62% em 5 pregões"), nunca como certeza. Proibidos termos como "garantido", "certeza", "lucro certo". Exibir em todas as telas de sinais e desempenho: "Sinais são estimativas probabilísticas. Rentabilidade passada, simulada ou real, não garante rentabilidade futura. Há risco de perda." Isso prepara o produto para a fase de comercialização.
**Critérios de aceite:**
- Dado qualquer tela de sinais ou desempenho e qualquer CSV exportado, quando exibido/gerado, então contém o aviso.
**Status:** rascunho

---

## Requisitos funcionais

### RF-024 — Gerar sinais diários
**Descrição:** Job que, após ingestão validada (RF-002/RF-003), calcula features (RF-011), aplica cada modelo aprovado ou em sombra e grava sinais ou registros de não emissão.
**Regras de negócio relacionadas:** RN-025, RN-026, RN-027
**Critérios de aceite:**
- Dado um dia de pregão com dados válidos e um modelo aprovado de ações, quando o job roda, então grava 15 sinais (um por ação) antes do prazo limite.
- Dado falha em um ativo, quando o job termina, então os demais ativos têm sinal e o ativo com falha tem registro de não emissão com motivo.
- Dado um dia UTC encerrado e um modelo aprovado de cripto, quando o job roda dentro da janela, então cada um dos 100 membros do universo tem um sinal (se elegível) ou uma não emissão com motivo.
**Status:** rascunho

### RF-025 — Gravação imutável com cadeia de hashes
**Descrição:** Persistir sinais, não emissões, erratas e apurações em armazenamento append-only com cadeia de hashes e exportação da âncora externa a cada execução (RF-060).
**Regras de negócio relacionadas:** RN-028
**Critérios de aceite:**
- Dado gravações concorrentes, quando ocorrem, então a cadeia permanece linear e válida.
- Dado o fim do dia, quando o job de âncora roda, então o arquivo de âncora do dia existe com o hash do último registro.
**Status:** rascunho

### RF-026 — Apurar resultados de sinais vencidos
**Descrição:** Job diário que apura todos os sinais cujo horizonte terminou e reprocessa pendências.
**Regras de negócio relacionadas:** RN-029
**Critérios de aceite:**
- Dado sinais vencidos ontem, quando o job roda após a ingestão, então todos ficam apurados, pendentes ou não apuráveis — nenhum fica sem status.
**Status:** rascunho

### RF-027 — Registrar errata
**Descrição:** Comando/tela para registrar errata em um sinal, com tipo e motivo obrigatórios.
**Regras de negócio relacionadas:** RN-028
**Critérios de aceite:**
- Dado uma errata sem motivo, quando submetida, então é recusada.
**Status:** rascunho

### RF-028 — Verificação de integridade do registro
**Descrição:** Verificação diária automática (e sob demanda) da cadeia de hashes contra as âncoras exportadas.
**Regras de negócio relacionadas:** RN-028
**Critérios de aceite:**
- Dado uma cadeia íntegra, quando verificada, então o resultado é "OK" com o número de registros verificados.
- Dado uma inconsistência, quando verificada, então é gerado alerta crítico de saúde (RF-032) e o painel exibe faixa de aviso até a resolução.
**Status:** rascunho
