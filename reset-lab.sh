#!/usr/bin/env bash
set -euo pipefail
read -r -p 'This removes the local lab volumes. Type RESET to continue: ' answer
[[ "$answer" == 'RESET' ]] || { echo 'Cancelled.'; exit 0; }
docker compose down -v
./start-lab.sh
