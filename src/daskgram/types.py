"""Lightweight objects for the parts of an update a bot actually reads.

Every object keeps the raw JSON in ``.raw``, so a field this release does not
know about is still reachable: the server evolves faster than the dataclasses.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


def _get(data: dict, *path: str) -> Any:
    current: Any = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


@dataclass
class User:
    id: int
    is_bot: bool = False
    first_name: str = ""
    last_name: Optional[str] = None
    username: Optional[str] = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Optional[dict]) -> Optional["User"]:
        if not data:
            return None
        return cls(
            id=int(data.get("id") or 0),
            is_bot=bool(data.get("is_bot")),
            first_name=data.get("first_name") or "",
            last_name=data.get("last_name"),
            username=data.get("username"),
            raw=data,
        )

    @property
    def full_name(self) -> str:
        return " ".join(part for part in (self.first_name, self.last_name) if part)

    @property
    def mention(self) -> str:
        """HTML mention that always resolves, unlike @username."""
        name = self.full_name or str(self.id)
        return f'<a href="tg://user?id={self.id}">{name}</a>'


@dataclass
class Chat:
    id: int
    type: str = ""
    title: Optional[str] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Optional[dict]) -> Optional["Chat"]:
        if not data:
            return None
        return cls(
            id=int(data.get("id") or 0),
            type=data.get("type") or "",
            title=data.get("title"),
            username=data.get("username"),
            first_name=data.get("first_name"),
            last_name=data.get("last_name"),
            raw=data,
        )

    @property
    def is_private(self) -> bool:
        return self.type == "private"

    @property
    def display_name(self) -> str:
        if self.title:
            return self.title
        return " ".join(p for p in (self.first_name, self.last_name) if p) or str(self.id)


@dataclass
class Message:
    message_id: int
    date: int = 0
    chat: Optional[Chat] = None
    from_user: Optional[User] = None
    text: Optional[str] = None
    caption: Optional[str] = None
    reply_to_message: Optional["Message"] = None
    users_shared: Optional[dict] = None
    chat_shared: Optional[dict] = None
    forward_origin: Optional[dict] = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Optional[dict]) -> Optional["Message"]:
        if not data:
            return None
        return cls(
            message_id=int(data.get("message_id") or 0),
            date=int(data.get("date") or 0),
            chat=Chat.from_dict(data.get("chat")),
            from_user=User.from_dict(data.get("from")),
            text=data.get("text"),
            caption=data.get("caption"),
            reply_to_message=cls.from_dict(data.get("reply_to_message")),
            users_shared=data.get("users_shared"),
            chat_shared=data.get("chat_shared"),
            forward_origin=data.get("forward_origin"),
            raw=data,
        )

    @property
    def content(self) -> Optional[str]:
        """text, or the caption of a media message."""
        return self.text if self.text is not None else self.caption


@dataclass
class CallbackQuery:
    id: str
    from_user: Optional[User] = None
    data: Optional[str] = None
    message: Optional[Message] = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Optional[dict]) -> Optional["CallbackQuery"]:
        if not data:
            return None
        return cls(
            id=data.get("id") or "",
            from_user=User.from_dict(data.get("from")),
            data=data.get("data"),
            message=Message.from_dict(data.get("message")),
            raw=data,
        )


@dataclass
class Update:
    update_id: int
    message: Optional[Message] = None
    edited_message: Optional[Message] = None
    callback_query: Optional[CallbackQuery] = None
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Update":
        return cls(
            update_id=int(data.get("update_id") or 0),
            message=Message.from_dict(data.get("message")),
            edited_message=Message.from_dict(data.get("edited_message")),
            callback_query=CallbackQuery.from_dict(data.get("callback_query")),
            raw=data,
        )
