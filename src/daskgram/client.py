"""The DaskGram bot client.

    from daskgram import Bot

    bot = Bot("1780243212:secret")      # no base URL to pass
    bot.send_message(123456789, "привет")

The API address is a constant of this library, not an argument of every script.
``api_url=`` exists only for a self-hosted DaskGram and is never needed for the
public one.
"""
from __future__ import annotations

import asyncio
import json
import mimetypes
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Tuple

from .errors import BotError, NetworkError
from .types import CallbackQuery, Message, Update

DEFAULT_API_URL = "https://api.daskgram.xyz"
DEFAULT_TIMEOUT = 30.0

_CAMEL = re.compile(r"_([a-z])")

FileInput = Any  # bytes, (name, bytes), or a file object


def _camel(name: str) -> str:
    """send_message -> sendMessage (the wire format of the Bot API)."""
    return _CAMEL.sub(lambda m: m.group(1).upper(), name)


def _as_file(value: FileInput) -> Tuple[str, bytes]:
    """Normalise a file argument to (filename, content)."""
    if isinstance(value, bytes):
        return "file", value
    if isinstance(value, tuple) and len(value) == 2:
        return str(value[0]), value[1]
    if hasattr(value, "read"):
        name = os.path.basename(getattr(value, "name", "") or "file")
        data = value.read()
        if isinstance(data, str):
            data = data.encode()
        return name, data
    if isinstance(value, str) and os.path.isfile(value):
        with open(value, "rb") as handle:
            return os.path.basename(value), handle.read()
    raise TypeError(f"unsupported file argument: {type(value)!r}")


def _multipart(fields: Dict[str, Any], files: Dict[str, FileInput]) -> Tuple[bytes, str]:
    """Encode a request as multipart/form-data (the Bot API's upload format)."""
    boundary = "----daskgram" + uuid.uuid4().hex
    chunks: List[bytes] = []
    for key, value in fields.items():
        if value is None:
            continue
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        elif isinstance(value, bool):
            value = "true" if value else "false"
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode())
        chunks.append(str(value).encode() + b"\r\n")
    for key, value in files.items():
        filename, content = _as_file(value)
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(
            f'Content-Disposition: form-data; name="{key}"; filename="{filename}"\r\n'.encode()
        )
        chunks.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        chunks.append(content + b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


class Bot:
    """Synchronous client. One instance per token; safe to reuse."""

    def __init__(
        self,
        token: str,
        api_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        if not token or ":" not in token:
            raise ValueError("bot token must look like '<id>:<secret>'")
        self.token = token
        self.api_url = (api_url or DEFAULT_API_URL).rstrip("/")
        self.timeout = timeout
        self._message_handlers: List[Callable[[Message], Any]] = []
        self._callback_handlers: List[Callable[[CallbackQuery], Any]] = []

    def __repr__(self) -> str:
        bot_id = self.token.split(":", 1)[0]
        return f"Bot(id={bot_id}, api_url={self.api_url!r})"

    # --- the methods every bot calls first --------------------------------
    #
    # They carry real signatures so positional calls work and an IDE can
    # complete them: bot.send_message(chat_id, "текст"). Everything else falls
    # through to __getattr__, which speaks keyword arguments.

    def get_me(self) -> dict:
        return self.call("getMe")

    def send_message(self, chat_id: int, text: str, **params: Any) -> dict:
        return self.call("sendMessage", chat_id=chat_id, text=text, **params)

    def _send_media(
        self, method: str, field: str, chat_id: int, media: Any, **params: Any
    ) -> dict:
        """A str is a file_id sent as a field; anything else is an upload."""
        if isinstance(media, str):
            return self.call(method, chat_id=chat_id, **{field: media}, **params)
        files = dict(params.pop("files", None) or {})
        files[field] = media
        return self.call(method, files=files, chat_id=chat_id, **params)

    def send_photo(self, chat_id: int, photo: Any, **params: Any) -> dict:
        return self._send_media("sendPhoto", "photo", chat_id, photo, **params)

    def send_document(self, chat_id: int, document: Any, **params: Any) -> dict:
        return self._send_media("sendDocument", "document", chat_id, document, **params)

    def send_video(self, chat_id: int, video: Any, **params: Any) -> dict:
        return self._send_media("sendVideo", "video", chat_id, video, **params)

    def send_audio(self, chat_id: int, audio: Any, **params: Any) -> dict:
        return self._send_media("sendAudio", "audio", chat_id, audio, **params)

    def send_voice(self, chat_id: int, voice: Any, **params: Any) -> dict:
        return self._send_media("sendVoice", "voice", chat_id, voice, **params)

    def send_animation(self, chat_id: int, animation: Any, **params: Any) -> dict:
        return self._send_media("sendAnimation", "animation", chat_id, animation, **params)

    def send_sticker(self, chat_id: int, sticker: Any, **params: Any) -> dict:
        return self._send_media("sendSticker", "sticker", chat_id, sticker, **params)

    def send_location(
        self, chat_id: int, latitude: float, longitude: float, **params: Any
    ) -> dict:
        return self.call(
            "sendLocation", chat_id=chat_id, latitude=latitude, longitude=longitude, **params
        )

    def edit_message_text(self, text: str, **params: Any) -> Any:
        return self.call("editMessageText", text=text, **params)

    def delete_message(self, chat_id: int, message_id: int, **params: Any) -> Any:
        return self.call(
            "deleteMessage", chat_id=chat_id, message_id=message_id, **params
        )

    def answer_callback_query(self, callback_query_id: str, **params: Any) -> Any:
        return self.call(
            "answerCallbackQuery", callback_query_id=callback_query_id, **params
        )

    def send_chat_action(self, chat_id: int, action: str, **params: Any) -> Any:
        return self.call("sendChatAction", chat_id=chat_id, action=action, **params)

    # --- transport ---------------------------------------------------------

    def call(
        self,
        method: str,
        files: Optional[Dict[str, FileInput]] = None,
        http_timeout: Optional[float] = None,
        **params: Any,
    ) -> Any:
        """Call any Bot API method. ``method`` is the wire name (sendMessage).

        ``http_timeout`` bounds the socket; a method's own ``timeout`` argument
        (getUpdates long polling) travels in the body and is left untouched.
        """
        url = f"{self.api_url}/bot{self.token}/{method}"
        if files:
            body, content_type = _multipart(params, files)
        else:
            body = json.dumps(
                {k: v for k, v in params.items() if v is not None}, ensure_ascii=False
            ).encode()
            content_type = "application/json"
        request = urllib.request.Request(
            url, data=body, headers={"Content-Type": content_type}, method="POST"
        )
        try:
            with urllib.request.urlopen(
                request, timeout=http_timeout or self.timeout
            ) as response:
                payload = json.loads(response.read().decode() or "{}")
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode(errors="replace")
            try:
                payload = json.loads(raw)
            except ValueError:
                payload = {"ok": False, "error_code": exc.code, "description": raw[:300]}
            raise BotError(
                method,
                int(payload.get("error_code") or exc.code),
                payload.get("description") or "request failed",
                (payload.get("parameters") or {}).get("retry_after"),
            ) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise NetworkError(f"{method}: {exc}") from exc

        if not payload.get("ok"):
            raise BotError(
                method,
                int(payload.get("error_code") or 0),
                payload.get("description") or "request failed",
                (payload.get("parameters") or {}).get("retry_after"),
            )
        return payload.get("result")

    def __getattr__(self, name: str) -> Callable[..., Any]:
        """bot.send_video_note(...) -> call("sendVideoNote", ...).

        Every Bot API method is reachable this way, including ones added on the
        server after this release, so the client never needs a release to expose
        a new method. Arguments here are keyword-only; the handful of methods
        with positional signatures are defined above.
        """
        if name.startswith("_"):
            raise AttributeError(name)

        def method(*args: Any, **params: Any) -> Any:
            if args:
                raise TypeError(
                    f"{name}() takes keyword arguments only; "
                    f"use bot.call('{_camel(name)}', ...) for a positional call"
                )
            files = params.pop("files", None)
            http_timeout = params.pop("http_timeout", None)
            return self.call(_camel(name), files=files, http_timeout=http_timeout, **params)

        method.__name__ = name
        return method

    # --- polling -----------------------------------------------------------

    def get_updates(
        self,
        offset: int = 0,
        timeout: int = 30,
        allowed_updates: Optional[Iterable[str]] = None,
    ) -> List[dict]:
        # The socket timeout must outlive the long-poll wait, otherwise every
        # idle poll ends as a client-side timeout instead of an empty answer.
        return self.call(
            "getUpdates",
            http_timeout=timeout + 15,
            offset=offset,
            timeout=timeout,
            allowed_updates=list(allowed_updates) if allowed_updates else None,
        )

    def polling(
        self,
        timeout: int = 30,
        allowed_updates: Optional[Iterable[str]] = None,
        drop_pending: bool = False,
        retry_delay: float = 3.0,
    ) -> Iterator[Update]:
        """Yield updates forever, resuming after network errors."""
        if drop_pending:
            try:
                self.call("deleteWebhook", drop_pending_updates=True)
            except BotError:
                pass
        offset = 0
        while True:
            try:
                updates = self.get_updates(
                    offset=offset, timeout=timeout, allowed_updates=allowed_updates
                )
            except NetworkError:
                time.sleep(retry_delay)
                continue
            except BotError as exc:
                if exc.is_rate_limit:
                    time.sleep(exc.retry_after or retry_delay)
                    continue
                raise
            for raw in updates or []:
                offset = int(raw["update_id"]) + 1
                yield Update.from_dict(raw)

    # --- handlers ----------------------------------------------------------

    def message_handler(
        self, func: Optional[Callable[[Message], Any]] = None
    ) -> Callable[[Callable[[Message], Any]], Callable[[Message], Any]]:
        def register(handler: Callable[[Message], Any]) -> Callable[[Message], Any]:
            self._message_handlers.append(handler)
            return handler

        return register(func) if func else register

    def callback_handler(
        self, func: Optional[Callable[[CallbackQuery], Any]] = None
    ) -> Callable[[Callable[[CallbackQuery], Any]], Callable[[CallbackQuery], Any]]:
        def register(handler: Callable[[CallbackQuery], Any]) -> Callable[[CallbackQuery], Any]:
            self._callback_handlers.append(handler)
            return handler

        return register(func) if func else register

    def dispatch(self, update: Update) -> None:
        if update.message is not None:
            for handler in list(self._message_handlers):
                handler(update.message)
        if update.callback_query is not None:
            for handler in list(self._callback_handlers):
                handler(update.callback_query)

    def run_polling(self, **kwargs: Any) -> None:
        """Block forever, handing every update to the registered handlers."""
        for update in self.polling(**kwargs):
            try:
                self.dispatch(update)
            except Exception:  # a broken handler must not stop the bot
                import logging

                logging.getLogger("daskgram").exception("handler failed")


class AsyncBot:
    """Same surface, awaitable. Runs the synchronous client in a worker thread."""

    def __init__(
        self,
        token: str,
        api_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self._sync = Bot(token, api_url=api_url, timeout=timeout)
        self._message_handlers: List[Callable[[Message], Any]] = []
        self._callback_handlers: List[Callable[[CallbackQuery], Any]] = []

    @property
    def token(self) -> str:
        return self._sync.token

    @property
    def api_url(self) -> str:
        return self._sync.api_url

    async def call(self, method: str, **params: Any) -> Any:
        return await asyncio.to_thread(self._sync.call, method, **params)

    def __getattr__(self, name: str) -> Callable[..., Any]:
        if name.startswith("_"):
            raise AttributeError(name)

        async def method(*args: Any, **params: Any) -> Any:
            return await asyncio.to_thread(getattr(self._sync, name)(*args, **params))

        method.__name__ = name
        return method

    async def get_updates(
        self,
        offset: int = 0,
        timeout: int = 30,
        allowed_updates: Optional[Iterable[str]] = None,
    ) -> List[dict]:
        return await asyncio.to_thread(
            self._sync.get_updates, offset, timeout, allowed_updates
        )

    async def polling(self, **kwargs: Any):
        """Async generator of updates; see Bot.polling."""
        if kwargs.pop("drop_pending", False):
            try:
                await self.call("deleteWebhook", drop_pending_updates=True)
            except BotError:
                pass
        offset = 0
        retry_delay = kwargs.pop("retry_delay", 3.0)
        while True:
            try:
                updates = await self.get_updates(offset=offset, **kwargs)
            except NetworkError:
                await asyncio.sleep(retry_delay)
                continue
            except BotError as exc:
                if exc.is_rate_limit:
                    await asyncio.sleep(exc.retry_after or retry_delay)
                    continue
                raise
            for raw in updates or []:
                offset = int(raw["update_id"]) + 1
                yield Update.from_dict(raw)

    def message_handler(self, func: Optional[Callable] = None):
        def register(handler: Callable) -> Callable:
            self._message_handlers.append(handler)
            return handler

        return register(func) if func else register

    def callback_handler(self, func: Optional[Callable] = None):
        def register(handler: Callable) -> Callable:
            self._callback_handlers.append(handler)
            return handler

        return register(func) if func else register

    def dispatch(self, update: Update) -> None:
        if update.message is not None:
            for handler in list(self._message_handlers):
                result = handler(update.message)
                if asyncio.iscoroutine(result):
                    asyncio.create_task(result)
        if update.callback_query is not None:
            for handler in list(self._callback_handlers):
                result = handler(update.callback_query)
                if asyncio.iscoroutine(result):
                    asyncio.create_task(result)

    async def run_polling(self, **kwargs: Any) -> None:
        async for update in self.polling(**kwargs):
            self.dispatch(update)
