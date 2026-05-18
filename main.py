import asyncio
import logging
import sys
from os import getenv

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# Импорт роутеров из хендлеров
from handlers import client, admin
# Импорт функций инициализации БД и планировщика
from database.models import init_db
from utils.scheduler import send_reminders

# Загрузка переменных окружения
load_dotenv()

TOKEN = getenv("BOT_TOKEN")

async def main() -> None:
    """
    Основная функция запуска бота.
    """
    # Настройка базового логирования
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        stream=sys.stdout
    )

    try:
        # Инициализация базы данных (создание таблиц если их нет)
        await init_db()
        logging.info("База данных успешно инициализирована.")

        # Инициализация бота с поддержкой HTML разметки
        bot = Bot(
            token=TOKEN, 
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        
        # Инициализация диспетчера
        dp = Dispatcher()

        # Подключение роутеров (админский первым для приоритета команд)
        dp.include_router(admin.router)
        dp.include_router(client.router)

        # Настройка планировщика задач для отправки напоминаний
        scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
        # Проверка напоминаний каждые 30 минут
        scheduler.add_job(send_reminders, "interval", minutes=30, args=(bot,))
        scheduler.start()
        logging.info("Планировщик задач запущен.")

        # Удаление вебхуков и запуск опроса серверов Telegram
        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("Бот запущен и готов к работе.")
        
        await dp.start_polling(bot)

    except Exception as e:
        logging.error(f"Критическая ошибка при запуске: {e}")
    finally:
        # Закрытие сессии бота при завершении работы
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен!")