#!/usr/bin/env bash
set -euo pipefail
for url in http://localhost:8000/health/live http://localhost:8000/docs http://localhost:9090/-/healthy http://localhost:3001/api/health http://localhost:3100/ready http://localhost:3000/api/health http://localhost:8080; do
  ready=false
  for attempt in {1..12}; do
    if curl -fsS "$url" >/dev/null; then ready=true; break; fi
    sleep 3
  done
  "$ready" || { echo "Smoke test failed: $url did not become ready." >&2; exit 1; }
  echo "OK $url"
done
token=$(curl -fsS -X POST http://localhost:8000/api/v1/auth/login -H 'Content-Type: application/json' -d '{"email":"support@noclab.local","password":"training123"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
[[ -n "$token" ]]; echo 'OK login'
curl -fsSG http://localhost:9090/api/v1/query --data-urlencode 'query=http_requests_total' | grep -q 'success'; echo 'OK Prometheus metrics'
curl -fsS -u "${GRAFANA_ADMIN_USER:-admin}:${GRAFANA_ADMIN_PASSWORD:-noclabadmin}" 'http://localhost:3001/api/search?query=API%20Golden%20Signals' | grep -q 'API Golden Signals'; echo 'OK Grafana dashboard'
docker compose exec -T api python -m app.cli.scenarios activate retry_storm_rate_limit >/dev/null
docker compose exec -T api python -m app.cli.scenarios deactivate retry_storm_rate_limit >/dev/null
echo 'OK scenario engine'
