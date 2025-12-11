from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Dict, Iterable, List, Tuple

import pandas as pd

from session_reaper import config


@dataclass(frozen=True)
class SessionDefinition:
    name: str
    start_utc: time
    end_utc: time

    @property
    def wraps_midnight(self) -> bool:
        return self.end_utc <= self.start_utc

    def window_for_date(self, day: date) -> Tuple[datetime, datetime]:
        start_dt = datetime.combine(day, self.start_utc, tzinfo=config.UTC)
        end_dt = datetime.combine(day, self.end_utc, tzinfo=config.UTC)
        if self.wraps_midnight:
            end_dt += timedelta(days=1)
        return start_dt, end_dt

    def warsaw_range_label(self) -> str:
        today = datetime.now(config.UTC).date()
        start_utc, end_utc = self.window_for_date(today)
        start_pl = start_utc.astimezone(config.WARSAW_TZ)
        end_pl = end_utc.astimezone(config.WARSAW_TZ)
        return f"{start_pl:%H:%M}-{end_pl:%H:%M} Europe/Warsaw"


def load_session_definitions() -> List[SessionDefinition]:
    defs: List[SessionDefinition] = []
    for item in config.SESSION_DEFINITIONS:
        defs.append(
            SessionDefinition(
                name=item["name"],
                start_utc=_parse_hhmm(item["start_utc"]),
                end_utc=_parse_hhmm(item["end_utc"]),
            )
        )
    return defs


def _parse_hhmm(value: str) -> time:
    hour, minute = value.split(":")
    return time(int(hour), int(minute))


def build_session_windows(
    df: pd.DataFrame, session: SessionDefinition
) -> pd.DataFrame:
    """
    Create per-day session return table:
    columns: date, session, start, end, open, close, return_pct
    """
    if df.empty:
        return pd.DataFrame(
            columns=["date", "session", "start", "end", "open", "close", "return_pct"]
        )

    df = df.copy()
    df["date"] = df["open_time"].dt.date
    start_date = df["date"].min()
    end_date = df["date"].max()

    records = []
    day = start_date
    while day <= end_date:
        start_dt, end_dt = session.window_for_date(day)
        slice_df = df[(df["open_time"] >= start_dt) & (df["open_time"] < end_dt)]
        if not slice_df.empty:
            open_price = slice_df.iloc[0]["open"]
            close_price = slice_df.iloc[-1]["close"]
            ret_pct = (close_price - open_price) / open_price * 100
            records.append(
                {
                    "date": day,
                    "session": session.name,
                    "start": start_dt,
                    "end": end_dt,
                    "open": open_price,
                    "close": close_price,
                    "return_pct": ret_pct,
                }
            )
        day += timedelta(days=1)

    return pd.DataFrame.from_records(records)
