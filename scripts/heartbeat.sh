#!/usr/bin/env bash
set -euo pipefail
: "${PORT:=9091}"
: "${API_TOKEN:=}"
ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
curl -sS -X POST "http://127.0.0.1:${PORT}/timeline" \
  -H "Authorization: Bearer ${API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d "{\"note\":\"heartbeat\",\"by\":\"heimdall-bridge\",\"ts\":\"${ts}\"}" >/dev/null
