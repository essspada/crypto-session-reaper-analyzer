from __future__ import annotations

from datetime import date, datetime
from typing import Dict, List

from session_reaper import config
from session_reaper.analytics.backtest import BacktestResult
from session_reaper.analytics.sessions import SessionDefinition
from session_reaper.analytics.stats import HorizonStats


def _fmt_pct(value: float, precision: int = 3) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.{precision}f}%"


def _fmt_dir(direction: str) -> str:
    if direction == "long":
        return "лонг"
    if direction == "short":
        return "шорт"
    if direction == "нет данных":
        return "нет данных"
    return "нейтрально"


def _fmt_usd(value: float) -> str:
    sign = "+" if value >= 0 else "-"
    return f"{sign}${abs(value):.2f}"


def _short_trend_label(h: HorizonStats) -> str:
    if h.sample_size == 0:
        return "нет данных"
    mean_dir = h.mean_dir
    freq_dir = h.freq_dir
    if mean_dir == "up":
        if freq_dir in {"balanced", "up_soft", "flat"}:
            return "🔼 лёгкий лонг"
        return "🔼 лонг"
    if mean_dir == "down":
        if freq_dir in {"balanced", "down_soft", "flat"}:
            return "🔻 лёгкий шорт"
        return "🔻 шорт"
    return "➖ баланс"


def _warsaw_window(session: SessionDefinition, ref_date: date) -> str:
    start_utc, end_utc = session.window_for_date(ref_date)
    start_pl = start_utc.astimezone(config.WARSAW_TZ)
    end_pl = end_utc.astimezone(config.WARSAW_TZ)
    return f"{start_pl:%H:%M}-{end_pl:%H:%M} Europe/Warsaw"


def _utc_window(session: SessionDefinition, ref_date: date) -> str:
    start_utc, end_utc = session.window_for_date(ref_date)
    return f"{start_utc:%H:%M}-{end_utc:%H:%M} UTC"


def format_session_message(
    session: SessionDefinition,
    stats: Dict[str, List[HorizonStats]],
    backtests: Dict[str, List[BacktestResult]],
    ref_date: date,
    next_session: tuple[str, datetime] | None = None,
) -> str:
    warsaw_range = _warsaw_window(session, ref_date)
    utc_range = _utc_window(session, ref_date)
    lines = [
        f"🔔 Открытие сессии: {session.name}",
        f"🕒 {warsaw_range} | {utc_range}",
    ]
    if next_session:
        next_name, next_start = next_session
        next_pl = next_start.astimezone(config.WARSAW_TZ)
        remaining = next_start - datetime.now(config.UTC)
        hrs, rem = divmod(int(remaining.total_seconds()), 3600)
        mins, _ = divmod(rem, 60)
        lines.append(f"➡️ {next_name} через {hrs}ч {mins:02d}м (старт {next_pl:%H:%M})")

    for pair, horizons in stats.items():
        lines.append("━━━━━━━━━━━━━━━━━━")
        lines.append(f"💱 **{pair}** ({horizons[0].bias_icon} {_short_trend_label(horizons[0])})")
        lines.append("━━━━━━━━━━━━━━━━━━")
        for h in horizons:
            lines.append(f"📊 {h.horizon_label}:")
            lines.append(f"• средний ход: {_fmt_pct(h.avg_return, precision=3)}")
            lines.append(f"• рост/падение/флэт: {h.pct_up:.1f}% / {h.pct_down:.1f}% / {h.pct_flat:.1f}%")
            lines.append(f"• уклон: {_short_trend_label(h)}")
            lines.append("")
        bt_list = backtests.get(pair, [])
        if bt_list:
            lines.append("🎯 Бэктест:")
            for bt in bt_list:
                if bt.direction == "flat" or bt.trades == 0:
                    lines.append(f"• {bt.horizon_label}: {_fmt_dir(bt.direction)} | сделок 0")
                else:
                    lines.append(
                        f"• {bt.horizon_label}: {_fmt_dir(bt.direction)} | winrate {bt.win_rate:.1f}% | "
                        f"PnL {_fmt_pct(bt.total_return_pct, precision=1)} | сделок {bt.trades}"
                    )
        lines.append("")
    # Итог по 30d уклонам
    summary_bits = []
    for pair, horizons in stats.items():
        if horizons:
            summary_bits.append(f"{pair}: {_short_trend_label(horizons[0])}")
    if summary_bits:
        lines.append("📌 Итог: " + "; ".join(summary_bits))
    lines.append("ℹ️ ср. ход = среднее % изменение за сессию; рост/падение/флэт = доля сессий по знаку; 'сделок N' = сколько сессий участвовало в бэктесте")
    return "\n".join(lines)
