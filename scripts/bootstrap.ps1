<#
.SYNOPSIS
  Prepara o ambiente do projeto no Windows 11 (ADR-001 / README).
.DESCRIPTION
  1. confere pre-requisitos (Python 3.12, Git, Docker);
  2. cria .tools\ com o uv na versao fixada e instala as dependencias travadas (uv.lock) em .venv\;
  3. gera o .env com senhas aleatorias (se ainda nao existir);
  4. sobe o PostgreSQL (docker compose), aplica as migracoes e roda os testes.
  Use -SkipDocker para preparar apenas o Python (os testes de banco usam o PostgreSQL embutido).
#>
param(
    [switch]$SkipDocker,
    [switch]$SkipTests
)
$ErrorActionPreference = 'Stop'
$UvVersion = '0.13.14'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Write-Step([string]$Message) { Write-Host "==> $Message" -ForegroundColor Cyan }
function Assert-LastExit([string]$What) { if ($LASTEXITCODE -ne 0) { throw "$What falhou (codigo $LASTEXITCODE)." } }

Write-Step 'Conferindo pre-requisitos'
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { throw 'Python Launcher (py) nao encontrado. Instale o Python 3.12 (ver README).' }
$python = (& py -3.12 -c 'import sys; print(sys.executable)').Trim()
Assert-LastExit 'Localizar Python 3.12'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git nao encontrado (ver README).' }
if (-not $SkipDocker -and -not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker nao encontrado. Instale o Docker Desktop ou use -SkipDocker (ver README).'
}

Write-Step "Instalando uv $UvVersion em .tools\ (isolado do sistema)"
if (-not (Test-Path '.tools\Scripts\python.exe')) { & $python -m venv .tools; Assert-LastExit 'Criar .tools' }
# Versao e hashes fixados em scripts\uv-requirements.txt (cadeia de suprimentos).
& .\.tools\Scripts\python.exe -m pip install --quiet --disable-pip-version-check --require-hashes -r scripts\uv-requirements.txt
Assert-LastExit 'Instalar uv'
$uv = Join-Path $Root '.tools\Scripts\uv.exe'

Write-Step 'Instalando dependencias travadas (uv.lock) em .venv\'
$env:UV_PYTHON = $python
$env:UV_PYTHON_DOWNLOADS = 'never'
$env:UV_LINK_MODE = 'copy'
& $uv sync --frozen
Assert-LastExit 'uv sync'
& .\.venv\Scripts\pre-commit.exe install
Assert-LastExit 'pre-commit install'

if (-not (Test-Path '.env')) {
    Write-Step 'Gerando .env com senhas aleatorias (arquivo NAO versionado)'
    $bytes = New-Object byte[] 24
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes); $owner = ($bytes | ForEach-Object { $_.ToString('x2') }) -join ''
    $rng.GetBytes($bytes); $app = ($bytes | ForEach-Object { $_.ToString('x2') }) -join ''
    $content = (Get-Content '.env.example' -Raw -Encoding UTF8).Replace('<senha-do-dono>', $owner).Replace('<senha-da-aplicacao>', $app)
    [System.IO.File]::WriteAllText((Join-Path $Root '.env'), $content, (New-Object System.Text.UTF8Encoding $false))
}

if (-not $SkipDocker) {
    Write-Step 'Subindo o PostgreSQL (docker compose)'
    & docker compose up -d --wait
    Assert-LastExit 'docker compose up (o Docker Desktop esta aberto?)'
    Write-Step 'Aplicando migracoes'
    & .\.venv\Scripts\market-signals.exe db upgrade
    Assert-LastExit 'Migracoes'
    Write-Step 'Executando o job de exemplo'
    & .\.venv\Scripts\market-signals.exe jobs run example.heartbeat
    Assert-LastExit 'Job de exemplo'
}

if (-not $SkipTests) {
    Write-Step 'Rodando os testes'
    & .\.venv\Scripts\python.exe -m pytest
    Assert-LastExit 'pytest'
}
Write-Step 'Ambiente pronto.'
