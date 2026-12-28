import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN =TOKEN = "9003118560:AAG4TPpJs9l2kZykWYbCYIpaYa3ECt5QafM"
ADMIN_ID = 8534615690

bot = Bot(token=TOKEN)
dp = Dispatcher()

conn = sqlite3.connect("store.db")
cursor = conn.cursor()
cursor.execute("""CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    game TEXT,
    player_id TEXT,
    amount TEXT,
    status TEXT DEFAULT 'pending'
)""")
conn.commit()

GAMES = {
    "pubg": "PUBG Mobile - UC",
    "freefire": "Free Fire - جواهر"
}

@dp.message(Command("start"))
async def start(message: types.Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 PUBG UC", callback_data="game_pubg")],
        [InlineKeyboardButton(text="🔥 Free Fire", callback_data="game_freefire")],
        [InlineKeyboardButton(text="📦 طلباتي", callback_data="my_orders")]
    ])
    await message.answer("مرحباً بك في متجر شحن الألعاب! اختر اللعبة:", reply_markup=kb)

@dp.callback_query(lambda c: c.data.startswith("game_"))
async def choose_game(callback: types.CallbackQuery):
    game = callback.data.split("_")[1]
    await callback.message.answer(
        f"اخترت: {GAMES[game]}\n\nأرسل الآن **معرّف اللاعب (Player ID)** والكمية المطلوبة في رسالة واحدة، مثلاً:\n`12345678 60`"
    )
    await callback.answer()

@dp.message(lambda m: m.text and len(m.text.split()) == 2 and m.text.split()[0].isdigit())
async def receive_order(message: types.Message):
    player_id, amount = message.text.split()
    game = "PUBG"
    cursor.execute(
        "INSERT INTO orders (user_id, username, game, player_id, amount) VALUES (?, ?, ?, ?, ?)",
        (message.from_user.id, message.from_user.username, game, player_id, amount)
    )
    conn.commit()
    order_id = cursor.lastrowid
    await message.answer(
        f"✅ تم استلام طلبك رقم #{order_id}\n"
        f"اللعبة: {game}\n"
        f"المعرّف: {player_id}\n"
        f"الكمية: {amount}\n\n"
        f"💳 يرجى تحويل المبلغ إلى محفظة الشمش كاش:\n`ضع_عنوان_محفظتك`\n"
        f"ثم أرسل صورة الإيصال هنا."
    )
    admin_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ قبول", callback_data=f"accept_{order_id}")],
        [InlineKeyboardButton(text="❌ رفض", callback_data=f"reject_{order_id}")]
    ])
    await bot.send_message(
        ADMIN_ID,
        f"📥 طلب جديد #{order_id}\n"
        f"المستخدم: @{message.from_user.username or message.from_user.id}\n"
        f"اللعبة: {game}\n"
        f"المعرّف: {player_id}\n"
        f"الكمية: {amount}",
        reply_markup=admin_kb
    )

@dp.callback_query(lambda c: c.data.startswith(("accept_", "reject_")))
async def admin_decision(callback: types.CallbackQuery):
    action, order_id = callback.data.split("_")
    status = "accepted" if action == "accept" else "rejected"
    cursor.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    conn.commit()
    await callback.message.edit_text(f"تم تحديث الطلب #{order_id}: {status}")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "my_orders")
async def my_orders(callback: types.CallbackQuery):
    cursor.execute("SELECT id, game, amount, status FROM orders WHERE user_id=?", (callback.from_user.id,))
    rows = cursor.fetchall()
    if not rows:
        await callback.message.answer("لا توجد طلبات بعد.")
    else:
        text = "📦 طلباتك:\n" + "\n".join(
            [f"#{r[0]} - {r[1]} - {r[2]} - {r[3]}" for r in rows]
        )
        await callback.message.answer(text)
    await callback.answer()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
