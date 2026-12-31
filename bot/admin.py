import os
from decimal import Decimal, InvalidOperation

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy import func, select

from database.db import AsyncSessionLocal, Driver, Car, Payment

router = Router()


def get_admin_ids():
    raw = os.getenv("ADMIN_IDS", "")

    return {
        int(value.strip())
        for value in raw.split(",")
        if value.strip().isdigit()
    }


def is_admin(message):
    return (
        message.from_user is not None
        and message.from_user.id in get_admin_ids()
    )


@router.message(Command("admin"))
async def admin(message: Message):
    if not is_admin(message):
        await message.answer("⛔ Ruxsat yo‘q.")
        return

    await message.answer(
        "👑 <b>ODIL PREMIUM ADMIN PANEL</b>\n\n"
        "/drivers — Haydovchilar\n"
        "/cars — Avtomobillar\n"
        "/approve ID — Haydovchini tasdiqlash\n"
        "/reject ID — Haydovchini bloklash\n"
        "/setbalance ID SUMMA — Balansni belgilash\n"
        "/addcharge ID SUMMA IZOH — Qarzdorlik qo‘shish\n"
        "/addpayment ID SUMMA IZOH — To‘lov qabul qilish\n"
        "/finance — Moliyaviy hisobot\n"
        "/report — Umumiy hisobot"
    )


@router.message(Command("drivers"))
async def drivers(message: Message):
    if not is_admin(message):
        return

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Driver).order_by(Driver.id.desc()).limit(50)
        )
        rows = result.scalars().all()

    if not rows:
        await message.answer("Haydovchilar mavjud emas.")
        return

    lines = ["👥 <b>HAYDOVCHILAR</b>\n"]

    for d in rows:
        lines.append(
            f"ID: {d.id}\n"
            f"Ism: {d.full_name}\n"
            f"Telefon: {d.phone}\n"
            f"Balans: {float(d.balance):,.2f} so‘m\n"
            f"Holat: {'Faol' if d.is_active else 'Kutilmoqda'}\n"
        )

    await message.answer("\n".join(lines))


@router.message(Command("cars"))
async def cars(message: Message):
    if not is_admin(message):
        return

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Car).order_by(Car.id.desc()).limit(50)
        )
        rows = result.scalars().all()

    if not rows:
        await message.answer("Avtomobillar mavjud emas.")
        return

    lines = ["🚘 <b>AVTOMOBILLAR</b>\n"]

    for car in rows:
        lines.append(
            f"ID: {car.id}\n"
            f"Model: {car.model}\n"
            f"Raqam: {car.plate_number}\n"
            f"Haydovchi ID: {car.driver_id or '-'}\n"
        )

    await message.answer("\n".join(lines))


@router.message(Command("approve"))
async def approve(message: Message, command: CommandObject):
    if not is_admin(message):
        return

    if not command.args or not command.args.isdigit():
        await message.answer("Foydalanish: /approve 1")
        return

    driver_id = int(command.args)

    async with AsyncSessionLocal() as session:
        driver = await session.get(Driver, driver_id)

        if driver is None:
            await message.answer("Haydovchi topilmadi.")
            return

        driver.is_active = True
        telegram_id = driver.telegram_id
        await session.commit()

    await message.answer("✅ Haydovchi faollashtirildi.")

    try:
        await message.bot.send_message(
            telegram_id,
            "🎉 ODIL PREMIUM profilingiz tasdiqlandi!"
        )
    except Exception:
        pass


@router.message(Command("reject"))
async def reject(message: Message, command: CommandObject):
    if not is_admin(message):
        return

    if not command.args or not command.args.isdigit():
        await message.answer("Foydalanish: /reject 1")
        return

    driver_id = int(command.args)

    async with AsyncSessionLocal() as session:
        driver = await session.get(Driver, driver_id)

        if driver is None:
            await message.answer("Haydovchi topilmadi.")
            return

        driver.is_active = False
        telegram_id = driver.telegram_id
        await session.commit()

    await message.answer("⛔ Haydovchi faolsizlantirildi.")

    try:
        await message.bot.send_message(
            telegram_id,
            "Profilingiz faolsizlantirildi. Administrator bilan bog‘laning."
        )
    except Exception:
        pass


@router.message(Command("setbalance"))
async def set_balance(message: Message, command: CommandObject):
    if not is_admin(message):
        return

    parts = (command.args or "").split()

    if len(parts) != 2 or not parts[0].isdigit():
        await message.answer("Foydalanish: /setbalance 1 150000")
        return

    try:
        amount = Decimal(parts[1].replace(",", ""))
    except InvalidOperation:
        await message.answer("Summani raqamda kiriting.")
        return

    async with AsyncSessionLocal() as session:
        driver = await session.get(Driver, int(parts[0]))

        if driver is None:
            await message.answer("Haydovchi topilmadi.")
            return

        driver.balance = amount
        await session.commit()

    await message.answer(
        f"✅ Yangi balans: {amount:,.2f} so‘m"
    )


@router.message(Command("addcharge"))
async def add_charge(message: Message, command: CommandObject):
    if not is_admin(message):
        return

    parts = (command.args or "").split(maxsplit=2)

    if len(parts) < 2 or not parts[0].isdigit():
        await message.answer(
            "Foydalanish: /addcharge 1 50000 Kunlik ijara"
        )
        return

    try:
        amount = Decimal(parts[1].replace(",", ""))
    except InvalidOperation:
        await message.answer("Summani raqamda kiriting.")
        return

    if amount <= 0:
        await message.answer("Summa noldan katta bo‘lishi kerak.")
        return

    async with AsyncSessionLocal() as session:
        driver = await session.get(Driver, int(parts[0]))

        if driver is None:
            await message.answer("Haydovchi topilmadi.")
            return

        driver.balance = (driver.balance or Decimal("0")) + amount

        session.add(
            Payment(
                driver_id=driver.id,
                amount=amount,
                payment_type="Qarzdorlik",
                description=parts[2] if len(parts) > 2 else "Hisoblandi"
            )
        )

        await session.commit()

    await message.answer(
        f"✅ {amount:,.2f} so‘m qarzdorlik qo‘shildi."
    )


@router.message(Command("addpayment"))
async def add_payment(message: Message, command: CommandObject):
    if not is_admin(message):
        return

    parts = (command.args or "").split(maxsplit=2)

    if len(parts) < 2 or not parts[0].isdigit():
        await message.answer(
            "Foydalanish: /addpayment 1 50000 Naqd to‘lov"
        )
        return

    try:
        amount = Decimal(parts[1].replace(",", ""))
    except InvalidOperation:
        await message.answer("Summani raqamda kiriting.")
        return

    if amount <= 0:
        await message.answer("To‘lov noldan katta bo‘lishi kerak.")
        return

    async with AsyncSessionLocal() as session:
        driver = await session.get(Driver, int(parts[0]))

        if driver is None:
            await message.answer("Haydovchi topilmadi.")
            return

        driver.balance = (driver.balance or Decimal("0")) - amount

        session.add(
            Payment(
                driver_id=driver.id,
                amount=amount,
                payment_type="To‘lov",
                description=parts[2] if len(parts) > 2 else "Naqd to‘lov"
            )
        )

        await session.commit()

        new_balance = driver.balance

    await message.answer(
        f"✅ To‘lov qabul qilindi: {amount:,.2f} so‘m\n"
        f"Qolgan balans: {new_balance:,.2f} so‘m"
    )


@router.message(Command("finance"))
async def finance(message: Message):
    if not is_admin(message):
        return

    async with AsyncSessionLocal() as session:
        drivers_count = await session.scalar(
            select(func.count(Driver.id))
        ) or 0

        cars_count = await session.scalar(
            select(func.count(Car.id))
        ) or 0

        balance_sum = await session.scalar(
            select(func.coalesce(func.sum(Driver.balance), 0))
        ) or 0

        payments_sum = await session.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0))
        ) or 0

    await message.answer(
        "💰 <b>MOLIYAVIY HISOBOT</b>\n\n"
        f"Haydovchilar: {drivers_count}\n"
        f"Avtomobillar: {cars_count}\n"
        f"Haydovchilar qarzlari sof jami: {float(balance_sum):,.2f} so‘m\n"
        f"Qayd qilingan operatsiyalar: {float(payments_sum):,.2f} so‘m"
    )


@router.message(Command("report"))
async def report(message: Message):
    if not is_admin(message):
        return

    async with AsyncSessionLocal() as session:
        total = await session.scalar(
            select(func.count(Driver.id))
        ) or 0

        active = await session.scalar(
            select(func.count(Driver.id)).where(
                Driver.is_active.is_(True)
            )
        ) or 0

        cars_count = await session.scalar(
            select(func.count(Car.id))
        ) or 0

    await message.answer(
        "📊 <b>ODIL PREMIUM HISOBOTI</b>\n\n"
        f"Jami haydovchilar: {total}\n"
        f"Faol haydovchilar: {active}\n"
        f"Jami avtomobillar: {cars_count}"
    )
