"""
FastAPI webhook receiver for TradingView → Alpaca paper orders.

Endpoints:
    GET  /health    — liveness probe
    POST /webhook   — TradingView alert ingest (requires X-Webhook-Secret)

Behavior:
    - Every accepted alert is logged as line-delimited JSON to stdout.
    - If ALPACA_KEY + ALPACA_SECRET are present, a paper order is submitted
      to ALPACA_BASE_URL (paper sandbox by default), capped at MAX_NOTIONAL_USD.
    - Without Alpaca creds, the server stays in log-only mode — perfect for
      step 1 of the hub quickstart.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Literal, Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

load_dotenv()

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
ALPACA_KEY = os.getenv("ALPACA_KEY", "").strip()
ALPACA_SECRET = os.getenv("ALPACA_SECRET", "").strip()
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets").rstrip("/")
MAX_NOTIONAL_USD = float(os.getenv("MAX_NOTIONAL_USD", "500") or "500")

PAPER_ENABLED = bool(ALPACA_KEY and ALPACA_SECRET)


class AlertPayload(BaseModel):
    """Shape of TradingView's JSON alert body (see pine/alert-message.json)."""

    symbol: str = Field(min_length=1, max_length=20)
    side: Literal["buy", "sell"]
    price: float = Field(gt=0)
    qty: Optional[float] = Field(default=None, gt=0)
    notional: Optional[float] = Field(default=None, gt=0)
    strategy: Optional[str] = None

    @field_validator("symbol")
    @classmethod
    def _upper_symbol(cls, v: str) -> str:
        return v.strip().upper()


app = FastAPI(title="nexural-automation-starter", version="0.1.0")


def log_event(event: str, **fields: Any) -> None:
    """Line-delimited JSON to stdout — pipe to a file if you want persistence."""
    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **fields,
    }
    print(json.dumps(payload, default=str), file=sys.stdout, flush=True)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "paper_enabled": PAPER_ENABLED,
        "alpaca_base_url": ALPACA_BASE_URL if PAPER_ENABLED else None,
        "max_notional_usd": MAX_NOTIONAL_USD,
    }


@app.post("/webhook")
async def webhook(
    request: Request,
    x_webhook_secret: Optional[str] = Header(default=None, alias="X-Webhook-Secret"),
) -> dict[str, Any]:
    if not WEBHOOK_SECRET:
        log_event("config_error", reason="WEBHOOK_SECRET not set")
        raise HTTPException(status_code=500, detail="server missing WEBHOOK_SECRET")
    if x_webhook_secret != WEBHOOK_SECRET:
        log_event("unauthorized", header_present=bool(x_webhook_secret))
        raise HTTPException(status_code=401, detail="bad webhook secret")

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="body must be JSON")

    try:
        alert = AlertPayload.model_validate(body)
    except Exception as exc:  # pydantic ValidationError
        log_event("bad_payload", error=str(exc), body=body)
        raise HTTPException(status_code=422, detail=f"invalid payload: {exc}")

    log_event(
        "alert_received",
        symbol=alert.symbol,
        side=alert.side,
        price=alert.price,
        qty=alert.qty,
        notional=alert.notional,
        strategy=alert.strategy,
    )

    if not PAPER_ENABLED:
        return {"status": "logged", "paper_order": None}

    # Choose qty vs notional. Cap notional hard.
    order: dict[str, Any] = {
        "symbol": alert.symbol,
        "side": alert.side,
        "type": "market",
        "time_in_force": "day",
    }
    if alert.qty is not None:
        capped_notional = min(alert.qty * alert.price, MAX_NOTIONAL_USD)
        order["qty"] = round(capped_notional / alert.price, 4)
    else:
        notional = alert.notional or MAX_NOTIONAL_USD
        order["notional"] = round(min(notional, MAX_NOTIONAL_USD), 2)

    headers = {
        "APCA-API-KEY-ID": ALPACA_KEY,
        "APCA-API-SECRET-KEY": ALPACA_SECRET,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{ALPACA_BASE_URL}/v2/orders", json=order, headers=headers
            )
        if resp.status_code >= 400:
            log_event(
                "alpaca_error",
                status=resp.status_code,
                response=resp.text[:500],
                order=order,
            )
            raise HTTPException(status_code=502, detail=f"alpaca {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        log_event(
            "paper_order_submitted",
            order_id=data.get("id"),
            symbol=data.get("symbol"),
            side=data.get("side"),
            qty=data.get("qty"),
            notional=data.get("notional"),
            status=data.get("status"),
        )
        return {"status": "submitted", "paper_order": data}
    except httpx.HTTPError as exc:
        log_event("alpaca_network_error", error=str(exc))
        raise HTTPException(status_code=502, detail=f"alpaca network error: {exc}")
