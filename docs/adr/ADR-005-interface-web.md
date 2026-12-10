# ADR-005 — Tecnologia da interface web interna

- **Status:** proposto (aguarda parecer do `revisor-codigo`)
- **Data:** 2026-12-10
- **História:** US-092 (fatia M1A)
- **Requisitos:** RF-035, RN-030, RN-033, RN-036, RN-037, RN-050, RNF-006, RNF-010, RNF-011, RNF-012, RNF-014, RNF-015; ADR-001 (FastAPI + Uvicorn em 127.0.0.1)

## Contexto

O fundador pediu uma tela "para ver as coisas", inspirada em sistemas de mercado. O time é uma
pessoa, o sistema roda no notebook Windows 11 e vai migrar para uma VM Linux sem mudança de
código (RNF-002). A interface só **lê** o que os jobs gravaram (RN-037), não tem autenticação
(RN-036) e precisa abrir telas principais em ≤ 2 s e o gráfico em ≤ 3 s (RNF-010).

Ambiente verificado em 2026-12-10: Node.js 20.16 e npm 10.8 **estão** instalados no notebook,
mas não fazem parte dos pré-requisitos do README nem do CI.

## Decisão

| Tema | Escolha |
|------|---------|
| Arquitetura de telas | **Páginas renderizadas no servidor**: FastAPI + **Jinja2**, com JavaScript simples (sem framework, sem etapa de build) só para ordenar/filtrar tabelas e desenhar o gráfico |
| Gráfico de candles | **TradingView Lightweight Charts™ 5.4.0** (`lightweight-charts.standalone.production.js`), **servido localmente** de `src/market_signals/web/static/vendor/` (sem CDN, funciona offline) |
| Tabelas | Componente próprio (`static/js/table.js`, ~100 linhas): ordenação por coluna com `data-sort-value` vindo do servidor, filtro por atributo e busca textual. Sem biblioteca externa |
| Dados para o gráfico | Endpoint JSON interno (`/api/ativos/{id}/candles`) que devolve candles já armazenados, com fonte, `available_at` e marca "aproximado" |
| Escuta | `127.0.0.1:8000` por padrão (`SINAIS_WEB_HOST`, `SINAIS_WEB_PORT`). Sem exposição, um *middleware* recusa cliente fora do loopback (403) e cabeçalho `Host` diferente de `127.0.0.1`/`localhost`/`[::1]` (400, contra DNS rebinding). Exposto: aviso `web_exposed_on_network` no log e faixa "Acesso sem autenticação habilitado na rede" em todas as telas |
| Subida | Um comando: `market-signals web` |
| Idioma, fuso | pt-BR; instantes chegam em UTC e são exibidos em America/Sao_Paulo (cripto também em UTC), via `zoneinfo` + pacote `tzdata` (necessário no Windows) |

### Por que templates no servidor e não SPA (React/Vue/Svelte)

- **Uma pessoa mantém tudo**: uma linguagem (Python) e um processo. SPA exigiria Node no CI e no
  bootstrap, `package-lock`, build e duas pilhas de testes.
- **Regra RN-037 fica estrutural**: o servidor formata os valores já armazenados; o navegador
  não tem como calcular métricas porque recebe HTML pronto (exceto o gráfico, que só desenha).
- **Migração para Linux** sem mudança: só arquivos estáticos e Python.
- **Testável com pytest**: as telas são testadas com `TestClient` (inclusive a regra "banco vazio
  não mostra números").
- Custo de interatividade aceito: filtros e ordenação são locais à página; telas que precisarem
  de mais interação (comparação entre versões, US-062) podem usar *fetch* em endpoints JSON sem
  trocar a arquitetura. Reavaliar SPA se a interface passar a ter edição complexa.

### Licenças e atribuição

| Componente | Licença | Uso comercial futuro | Obrigações |
|-----------|---------|----------------------|------------|
| Lightweight Charts 5.4.0 (TradingView, Inc.) | Apache-2.0 | Permitido | Manter LICENSE e aviso; o README do pacote exige **exibir o aviso de atribuição e um link para https://www.tradingview.com/** na página. Cumprido por `attributionLogo: true` no gráfico e pela página `/sobre` (licença e NOTICE servidos em `/static/vendor/lightweight-charts/`). SHA-256 do arquivo registrado no NOTICE |
| tslib (embutido no anterior) | 0BSD | Permitido | Nenhuma |
| FastAPI, Starlette | MIT | Permitido | Manter aviso de copyright (pacotes) |
| Jinja2 | BSD-3-Clause | Permitido | Idem |
| Uvicorn, httpx | BSD-3-Clause | Permitido | Idem |
| tzdata | Apache-2.0 | Permitido | Idem |

Fontes: só fontes do sistema (`system-ui`, Segoe UI no Windows); nenhuma fonte baixada.
Custo: R$ 0 (dentro do teto da Q-10).

### Padrões de mercado adotados (genéricos)

Inspirados em convenções comuns a plataformas de análise, *home brokers* e terminais, **sem**
reproduzir marca, logotipo, nome, paleta ou leiaute de produto específico:

| Padrão | Onde | Como aparece aqui |
|--------|------|-------------------|
| Lista de ativos (*watchlist*) com último preço e variação | Ativos (US-096) | Tabela densa, ordenável, agrupada por classe, variação com ▲/▼ e texto, origem e validação por linha. Não editável (D-08/7.1) |
| Gráfico de candles com volume | Ativos → gráfico (US-097) | Candles + histograma de volume em painel inferior, seletor 1M/6M/1A/tudo, dica com OHLCV e origem |
| Painel de sinais | Sinais atuais (US-051) | Tabela com direção, probabilidade, confiança, validade; por ora estado vazio (US-099) |
| Cartões de métricas | Desempenho, Carteira, Calibração | Cartão com valor, natureza, período, n e "calculado em" obrigatórios |
| Quadro de critérios | Backtests (G1–G13), Prontidão (C1–C11) | Tabela critério × medido × limite × situação |
| Barra superior de status | Todas | Rótulo PRELIMINAR, última atualização de dados |
| Menu lateral fixo | Todas | Seções do RF-035 na ordem do requisito |

### Tema (tokens)

Definidos em `static/css/app.css` (`:root`), tema escuro próprio:

- **Cores:** `--bg #0e1319`, `--surface #151c24`, `--surface-2 #1c2530`, `--border #2a3542`,
  `--text #e4eaf0`, `--text-muted #9fadbb`, `--accent #6cb4ee`, `--pos #4cc38a` (alta/acerto,
  sempre com ▲ ou ✓ e texto), `--neg #f27474` (queda/erro, sempre com ▼ ou ⛔ e texto),
  `--warn #e8b04b`; natureza: SIMULADO lilás, REAL verde, SOMBRA cinza tracejado,
  PRELIMINAR âmbar.
- **Contraste:** todo token de texto ≥ 4,5:1 sobre fundo e superfícies (WCAG AA), conferido por
  `tests/web/test_theme.py`.
- **Tipografia:** `system-ui`; números com `tabular-nums`; escala 12/13/14/16/20/26 px.
- **Espaçamento:** escala de 4 px (`--sp-1` a `--sp-6`), raio 6 px.

### Componentes padrão

Guia em `/interno/componentes` (rota interna, fora do menu): tabela ordenável e filtrável,
cartão de métrica (recusa valor sem natureza, período, n e "calculado em"), selos de natureza,
de origem e de validação, estado vazio, estado de erro, faixa global e variação com ícone.

## Consequências

- **Positivas:** sem Node no projeto; uma pilha de testes; a interface sobe com um comando e
  funciona sem internet; regra RN-037 apoiada pela arquitetura.
- **Negativas / riscos:** interatividade limitada a JavaScript simples; a biblioteca de gráfico é
  atualizada à mão (baixar a versão nova, conferir licença e SHA-256, atualizar o NOTICE).
- A faixa de alertas críticos, a de dias perdidos e o indicador vermelho de atraso continuam na
  US-050.
