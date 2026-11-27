"""DaskGram bots without a base URL.

    from daskgram import Bot

    bot = Bot("1780243212:secret")
    bot.send_message(chat_id, "привет", reply_markup=InlineKeyboard().button("ok", "yes").build())
"""
from .client import DEFAULT_API_URL, AsyncBot, Bot
from .errors import BotError, NetworkError
from .keyboards import InlineKeyboard, ReplyKeyboard, remove_keyboard
from .types import CallbackQuery, Chat, Message, Update, User

__version__ = "0.1.0"

__all__ = [
    "Bot",
    "AsyncBot",
    "DEFAULT_API_URL",
    "BotError",
    "NetworkError",
    "InlineKeyboard",
    "ReplyKeyboard",
    "remove_keyboard",
    "Update",
    "Message",
    "User",
    "Chat",
    "CallbackQuery",
]
