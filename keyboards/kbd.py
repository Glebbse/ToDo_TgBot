from aiogram.types import KeyboardButton, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def reply_kbd(
        *btns: str,
        placeholder: str,
        sizes: tuple
):
    kbd = ReplyKeyboardBuilder()
    for text in btns:
        kbd.add(KeyboardButton(text=text))
    return kbd.adjust(*sizes).as_markup(input_field_placeholder=placeholder, resize_keyboard=True)


def get_callback_kbd(
        *,
        btns: dict[str, str | int],
        sizes: tuple
):
    kbd = InlineKeyboardBuilder()
    for text, data in btns.items():
        kbd.add(InlineKeyboardButton(text=text, callback_data=data))
    return kbd.adjust(*sizes).as_markup()
