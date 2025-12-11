from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Dict, Optional

from session_reaper import config


class StateStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (config.DATA_DIR / "state.json")
        self.state: Dict[str, Dict] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                self.state = json.loads(self.path.read_text())
            except Exception:
                self.state = {}
        # migrate legacy layout where session names lived at top level
        if "sessions" not in self.state:
            sessions = {
                k: v for k, v in self.state.items() if isinstance(v, dict) and "last_notified" in v
            }
            self.state = {"sessions": sessions}
        self.state.setdefault("sessions", {})

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.state, indent=2))

    def last_notified(self, session_name: str) -> Optional[date]:
        value = self.state.get("sessions", {}).get(session_name, {}).get("last_notified")
        if not value:
            return None
        try:
            return date.fromisoformat(value)
        except Exception:
            return None

    def mark_notified(self, session_name: str, day: date) -> None:
        self.state.setdefault("sessions", {}).setdefault(session_name, {})["last_notified"] = day.isoformat()
        self._save()

    def get_chat_id(self) -> Optional[str]:
        telegram = self.state.get("telegram", {})
        chat_id = telegram.get("chat_id")
        return str(chat_id) if chat_id else None

    def save_chat_id(self, chat_id: str) -> None:
        self.state.setdefault("telegram", {})["chat_id"] = str(chat_id)
        self._save()
