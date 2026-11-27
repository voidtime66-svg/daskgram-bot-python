"""Echo bot: answers every message with the same text.

    python examples/echo_bot.py

Token: take it from @BotFather in DaskGram and put it in DASKGRAM_BOT_TOKEN.
No API address is configured anywhere — the library knows it.
"""
import logging
import os

from daskgram import Bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

bot = Bot(os.environ["DASKGRAM_BOT_TOKEN"])


@bot.message_handler
def echo(message):
    if not message.content:
        return
    bot.send_message(message.chat.id, message.content)


if __name__ == "__main__":
    me = bot.get_me()
    logging.info("running as @%s", me.get("username"))
    bot.run_polling(allowed_updates=["message"])
