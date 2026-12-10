# Protótipo IA — sinais de compra e venda (MVP interno)

MVP interno que estima movimentos de preço de ações da B3 e criptomoedas e emite sinais
probabilísticos (nunca promessa de lucro). Roda no notebook Windows 11 do fundador e foi
estruturado para migrar para uma VM Linux sem mudança de código (RNF-002, RNF-011).

- Requisitos: `docs/requisitos/` · Backlog: `docs/backlog.md` · Decisões técnicas: `docs/adr/`
- Stack e justificativas: [ADR-001](docs/adr/ADR-001-stack.md)

## Pré-requisitos (máquina limpa)

| Item | Versão | Observação |
|------|--------|-----------|
| Windows 11 (ou Linux) | — | No Windows, use o PowerShell |
| Python | 3.12.x | <https://www.python.org/downloads/> — marque "py launcher" |
| Git | ≥ 2.36 | <https://git-scm.com/download/win> |
| Docker Desktop | ≥ 4.30 (Compose v2) | Necessário para o banco oficial. Deixe "Start Docker Desktop when you sign in" ligado |

Nada mais precisa ser instalado no sistema: o gerenciador de dependências (`uv`) e todas as
bibliotecas ficam em pastas do projeto (`.tools\` e `.venv\`).

## Instalação (≈ 15 min)

```powershell
git clone <url-do-repositorio> "D:\Protótipo IA"   # ou copie a pasta
cd "D:\Protótipo IA"
# Se o PowerShell bloquear scripts: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\scripts\bootstrap.ps1
```

O `bootstrap.ps1`:
1. confere Python 3.12, Git e Docker;
2. instala o `uv` (versão fixada) em `.tools\` e as dependências travadas do `uv.lock` em `.venv\`;
3. instala os ganchos de pre-commit (varredura de segredos e lint);
4. gera o `.env` com senhas aleatórias, se não existir (o `.env` **nunca** é versionado);
5. sobe o PostgreSQL 16 (`docker compose up -d --wait`), aplica as migrações, executa o job de
   exemplo e roda a suíte de testes.

Sem Docker (só para desenvolver/testar): `.\scripts\bootstrap.ps1 -SkipDocker`. Os testes de
banco usam então um PostgreSQL 16 embutido (pacote `pgserver`, apenas desenvolvimento).

### Passo a passo manual (equivalente)

```powershell
py -3.12 -m venv .tools
.\.tools\Scripts\python.exe -m pip install uv==0.13.14
$env:UV_PYTHON = (py -3.12 -c "import sys; print(sys.executable)")
.\.tools\Scripts\uv.exe sync --frozen
Copy-Item .env.example .env        # e troque os marcadores <...> por senhas fortes
docker compose up -d --wait
.\.venv\Scripts\market-signals.exe db upgrade
.\.venv\Scripts\python.exe -m pytest
```

No Linux é igual, trocando `.\.venv\Scripts\` por `.venv/bin/` e `py -3.12` por `python3.12`.

## Uso

```powershell
.\.venv\Scripts\market-signals.exe db upgrade                     # aplica migrações (papel dono)
.\.venv\Scripts\market-signals.exe jobs list                      # jobs cadastrados
.\.venv\Scripts\market-signals.exe jobs run example.heartbeat --param items=5
```

Cada execução de job:
- obtém uma **trava** no PostgreSQL (`pg_try_advisory_lock`); se outra execução do mesmo job
  estiver em andamento, termina **sem efeito** (log `job_skipped_locked`, código de saída 0);
- grava uma linha em `job_runs` (`run_id`, início, fim, duração, status, nº de itens, erro,
  versão do Python, plataforma, commit e hash do `uv.lock`);
- escreve logs JSON com `run_id` em `var\logs\app-AAAA-MM-DD.jsonl` (dia UTC) e no stderr.

Para ver a trava funcionando, abra dois terminais e rode quase ao mesmo tempo:
`market-signals jobs run example.heartbeat --param sleep_seconds=20`.

Código de saída: `0` sucesso ou ignorado por trava; `1` job falhou; `2` erro de uso/configuração.

## Configuração

Por variáveis de ambiente (prefixo `SINAIS_`) ou pelo arquivo `.env` local. Modelo em
`.env.example`.

| Variável | Uso |
|----------|-----|
| `SINAIS_DATABASE_URL` | Conexão da aplicação e dos jobs (papel `sinais_app`, sem DDL) |
| `SINAIS_MIGRATIONS_DATABASE_URL` | Conexão do dono do schema, só para migrações |
| `SINAIS_APP_DB_ROLE` | Nome do papel da aplicação (padrão `sinais_app`) |
| `SINAIS_DB_OWNER_PASSWORD`, `SINAIS_DB_APP_PASSWORD`, `SINAIS_DB_PORT` | Usadas pelo `docker compose` ao criar o banco |
| `SINAIS_LOG_DIR`, `SINAIS_LOG_LEVEL` | Pasta e nível dos logs (padrão `var/logs`, `INFO`) |

Segredos ficam só no `.env` ou em variáveis de ambiente. O `.gitignore` bloqueia `.env`,
dados (`var/`, `data/`), logs e backups.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest                 # tudo
.\.venv\Scripts\python.exe -m pytest -m "not db"     # só unitários (segundos)
.\scripts\check.ps1                                  # o mesmo que o CI: lint, tipos, segredos, testes + cobertura
```

Testes marcados `db` precisam de PostgreSQL, escolhido nesta ordem:
1. `SINAIS_TEST_ADMIN_DATABASE_URL` — servidor com papel que cria bancos e papéis
   (ex.: `postgresql://sinais_owner:<senha>@127.0.0.1:5432/postgres` do docker compose);
2. PostgreSQL 16 embutido (`pgserver`, instalado no `.venv`), sem Docker. A primeira subida leva
   ~1 min no Windows;
3. nenhum: os testes `db` são **pulados** com a mensagem "Banco de teste indisponível". No CI,
   `SINAIS_REQUIRE_DB_TESTS=1` transforma o pulo em falha.

Cada sessão de testes cria um banco descartável (`sinais_test_<id>`) e o apaga no fim.

## CI e varredura de segredos

- `.github/workflows/ci.yml`: lint (ruff), tipos (mypy), varredura de segredos (detect-secrets) e
  testes em Linux (PostgreSQL 16 em contêiner) e Windows (PostgreSQL embutido), com cobertura
  mínima de 90%.
- Para que um teste falhando **impeça a integração**, ao criar o repositório remoto ative
  *branch protection* na `main` exigindo os jobs `Lint, tipos e segredos`,
  `Testes (Linux + PostgreSQL 16)` e `Testes (Windows + PostgreSQL embutido)`.
- Localmente, o pre-commit roda detect-secrets e ruff a cada commit. Se um falso positivo
  aparecer, revise e atualize a linha de base:
  `.\.venv\Scripts\detect-secrets.exe scan --baseline .secrets.baseline`.

## Banco de dados

- PostgreSQL 16, timestamps sempre `timestamptz`, sessão em UTC. Exibição em BRT é feita na
  interface (RNF-006).
- Dois papéis: `sinais_owner` (dono do schema; migrações) e `sinais_app` (aplicação; só DML).
- Tabelas imutáveis (sinais, versões de modelo etc., em histórias futuras) recebem, na migração,
  `append_only_ddl()` (`src/market_signals/db/immutability.py`): `REVOKE UPDATE, DELETE,
  TRUNCATE` do papel da aplicação **e** gatilhos que recusam essas operações para qualquer papel.
- Nova migração: `.\.venv\Scripts\alembic.exe revision -m "descricao"` (escreva o SQL à mão).

## Estrutura

```
src/market_signals/   código (config, tempo, logs, banco, executor de jobs, CLI)
migrations/           migrações Alembic (fonte da verdade do schema)
tests/unit/           testes sem banco
tests/integration/    testes com PostgreSQL (marcador db)
docker/initdb/        criação do papel da aplicação no primeiro start do contêiner
scripts/              bootstrap.ps1 (instalação) e check.ps1 (CI local)
docs/                 requisitos, backlog, ADRs e pareceres de revisão
```
