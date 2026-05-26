/**
 * Express webhook receiver for TradingView -> Alpaca paper orders.
 *
 * Endpoints:
 *   GET  /health    liveness probe
 *   POST /webhook   TradingView alert ingest (requires X-Webhook-Secret)
 *
 * Behavior matches python/app.py byte-for-byte where it makes sense:
 *   - Same env schema (../.env)
 *   - Same payload shape
 *   - Same notional cap
 *   - Same log-only fallback when Alpaca creds are absent
 */

"use strict";

const path = require("path");
const express = require("express");
require("dotenv").config({ path: path.resolve(__dirname, "..", ".env") });

const WEBHOOK_SECRET = (process.env.WEBHOOK_SECRET || "").trim();
const ALPACA_KEY = (process.env.ALPACA_KEY || "").trim();
const ALPACA_SECRET = (process.env.ALPACA_SECRET || "").trim();
const ALPACA_BASE_URL = (process.env.ALPACA_BASE_URL || "https://paper-api.alpaca.markets").replace(/\/$/, "");
const MAX_NOTIONAL_USD = Number(process.env.MAX_NOTIONAL_USD || 500);
const PORT = Number(process.env.PORT || 8000);
const PAPER_ENABLED = Boolean(ALPACA_KEY && ALPACA_SECRET);

const app = express();
app.use(express.json({ limit: "32kb" }));

function logEvent(event, fields = {}) {
  const payload = { ts: new Date().toISOString(), event, ...fields };
  process.stdout.write(JSON.stringify(payload) + "\n");
}

function validateAlert(body) {
  if (!body || typeof body !== "object") return "body must be an object";
  const { symbol, side, price, qty, notional } = body;
  if (typeof symbol !== "string" || !symbol.trim()) return "symbol required";
  if (side !== "buy" && side !== "sell") return "side must be 'buy' or 'sell'";
  if (typeof price !== "number" || !(price > 0)) return "price must be > 0";
  if (qty !== undefined && (typeof qty !== "number" || !(qty > 0))) return "qty must be > 0";
  if (notional !== undefined && (typeof notional !== "number" || !(notional > 0))) return "notional must be > 0";
  return null;
}

app.get("/health", (_req, res) => {
  res.json({
    ok: true,
    paper_enabled: PAPER_ENABLED,
    alpaca_base_url: PAPER_ENABLED ? ALPACA_BASE_URL : null,
    max_notional_usd: MAX_NOTIONAL_USD,
  });
});

app.post("/webhook", async (req, res) => {
  if (!WEBHOOK_SECRET) {
    logEvent("config_error", { reason: "WEBHOOK_SECRET not set" });
    return res.status(500).json({ detail: "server missing WEBHOOK_SECRET" });
  }
  const presented = req.get("X-Webhook-Secret");
  if (presented !== WEBHOOK_SECRET) {
    logEvent("unauthorized", { header_present: Boolean(presented) });
    return res.status(401).json({ detail: "bad webhook secret" });
  }

  const err = validateAlert(req.body);
  if (err) {
    logEvent("bad_payload", { error: err, body: req.body });
    return res.status(422).json({ detail: `invalid payload: ${err}` });
  }

  const alert = {
    symbol: String(req.body.symbol).trim().toUpperCase(),
    side: req.body.side,
    price: Number(req.body.price),
    qty: req.body.qty,
    notional: req.body.notional,
    strategy: req.body.strategy ?? null,
  };

  logEvent("alert_received", alert);

  if (!PAPER_ENABLED) {
    return res.json({ status: "logged", paper_order: null });
  }

  const order = { symbol: alert.symbol, side: alert.side, type: "market", time_in_force: "day" };
  if (typeof alert.qty === "number") {
    const cappedNotional = Math.min(alert.qty * alert.price, MAX_NOTIONAL_USD);
    order.qty = Number((cappedNotional / alert.price).toFixed(4));
  } else {
    const notional = typeof alert.notional === "number" ? alert.notional : MAX_NOTIONAL_USD;
    order.notional = Number(Math.min(notional, MAX_NOTIONAL_USD).toFixed(2));
  }

  try {
    const resp = await fetch(`${ALPACA_BASE_URL}/v2/orders`, {
      method: "POST",
      headers: {
        "APCA-API-KEY-ID": ALPACA_KEY,
        "APCA-API-SECRET-KEY": ALPACA_SECRET,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(order),
    });
    const text = await resp.text();
    if (!resp.ok) {
      logEvent("alpaca_error", { status: resp.status, response: text.slice(0, 500), order });
      return res.status(502).json({ detail: `alpaca ${resp.status}: ${text.slice(0, 200)}` });
    }
    const data = JSON.parse(text);
    logEvent("paper_order_submitted", {
      order_id: data.id,
      symbol: data.symbol,
      side: data.side,
      qty: data.qty,
      notional: data.notional,
      status: data.status,
    });
    return res.json({ status: "submitted", paper_order: data });
  } catch (exc) {
    logEvent("alpaca_network_error", { error: String(exc) });
    return res.status(502).json({ detail: `alpaca network error: ${exc}` });
  }
});

app.listen(PORT, () => {
  logEvent("server_started", { port: PORT, paper_enabled: PAPER_ENABLED, alpaca_base_url: ALPACA_BASE_URL });
});

module.exports = app;
