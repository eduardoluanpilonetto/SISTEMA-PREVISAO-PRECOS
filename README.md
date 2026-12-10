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
.\.tools\Scripts\python.exe -m pip install --require-hashes -r scripts\uv-requirements.txt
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

Código de saída: `0` sucesso ou ignorado por trava; `1` job falhou, banco indisponível ou fim da
execução não gravado em `job_runs` (o log `job_finished` vale); `2` erro de uso/configuração.

## Universo de ativos e catálogo de fontes

- `config/universe.toml`: ativos do universo (15 ações da lista padrão da Q-06) com id interno
  estável, tickers com vigência (`valid_from`) e `removed_on` para retirar um ativo sem perder o
  histórico. Ativos `role = "visualization"` (BTC/ETH provisórios) nunca recebem sinal.
- `config/sources.toml`: catálogo de fontes (RN-007) com endpoint, termos (link e data da
  leitura), restrições e a marca "provisória". Fontes nunca são apagadas.
- Os dois arquivos são validados ao carregar; configuração inválida interrompe a execução. O
  SHA-256 dos dois é gravado em `job_runs.runtime.universe_config_sha256` em toda execução.

## Coleta de preços D1 (dados reais)

```powershell
# Ações do universo, OHLCV bruto D1 da B3 (COTAHIST, ADR-006). Padrão: do 1º dia do mês,
# 12 meses atrás, até hoje. Período explícito e nova leitura da fonte (ignora o cache):
.\.venv\Scripts\market-signals.exe jobs run marketdata.equities_d1
.\.venv\Scripts\market-signals.exe jobs run marketdata.equities_d1 --param start=2026-01-02 --param end=2026-12-10
.\.venv\Scripts\market-signals.exe jobs run marketdata.equities_d1 --param start=2026-11-01 --param refresh=true
```

BTC/USDT e ETH/USDT (fonte **provisória**, só visualização; não decide a exchange de referência,
Q-17). Dia UTC; só candles fechados; padrão: 12 meses até ontem (UTC):

```powershell
.\.venv\Scripts\market-signals.exe jobs run marketdata.crypto_d1_provisional
```

- Grava em `candle_versions` (somente-inserção): uma versão por ativo, fonte e pregão. Rodar de
  novo não duplica; um valor alterado pela fonte vira **versão nova** (a original fica).
- `available_at`: momento real da coleta quando coletado no próprio dia do pregão; senão
  00:00 de Brasília do dia seguinte, marcado **aproximado** (convenção do ADR-006).
- Arquivos brutos baixados ficam em `var/cache/raw/` (não versionado). O arquivo do dia só é
  publicado pela B3 por volta das 21:00 de Brasília; antes disso aparece como "não publicado".
- Cada execução registra em `job_runs.details` candles novos, versões novas, arquivos lidos,
  ativos com falha e o hash do universo. Falha de um arquivo não impede gravar os demais; a
  execução termina `failed` (código de saída 1) com a mensagem redigida.
- Preços ainda **não validados** (a validação é a US-010): aparecem na interface com esse rótulo e
  nunca são devolvidos pela consulta de dados válidos.

## Interface web (uso interno)

```powershell
.\.venv\Scripts\market-signals.exe web        # sobe em http://127.0.0.1:8000  (Ctrl+C para parar)
```

Abra <http://127.0.0.1:8000> no navegador (Chrome, Edge ou Firefox, tela ≥ 1366 px). A interface
só aceita conexões desta máquina (RN-036). Para expor na rede (não recomendado, sem
autenticação), defina `SINAIS_WEB_HOST`; todas as telas passam a mostrar uma faixa de aviso.
Telas com dados reais (rode antes a coleta, seção acima):

- **Ativos** (`/ativos`): último fechamento bruto, variação bruta, fonte, coleta e validação.
- **Gráfico** (`/ativos/<id>`, ex.: `/ativos/petrobras_pn`): candles D1 com volume, zoom e período.
- **Saúde** (`/saude`): último dado por ativo, última tentativa de coleta e execuções dos jobs.

Guia de componentes: <http://127.0.0.1:8000/interno/componentes>. Decisões: [ADR-005](docs/adr/ADR-005-interface-web.md).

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
| `SINAIS_WEB_HOST`, `SINAIS_WEB_PORT` | Endereço da interface (padrão `127.0.0.1`, `8000`) |
| `SINAIS_WEB_ALLOWED_HOSTS` | Nomes aceitos no cabeçalho Host quando a interface é exposta na rede (separados por vírgula); sem eles, só endereços locais e o próprio `SINAIS_WEB_HOST` |

Segredos ficam só no `.env` ou em variáveis de ambiente. O `.gitignore` bloqueia `.env`,
dados (`var/`, `data/`), logs e backups.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest                 # tudo
.\.venv\Scripts\python.exe -m pytest -m "not db"     # só unitários (segundos)
.\scripts\check.ps1                                  # o mesmo que o CI: lint, tipos, segredos, testes + cobertura
```

Testes marcados `db` precisam de PostgreSQL, escolhido nesta ordem:
1. `SINAIS_TEST_ADMIN_DATABASE_URL` — servidor **descartável, só para testes**, com papel que
   cria bancos e papéis. **Nunca aponte para o banco oficial** do docker compose: os testes criam
   papéis e bancos, e uma sessão interrompida deixaria lixo no cluster que guarda os registros
   imutáveis e vai para o backup. Exemplo de contêiner separado (outra porta, sem volume, sem
   senha e acessível só em 127.0.0.1; apague com `docker stop sinais-test-db`):
   ```powershell
   docker run -d --rm --name sinais-test-db -p 127.0.0.1:55432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16-bookworm
   $env:SINAIS_TEST_ADMIN_DATABASE_URL = "postgresql://postgres@127.0.0.1:55432/postgres"
   ```
2. PostgreSQL 16 embutido (`pgserver`, instalado no `.venv`), sem Docker — **padrão local**.
   A primeira subida leva ~1 min no Windows;
3. nenhum: os testes `db` são **pulados** com a mensagem "Banco de teste indisponível". No CI e
   no `scripts\check.ps1`, `SINAIS_REQUIRE_DB_TESTS=1` transforma o pulo em falha.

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

## Validar a instalação oficial com Docker (critério de aceite 2 da US-001)

Num clone limpo, com o Docker Desktop aberto, cronometrando do início ao fim:

```powershell
git clone <url-do-repositorio> C:\temp\sinais-validacao
cd C:\temp\sinais-validacao
Measure-Command { .\scripts\bootstrap.ps1 | Out-Default } | Select-Object TotalMinutes
docker compose ps                                      # serviço db "healthy"
.\.venv\Scripts\market-signals.exe jobs run example.heartbeat --param items=3
docker compose exec db psql -U sinais_owner -d sinais -c "SELECT job_name, status, items_processed, started_at FROM job_runs ORDER BY started_at DESC LIMIT 3"
```

Esperado: bootstrap termina com "Ambiente pronto." em menos de 30 min, migrações aplicadas,
`pytest` verde e linhas `succeeded` em `job_runs`. Anexe a saída e o tempo ao parecer da US-001.
Para refazer do zero: `docker compose down -v` (**apaga o volume do banco**; só em validação).

## Publicar no GitHub e ligar o CI

1. No GitHub, crie um repositório **privado** e vazio (sem README nem .gitignore).
2. No PowerShell, na pasta do projeto:
   ```powershell
   git remote add origin https://github.com/<seu-usuario>/<repositorio>.git
   git push -u origin main
   ```
3. Em **Actions**, confira que o workflow `CI` rodou e que os três jobs ficaram verdes:
   `Lint, tipos e segredos`, `Testes (Linux + PostgreSQL 16)` e
   `Testes (Windows + PostgreSQL embutido)`.
4. Em **Settings → Branches → Add branch protection rule** (ou *Rulesets*) para `main`:
   marque *Require a pull request before merging* e *Require status checks to pass*, e
   selecione os três jobs acima como obrigatórios. Marque também *Do not allow bypassing*
   (inclui administradores).
5. Prove o bloqueio:
   ```powershell
   git switch -c teste-ci-bloqueio
   Set-Content tests\unit\test_falha_proposital.py "def test_falha(): assert False" -Encoding utf8
   git add tests\unit\test_falha_proposital.py; git commit -m "teste: falha proposital"
   git push -u origin teste-ci-bloqueio
   ```
   Abra o pull request: os jobs de teste devem falhar e o botão de merge deve ficar bloqueado.
   Registre o link do PR no parecer da US-001, feche o PR sem merge e apague a branch
   (`git switch main; git branch -D teste-ci-bloqueio; git push origin --delete teste-ci-bloqueio`).

## Banco de dados

- PostgreSQL 16, timestamps sempre `timestamptz`, sessão em UTC. Exibição em BRT é feita na
  interface (RNF-006).
- Dois papéis: `sinais_owner` (dono do schema; migrações) e `sinais_app` (aplicação; só DML).
- Privilégios padrão **fechados**: tabela nova dá ao papel da aplicação só `SELECT` e `INSERT`.
  `UPDATE` é concedido tabela a tabela, explicitamente, na migração que cria a tabela.
- Tabelas imutáveis (sinais, versões de modelo etc., em histórias futuras) recebem, na migração,
  `append_only_ddl()` (`src/market_signals/db/immutability.py`) — `REVOKE UPDATE, DELETE,
  TRUNCATE` do papel da aplicação **e** gatilhos que recusam essas operações para qualquer papel —
  e **devem** ser adicionadas a `IMMUTABLE_TABLES` no mesmo módulo.
- **Classificação total (US-091):** toda tabela nova entra em `IMMUTABLE_TABLES` **ou** em
  `MUTABLE_TABLES` (com justificativa escrita) na mesma migração. O teste permanente
  `tests/integration/test_immutability_registry.py` fica vermelho se houver tabela não
  classificada, se uma tabela fora de `MUTABLE_TABLES` der UPDATE/DELETE ao papel da aplicação
  (inclusive `GRANT UPDATE (coluna)`) ou se um gatilho de imutabilidade não disparar na operação
  normal (desabilitado, só em réplica, com `WHEN` ou `UPDATE OF coluna`).
- **Idempotência obrigatória:** a trava de jobs evita concorrência acidental, mas cai se a
  conexão cair. Toda tabela de dados e de sinais precisa de chave natural única (ex.: ativo +
  data + versão do modelo) e gravação com `INSERT ... ON CONFLICT DO NOTHING` (ADR-001).
- Instantes sempre com fuso: o adaptador do psycopg recusa `datetime` sem fuso em qualquer SQL.
- Logs e `job_runs.error_message` passam pelo redator de segredos (`market_signals.redaction`):
  mascara o valor de todo campo de log com nome sensível (`api_key`, `token`, `password`... também
  aninhado), chaves entre aspas (repr/JSON), `Bearer` em qualquer caixa, forma codificada
  (`%3D`) e senha de URL, mesmo com `@`.
- Nova migração: `.\.venv\Scripts\alembic.exe revision -m "descricao"` (escreva o SQL à mão).

## Estrutura

```
src/market_signals/   código (config, tempo, logs, banco, executor de jobs, CLI, coleta, interface web)
config/               universo de ativos e catálogo de fontes (versionados)
migrations/           migrações Alembic (fonte da verdade do schema)
tests/unit/           testes sem banco
tests/integration/    testes com PostgreSQL (marcador db)
docker/initdb/        criação do papel da aplicação no primeiro start do contêiner
scripts/              bootstrap.ps1 (instalação) e check.ps1 (CI local)
docs/                 requisitos, backlog, ADRs e pareceres de revisão
```
