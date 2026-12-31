from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy import select

from bot.keyboards import main_menu
from database.db import AsyncSessionLocal, Driver, Car, Payment

router = Router()


@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🚖 <b>ODIL PREMIUM</b>\n\n"
        "Haydovchilar boshqaruv tizimiga xush kelibsiz!\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=main_menu()
    )


@router.message(F.text == "👤 Mening profilim")
async def profile(message: Message):
    async with AsyncSessionLocal() as session:
        driver = await session.scalar(
            select(Driver).where(
                Driver.telegram_id == message.from_user.id
            )
        )

        if driver is None:
            await message.answer("Avval ro‘yxatdan o‘ting.")
            return

        car = await session.scalar(
            select(Car).where(Car.driver_id == driver.id)
        )

        name = driver.full_name
        phone = driver.phone
        active = driver.is_active
        car_info = (
            f"{car.model} — {car.plate_number}"
            if car else "Biriktirilmagan"
        )

    await message.answer(
        "👤 <b>MENING PROFILIM</b>\n\n"
        f"Ism: {name}\n"
        f"Telefon: {phone}\n"
        f"Avtomobil: {car_info}\n"
        f"Holat: {'Faol' if active else 'Tasdiqlash kutilmoqda'}"
    )


@router.message(F.text == "💰 Mening balansim")
async def balance(message: Message):
    async with AsyncSessionLocal() as session:
        driver = await session.scalar(
            select(Driver).where(
                Driver.telegram_id == message.from_user.id
            )
        )

    if driver is None:
        await message.answer("Avval ro‘yxatdan o‘ting.")
        return

    amount = float(driver.balance or 0)

    await message.answer(
        f"💰 Hisobingiz: <b>{amount:,.2f} so‘m</b>\n\n"
        "Musbat balans — park oldidagi qarzingiz.\n"
        "Manfiy balans — ortiqcha to‘lovingiz."
    )


@router.message(F.text == "📊 Ish faoliyatim")
async def activity(message: Message):
    await message.answer(
        "📊 Ish faoliyati hisoboti keyingi bosqichda ulanadi."
    )


@router.message(F.text == "💳 To‘lovlarim")
async def payments(message: Message):
    async with AsyncSessionLocal() as session:
        driver = await session.scalar(
            select(Driver).where(
                Driver.telegram_id == message.from_user.id
            )
        )

        if driver is None:
            await message.answer("Avval ro‘yxatdan o‘ting.")
            return

        result = await session.execute(
            select(Payment)
            .where(Payment.driver_id == driver.id)
            .order_by(Payment.created_at.desc())
            .limit(10)
        )

        rows = result.scalars().all()

    if not rows:
        await message.answer("To‘lovlar tarixi hozircha bo‘sh.")
        return

    lines = ["💳 <b>TO‘LOVLAR TARIXI</b>\n"]

    for row in rows:
        lines.append(
            f"{row.payment_type}: {float(row.amount):,.2f} so‘m\n"
            f"{row.created_at:%d.%m.%Y}\n"
            f"{row.description or ''}\n"
        )

    await message.answer("\n".join(lines))


@router.message(F.text == "📞 Administrator")
async def support(message: Message):
    import os

    username = os.getenv("SUPPORT_USERNAME", "").strip().lstrip("@")

    if username:
        await message.answer(f"📞 Administrator: @{username}")
    else:
        await message.answer(
            "Administrator aloqa ma’lumotlari hali sozlanmagan."
        )
