from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict

import pandas as pd

from session_reaper import config
from session_reaper.data.binance_client import fetch_klines


class CandleStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or (config.DATA_DIR / "history")
        self.root.mkdir(parents=True, exist_ok=True)
        self.interval = config.KLINE_INTERVAL
        self.interval_td = pd.to_timedelta(self.interval)

    def _path(self, symbol: str) -> Path:
        return self.root / f"{symbol.upper()}_{self.interval}.csv"

    def load(self, symbol: str) -> pd.DataFrame:
        path = self._path(symbol)
        if not path.exists():
            return pd.DataFrame(columns=["open_time", "open", "high", "low", "close", "volume", "close_time"])
        df = pd.read_csv(path, parse_dates=["open_time", "close_time"])
        df["open_time"] = pd.to_datetime(df["open_time"], utc=True)
        df["close_time"] = pd.to_datetime(df["close_time"], utc=True)
        return df

    def save(self, symbol: str, df: pd.DataFrame) -> None:
        path = self._path(symbol)
        df.sort_values("open_time").to_csv(path, index=False)

    def update_history(self, symbol: str) -> pd.DataFrame:
        """
        Ensure local history is up to date. Returns combined DataFrame.
        """
        existing = self.load(symbol)
        now = datetime.now(timezone.utc)

        if existing.empty:
            start_time = now - timedelta(days=config.HISTORY_LOOKBACK_DAYS)
        else:
            start_time = existing["open_time"].max().to_pydatetime() + self.interval_td

        frames = []
        if not existing.empty:
            frames.append(existing)

        cursor = start_time
        while cursor < now:
            end = min(cursor + self.interval_td * 1000, now)
            chunk = fetch_klines(symbol, self.interval, start=cursor, end=end)
            if chunk.empty:
                break
            frames.append(chunk)
            cursor = chunk["open_time"].max().to_pydatetime() + self.interval_td
            time.sleep(0.25)  # polite pacing to avoid rate limits

        if not frames:
            return existing

        combined = pd.concat(frames, ignore_index=True)
        combined = combined.drop_duplicates(subset=["open_time"]).sort_values("open_time").reset_index(drop=True)
        self.save(symbol, combined)
        return combined


def load_all(store: CandleStore) -> Dict[str, pd.DataFrame]:
    data: Dict[str, pd.DataFrame] = {}
    for pair in config.PAIRS:
        data[pair] = store.update_history(pair)
    return data
