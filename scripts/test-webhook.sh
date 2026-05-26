#!/usr/bin/env bash
# Fire a sample alert at a locally running receiver — works against both
# the Python and Node implementations.
set -euo pipefail

URL="${1:-http://localhost:8000/webhook}"
SECRET="${WEBHOOK_SECRET:-}"

if [[ -z "$SECRET" ]]; then
  ENV_FILE="$(cd "$(dirname "$0")/.." && pwd)/.env"
  if [[ -f "$ENV_FILE" ]]; then
    SECRET="$(grep -E '^WEBHOOK_SECRET=' "$ENV_FILE" | head -n1 | cut -d= -f2- || true)"
  fi
fi

if [[ -z "$SECRET" ]]; then
  echo "WEBHOOK_SECRET not set in env and not found in ../.env" >&2
  exit 2
fi

curl -sS -X POST "$URL" \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: $SECRET" \
  -d '{"symbol":"SPY","side":"buy","price":520.5,"qty":1,"strategy":"sma-cross"}'
echo
