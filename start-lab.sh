#!/usr/bin/env bash
set -euo pipefail
command -v docker >/dev/null || { echo 'Docker is required.'; exit 1; }
docker info >/dev/null || { echo 'Docker daemon is not running.'; exit 1; }
[[ -f .env ]] || cp .env.example .env
docker compose up --build -d
for i in {1..36}; do curl -fsS http://localhost:8000/health/live >/dev/null && break; sleep 5; done
docker compose exec -T api python -m app.cli.migrate
docker compose exec -T api python -m app.cli.seed
docker compose exec -T api python -m app.cli.configure_metabase
./scripts/smoke-test.sh
echo 'Ready: http://localhost:8000/docs (API), :3001 (Grafana), :3000 (Metabase), :8080 (Adminer)'
