# Node receiver — Express

## Run

```bash
npm install
cp ../.env.example .env       # then edit WEBHOOK_SECRET
node server.js                # or: npm run dev
```

Requires Node 18+ (uses the built-in `fetch`).

## Test locally

```bash
SECRET="$(grep WEBHOOK_SECRET ../.env | cut -d= -f2-)"
curl -s -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: $SECRET" \
  -d '{"symbol":"SPY","side":"buy","price":520.5,"qty":1,"strategy":"sma-cross"}' | jq .
```

Same response shape as the Python receiver.

## Health

```bash
curl -s http://localhost:8000/health | jq .
```
