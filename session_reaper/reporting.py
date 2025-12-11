from __future__ import annotations

from datetime import date, datetime
from typing import Dict, List

from session_reaper import config
from session_reaper.analytics.backtest import BacktestResult
from session_reaper.analytics.sessions import SessionDefinition
from session_reaper.analytics.stats import HorizonStats

STRINGS = {
    "en": {
        "open": "🔔 Session open: {session}",
        "time": "🕒 {warsaw} | {utc}",
        "next": "➡️ {next} in {hrs}h {mins:02d}m (starts {time})",
        "pair": "💱 **{pair}** ({icon} {trend})",
        "avg": "• avg move: {value}",
        "udf": "• up/down/flat: {up}% / {down}% / {flat}%",
        "tilt": "• tilt: {trend}",
        "backtest": "🎯 Backtest:",
        "bt_line": "• {horizon}: {direction} | winrate {win:.1f}% | PnL {pnl} | trades {trades}",
        "bt_none": "• {horizon}: {direction} | trades 0",
        "summary": "📌 Summary: {text}",
        "info": "ℹ️ avg move = average % per session; up/down/flat = share of sessions; 'trades N' = sessions in backtest",
        "trend_long": "🔼 long",
        "trend_long_mild": "🔼 mild long",
        "trend_short": "🔻 short",
        "trend_short_mild": "🔻 mild short",
        "trend_bal": "➖ balanced",
        "trend_none": "no data",
        "dir_long": "long",
        "dir_short": "short",
        "dir_neutral": "neutral",
        "dir_none": "no data",
    },
    "ru": {
        "open": "🔔 Открытие сессии: {session}",
        "time": "🕒 {warsaw} | {utc}",
        "next": "➡️ {next} через {hrs}ч {mins:02d}м (старт {time})",
        "pair": "💱 **{pair}** ({icon} {trend})",
        "avg": "• средний ход: {value}",
        "udf": "• рост/падение/флэт: {up}% / {down}% / {flat}%",
        "tilt": "• уклон: {trend}",
        "backtest": "🎯 Бэктест:",
        "bt_line": "• {horizon}: {direction} | winrate {win:.1f}% | PnL {pnl} | сделок {trades}",
        "bt_none": "• {horizon}: {direction} | сделок 0",
        "summary": "📌 Итог: {text}",
        "info": "ℹ️ ср. ход = среднее % изменение за сессию; рост/падение/флэт = доля сессий; 'сделок N' = сколько сессий участвовало в бэктесте",
        "trend_long": "🔼 лонг",
        "trend_long_mild": "🔼 лёгкий лонг",
        "trend_short": "🔻 шорт",
        "trend_short_mild": "🔻 лёгкий шорт",
        "trend_bal": "➖ баланс",
        "trend_none": "нет данных",
        "dir_long": "лонг",
        "dir_short": "шорт",
        "dir_neutral": "нейтрально",
        "dir_none": "нет данных",
    },
}


def _fmt_pct(value: float, precision: int = 3) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.{precision}f}%"


def _fmt_dir(direction: str, lang: str) -> str:
    strings = STRINGS.get(lang, STRINGS["en"])
    if direction == "long":
        return strings["dir_long"]
    if direction == "short":
        return strings["dir_short"]
    if direction == "нет данных":
        return strings["dir_none"]
    return strings["dir_neutral"]


def _fmt_usd(value: float) -> str:
    sign = "+" if value >= 0 else "-"
    return f"{sign}${abs(value):.2f}"


def _short_trend_label(h: HorizonStats, lang: str) -> str:
    strings = STRINGS.get(lang, STRINGS["en"])
    if h.sample_size == 0:
        return strings["trend_none"]
    mean_dir = h.mean_dir
    freq_dir = h.freq_dir
    if mean_dir == "up":
        if freq_dir in {"balanced", "up_soft", "flat"}:
            return strings["trend_long_mild"]
        return strings["trend_long"]
    if mean_dir == "down":
        if freq_dir in {"balanced", "down_soft", "flat"}:
            return strings["trend_short_mild"]
        return strings["trend_short"]
    return strings["trend_bal"]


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
    lang: str = "en",
) -> str:
    strings = STRINGS.get(lang, STRINGS["en"])
    warsaw_range = _warsaw_window(session, ref_date)
    utc_range = _utc_window(session, ref_date)
    lines = [
        strings["open"].format(session=session.name),
        strings["time"].format(warsaw=warsaw_range, utc=utc_range),
    ]
    if next_session:
        next_name, next_start = next_session
        next_pl = next_start.astimezone(config.WARSAW_TZ)
        remaining = next_start - datetime.now(config.UTC)
        hrs, rem = divmod(int(remaining.total_seconds()), 3600)
        mins, _ = divmod(rem, 60)
        lines.append(strings["next"].format(next=next_name, hrs=hrs, mins=mins, time=next_pl.strftime("%H:%M")))

    for pair, horizons in stats.items():
        lines.append("━━━━━━━━━━━━━━━━━━")
        lines.append(strings["pair"].format(pair=pair, icon=horizons[0].bias_icon, trend=_short_trend_label(horizons[0], lang)))
        lines.append("━━━━━━━━━━━━━━━━━━")
        for h in horizons:
            lines.append(f"📊 {h.horizon_label}:")
            lines.append(strings["avg"].format(value=_fmt_pct(h.avg_return, precision=3)))
            lines.append(strings["udf"].format(up=h.pct_up, down=h.pct_down, flat=h.pct_flat))
            lines.append(strings["tilt"].format(trend=_short_trend_label(h, lang)))
            lines.append("")
        bt_list = backtests.get(pair, [])
        if bt_list:
            lines.append(strings["backtest"])
            for bt in bt_list:
                if bt.direction == "flat" or bt.trades == 0:
                    lines.append(strings["bt_none"].format(horizon=bt.horizon_label, direction=_fmt_dir(bt.direction, lang)))
                else:
                    lines.append(
                        strings["bt_line"].format(
                            horizon=bt.horizon_label,
                            direction=_fmt_dir(bt.direction, lang),
                            win=bt.win_rate,
                            pnl=_fmt_pct(bt.total_return_pct, precision=1),
                            trades=bt.trades,
                        )
                    )
        lines.append("")
    # Итог по 30d уклонам
    summary_bits = []
    for pair, horizons in stats.items():
        if horizons:
            summary_bits.append(f"{pair}: {_short_trend_label(horizons[0], lang)}")
    if summary_bits:
        lines.append(strings["summary"].format(text="; ".join(summary_bits)))
    lines.append(strings["info"])
    return "\n".join(lines)
