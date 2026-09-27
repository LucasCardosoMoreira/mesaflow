param([string]$PostgresBin = 'C:\Program Files\PostgreSQL\18\bin')
$ErrorActionPreference = 'Stop'
$workspace = Split-Path $PSScriptRoot -Parent
$dataPath = Join-Path $workspace '.postgres'
if (-not (Test-Path (Join-Path $dataPath 'PG_VERSION'))) {
    & (Join-Path $PostgresBin 'initdb.exe') -D $dataPath -U mesaflow -A trust --encoding=UTF8 --locale=C
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao inicializar PostgreSQL.' }
}
# Local-only cluster, bound to loopback. Never use trust authentication on a server.
& (Join-Path $PostgresBin 'pg_ctl.exe') -D $dataPath -l (Join-Path $workspace 'postgres.log') -o '-p 55432 -h 127.0.0.1' start
& (Join-Path $PostgresBin 'createdb.exe') -h 127.0.0.1 -p 55432 -U mesaflow mesaflow
& (Join-Path $PostgresBin 'createdb.exe') -h 127.0.0.1 -p 55432 -U mesaflow mesaflow_test
