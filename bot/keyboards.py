from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu():
    keyboard = [
        [KeyboardButton(text="📝 Ro‘yxatdan o‘tish")],
        [
            KeyboardButton(text="👤 Mening profilim"),
            KeyboardButton(text="💰 Mening balansim"),
        ],
        [
            KeyboardButton(text="📊 Ish faoliyatim"),
            KeyboardButton(text="💳 To‘lovlarim"),
        ],
        [KeyboardButton(text="📞 Administrator")],
    ]

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Bo‘limni tanlang..."
    )
