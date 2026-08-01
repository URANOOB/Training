#!/usr/bin/env bash
set -euo pipefail
command="${1:-list}"
scenario="${2:-}"
if [[ -n "$scenario" ]]; then
  docker compose exec -T api python -m app.cli.scenarios "$command" "$scenario"
else
  docker compose exec -T api python -m app.cli.scenarios "$command"
fi
