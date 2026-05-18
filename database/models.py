import aiosqlite
import logging
from datetime import datetime, timedelta

# Путь к файлу базы данных
DB_PATH = 'manicure_bot.db'

async def init_db():
    """
    Инициализация базы данных: создание таблиц для записей и выходных дней.
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            # Таблица записей
            await db.execute('''
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    service TEXT,
                    booking_date TEXT,
                    booking_time TEXT,
                    client_name TEXT,
                    client_phone TEXT,
                    reminded INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active'
                )
            ''')
            # Таблица выходных дней
            await db.execute('''
                CREATE TABLE IF NOT EXISTS holidays (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    holiday_date TEXT UNIQUE
                )
            ''')
            await db.commit()
            logging.info("База данных успешно инициализирована")
    except Exception as e:
        logging.error(f"Ошибка при инициализации БД: {e}")

async def add_booking(user_id, service, date, time, name, phone):
    """
    Добавление новой записи в БД.
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO bookings (user_id, service, booking_date, booking_time, client_name, client_phone) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, service, date, time, name, phone)
            )
            await db.commit()
            return True
    except Exception as e:
        logging.error(f"Ошибка при добавлении записи: {e}")
        return False

async def get_occupied_slots(date):
    """
    Получение списка занятого времени на конкретную дату.
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT booking_time FROM bookings WHERE booking_date = ? AND status = 'active'",
                (date,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]
    except Exception as e:
        logging.error(f"Ошибка при получении занятых слотов: {e}")
        return []

async def is_holiday(date):
    """
    Проверка, является ли день выходным.
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT id FROM holidays WHERE holiday_date = ?", (date,)) as cursor:
                return await cursor.fetchone() is not None
    except Exception as e:
        logging.error(f"Ошибка при проверке выходного: {e}")
        return False

async def add_holiday(date):
    """
    Добавление даты в список выходных.
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR IGNORE INTO holidays (holiday_date) VALUES (?)", (date,))
            await db.commit()
            return True
    except Exception as e:
        logging.error(f"Ошибка при добавлении выходного: {e}")
        return False

async def get_bookings_for_period(start_date, end_date=None):
    """
    Получение записей на день или на период (неделю).
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            if end_date:
                query = "SELECT * FROM bookings WHERE booking_date BETWEEN ? AND ? AND status = 'active' ORDER BY booking_date, booking_time"
                params = (start_date, end_date)
            else:
                query = "SELECT * FROM bookings WHERE booking_date = ? AND status = 'active' ORDER BY booking_time"
                params = (start_date,)
            
            async with db.execute(query, params) as cursor:
                return await cursor.fetchall()
    except Exception as e:
        logging.error(f"Ошибка при получении записей за период: {e}")
        return []

async def cancel_booking(booking_id):
    """
    Отмена записи (смена статуса).
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            await db.commit()
            return True
    except Exception as e:
        logging.error(f"Ошибка при отмене записи: {e}")
        return False

async def get_reminders():
    """
    Поиск записей, до которых осталось менее 24 часов и напоминание еще не было отправлено.
    """
    try:
        tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT id, user_id, booking_date, booking_time, service FROM bookings WHERE booking_date = ? AND reminded = 0 AND status = 'active'",
                (tomorrow,)
            ) as cursor:
                return await cursor.fetchall()
    except Exception as e:
        logging.error(f"Ошибка при получении списка для напоминаний: {e}")
        return []

async def mark_reminded(booking_id):
    """
    Отметка о том, что напоминание отправлено.
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE bookings SET reminded = 1 WHERE id = ?", (booking_id,))
            await db.commit()
    except Exception as e:
        logging.error(f"Ошибка при обновлении статуса напоминания: {e}")