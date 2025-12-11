from __future__ import annotations

import argparse
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from session_reaper import config
from session_reaper.analytics.backtest import run_directional_backtest
from session_reaper.analytics.sessions import (
    SessionDefinition,
    build_session_windows,
    load_session_definitions,
)
from session_reaper.analytics.stats import compute_horizon_stats
from session_reaper.data.store import CandleStore, load_all
from session_reaper.notifications.telegram import TelegramNotifier
from session_reaper.reporting import format_session_message
from session_reaper.state import StateStore


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").lower() in {"1", "true", "yes", "on"}


def _load_env_file(path: Path) -> None:
    """Lightweight .env loader to make local runs painless."""
    if not path.exists():
        return
    try:
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except Exception as exc:
        print(f"[env] Failed to load {path}: {exc}")


def _should_notify(session: SessionDefinition, now: datetime, state: StateStore) -> Optional[datetime]:
    """
    Returns start datetime (UTC) if we should send a notification for this session now.
    """
    window = timedelta(minutes=config.NOTIFY_LOOKAHEAD_MINUTES)
    for day in [now.date(), (now - timedelta(days=1)).date()]:
        start_dt, _ = session.window_for_date(day)
        if start_dt - window <= now <= start_dt + window:
            last = state.last_notified(session.name)
            if last == start_dt.date():
                return None
            return start_dt
    return None


def _build_session_returns(
    data_by_pair: Dict[str, pd.DataFrame], sessions: Dict[str, SessionDefinition]
) -> Dict[str, Dict[str, pd.DataFrame]]:
    cache: Dict[str, Dict[str, pd.DataFrame]] = {}
    for session in sessions.values():
        cache[session.name] = {}
        for pair, df in data_by_pair.items():
            cache[session.name][pair] = build_session_windows(df, session)
    return cache


def _compute_stats_bundle(session_returns: pd.DataFrame, now: datetime):
    return [
        compute_horizon_stats(session_returns, 30, now, "30d"),
        compute_horizon_stats(session_returns, 365, now, "365d"),
    ]


def _compute_backtests(session_returns: pd.DataFrame, now: datetime):
    return [
        run_directional_backtest(session_returns, 30, now, "30d"),
        run_directional_backtest(session_returns, 365, now, "365d"),
    ]


def _next_session_start(
    sessions: list[SessionDefinition],
    now: datetime,
    exclude_names: Optional[set[str]] = None,
) -> Optional[tuple[str, datetime]]:
    candidate: Optional[tuple[str, datetime]] = None
    for offset in range(0, 3):  # today, +1, +2 for safety
        day = now.date() + timedelta(days=offset)
        for sess in sessions:
            if exclude_names and sess.name in exclude_names:
                continue
            start, _ = sess.window_for_date(day)
            if start <= now:
                continue
            if candidate is None or start < candidate[1]:
                candidate = (sess.name, start)
    return candidate


def run_service(dry_run: bool = False, run_once: bool = False, lang: str = "en", console_only: Optional[bool] = None) -> None:
    _load_env_file(config.ROOT_DIR / ".env")
    store = CandleStore()
    state = StateStore()
    telegram_cfg = config.load_telegram_config()
    # If no token provided, default to console-only mode
    if console_only is None:
        console_only = not telegram_cfg.token
    notifier = TelegramNotifier(**telegram_cfg.__dict__, state=state, dry_run=dry_run or console_only)
    sessions_list = load_session_definitions()
    sessions_by_name = {s.name: s for s in sessions_list}
    if not (dry_run or console_only):
        resolved = notifier.ensure_chat_id()
        if resolved:
            print(f"[telegram] chat_id resolved to {resolved} (cached in state)")
        elif notifier.token:
            print("[telegram] chat_id not yet known; send /start to the bot to generate it")

    print(
        f"Session Reaper started. dry_run={dry_run} run_once={run_once}. "
        "Updating data and watching sessions..."
    )
    last_countdown = ""
    while True:
        now = datetime.now(config.UTC)
        data = load_all(store)
        session_returns_cache = _build_session_returns(data, sessions_by_name)

        # Lightweight countdown log to next session start
        next_session = _next_session_start(sessions_list, now)
        if next_session:
            name, start_dt = next_session
            delta = start_dt - now
            hrs, rem = divmod(int(delta.total_seconds()), 3600)
            mins, _ = divmod(rem, 60)
            pl_time = start_dt.astimezone(config.WARSAW_TZ).strftime("%H:%M")
            color = "\x1b[36m"  # cyan
            reset = "\x1b[0m"
            msg = f"{color}[next]{reset} {name} старт через {hrs}ч {mins:02d}м (Europe/Warsaw {pl_time})"
            if msg != last_countdown:
                print(msg)
                last_countdown = msg

        for session in sessions_list:
            start_dt = _should_notify(session, now, state)
            if not start_dt:
                continue

            stats = {}
            backtests = {}
            for pair in config.PAIRS:
                returns_df = session_returns_cache[session.name][pair]
                stats[pair] = _compute_stats_bundle(returns_df, now)
                backtests[pair] = _compute_backtests(returns_df, now)

            next_for_message = _next_session_start(
                sessions_list, start_dt, exclude_names={session.name}
            )
            message = format_session_message(
                session, stats, backtests, start_dt.date(), next_for_message, lang=lang
            )
            color = "\x1b[35m"  # magenta
            reset = "\x1b[0m"
            print(f"{color}[notify]{reset} {session.name} @ {start_dt.isoformat()} UTC")
            sent = notifier.send(message)
            if sent:
                state.mark_notified(session.name, start_dt.date())
            else:
                print(f"[notify] send failed for {session.name}; will retry while in window")

        if run_once:
            break
        time.sleep(config.UPDATE_INTERVAL_SECONDS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Session Reaper runner")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Log notifications to stdout instead of sending to Telegram.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single update/notify cycle and exit (useful for quick checks).",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "ru"],
        help="Preferred language for messages (en/ru).",
    )
    parser.add_argument(
        "--console",
        action="store_true",
        help="Force console-only mode even if Telegram token is set.",
    )
    args = parser.parse_args()
    dry_run = args.dry_run or _env_flag("SESSION_REAPER_DRY_RUN")
    lang = args.lang or os.environ.get("SESSION_REAPER_LANG")
    if not lang:
        try:
            choice = input("Select language (en/ru) [en]: ").strip().lower()
            lang = choice if choice in {"en", "ru"} else "en"
        except EOFError:
            lang = "en"

    console_only = args.console or _env_flag("SESSION_REAPER_CONSOLE")
    if console_only:
        run_service(dry_run=True, run_once=args.once, lang=lang, console_only=True)
        raise SystemExit

    if not config.load_telegram_config().token:
        try:
            choice = input("Use Telegram for alerts? (y/n) [n]: ").strip().lower()
            console_only = choice != "y"
        except EOFError:
            console_only = True

    run_service(dry_run=dry_run, run_once=args.once, lang=lang, console_only=console_only)
