$ErrorActionPreference = 'Stop'
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker Desktop is not installed or is not on PATH.' }
docker info *> $null; if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is installed but not running.' }
if (-not (Test-Path .env)) { Copy-Item .env.example .env; Write-Host 'Created .env from .env.example' }
docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw 'docker compose up failed.' }
for ($i=0; $i -lt 36; $i++) { try { Invoke-WebRequest http://localhost:8000/health/live -UseBasicParsing *> $null; break } catch { Start-Sleep -Seconds 5 } }
docker compose exec -T api python -m app.cli.migrate
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed. Run: docker compose logs api postgres' }
docker compose exec -T api python -m app.cli.seed
if ($LASTEXITCODE -ne 0) { throw 'Data seed failed. Run: docker compose logs api' }
docker compose exec -T api python -m app.cli.configure_metabase
if ($LASTEXITCODE -ne 0) { throw 'Metabase setup failed. Run: docker compose logs metabase api' }
& "$PSScriptRoot/scripts/smoke-test.ps1"
Write-Host "`nReady: API http://localhost:8000/docs | Grafana http://localhost:3001 | Metabase http://localhost:3000 | Adminer http://localhost:8080"
Write-Host 'Training login: support@noclab.local / training123'
