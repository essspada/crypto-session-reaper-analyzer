from __future__ import annotations

import time
from datetime import datetime
from typing import Iterable, List, Optional

import pandas as pd
import requests

from session_reaper import config


def _to_millis(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


def fetch_klines(
    symbol: str,
    interval: str,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    limit: int = 1000,
) -> pd.DataFrame:
    """
    Pull klines from Binance public REST API.
    start/end are timezone-aware datetimes (UTC recommended).
    """
    params = {"symbol": symbol.upper(), "interval": interval, "limit": limit}
    if start:
        params["startTime"] = _to_millis(start)
    if end:
        params["endTime"] = _to_millis(end)

    url = f"{config.BINANCE_BASE_URL}/api/v3/klines"
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    raw = resp.json()
    if not raw:
        return pd.DataFrame(columns=["open_time", "open", "high", "low", "close", "volume"])
    return _klines_to_df(raw)


def _klines_to_df(raw: Iterable[List]) -> pd.DataFrame:
    cols = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_asset_volume",
        "number_of_trades",
        "taker_buy_base_asset_volume",
        "taker_buy_quote_asset_volume",
        "ignore",
    ]
    df = pd.DataFrame(raw, columns=cols)
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)
    numeric_cols = ["open", "high", "low", "close", "volume"]
    df[numeric_cols] = df[numeric_cols].astype(float)
    return df[["open_time", "open", "high", "low", "close", "volume", "close_time"]]
