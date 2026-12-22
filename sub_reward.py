import sqlite3

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (CallbackQuery, InlineKeyboardButton,
                           InlineKeyboardMarkup, Message)

CHANNEL = "@your_channel"                      # ваш канал
CHANNEL_URL = "https://t.me/your_channel"
REWARD = 100

router = Router()
db = sqlite3.connect("bot.db")
db.execute("CREATE TABLE IF NOT EXISTS balance (user_id INTEGER PRIMARY KEY, stars INTEGER NOT NULL DEFAULT 0)")
db.execute("CREATE TABLE IF NOT EXISTS rewards (user_id INTEGER, channel TEXT, PRIMARY KEY (user_id, channel))")
db.commit()


@router.message(Command("bonus"))
async def bonus(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Підписатися", url=CHANNEL_URL)],
        [InlineKeyboardButton(text="✅ Перевірити", callback_data="check_sub")],
    ])
    await message.answer(f"Підпишіться на канал і отримайте {REWARD} ⭐", reply_markup=keyboard)


@router.callback_query(F.data == "check_sub")
async def check_sub(call: CallbackQuery, bot: Bot):
    member = await bot.get_chat_member(CHANNEL, call.from_user.id)
    subscribed = member.status in ("member", "administrator", "creator") or (
        member.status == "restricted" and member.is_member
    )
    if not subscribed:
        await call.answer("Ви ще не підписалися на канал", show_alert=True)
        return

    user_id = call.from_user.id
    with db:  # одна транзакція
        first_time = db.execute(
            "INSERT OR IGNORE INTO rewards VALUES (?, ?)", (user_id, CHANNEL)
        ).rowcount == 1
        if first_time:
            db.execute(
                "INSERT INTO balance VALUES (?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET stars = stars + excluded.stars",
                (user_id, REWARD),
            )

    text = f"Вам нараховано {REWARD} ⭐" if first_time else "Ви вже отримали цю нагороду"
    await call.answer(text, show_alert=True)
