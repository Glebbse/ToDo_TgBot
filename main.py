import asyncio
import os

from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv
from aiogram import Dispatcher, Bot

from handlers.private import private_router


load_dotenv()
token = os.getenv("KEY")
ALLOWED_UPDATES = ["message", "edited message", "callback_query"]
dp = Dispatcher()
bot = Bot(token=token, default=DefaultBotProperties(parse_mode="HTML"))
dp.include_routers(private_router)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=ALLOWED_UPDATES)


asyncio.run(main())