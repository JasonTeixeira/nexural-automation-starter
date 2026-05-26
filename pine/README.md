# Pine snippet — TradingView alert setup

## Step 1 — Add the script to a chart

1. Open TradingView → Pine Editor → paste `sma-cross-alert.pine`.
2. **Add to chart**.

## Step 2 — Create the alert

1. Right-click the chart → **Add alert**.
2. Condition: **Nexural SMA-Cross Starter → any alertcondition()**.
3. Webhook URL: your ngrok URL + `/webhook` (e.g. `https://abcd-1234.ngrok-free.app/webhook`).
4. **Message** body: paste the contents of `alert-message.json` exactly — the `{{ticker}}`/`{{close}}` placeholders are substituted by TradingView.
5. Add header: `X-Webhook-Secret: <your WEBHOOK_SECRET from .env>`.

## Step 3 — Verify

When the alert fires, watch the receiver's stdout. You should see one `alert_received` line and — if paper is enabled — one `paper_order_submitted` line right after.
