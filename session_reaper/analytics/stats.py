from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Tuple

import pandas as pd

from session_reaper import config

# Thresholds for classification
DOMINANT_SHARE = 0.55  # >=55% случаев
EDGE_SHARE = 0.50      # мягкий перевес (с учётом среднего ретёрна)


@dataclass
class HorizonStats:
    horizon_label: str
    sample_size: int
    pct_up: float
    pct_down: float
    pct_flat: float
    avg_return: float
    mean_dir: str
    freq_dir: str

    def summary_line(self, pair: str, session: str) -> str:
        return (
            f"{pair} / {session} / {self.horizon_label}: "
            f"{self.bias_text} | рост {self.pct_up:.1f}% / падение {self.pct_down:.1f}% / флэт {self.pct_flat:.1f}% "
            f"| средний {self.avg_return:+.3f}% (n={self.sample_size})"
        )

    @property
    def bias_icon(self) -> str:
        if self.sample_size == 0:
            return "⚪️"
        if self.mean_dir == "up":
            return "🟢"
        if self.mean_dir == "down":
            return "🔴"
        return "🟡"

    @property
    def bias_text(self) -> str:
        if self.sample_size == 0:
            return "нет данных"
        avg = self.avg_return
        if self.freq_dir in {"up", "up_soft"} and self.mean_dir == "up":
            return f"в основном лонговая (ростов больше, средний {avg:+.3f}%)"
        if self.freq_dir in {"down", "down_soft"} and self.mean_dir == "down":
            return f"в основном шортовая (падений больше, средний {avg:+.3f}%)"
        if self.freq_dir == "flat" and self.mean_dir == "flat":
            return f"во многом флэтовая (флэт чаще, средний {avg:+.3f}%)"
        if self.freq_dir == "flat" and self.mean_dir == "up":
            return f"флэт чаще, но средний в плюс {avg:+.3f}%"
        if self.freq_dir == "flat" and self.mean_dir == "down":
            return f"флэт чаще, но средний в минус {avg:+.3f}%"
        if self.freq_dir == "balanced" and self.mean_dir == "up":
            return f"баланс с лёгким лонговым уклоном по среднему ({avg:+.3f}%)"
        if self.freq_dir == "balanced" and self.mean_dir == "down":
            return f"баланс с лёгким шортовым уклоном по среднему ({avg:+.3f}%)"
        if self.freq_dir == "balanced" and self.mean_dir == "flat":
            if avg > 0:
                return f"баланс с лёгким лонговым уклоном по среднему ({avg:+.3f}%)"
            if avg < 0:
                return f"баланс с лёгким шортовым уклоном по среднему ({avg:+.3f}%)"
            return "баланс, средний около 0%"
        if self.freq_dir in {"up", "up_soft"} and self.mean_dir == "down":
            return f"ростов больше, но средний в минус {avg:+.3f}%"
        if self.freq_dir in {"down", "down_soft"} and self.mean_dir == "up":
            return f"падений больше, но средний в плюс {avg:+.3f}%"
        return f"смешанная модель (средний {avg:+.3f}%)"


def _bias_label(avg_ret: float) -> str:
    if avg_ret > config.BIAS_THRESHOLD_PCT:
        return "в основном лонговая модель"
    if avg_ret < -config.BIAS_THRESHOLD_PCT:
        return "в основном шортовая модель"
    return "во многом флэтовая модель"


def compute_horizon_stats(
    session_returns: pd.DataFrame,
    horizon_days: int,
    as_of: datetime,
    horizon_label: str,
) -> HorizonStats:
    since = as_of - timedelta(days=horizon_days)
    sample = session_returns[session_returns["start"] >= since]
    if sample.empty:
        return HorizonStats(horizon_label, 0, 0, 0, 0, 0, "flat", "flat")

    up = (sample["return_pct"] > config.BIAS_THRESHOLD_PCT).sum()
    down = (sample["return_pct"] < -config.BIAS_THRESHOLD_PCT).sum()
    flat = len(sample) - up - down
    total = len(sample)
    avg = sample["return_pct"].mean()
    up_share = up / total
    down_share = down / total
    flat_share = flat / total

    # frequency-based direction with explicit thresholds
    if flat_share >= DOMINANT_SHARE:
        freq_dir = "flat"
    elif up_share >= DOMINANT_SHARE:
        freq_dir = "up"
    elif down_share >= DOMINANT_SHARE:
        freq_dir = "down"
    elif up_share >= EDGE_SHARE and avg > config.BIAS_THRESHOLD_PCT:
        freq_dir = "up_soft"
    elif down_share >= EDGE_SHARE and avg < -config.BIAS_THRESHOLD_PCT:
        freq_dir = "down_soft"
    else:
        freq_dir = "balanced"

    # mean-based direction
    if avg > config.BIAS_THRESHOLD_PCT:
        mean_dir = "up"
    elif avg < -config.BIAS_THRESHOLD_PCT:
        mean_dir = "down"
    else:
        mean_dir = "flat"

    return HorizonStats(
        horizon_label=horizon_label,
        sample_size=total,
        pct_up=up / total * 100,
        pct_down=down / total * 100,
        pct_flat=flat / total * 100,
        avg_return=avg,
        mean_dir=mean_dir,
        freq_dir=freq_dir,
    )
