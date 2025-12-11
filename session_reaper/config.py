from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

# Core paths and defaults
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data_store"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# External services
BINANCE_BASE_URL = os.environ.get("BINANCE_BASE_URL", "https://api.binance.com")

# Markets
PAIRS = ["BTCUSDT", "ETHUSDT"]
KLINE_INTERVAL = "15m"
HISTORY_LOOKBACK_DAYS = 400  # fetch enough history to cover 1y stats plus buffer

# Backtest assumptions
BACKTEST_START_BALANCE = 1000.0  # USD стартовый баланс
BACKTEST_MARGIN_PER_TRADE = 100.0  # маржа на сделку
BACKTEST_LEVERAGE = 80  # кредитное плечо
BACKTEST_FEE_RATE = 0.0004  # 0.04% taker per side (Binance futures)
BACKTEST_SLIPPAGE_RATE = 0.0001  # 0.01% per side на проскальзывание
BACKTEST_MIN_EDGE_PCT = 0.1  # минимальный ожидаемый edge в % для входа (чуть выше комиссии)

# Time handling
WARSAW_TZ = ZoneInfo("Europe/Warsaw")
UTC = ZoneInfo("UTC")

# Session definitions in UTC. Adjust here to tune windows.
SESSION_DEFINITIONS = [
    {"name": "Asia_Tokyo", "start_utc": "00:00", "end_utc": "06:00"},
    {"name": "Asia_Singapore", "start_utc": "01:00", "end_utc": "09:00"},
    {"name": "Asia_HongKong", "start_utc": "01:30", "end_utc": "08:00"},
    {"name": "Asia_Sydney", "start_utc": "22:00", "end_utc": "06:00"},
    {"name": "Europe_London", "start_utc": "07:00", "end_utc": "15:30"},
    {"name": "Europe_Frankfurt", "start_utc": "07:00", "end_utc": "15:30"},
    {"name": "US_NewYork", "start_utc": "13:30", "end_utc": "20:00"},
    {"name": "US_Chicago", "start_utc": "14:30", "end_utc": "21:00"},
]

# Analytics thresholds
BIAS_THRESHOLD_PCT = 0.1  # +/- threshold for deciding long/short/flat bias

# Loop cadence
UPDATE_INTERVAL_SECONDS = 60
NOTIFY_LOOKAHEAD_MINUTES = 5  # notify if we are within this window of session start


@dataclass
class TelegramConfig:
    token: str | None
    chat_id: str | None


def load_telegram_config() -> TelegramConfig:
    return TelegramConfig(
        token=os.environ.get("TELEGRAM_BOT_TOKEN"),
        chat_id=os.environ.get("TELEGRAM_CHAT_ID"),
    )
