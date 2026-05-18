import logging
from aiogram import Router, F, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime, timedelta
import os

# Импорт клавиатур и моделей базы данных
from keyboards.inline import (get_services_keyboard, get_dates_keyboard, 
                              get_time_slots_keyboard, get_cancel_keyboard)
from database.models import db_manager

router = Router()

# Определение состояний FSM для процесса записи
class BookingState(StatesGroup):
    waiting_for_service = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_name = State()
    waiting_for_phone = State()

@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    """Обработка команды /start: приветствие и выбор услуги"""
    try:
        await state.clear()
        await message.answer(
            "Привет! Я бот для записи на маникюр. Пожалуйста, выберите услугу:",
            reply_markup=get_services_keyboard()
        )
        await state.set_state(BookingState.waiting_for_service)
    except Exception as e:
        logging.error(f"Ошибка в cmd_start: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")

@router.callback_query(BookingState.waiting_for_service, F.data.startswith("service_"))
async def process_service_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора услуги и переход к выбору даты"""
    try:
        service_name = callback.data.split("_")[1]
        await state.update_data(service=service_name)
        
        # Получаем доступные даты (на ближайшие 14 дней)
        await callback.message.edit_text(
            f"Вы выбрали: {service_name.capitalize()}. Теперь выберите дату:",
            reply_markup=get_dates_keyboard()
        )
        await state.set_state(BookingState.waiting_for_date)
        await callback.answer()
    except Exception as e:
        logging.error(f"Ошибка при выборе услуги: {e}")
        await callback.answer("Ошибка при выборе услуги.")

@router.callback_query(BookingState.waiting_for_date, F.data.startswith("date_"))
async def process_date_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора даты и переход к выбору времени"""
    try:
        selected_date = callback.data.split("_")[1]
        await state.update_data(date=selected_date)
        
        # Получаем занятые слоты из базы данных
        booked_slots = await db_manager.get_booked_slots(selected_date)
        # Получаем список выходных
        is_weekend = await db_manager.is_day_off(selected_date)
        
        if is_weekend:
            await callback.answer("Извините, этот день является выходным.", show_alert=True)
            return

        await callback.message.edit_text(
            f"Вы выбрали дату: {selected_date}. Выберите удобное время:",
            reply_markup=get_time_slots_keyboard(booked_slots)
        )
        await state.set_state(BookingState.waiting_for_time)
        await callback.answer()
    except Exception as e:
        logging.error(f"Ошибка при выборе даты: {e}")
        await callback.answer("Ошибка при выборе даты.")

@router.callback_query(BookingState.waiting_for_time, F.data.startswith("time_"))
async def process_time_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора времени и переход к вводу имени"""
    try:
        selected_time = callback.data.split("_")[1]
        await state.update_data(time=selected_time)
        
        await callback.message.edit_text(
            f"Отлично! Вы выбрали время: {selected_time}. Как мне вас называть?",
            reply_markup=None
        )
        await state.set_state(BookingState.waiting_for_name)
        await callback.answer()
    except Exception as e:
        logging.error(f"Ошибка при выборе времени: {e}")

@router.message(BookingState.waiting_for_name)
async def process_name(message: types.Message, state: FSMContext):
    """Получение имени клиента"""
    await state.update_data(name=message.text)
    await message.answer("Введите ваш номер телефона для связи (например, +79991234567):")
    await state.set_state(BookingState.waiting_for_phone)

@router.message(BookingState.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    """Завершение регистрации: сохранение в БД и уведомление админа"""
    try:
        phone = message.text
        user_data = await state.get_data()
        
        # Сохранение записи в базу данных
        booking_id = await db_manager.add_booking(
            user_id=message.from_user.id,
            name=user_data['name'],
            phone=phone,
            service=user_data['service'],
            date=user_data['date'],
            time=user_data['time']
        )
        
        # Подтверждение пользователю
        confirmation_text = (
            f"✅ Запись подтверждена!\n\n"
            f"👤 Имя: {user_data['name']}\n"
            f"💅 Услуга: {user_data['service']}\n"
            f"📅 Дата: {user_data['date']}\n"
            f"⏰ Время: {user_data['time']}\n"
            f"📞 Телефон: {phone}\n\n"
            f"Мы пришлем напоминание за 24 часа до визита."
        )
        await message.answer(confirmation_text)
        
        # Уведомление администратора
        admin_id = os.getenv("ADMIN_ID")
        if admin_id:
            admin_text = (
                f"🔔 Новая запись!\n\n"
                f"Клиент: {user_data['name']} (@{message.from_user.username or 'N/A'})\n"
                f"Услуга: {user_data['service']}\n"
                f"Дата/Время: {user_data['date']} в {user_data['time']}\n"
                f"Телефон: {phone}"
            )
            await message.bot.send_message(chat_id=admin_id, text=admin_text)
        
        await state.clear()
    except Exception as e:
        logging.error(f"Ошибка при финальном оформлении записи: {e}")
        await message.answer("Произошла ошибка при сохранении записи. Пожалуйста, свяжитесь с мастером напрямую.")