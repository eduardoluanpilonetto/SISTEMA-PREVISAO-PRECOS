# Protótipo IA — Sinais de compra e venda para corretoras

Produto SaaS B2B vendido para corretoras de investimento. Usa IA para estimar movimentos de preço de ações e criptomoedas e emitir sinais de compra e venda.

## Time de agentes (`.claude/agents/`)

| Agente | Papel | Produz |
|--------|-------|--------|
| `consultor-negocio` | Regras de negócio, requisitos funcionais, domínio e regulatório | `docs/requisitos/` |
| `product-owner` | Decide o que fazer e em que ordem | `docs/backlog.md` |
| `engenheiro-software` | Implementa as histórias e os testes | código, `docs/adr/` |
| `revisor-codigo` | Code review de código e lógica de negócio (não altera código) | `docs/reviews/` |

## Fluxo de trabalho

1. **Consultor** levanta e detalha requisitos (RN/RF/RNF) com critérios de aceite.
2. **PO** transforma em histórias (US-XXX), prioriza e escolhe a próxima.
3. **Engenheiro** implementa a história com testes.
4. **Revisor** emite parecer. Se REPROVADO, volta para o passo 3.
5. **PO** aceita a história e escolhe a próxima.

Dúvidas de regra de negócio sempre voltam para o consultor; ninguém inventa regra.

## Convenções

- Documentação e textos para o usuário em português; código e nomes técnicos em inglês.
- IDs estáveis e nunca reaproveitados: `RN-`, `RF-`, `RNF-`, `US-`, `ADR-`.
- Sinais são probabilísticos, nunca promessa de lucro. Toda previsão é validada com backtest fora da amostra, com custos e comparação com baseline.
