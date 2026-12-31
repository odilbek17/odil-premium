from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from sqlalchemy import select

from database.db import AsyncSessionLocal, Driver, Car

router = Router()


class Registration(StatesGroup):
    full_name = State()
    phone = State()
    car_model = State()
    car_number = State()


@router.message(F.text == "📝 Ro‘yxatdan o‘tish")
async def start_registration(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Registration.full_name)
    await message.answer("👤 Ism va familiyangizni kiriting:")


@router.message(Registration.full_name)
async def get_name(message: Message, state: FSMContext):
    name = (message.text or "").strip()

    if len(name) < 3:
        await message.answer("Ism va familiyangizni to‘liq kiriting.")
        return

    await state.update_data(full_name=name)
    await state.set_state(Registration.phone)
    await message.answer("📞 Telefon raqamingizni kiriting:")


@router.message(Registration.phone)
async def get_phone(message: Message, state: FSMContext):
    phone = (message.text or "").strip()

    if len(phone) < 7:
        await message.answer("Telefon raqamini to‘g‘ri kiriting.")
        return

    await state.update_data(phone=phone)
    await state.set_state(Registration.car_model)
    await message.answer("🚘 Avtomobil markasi va modelini kiriting:")


@router.message(Registration.car_model)
async def get_model(message: Message, state: FSMContext):
    model = (message.text or "").strip()

    if len(model) < 2:
        await message.answer("Avtomobil modelini to‘g‘ri kiriting.")
        return

    await state.update_data(car_model=model)
    await state.set_state(Registration.car_number)
    await message.answer("🔢 Davlat raqamini kiriting:")


@router.message(Registration.car_number)
async def get_number(message: Message, state: FSMContext):
    plate = (message.text or "").strip().upper()

    if len(plate) < 4:
        await message.answer("Davlat raqamini to‘g‘ri kiriting.")
        return

    data = await state.get_data()
    telegram_id = message.from_user.id

    try:
        async with AsyncSessionLocal() as session:
            driver = await session.scalar(
                select(Driver).where(
                    Driver.telegram_id == telegram_id
                )
            )

            if driver is None:
                driver = Driver(
                    telegram_id=telegram_id,
                    full_name=data["full_name"],
                    phone=data["phone"],
                    is_active=False
                )
                session.add(driver)
                await session.flush()
            else:
                driver.full_name = data["full_name"]
                driver.phone = data["phone"]

            car = await session.scalar(
                select(Car).where(Car.plate_number == plate)
            )

            if car and car.driver_id != driver.id:
                await message.answer(
                    "❌ Bu avtomobil boshqa haydovchiga biriktirilgan."
                )
                return

            if car is None:
                car = Car(
                    model=data["car_model"],
                    plate_number=plate,
                    driver_id=driver.id
                )
                session.add(car)
            else:
                car.model = data["car_model"]

            await session.commit()

        await message.answer(
            "✅ <b>Ro‘yxatdan o‘tish muvaffaqiyatli!</b>\n\n"
            f"Ism: {data['full_name']}\n"
            f"Telefon: {data['phone']}\n"
            f"Mashina: {data['car_model']}\n"
            f"Raqam: {plate}\n\n"
            "⏳ Administrator tasdig‘ini kuting."
        )

    except Exception:
        await message.answer(
            "❌ Xatolik yuz berdi. Administratorga murojaat qiling."
        )
        raise

    finally:
        await state.clear()
