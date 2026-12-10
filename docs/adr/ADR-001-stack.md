# ADR-001 — Stack técnica, banco de dados e fundação do projeto

- **Status:** proposto (aguarda parecer do `revisor-codigo`)
- **Data:** 2026-12-10
- **História:** US-001
- **Requisitos:** RNF-002, RNF-003 (base), RNF-004, RNF-006, RNF-008, RNF-009, RNF-011, RNF-013, RNF-014, RNF-015, RNF-017, RNF-018, RF-058 (trava)

## Contexto

O MVP roda no notebook Windows 11 do fundador (Q-11) e precisa migrar para uma VM Linux
sempre ligada antes do forward test oficial, **só com reimplantação** (RNF-002, RNF-011).
Volumes são pequenos (RNF-017: < 1 GB de candles D1, ~250 mil sinais/ano por versão de cripto,
≤ 20 GB no 1º ano). Há um único operador. As exigências mais caras de mudar depois são:
imutabilidade no armazenamento (RNF-003), timestamps UTC (RNF-006), reprodutibilidade com
lockfile (RNF-004) e convivência com o uso pessoal do notebook (RNF-018). Teto de custo:
R$ 300/mês (Q-10, padrão).

Ambiente verificado no notebook em 2026-12-10: Python 3.12.4 (e 3.11), Git 2.36, Docker Desktop
instalado com Compose v2.28 (daemon **parado** no momento), WSL disponível, sem PostgreSQL
nativo, sem `uv`.

## Decisão

| Tema | Escolha | Observação |
|------|---------|-----------|
| Linguagem | **Python 3.12** (`>=3.12,<3.13`) | Ecossistema de dados/ML (pandas/polars, scikit-learn, LightGBM) |
| Banco | **PostgreSQL 16 puro**, em contêiner `postgres:16-bookworm` via **Docker Compose** | **Sem TimescaleDB no MVP** (ver alternativas) |
| Acesso a dados | SQLAlchemy 2 (Core) + psycopg 3 | Sem ORM pesado; SQL explícito |
| Migrações | Alembic, com SQL escrito à mão | Fonte da verdade do schema; teste garante espelho com `schema.py` |
| Web/API interna | **FastAPI + Uvicorn**, ouvindo só em `127.0.0.1` | Entra no M4 (interface). A tecnologia de telas (ex.: templates no servidor x SPA) terá ADR próprio no início do M4 (RNF-014) |
| Dependências | **uv** 0.13.14 com **`uv.lock`** universal (Windows + Linux) | `uv` instalado em `.tools\` do projeto, sem instalação no sistema |
| Configuração | pydantic-settings; variáveis `SINAIS_*` + `.env` local não versionado | Segredos sem valor padrão; `SecretStr` evita vazamento em logs/repr |
| Logs | structlog, JSON por linha, `timestamp` UTC (`Z`), `run_id` por contexto | Um arquivo por dia UTC em `var/logs/`; a aplicação nunca apaga logs (RNF-013) |
| Executor de jobs | CLI própria (`market-signals jobs run`) + **trava `pg_try_advisory_lock`** + tabela `job_runs` | Agendamento pelo Agendador de Tarefas do Windows (RF-058, US futura) ou cron/systemd no Linux |
| Tempo | `timestamptz` em toda coluna de instante; sessão `timezone=UTC`; tipo `UTCDateTime` e **adaptador psycopg** recusam datetime sem fuso em qualquer SQL (inclusive `text()`); ruff `DTZ` proíbe datetime ingênuo no código | Teste de schema falha se surgir coluna `timestamp without time zone` |
| Imutabilidade (base) | Papéis separados: `sinais_owner` (DDL/migrações) e `sinais_app` (só DML). **Privilégios padrão fechados** (migração 0002): tabela nova dá ao papel da aplicação só SELECT e INSERT; UPDATE é concedido tabela a tabela. Helper `append_only_ddl()` = `REVOKE UPDATE, DELETE, TRUNCATE` **+** gatilhos `forbid_mutation()` que recusam UPDATE/DELETE/TRUNCATE para qualquer papel. **Registro central `IMMUTABLE_TABLES`** + teste permanente que confere gatilhos ativos e privilégios de cada tabela registrada e acusa tabela com gatilho fora do registro | As tabelas imutáveis em si chegam nas histórias de sinais/modelos; testado em tabelas de teste (inclui controle negativo) |
| Reprodutibilidade | `job_runs.runtime` registra versão do Python, plataforma, versão do app, commit git, `git_dirty` (alterações não commitadas) e SHA-256 do `uv.lock` | RNF-004. Corridas oficiais (sinais, backtest) deverão recusar árvore suja, nas histórias respectivas |
| Segredos em logs | Redator central (`market_signals.redaction`) no processador do structlog e antes de gravar `job_runs.error_message`: credenciais em URL, parâmetros `*key`, `*token`, `*secret`, `password`, `signature` e cabeçalhos `Bearer` | Preventivo para as APIs de dados das próximas histórias |
| Testes | pytest + pytest-cov (mínimo 90%); testes de banco marcados `db` | Banco de teste: servidor configurado → PostgreSQL 16 embutido (`pgserver`, só dev) → pulo explícito |
| Qualidade | ruff (lint + formatação), mypy `strict` em `src/` | |
| Segredos | **detect-secrets** (pre-commit + CI) com `.secrets.baseline` | `.gitignore` bloqueia `.env`, dados, logs, backups |
| CI | **GitHub Actions** (`.github/workflows/ci.yml`): lint, tipos, segredos, testes em Linux (PostgreSQL 16 de serviço) e Windows (embutido) | Bloqueio de merge exige *branch protection* no remoto |

### Por que contêiner e não PostgreSQL nativo no Windows

- **Mesma imagem no notebook e na VM Linux**: a migração (RNF-002) vira `docker compose up` +
  restauração do backup, sem diferença de versão, locale ou extensões.
- Um comando para subir (RNF-011); Docker Desktop **já está instalado** no notebook.
- Porta publicada só em `127.0.0.1`; dados em volume nomeado (`pgdata`).
- **Risco conhecido:** o Docker Desktop é um aplicativo de sessão de usuário (sobe no logon, não
  no boot). Se o notebook reiniciar sem logon, o banco fica fora do ar até o logon. Com o
  notebook em suspensão (cenário típico), o contêiner volta junto. O spike US-004 (despertar no
  Windows) vai medir isso. **Plano B sem mudança de código:** PostgreSQL 16 nativo como serviço
  do Windows (sobe no boot), trocando só as URLs do `.env`.

### Por que sem TimescaleDB no MVP

- Volume D1 do MVP (RNF-017) é da ordem de 10⁶ linhas: PostgreSQL puro com índice
  `(ativo, data)` responde bem e com folga às metas de RNF-010.
- TimescaleDB adiciona dependência de extensão (sem instalador oficial simples para Windows
  nativo, ausente do PostgreSQL embutido usado nos testes, licença TSL em parte dos recursos) e
  complica o plano B nativo e a restauração.
- **Reavaliar** se entrarem dados intradiários ou se as consultas de séries passarem das metas
  de RNF-010. A troca é aditiva (`CREATE EXTENSION` + `create_hypertable`), sem reescrever código.

### Por que executor próprio e não Celery/Airflow/APScheduler

Um operador, poucos jobs diários, notebook que dorme: um orquestrador residente (Airflow,
Celery + broker, APScheduler em daemon) consome memória e CPU o tempo todo (RNF-018) e não
sobrevive melhor a suspensões. O Agendador de Tarefas do Windows (e cron/systemd no Linux)
dispara a CLI; a trava de sessão do PostgreSQL impede execução simultânea e é liberada
automaticamente se o processo morrer (sem arquivo de trava órfão). Execução ignorada por trava
não grava linha em `job_runs` (termina sem efeito) e emite log `job_skipped_locked`.

### Trava e idempotência (obrigatório para as próximas histórias)

A trava `pg_try_advisory_lock` vale enquanto a **conexão dedicada** estiver viva. Se essa
conexão cair no meio do job (reinício do PostgreSQL ou do Docker Desktop, rede), o servidor
libera a trava e um novo disparo pode rodar em paralelo. O executor:
- confere, ao fim do job, se a sessão da trava continua viva e registra `job_lock_lost` se não;
- trata a falha ao liberar a trava numa conexão morta como aviso (`job_lock_release_failed`),
  sem trocar o resultado do job nem derrubar a CLI;
- escreve o log `job_finished` **antes** de gravar o fim em `job_runs`; se a gravação falhar,
  registra `job_run_persist_failed` com o `run_id`, preserva o erro original do job e a CLI sai
  com código 1.

Portanto, a trava evita concorrência **acidental**, mas **não substitui a idempotência**:
toda tabela de dados e de sinais **deve** ter chave natural única (ex.: ativo + data de
referência + versão do modelo; fonte + ativo + data + versão do candle) e gravar com
`INSERT ... ON CONFLICT DO NOTHING` (ou verificação equivalente na mesma transação). Em
tabelas somente-inserção, uma duplicata não pode ser apagada depois.

### Alternativas consideradas

| Alternativa | Motivo de não adotar agora |
|-------------|---------------------------|
| PostgreSQL + TimescaleDB | Ver acima; reavaliar com dados intradiários |
| PostgreSQL nativo no Windows | É o plano B; perde a paridade com a VM Linux e exige instalação no sistema |
| SQLite / DuckDB | Sem papéis/permissões para RNF-003; concorrência de escrita limitada; DuckDB pode entrar depois para análises de backtest em Parquet |
| pip + pip-tools / Poetry | `uv.lock` é universal (Windows e Linux num só arquivo) e muito mais rápido; Poetry exigiria instalação global |
| gitleaks | Binário não instalado no notebook; a Action exige licença para contas de organização. detect-secrets roda via pip no `.venv` |

## Estimativa de custo mensal (RNF-015, teto R$ 300)

| Item | Fase notebook (agora) | Fase VM (antes do forward test oficial) |
|------|----------------------|------------------------------------------|
| Python, PostgreSQL, FastAPI, bibliotecas | R$ 0 (código aberto) | R$ 0 |
| Docker Desktop | R$ 0 se a empresa se enquadrar no uso gratuito dos termos da Docker (pequena empresa / uso pessoal) — **confirmar** | Docker Engine no Linux: R$ 0 |
| Computação | R$ 0 (notebook existente) | VM 2 vCPU / 4 GB / 40–80 GB: **~R$ 40 a R$ 150** conforme provedor |
| Backup externo criptografado | R$ 0–15 (nuvem pessoal existente ou disco externo) | R$ 5–30 (armazenamento de objetos, < 50 GB) |
| CI (GitHub Actions, repositório privado) | R$ 0 dentro da cota gratuita (~2.000 min/mês; Windows conta em dobro; uso estimado ~1.000 min/mês) | R$ 0 |
| Dados de mercado | R$ 0 (fontes gratuitas; Q-14/US-002) | R$ 0; eventual plano pago de agregador cripto é decisão da Q-18, fora deste ADR |
| **Total estimado** | **R$ 0–15/mês** | **~R$ 45–180/mês** (abaixo do teto de R$ 300) |

Valores são estimativas de ordem de grandeza (câmbio e preços de dez/2026 não cotados
formalmente); a cotação exata entra no ADR de migração para a VM.

## Consequências

- **Positivas:** mesma stack no notebook e na VM; banco sobe com um comando; trava sem estado
  órfão; schema e permissões versionados; toda execução de job é rastreável por `run_id` em log
  e banco; CI reproduz Linux e Windows.
- **Negativas / riscos:**
  - Docker Desktop depende de logon (mitigação: US-004 e plano B nativo).
  - O `POSTGRES_USER` do contêiner (`sinais_owner`) é superusuário. A proteção de RNF-003 vale
    para o papel da aplicação (sem privilégio) e, via gatilho, para qualquer papel em operações
    normais; um superusuário ainda pode desabilitar gatilhos. A cadeia de hashes com âncora
    externa (RN-028, RN-049) cobre esse caso. Endurecimento possível na VM: dono do schema sem
    superusuário.
  - `pgserver` (PostgreSQL embutido) é usado **só em testes** e precisou de dois contornos no
    Windows (binários copiados para caminho ASCII, porque o projeto está em `D:\Protótipo IA`,
    e base de fusos copiada do pacote `tzdata`). O CI Linux usa o PostgreSQL 16 oficial.
  - Execução que morre no meio (queda de energia) fica com `status = 'running'` em `job_runs`;
    a detecção de execuções órfãs (status `abandoned`, conferindo `pg_locks`) fica para a
    história de RF-059, que precisa vir antes de qualquer métrica sobre `job_runs`.
  - A senha do papel da aplicação fica no ambiente do contêiner (visível em `docker inspect`
    para quem já controla o Docker do notebook). O script de initdb a lê com `\getenv`, sem
    expô-la na linha de comando. Endurecimento possível na VM: `*_FILE` / Docker secrets.
  - Sem remoto, o bloqueio de merge pelo CI ainda não está ativo (depende do fundador criar o
    repositório privado e ligar *branch protection*).
