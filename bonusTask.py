import asyncio
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command
from aiogram.types import Message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("simple_chatbot")

HELP_TEXT = (
    "Я простой чат-бот, отвечающий по заданным правилам.\n\n"
    "Доступные команды:\n"
    "/start — приветствие и начало работы\n"
    "/help — список команд и примеры фраз\n"
    "/time — текущее время и дата\n\n"
    "Примеры фраз: «привет», «как дела», «кто ты», «спасибо», «пока»."
)

RULES = [
    (
        re.compile(r"\b(привет|здравствуй|здравствуйте|хай|hello|hi)\b"),
        "Привет! Чем могу помочь? Напиши /help, чтобы посмотреть список команд.",
    ),
    (
        re.compile(r"\bкак\s+дела\b|\bкак\s+ты\b|\bчто\s+нового\b"),
        "У меня всё отлично, работаю в штатном режиме! А как твои дела?",
    ),
    (
        re.compile(r"\bкто\s+ты\b|\bчто\s+ты\s+умеешь\b"),
        "Я учебный чат-бот на Python (aiogram). Умею отвечать на команды и базовые фразы.",
    ),
    (
        re.compile(r"\b(спасибо|благодарю|thx|thanks)\b"),
        "Пожалуйста! Рад был помочь.",
    ),
    (
        re.compile(r"\b(пока|до\s+свидания|увидимся|bye|exit|выход)\b"),
        "До встречи! Если понадоблюсь, просто напиши снова.",
    ),
]


def load_dotenv_file(env_path: str = ".env") -> None:
    path = Path(env_path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get_bot_reply(user_text: str | None) -> str:
    if user_text is None:
        return "Я понимаю только текстовые сообщения. Попробуй написать текст или /help."

    cleaned = user_text.strip().lower()
    if not cleaned:
        return "Сообщение пустое. Напиши что-нибудь или используй /help."

    if cleaned in ("/start", "/help"):
        return HELP_TEXT

    if cleaned == "/time":
        now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        return f"Текущая дата и время: {now}"

    for pattern, response in RULES:
        if pattern.search(cleaned):
            return response

    return (
        "Извини, я не понял это сообщение. "
        "Попробуй написать «привет», «как дела», «пока» или введи /help."
    )


dp = Dispatcher()


@dp.message(Command("start", "help"))
async def cmd_start_help(message: Message) -> None:
    user_id = message.from_user.id if message.from_user else "unknown"
    logger.info("Command from user %s: %s", user_id, message.text)
    await message.answer(get_bot_reply(message.text))


@dp.message(Command("time"))
async def cmd_time(message: Message) -> None:
    user_id = message.from_user.id if message.from_user else "unknown"
    logger.info("Command from user %s: %s", user_id, message.text)
    await message.answer(get_bot_reply(message.text))


@dp.message(F.text)
async def handle_text(message: Message) -> None:
    user_id = message.from_user.id if message.from_user else "unknown"
    logger.info("Incoming text from user %s: %r", user_id, message.text)
    await message.answer(get_bot_reply(message.text))


@dp.message()
async def handle_other(message: Message) -> None:
    user_id = message.from_user.id if message.from_user else "unknown"
    logger.info("Non-text message from user %s: type=%s", user_id, message.content_type)
    await message.answer(get_bot_reply(None))


@dp.errors()
async def error_handler(event) -> bool:
    logger.exception("Unhandled error during update processing: %s", event.exception)
    return True


async def main() -> None:
    load_dotenv_file(".env")
    token = os.getenv("BOT_TOKEN")
    if not token:
        logger.error("BOT_TOKEN is not set in environment or .env file.")
        raise RuntimeError("Укажите BOT_TOKEN в файле .env или в переменных окружения")

    proxy_url = os.getenv("TELEGRAM_PROXY", "").strip()
    session = AiohttpSession(proxy=proxy_url) if proxy_url else AiohttpSession()
    bot = Bot(token=token, session=session)

    logger.info("Starting Telegram bot polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    if os.name == "nt":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
