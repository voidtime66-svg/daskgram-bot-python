# daskgram — библиотека для ботов DaskGram

Адрес Bot API **зашит внутри**, поэтому бот начинается с одной строки:

```python
from daskgram import Bot

bot = Bot("1780243212:secret")
bot.send_message(chat_id, "привет")
```

Никаких `base_url`, `api_server` и переменных окружения с адресом.

## Установка

```bash
pip install daskgram --extra-index-url https://daskgram.xyz/pypi/simple/
```

или прямо из репозитория:

```bash
pip install git+https://github.com/voidtime66-svg/daskgram-bot-python
```

Зависимостей нет — только стандартная библиотека Python 3.9+.

### Чтобы ставить без флагов

`pip install daskgram` без `--extra-index-url` ищет пакет только на PyPI.
Два способа это получить:

**На своей машине** — один раз указать наш индекс, дальше команда обычная:

```bash
pip config set global.extra-index-url https://daskgram.xyz/pypi/simple/
pip install daskgram
```

**Для всех** — опубликовать пакет на PyPI (имя `daskgram` там свободно):

```bash
TWINE_PASSWORD=pypi-XXXXXXXX ./release.sh
```

Токен берётся на https://pypi.org/manage/account/token/, логин для него —
`__token__`. После загрузки `pip install daskgram` работает у любого человека
без настройки.

## Быстрый старт

```python
from daskgram import Bot

bot = Bot("1780243212:secret")


@bot.message_handler
def on_message(message):
    if message.content:
        bot.send_message(message.chat.id, message.content)


if __name__ == "__main__":
    print(bot.get_me()["username"])
    bot.run_polling(allowed_updates=["message"])
```

`message` — это объект с полями `message_id`, `chat`, `from_user`, `text`, `caption`,
`reply_to_message`, `users_shared`, `chat_shared`, `forward_origin` и `raw`
(сырой JSON целиком — если сервер отдал поле, которого библиотека ещё не знает,
оно всё равно доступно).

## Клавиатуры

```python
from daskgram import InlineKeyboard, ReplyKeyboard

markup = (
    InlineKeyboard()
    .button("Да", "yes")
    .button("Нет", "no")
    .row()
    .button("Сайт", url="https://daskgram.xyz")
    .build()
)
bot.send_message(chat_id, "Подтверждаете?", reply_markup=markup)

# reply-клавиатура с системными пикерами
keyboard = (
    ReplyKeyboard()
    .request_chat("Выбрать канал", 1, is_channel=True)
    .request_chat("Выбрать группу", 2, is_channel=False)
    .row()
    .request_users("Выбрать бота", 3, is_bot=True)
    .build()
)
```

Ответ на нажатие кнопки:

```python
@bot.callback_handler
def on_callback(query):
    bot.answer_callback_query(query.id, "ок")
    print(query.data)
```

## Файлы

```python
bot.send_photo(chat_id, files={"photo": open("cat.jpg", "rb")}, caption="кот")
bot.send_document(chat_id, files={"document": ("report.pdf", pdf_bytes)})
```

## Любой метод Bot API

Методы вызываются в snake_case и превращаются в имена API автоматически:

```python
bot.send_message(...)          # sendMessage
bot.edit_message_text(...)     # editMessageText
bot.answer_callback_query(...) # answerCallbackQuery
bot.send_video_note(...)       # sendVideoNote
```

Если нужен явный вызов (или метод появился на сервере позже этой версии):

```python
bot.call("sendMessage", chat_id=1, text="hi")
```

## Асинхронный вариант

```python
import asyncio
from daskgram import AsyncBot

bot = AsyncBot("1780243212:secret")


async def main():
    async for update in bot.polling(allowed_updates=["message"]):
        if update.message:
            await bot.send_message(update.message.chat.id, "привет")

asyncio.run(main())
```

## Ошибки

```python
from daskgram import BotError, NetworkError

try:
    bot.send_message(chat_id, "текст")
except BotError as exc:          # сервер ответил ok: false
    print(exc.error_code, exc.description)
    if exc.is_rate_limit:        # 429
        ...
except NetworkError:             # не достучались: DNS, TLS, таймаут
    ...
```

## Свой сервер

Для self-hosted DaskGram адрес можно переопределить, но для публичного он не нужен:

```python
bot = Bot(token, api_url="http://127.0.0.1:2402")
```

## Разработка

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python -m pip wheel . -w dist --no-deps
```

## Лицензия

MIT
