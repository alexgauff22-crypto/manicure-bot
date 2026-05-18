import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from database.models import get_appointments_for_reminder, mark_reminder_sent

# Настройка логирования
logger = logging.getLogger(__name__)

async def check_and_send_reminders(bot: Bot):
    """
    Функция проверяет базу данных на наличие записей, 
    до которых осталось около 24 часов, и отправляет уведомление.
    """
    try:
        # Получаем список записей, требующих уведомления (за 24 часа)
        # Метод get_appointments_for_reminder должен возвращать записи,
        # где разница во времени <= 24ч и флаг reminder_sent = 0
        appointments = await get_appointments_for_reminder()

        if not appointments:
            return

        for appt in appointments:
            try:
                # Предполагаемая структура appt: (id, user_id, service_name, date, time)
                appt_id = appt[0]
                user_id = appt[1]
                service = appt[2]
                date_str = appt[3]
                time_str = appt[4]

                message_text = (
                    f"🔔 <b>Напоминание о записи!</b>\n\n"
                    f"Вы записаны на завтра:\n"
                    f"💅 Услуга: {service}\n"
                    f"📅 Дата: {date_str}\n"
                    f"⏰ Время: {time_str}\n\n"
                    f"Ждем вас! Если ваши планы изменились, пожалуйста, сообщите нам."
                )

                await bot.send_message(chat_id=user_id, text=message_text, parse_mode="HTML")
                
                # Отмечаем в БД, что напоминание отправлено, чтобы не слать повторно
                await mark_reminder_sent(appt_id)
                logger.info(f"Напоминание успешно отправлено пользователю {user_id} для записи {appt_id}")

            except Exception as e:
                logger.error(f"Не удалось отправить сообщение пользователю {user_id}: {e}")

    except Exception as e:
        logger.error(f"Ошибка в процессе работы планировщика напоминаний: {e}")


def setup_scheduler(bot: Bot):
    """
    Инициализация и запуск планировщика задач.
    """
    try:
        scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
        
        # Добавляем задачу: проверка базы каждые 30 минут
        scheduler.add_job(
            check_and_send_reminders, 
            trigger="interval", 
            minutes=30, 
            args=[bot],
            id="reminders_job",
            replace_existing=True
        )
        
        scheduler.start()
        logger.info("Планировщик задач запущен (проверка напоминаний каждые 30 минут)")
        return scheduler
    except Exception as e:
        logger.critical(f"Ошибка при запуске планировщика: {e}")
        return None