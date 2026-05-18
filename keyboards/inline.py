import datetime
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Словарь с услугами
SERVICES = {
    "manicure": "💅 Маникюр",
    "pedicure": "🦶 Педикюр",
    "coating": "✨ Покрытие",
    "removal": "🗑 Снятие"
}

def get_services_keyboard() -> InlineKeyboardMarkup:
    """
    Генерация клавиатуры выбора услуг
    """
    builder = InlineKeyboardBuilder()
    for callback_data, name in SERVICES.items():
        builder.row(InlineKeyboardButton(text=name, callback_data=f"service:{callback_data}"))
    return builder.as_markup()

def get_dates_keyboard(days_count: int = 14) -> InlineKeyboardMarkup:
    """
    Генерация клавиатуры с датами на ближайшие дни
    """
    builder = InlineKeyboardBuilder()
    today = datetime.datetime.now()
    
    for i in range(days_count):
        date = today + datetime.timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        display_date = date.strftime("%d.%m (%a)")
        builder.button(text=display_date, callback_data=f"date:{date_str}")
    
    builder.adjust(2) # По 2 кнопки в ряд
    return builder.as_markup()

def get_time_slots_keyboard(booked_slots: list) -> InlineKeyboardMarkup:
    """
    Генерация клавиатуры временных слотов (10:00 - 19:00)
    Исключает уже занятые слоты
    """
    builder = InlineKeyboardBuilder()
    start_hour = 10
    end_hour = 19
    
    for hour in range(start_hour, end_hour + 1):
        time_str = f"{hour:02d}:00"
        if time_str not in booked_slots:
            builder.button(text=time_str, callback_data=f"time:{time_str}")
    
    builder.adjust(3) # По 3 кнопки в ряд
    return builder.as_markup()

def get_confirm_keyboard() -> InlineKeyboardMarkup:
    """
    Клавиатура подтверждения записи
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить", callback_data="confirm_booking")
    builder.button(text="❌ Отмена", callback_data="cancel_booking")
    return builder.as_markup()

def get_admin_main_keyboard() -> InlineKeyboardMarkup:
    """
    Главное меню администратора
    """
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📅 Записи на сегодня", callback_data="admin_view_today"))
    builder.row(InlineKeyboardButton(text="🗓 Записи на неделю", callback_data="admin_view_week"))
    builder.row(InlineKeyboardButton(text="🔒 Управление выходными", callback_data="admin_manage_weekends"))
    return builder.as_markup()

def get_cancel_booking_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    """
    Кнопка для отмены конкретной записи мастером
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="🚫 Отменить запись", callback_data=f"admin_cancel:{booking_id}")
    return builder.as_markup()