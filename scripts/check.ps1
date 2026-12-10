<#
.SYNOPSIS
  Mesmas verificacoes do CI, rodando localmente: lint, formatacao, tipos, segredos e testes.
#>
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$bin = Join-Path $Root '.venv\Scripts'
$failed = @()
# Como no CI: sem banco de teste, os testes `db` FALHAM em vez de serem pulados.
$env:SINAIS_REQUIRE_DB_TESTS = '1'

function Invoke-Check([string]$Name, [scriptblock]$Command) {
    Write-Host "==> $Name" -ForegroundColor Cyan
    & $Command
    if ($LASTEXITCODE -ne 0) { $script:failed += $Name }
}

Invoke-Check 'ruff check' { & "$bin\ruff.exe" check . }
Invoke-Check 'ruff format' { & "$bin\ruff.exe" format --check . }
Invoke-Check 'mypy' { & "$bin\mypy.exe" }
Invoke-Check 'detect-secrets' {
    $files = git ls-files --cached --others --exclude-standard | Where-Object { $_ -ne 'uv.lock' }
    & "$bin\detect-secrets-hook.exe" --baseline .secrets.baseline @files
}
Invoke-Check 'pytest + cobertura' { & "$bin\python.exe" -m pytest --cov --cov-report=term-missing }

if ($failed.Count -gt 0) {
    Write-Host ("FALHOU: " + ($failed -join ', ')) -ForegroundColor Red
    exit 1
}
Write-Host 'Todas as verificacoes passaram.' -ForegroundColor Green
