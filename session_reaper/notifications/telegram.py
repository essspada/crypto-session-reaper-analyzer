from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

import requests

from session_reaper.state import StateStore


class TelegramNotifier:
    def __init__(
        self,
        token: Optional[str],
        chat_id: Optional[str] = None,
        state: Optional[StateStore] = None,
        dry_run: bool = False,
    ) -> None:
        self.token = token
        self.state = state
        self.dry_run = dry_run
        stored_chat_id = self.state.get_chat_id() if self.state else None
        self.chat_id = chat_id or stored_chat_id
        if self.chat_id and self.state and stored_chat_id != self.chat_id:
            self.state.save_chat_id(self.chat_id)
        self._last_lookup_at: Optional[datetime] = None

    def _api_url(self, method: str) -> str:
        return f"https://api.telegram.org/bot{self.token}/{method}"

    def ensure_chat_id(self) -> Optional[str]:
        if self.chat_id:
            return self.chat_id
        if self.state:
            stored = self.state.get_chat_id()
            if stored:
                self.chat_id = stored
                return self.chat_id
        if not self.token:
            return None
        now_utc = datetime.now(timezone.utc)
        if self._last_lookup_at and now_utc - self._last_lookup_at < timedelta(minutes=1):
            return None
        self._last_lookup_at = now_utc

        try:
            resp = requests.get(self._api_url("getUpdates"), timeout=10)
            resp.raise_for_status()
            data = resp.json()
            updates = data.get("result", [])
            if not updates:
                return None
            last = updates[-1]
            chat = last.get("message", {}).get("chat") or last.get("channel_post", {}).get("chat")
            if chat and "id" in chat:
                self.chat_id = str(chat["id"])
                if self.state:
                    self.state.save_chat_id(self.chat_id)
        except Exception as exc:
            print(f"[telegram] Failed to resolve chat id: {exc}")
        return self.chat_id

    def send(self, text: str) -> bool:
        if self.dry_run:
            print("[telegram][dry-run] would send message:\n", text)
            return True
        if not self.token:
            print("[telegram] TELEGRAM_BOT_TOKEN not set; skipping send")
            return False

        chat_id = self.ensure_chat_id()
        if not chat_id:
            print("[telegram] chat_id unknown; send /start to the bot then restart")
            return False

        payload = {"chat_id": chat_id, "text": text}
        try:
            resp = requests.post(self._api_url("sendMessage"), data=payload, timeout=10)
            resp.raise_for_status()
            return True
        except Exception as exc:
            print(f"[telegram] Failed to send message: {exc}")
            return False
