from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd

from session_reaper import config
from session_reaper.analytics.stats import DOMINANT_SHARE, EDGE_SHARE


@dataclass
class BacktestResult:
    horizon_label: str
    direction: str
    trades: int
    win_rate: float
    total_pnl_abs: float
    total_return_pct: float
    avg_trade_pnl_abs: float
    start_balance: float
    end_balance: float

    def summary(self) -> str:
        return (
            f"{self.horizon_label}: {self.direction}, winrate {self.win_rate:.1f}%, "
            f"PnL ${self.total_pnl_abs:.2f} ({self.total_return_pct:.2f}%), "
            f"сделок {self.trades}"
        )


def run_directional_backtest(
    session_returns: pd.DataFrame, horizon_days: int, as_of: datetime, horizon_label: str
) -> BacktestResult:
    since = as_of - timedelta(days=horizon_days)
    sample = session_returns[session_returns["start"] >= since].copy()
    if sample.empty:
        return BacktestResult(
            horizon_label, "нет данных", 0, 0, 0, 0, 0, config.BACKTEST_START_BALANCE, config.BACKTEST_START_BALANCE
        )

    start_balance = config.BACKTEST_START_BALANCE
    balance = start_balance
    margin = config.BACKTEST_MARGIN_PER_TRADE
    leverage = config.BACKTEST_LEVERAGE
    fee_rate = config.BACKTEST_FEE_RATE
    slippage_rate = config.BACKTEST_SLIPPAGE_RATE
    min_edge_pct = config.BACKTEST_MIN_EDGE_PCT
    trade_pnls = []

    sample = sample.sort_values("start")
    for idx, row in sample.iterrows():
        start_ts = row["start"]
        # build history up to previous session within horizon
        hist_since = start_ts - timedelta(days=horizon_days)
        history = sample[(sample["start"] < start_ts) & (sample["start"] >= hist_since)]
        if history.empty:
            continue
        avg = history["return_pct"].mean()
        up = (history["return_pct"] > config.BIAS_THRESHOLD_PCT).sum()
        down = (history["return_pct"] < -config.BIAS_THRESHOLD_PCT).sum()
        flat = len(history) - up - down
        total = len(history)
        up_share = up / total
        down_share = down / total
        flat_share = flat / total

        # Direction follows same thresholds as stats: доминирующая доля или мягкий перевес + знак среднего.
        if flat_share >= DOMINANT_SHARE:
            continue
        if up_share >= DOMINANT_SHARE or (up_share >= EDGE_SHARE and avg > 0):
            dir_sign = 1
            direction = "long"
        elif down_share >= DOMINANT_SHARE or (down_share >= EDGE_SHARE and avg < 0):
            dir_sign = -1
            direction = "short"
        elif avg > config.BIAS_THRESHOLD_PCT / 2:
            dir_sign = 1
            direction = "long"
        elif avg < -config.BIAS_THRESHOLD_PCT / 2:
            dir_sign = -1
            direction = "short"
        else:
            continue

        # skip if expected edge меньше расходов
        expected_edge_pct = abs(avg)
        cost_pct = (fee_rate + slippage_rate) * 2 * 100
        if expected_edge_pct < max(cost_pct, min_edge_pct):
            continue

        ret = row["return_pct"]
        notional = margin * leverage
        gross = notional * (ret / 100.0) * dir_sign
        fees = notional * fee_rate * 2  # вход + выход
        slippage = notional * slippage_rate * 2
        trade_pnl = gross - fees - slippage
        balance += trade_pnl
        trade_pnls.append(trade_pnl)
    trades = len(trade_pnls)
    wins = sum(1 for p in trade_pnls if p > 0)
    win_rate = wins / trades * 100 if trades else 0
    total_pnl_abs = sum(trade_pnls)
    total_return_pct = (balance - start_balance) / start_balance * 100
    avg_trade_pnl_abs = total_pnl_abs / trades if trades else 0

    return BacktestResult(
        horizon_label=horizon_label,
        direction=direction,
        trades=trades,
        win_rate=win_rate,
        total_pnl_abs=total_pnl_abs,
        total_return_pct=total_return_pct,
        avg_trade_pnl_abs=avg_trade_pnl_abs,
        start_balance=start_balance,
        end_balance=balance,
    )
