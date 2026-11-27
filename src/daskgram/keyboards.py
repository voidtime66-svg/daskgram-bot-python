"""Builders for the two keyboard types the Bot API accepts.

They produce plain dicts, so the result can be passed straight to
``send_message(reply_markup=...)`` or embedded in another payload.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


class InlineKeyboard:
    """Buttons under a message. Each button carries a callback or a URL."""

    def __init__(self) -> None:
        self._rows: List[List[Dict[str, Any]]] = []
        self._current: List[Dict[str, Any]] = []

    def button(
        self,
        text: str,
        callback_data: Optional[str] = None,
        url: Optional[str] = None,
        **extra: Any,
    ) -> "InlineKeyboard":
        if callback_data is None and url is None:
            raise ValueError("a button needs callback_data or url")
        payload: Dict[str, Any] = {"text": text}
        if callback_data is not None:
            payload["callback_data"] = callback_data
        if url is not None:
            payload["url"] = url
        payload.update(extra)
        self._current.append(payload)
        return self

    def row(self, *buttons: Dict[str, Any]) -> "InlineKeyboard":
        """Finish the current row, optionally filling it with ready-made buttons."""
        self._flush()
        if buttons:
            self._current = list(buttons)
            self._flush()
        return self

    def _flush(self) -> None:
        if self._current:
            self._rows.append(self._current)
            self._current = []

    def build(self) -> Dict[str, Any]:
        self._flush()
        return {"inline_keyboard": self._rows}


class ReplyKeyboard:
    """Buttons under the input field, optionally asking the client for data.

    ``request_users`` / ``request_chat`` let the client pick a user or a chat
    and send it back as ``users_shared`` / ``chat_shared``.
    """

    def __init__(self, resize: bool = True, one_time: bool = False) -> None:
        self._rows: List[List[Dict[str, Any]]] = []
        self._current: List[Dict[str, Any]] = []
        self._resize = resize
        self._one_time = one_time

    def button(self, text: str, **extra: Any) -> "ReplyKeyboard":
        payload: Dict[str, Any] = {"text": text}
        payload.update(extra)
        self._current.append(payload)
        return self

    def request_users(self, text: str, request_id: int, is_bot: bool = False) -> "ReplyKeyboard":
        return self.button(
            text,
            request_users={"request_id": request_id, "user_is_bot": is_bot},
        )

    def request_chat(self, text: str, request_id: int, is_channel: bool) -> "ReplyKeyboard":
        return self.button(
            text,
            request_chat={"request_id": request_id, "chat_is_channel": is_channel},
        )

    def row(self) -> "ReplyKeyboard":
        if self._current:
            self._rows.append(self._current)
            self._current = []
        return self

    def build(self) -> Dict[str, Any]:
        self.row()
        return {
            "keyboard": self._rows,
            "resize_keyboard": self._resize,
            "one_time_keyboard": self._one_time,
        }


def remove_keyboard() -> Dict[str, Any]:
    return {"remove_keyboard": True}
