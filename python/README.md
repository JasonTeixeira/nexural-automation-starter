# Python receiver — FastAPI

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env       # then edit WEBHOOK_SECRET
uvicorn app:app --reload --port 8000
```

## Test locally (no TradingView needed)

```bash
SECRET="$(grep WEBHOOK_SECRET ../.env | cut -d= -f2-)"
curl -s -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: $SECRET" \
  -d '{"symbol":"SPY","side":"buy","price":520.5,"qty":1,"strategy":"sma-cross"}' | jq .
```

Expected (log-only mode): `{"status":"logged","paper_order":null}`.
With Alpaca paper creds set: `{"status":"submitted","paper_order":{...}}`.

## Health

```bash
curl -s http://localhost:8000/health | jq .
```
