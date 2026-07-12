# Nexural Automation Starter

**A paper-money-safe TradingView → webhook → Alpaca paper-order pipeline: one config schema, two runtimes (FastAPI and Express), and guardrails that make a runaway alert boring instead of expensive.**

![License: MIT](https://img.shields.io/badge/License-MIT-green)
![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)
![Node](https://img.shields.io/badge/Node%2018%2B-Express-339933?logo=nodedotjs&logoColor=white)
![Trading](https://img.shields.io/badge/trading-paper%20only%20by%20default-orange)

This is the working code behind the two quickstarts on the **[Nexural automation hub](https://www.nexural.com/learn/automation)**:

- **[Your first automation · 15 min](https://www.nexural.com/learn/automation#first-automation-15min)** — TradingView alert → webhook → structured log
- **[Your first paper order · 10 min](https://www.nexural.com/learn/automation#first-paper-order-10min)** — webhook → Alpaca paper order

## Why this exists

Every "connect TradingView to a broker" tutorial skips the parts that matter: authenticating the webhook, validating the payload, and capping what a misfiring alert can do. This starter is the transport layer done safely — a public tunnel URL can't be sprayed by strangers, malformed alerts are rejected with clear errors, and every order is hard-capped and routed to Alpaca's **paper** sandbox by default. It is deliberately a starter, not a strategy: the trading logic stays in your Pine Script.

## Architecture

```mermaid
flowchart LR
    PINE[TradingView alert<br/>Pine v5 SMA-cross strategy] -->|JSON body + X-Webhook-Secret header| NGROK[ngrok tunnel]
    NGROK --> RX[POST /webhook<br/>FastAPI app.py or Express server.js]
    RX -->|wrong or missing secret| REJ[401 rejected + logged]
    RX --> VAL[Payload validation<br/>Pydantic / hand-rolled schema]
    VAL -->|invalid| BAD[422 rejected + logged]
    VAL --> LOG[Line-delimited JSON log<br/>to stdout]
    LOG -->|no Alpaca creds| ONLY[Log-only mode<br/>status: logged]
    LOG -->|ALPACA_KEY + SECRET set| CAP[Hard notional cap<br/>MAX_NOTIONAL_USD, default $500]
    CAP --> ALPACA[Alpaca PAPER API<br/>POST /v2/orders]
```

## What it does

- **Two interchangeable receivers** — `python/app.py` (FastAPI + httpx + Pydantic) and `node/server.js` (Express, Node 18+ built-in `fetch`) — exposing the same `/webhook` and `/health` endpoints, driven by one shared `.env` schema (`.env.example`).
- **Shared-secret authentication**: every request must carry the `X-Webhook-Secret` header matching `WEBHOOK_SECRET`; failures return 401 and are logged with whether a header was even present.
- **Strict payload validation**: `symbol`, `side` (`buy`/`sell` only), `price > 0`, optional `qty`/`notional > 0` — enforced by Pydantic in Python and an equivalent validator in Node; bad payloads get a 422 with the reason.
- **Hard notional cap**: whether the alert sends `qty` or `notional`, the order is clamped to `MAX_NOTIONAL_USD` (default $500) before it ever reaches Alpaca — so even the paper account can't be blown up by a looping alert.
- **Log-only by default**: without Alpaca credentials the server logs every alert as line-delimited JSON and submits nothing. Set `ALPACA_KEY`/`ALPACA_SECRET` and it forwards to the **paper** sandbox (`paper-api.alpaca.markets`) — never live unless you deliberately change the base URL.
- **Complete TradingView side**: `pine/sma-cross-alert.pine` (a minimal SMA-cross strategy with `alertcondition`s) plus `pine/alert-message.json` with the exact `{{ticker}}`/`{{close}}` placeholder body.
- **Local test harness**: `scripts/test-webhook.sh` fires a realistic signed alert at either runtime — no TradingView account needed to verify the loop.

## Quickstart

**Python (FastAPI):**

```bash
git clone https://github.com/JasonTeixeira/nexural-automation-starter.git
cd nexural-automation-starter/python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env       # edit WEBHOOK_SECRET at minimum
uvicorn app:app --reload --port 8000
```

**Node (Express):**

```bash
cd nexural-automation-starter/node
npm install
cp ../.env.example .env
node server.js                # or: npm run dev
```

**Prove the loop locally (no TradingView needed):**

```bash
./scripts/test-webhook.sh
# log-only mode → {"status":"logged","paper_order":null}
curl -s http://localhost:8000/health | jq .
```

**Wire up TradingView:** expose the server with `ngrok http 8000`, point an alert at `https://<your-tunnel>/webhook` with the body from [`pine/alert-message.json`](pine/alert-message.json) and the `X-Webhook-Secret` header. Full walkthrough in [`pine/README.md`](pine/README.md).

**Go to paper orders:** create a free paper account at [alpaca.markets](https://alpaca.markets/), fill `ALPACA_KEY`, `ALPACA_SECRET`, and `MAX_NOTIONAL_USD` in `.env`, restart. Responses switch to `{"status":"submitted","paper_order":{...}}`.

## Design decisions (what this deliberately does NOT do)

- **No live trading.** Default `ALPACA_BASE_URL` is the paper sandbox. Changing it to live is an explicit, on-you decision — the LICENSE says so too.
- **No strategy.** This is transport. The edge lives in your Pine Script, not in the plumbing.
- **No persistence.** Logs are line-delimited JSON to stdout — pipe to a file or a shipper when you need history.
- **No retries or queues.** First version on purpose: get the loop working end-to-end before adding durability. The [hub guide](https://www.nexural.com/learn/automation) covers each of these as upgrades.

## Repo map

```
python/          FastAPI receiver + Alpaca paper-order client (app.py)
node/            Express receiver, same contract (server.js)
pine/            Pine v5 strategy + TradingView alert JSON body
scripts/         test-webhook.sh — fire a signed test alert locally
.env.example     one config schema shared by both runtimes
```

## License

MIT — see [LICENSE](LICENSE). Paper money only by default.

---

Built by Jason Teixeira — [agency.sageideas.dev](https://agency.sageideas.dev) · Part of a proof-driven portfolio: every claim links to an artifact.
