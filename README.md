# nexural-automation-starter

> Minimal, paper-money-safe webhook + paper-order starter kit for the **[Nexural automation hub](https://www.nexural.com/learn/automation)**.

This repo is the working code behind the two quickstarts on the hub:

- **[Your first automation · 15 min](https://www.nexural.com/learn/automation#first-automation-15min)** — TradingView alert → webhook → log
- **[Your first paper order · 10 min](https://www.nexural.com/learn/automation#first-paper-order-10min)** — webhook → Alpaca paper order

Pick the runtime you're comfortable with — both expose the same `/webhook` endpoint shape and both ship with the same `.env` schema.

---

## What you get

```
nexural-automation-starter/
├── python/             FastAPI receiver + Alpaca paper-order client
├── node/               Express receiver + Alpaca paper-order client
├── pine/               Pine Script v5 alert snippet (copy/paste into TradingView)
├── scripts/            Local test helpers (curl-based)
├── .env.example        One config schema for both runtimes
└── README.md           You are here
```

Both servers:

- Validate a shared `WEBHOOK_SECRET` (header `X-Webhook-Secret`) so a public ngrok URL can't be sprayed by randoms.
- Log every incoming alert with timestamp, symbol, side, and price.
- Forward to **Alpaca paper** (default — never real money) when `ALPACA_KEY`/`ALPACA_SECRET` are set; otherwise stay in log-only mode.
- Cap orders to a configurable max notional so a runaway alert can't blow up the paper account either.

---

## 60-second start (Python)

```bash
git clone https://github.com/JasonTeixeira/nexural-automation-starter.git
cd nexural-automation-starter/python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env       # edit WEBHOOK_SECRET at minimum
uvicorn app:app --reload --port 8000
```

In a second terminal, expose it:

```bash
ngrok http 8000
# → https://abcd-1234.ngrok-free.app
```

Then point a TradingView alert at `https://abcd-1234.ngrok-free.app/webhook` with the JSON body from [`pine/alert-message.json`](./pine/alert-message.json) and the `X-Webhook-Secret` header.

---

## 60-second start (Node)

```bash
cd nexural-automation-starter/node
npm install
cp ../.env.example .env
node server.js
```

Same ngrok step. Same alert body. Same outcome.

---

## Going to paper orders

1. Create a free **paper** account at [alpaca.markets](https://alpaca.markets/). Generate paper API keys.
2. Fill in `.env`:
   ```
   ALPACA_KEY=PK...
   ALPACA_SECRET=...
   ALPACA_BASE_URL=https://paper-api.alpaca.markets
   MAX_NOTIONAL_USD=500
   ```
3. Restart the server. Every webhook that passes the secret check is now routed to a paper order with a strict notional cap.

---

## What this repo deliberately does NOT do

- **No live trading.** Default `ALPACA_BASE_URL` points at the paper sandbox. If you change it to live, that's on you.
- **No strategy.** This is a transport layer. The strategy lives in your Pine Script / your head.
- **No persistence.** Logs are line-delimited JSON to stdout. Pipe it to a file if you want.
- **No retries.** First version on purpose — get it working end-to-end before adding queues.

The [hub guide](https://www.nexural.com/learn/automation) covers each of these as upgrades.

---

## License

MIT — do whatever, no warranty, paper money only.
