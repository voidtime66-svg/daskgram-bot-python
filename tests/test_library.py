"""Unit tests that need no network: wire format, keyboards, types."""
import json
import unittest

from daskgram import (
    Bot,
    BotError,
    Chat,
    InlineKeyboard,
    Message,
    ReplyKeyboard,
    Update,
    User,
)
from daskgram.client import _camel, _multipart


class WireFormatTest(unittest.TestCase):
    def test_snake_to_camel(self):
        self.assertEqual(_camel("send_message"), "sendMessage")
        self.assertEqual(_camel("get_updates"), "getUpdates")
        self.assertEqual(_camel("answer_callback_query"), "answerCallbackQuery")
        self.assertEqual(_camel("send_video_note"), "sendVideoNote")
        self.assertEqual(_camel("send"), "send")

    def test_multipart_carries_file_and_fields(self):
        body, content_type = _multipart(
            {"chat_id": 1, "caption": "привет"}, {"photo": ("a.jpg", b"binary")}
        )
        self.assertIn("multipart/form-data; boundary=", content_type)
        self.assertIn(b'name="chat_id"', body)
        self.assertIn(b'name="photo"; filename="a.jpg"', body)
        self.assertIn(b"binary", body)
        self.assertIn("привет".encode(), body)

    def test_multipart_serialises_structures(self):
        body, _ = _multipart({"reply_markup": {"inline_keyboard": []}, "flag": True}, {})
        self.assertIn(b'{"inline_keyboard": []}', body)
        self.assertIn(b"true", body)


class TokenTest(unittest.TestCase):
    def test_rejects_token_without_secret(self):
        with self.assertRaises(ValueError):
            Bot("12345")
        with self.assertRaises(ValueError):
            Bot("")

    def test_default_api_url_is_built_in(self):
        bot = Bot("12345:abc")
        self.assertEqual(bot.api_url, "https://api.daskgram.xyz")
        self.assertIn("12345", repr(bot))
        self.assertNotIn("abc", repr(bot), "the secret must not leak into logs")

    def test_api_url_override_is_optional(self):
        bot = Bot("12345:abc", api_url="http://127.0.0.1:2402/")
        self.assertEqual(bot.api_url, "http://127.0.0.1:2402")


class KeyboardTest(unittest.TestCase):
    def test_inline_keyboard_rows(self):
        markup = (
            InlineKeyboard()
            .button("да", "yes")
            .button("нет", "no")
            .row()
            .button("сайт", url="https://daskgram.xyz")
            .build()
        )
        self.assertEqual(len(markup["inline_keyboard"]), 2)
        self.assertEqual(markup["inline_keyboard"][0][1]["callback_data"], "no")
        self.assertEqual(markup["inline_keyboard"][1][0]["url"], "https://daskgram.xyz")

    def test_inline_button_needs_action(self):
        with self.assertRaises(ValueError):
            InlineKeyboard().button("пусто")

    def test_reply_keyboard_request_users(self):
        markup = (
            ReplyKeyboard()
            .request_users("Выбрать пользователя", 1)
            .row()
            .request_chat("Выбрать канал", 2, is_channel=True)
            .build()
        )
        self.assertTrue(markup["resize_keyboard"])
        self.assertEqual(
            markup["keyboard"][0][0]["request_users"],
            {"request_id": 1, "user_is_bot": False},
        )
        self.assertEqual(
            markup["keyboard"][1][0]["request_chat"],
            {"request_id": 2, "chat_is_channel": True},
        )


class MethodSurfaceTest(unittest.TestCase):
    """The signatures every bot uses: positional arguments must work."""

    def setUp(self):
        self.bot = Bot("1:x")
        self.seen = {}

        def fake_call(method, **kwargs):
            self.seen = {"method": method, **kwargs}
            return {"message_id": 1}

        self.bot.call = fake_call

    def test_positional_send_message(self):
        self.bot.send_message(5, "привет")
        self.assertEqual(self.seen["method"], "sendMessage")
        self.assertEqual(self.seen["chat_id"], 5)
        self.assertEqual(self.seen["text"], "привет")

    def test_media_bytes_become_an_upload(self):
        self.bot.send_photo(5, b"binary")
        self.assertEqual(self.seen["method"], "sendPhoto")
        self.assertEqual(self.seen["files"], {"photo": b"binary"})
        self.assertNotIn("photo", self.seen)

    def test_media_string_stays_a_file_id(self):
        self.bot.send_document(5, "FILEID123")
        self.assertEqual(self.seen["document"], "FILEID123")
        self.assertNotIn("files", self.seen)

    def test_delete_message_and_callback(self):
        self.bot.delete_message(5, 9)
        self.assertEqual(self.seen["method"], "deleteMessage")
        self.assertEqual((self.seen["chat_id"], self.seen["message_id"]), (5, 9))
        self.bot.answer_callback_query("cb-1", text="ок")
        self.assertEqual(self.seen["callback_query_id"], "cb-1")

    def test_keyword_only_for_the_long_tail(self):
        with self.assertRaises(TypeError):
            self.bot.send_video_note(5, "x")
        self.bot.send_video_note(chat_id=5, video_note="x")
        self.assertEqual(self.seen["method"], "sendVideoNote")


class TypesTest(unittest.TestCase):
    def test_update_parses_message(self):
        raw = {
            "update_id": 7,
            "message": {
                "message_id": 42,
                "date": 1700000000,
                "chat": {"id": 100, "type": "private", "first_name": "Николай"},
                "from": {"id": 100, "first_name": "Николай", "username": "n1kolaiyt"},
                "text": "привет",
            },
        }
        update = Update.from_dict(raw)
        self.assertEqual(update.update_id, 7)
        self.assertIsInstance(update.message, Message)
        self.assertIsInstance(update.message.chat, Chat)
        self.assertIsInstance(update.message.from_user, User)
        self.assertEqual(update.message.content, "привет")
        self.assertEqual(update.message.chat.display_name, "Николай")
        self.assertEqual(update.message.raw["message_id"], 42)

    def test_unknown_fields_stay_in_raw(self):
        update = Update.from_dict({"update_id": 1, "message": {"message_id": 2, "future_field": "x"}})
        self.assertEqual(update.message.raw["future_field"], "x")

    def test_mention_uses_id_not_username(self):
        user = User.from_dict({"id": 5, "first_name": "Иван"})
        self.assertEqual(user.mention, '<a href="tg://user?id=5">Иван</a>')

    def test_error_text(self):
        error = BotError("sendMessage", 403, "bot was blocked by the user")
        self.assertIn("403", str(error))
        self.assertFalse(error.is_rate_limit)
        self.assertTrue(BotError("sendMessage", 429, "too many", 5).is_rate_limit)


if __name__ == "__main__":
    unittest.main()
