# Session Reaper

English | [Русский](README.ru.md)

Session Reaper is a hands-off Telegram bot that tracks how BTC/ETH behave during global trading sessions. It downloads 15m Binance data, slices it into sessions, builds 30d/365d stats, runs a simple directional backtest (with fees/slippage), and sends a clean alert at every session open in Europe/Warsaw time.

## What it solves
- “How does the pair move during this session?” — shows average move and up/down/flat shares.
- “Is there a persistent bias?” — 30d/365d long/short/balance bias at a glance.
- “What if I trade the bias?” — backtest PnL with fees/slippage (no lookahead).
- Fully autonomous: fetches history, updates every minute, and avoids duplicate alerts.

## Features
- Pairs: BTCUSDT, ETHUSDT (tweak in `config.py`).
- Sessions (UTC): Asia_Tokyo, Asia_Singapore, Asia_HongKong, Asia_Sydney, Europe_London, Europe_Frankfurt, US_NewYork, US_Chicago.
- Alerts at session open in Europe/Warsaw with 30d/365d bias, stats, and backtest PnL.
- Backtest realism: balance/margin/leverage + fees/slippage; no lookahead.
- State persistence: one alert per session per day.

## Quick start
```bash
# clone or download, then:
cd crypto-session-reaper-analyzer
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# env
cp .env.example .env
# set TELEGRAM_BOT_TOKEN and optionally TELEGRAM_CHAT_ID
export TELEGRAM_BOT_TOKEN="123:abc"
# export TELEGRAM_CHAT_ID="123456789"
# export SESSION_REAPER_DRY_RUN=1

python -m session_reaper.runner
# test without sending: python -m session_reaper.runner --dry-run --once
# if TELEGRAM_BOT_TOKEN is not set, messages are printed to console only
```

## Configuration
- Edit `session_reaper/config.py` to adjust pairs, sessions, thresholds, backtest params (balance/margin/leverage/fees/slippage), and timing.
- `.env` variables:
  - `TELEGRAM_BOT_TOKEN` (required)
  - `TELEGRAM_CHAT_ID` (optional, auto-resolves on first /start if not set)
  - `SESSION_REAPER_DRY_RUN=1` to log instead of send
  - `BINANCE_BASE_URL` to override endpoint

## How it works
1. Downloads/updates local history (`session_reaper/data/store.py`).
2. Builds per-session returns (`session_reaper/analytics/sessions.py`).
3. Computes 30d/365d stats (`session_reaper/analytics/stats.py`).
4. Runs directional backtest with fees/slippage and no lookahead (`session_reaper/analytics/backtest.py`).
5. Renders Telegram message (`session_reaper/reporting.py`) and sends via `session_reaper/notifications/telegram.py`.
6. Main loop (`session_reaper/runner.py`) repeats every minute, deduping alerts via `data_store/state.json`.

## Data & state
- Historical data and state are written to `data_store/` (created at runtime). Keep this folder out of VCS.

## i18n
- Russian README: see `README.ru.md`.
