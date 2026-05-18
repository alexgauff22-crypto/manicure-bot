import logging
import os
from datetime import datetime, timedelta
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

# Импорт функций БД и клавиатур согласно архитектуре проекта
from database.models import (
    get_appointments_by_date,
    get_appointments_in_range,
    delete_appointment,
    add_day_off,
    get_all_days_off
)
from keyboards.inline import admin_main_kb, cancel_appointment_kb, back_to_admin_kb

load_dotenv()
ADMIN_ID = os.getenv("ADMIN_ID")

router = Router()

# Состояния для FSM (машины состояний)
class AdminStates(StatesGroup):
    waiting_for_day_off = State()

async def check_admin(message: types.Message) -> bool:
    """Простая проверка на права администратора"""
    if str(message.from_user.id) != str(ADMIN_ID):
        await message.answer("⛔ У вас нет доступа к этой команде.")
        return False
    return True

@router.message(Command("admin"))
async def admin_panel(message: types.Message):
    """Главное меню админ-панели"""
    try:
        if not await check_admin(message):
            return

        await message.answer(
            "🛠 Панель управления мастером\n\nВыберите действие из меню ниже:",
            reply_markup=admin_main_kb()
        )
    except Exception as e:
        logging.error(f"Ошибка в admin_panel: {e}")

@router.callback_query(F.data == "admin_today")
async def view_today(callback: types.CallbackQuery):
    """Просмотр записей на текущий день"""
    try:
        today = datetime.now().date()
        appointments = await get_appointments_by_date(str(today))

        if not appointments:
            text = f"📅 На сегодня ({today}) записей пока нет."
        else:
            text = f"📅 Записи на сегодня ({today}):\n\n"
            for app in appointments:
                # Формат: Время - Услуга - Клиент (Телефон)
                text += f"⏰ {app['time']} — {app['service']}\n👤 {app['client_name']} ({app['phone']})\n\n"

        await callback.message.edit_text(text, reply_markup=back_to_admin_kb())
    except Exception as e:
        logging.error(f"Ошибка в view_today: {e}")
        await callback.answer("Ошибка при получении записей.")

@router.callback_query(F.data == "admin_week")
async def view_week(callback: types.CallbackQuery):
    """Просмотр записей на ближайшие 7 дней"""
    try:
        start_date = datetime.now().date()
        end_date = start_date + timedelta(days=7)
        appointments = await get_appointments_in_range(str(start_date), str(end_date))

        if not appointments:
            text = "📅 На ближайшую неделю записей нет."
        else:
            text = f"📅 Записи на неделю ({start_date} — {end_date}):\n\n"
            current_date = ""
            for app in appointments:
                if app['date'] != current_date:
                    current_date = app['date']
                    text += f"\n🔵 {current_date}:\n"
                text += f"  └ {app['time']} - {app['client_name']} ({app['service']})\n"

        await callback.message.edit_text(text, reply_markup=back_to_admin_kb())
    except Exception as e:
        logging.error(f"Ошибка в view_week: {e}")
        await callback.answer("Ошибка при формировании отчета.")

@router.callback_query(F.data == "admin_manage_cancel")
async def list_for_cancel(callback: types.CallbackQuery):
    """Вывод списка записей для возможности отмены"""
    try:
        today = datetime.now().date()
        # Получаем все будущие записи
        appointments = await get_appointments_in_range(str(today), str(today + timedelta(days=31)))

        if not appointments:
            await callback.message.edit_text("Нет активных записей для отмены.", reply_markup=back_to_admin_kb())
            return

        await callback.message.edit_text(
            "Выберите запись, которую нужно отменить:",
            reply_markup=cancel_appointment_kb(appointments)
        )
    except Exception as e:
        logging.error(f"Ошибка в list_for_cancel: {e}")

@router.callback_query(F.data.startswith("cancel_id:"))
async def process_cancellation(callback: types.CallbackQuery):
    """Удаление выбранной записи из БД"""
    try:
        appointment_id = int(callback.data.split(":")[1])
        await delete_appointment(appointment_id)
        
        await callback.answer("✅ Запись успешно отменена", show_alert=True)
        # Возвращаемся в главное меню админки
        await callback.message.edit_text("Запись удалена. Что-нибудь еще?", reply_markup=admin_main_kb())
    except Exception as e:
        logging.error(f"Ошибка в process_cancellation: {e}")
        await callback.answer("Произошла ошибка при удалении.")

@router.callback_query(F.data == "admin_days_off")
async def manage_days_off(callback: types.CallbackQuery, state: FSMContext):
    """Просмотр и добавление выходных дней"""
    try:
        days_off = await get_all_days_off()
        text = "🏖 Список установленных выходных:\n"
        
        if not days_off:
            text += "Выходных пока нет."
        else:
            for day in days_off:
                text += f"• {day}\n"

        text += "\nВведите дату в формате ГГГГ-ММ-ДД, чтобы сделать её выходным (например, 2024-12-31):"
        
        await callback.message.edit_text(text, reply_markup=back_to_admin_kb())
        await state.set_state(AdminStates.waiting_for_day_off)
    except Exception as e:
        logging.error(f"Ошибка в manage_days_off: {e}")

@router.message(AdminStates.waiting_for_day_off)
async def process_add_day_off(message: types.Message, state: FSMContext):
    """Обработка текстового ввода даты выходного"""
    if not await check_admin(message):
        return

    try:
        date_str = message.text.strip()
        # Валидация формата даты
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            await message.answer("❌ Неверный формат! Используйте ГГГГ-ММ-ДД (например, 2024-06-15)")
            return

        await add_day_off(date_str)
        await message.answer(f"✅ Дата {date_str} теперь помечена как выходной.")
        await state.clear()
        # Показываем меню снова
        await message.answer("Вернуться в меню:", reply_markup=admin_main_kb())
        
    except Exception as e:
        logging.error(f"Ошибка в process_add_day_off: {e}")
        await message.answer("Ошибка при сохранении выходного.")

@router.callback_query(F.data == "admin_back")
async def back_to_main(callback: types.CallbackQuery, state: FSMContext):
    """Кнопка возврата в корень админки"""
    await state.clear()
    await callback.message.edit_text("Выберите действие:", reply_markup=admin_main_kb())
