import asyncio
import os
import random
import logging
from datetime import date

import aiosqlite
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, Update
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.getenv("BOT_TOKEN", "").strip()
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
DB_PATH = os.getenv("DB_PATH", "game.db")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)

logging.basicConfig(level=logging.INFO)
bot = Bot(TOKEN)
dp = Dispatcher()

TITLE = "🎮 Игровой клуб от Мисседа"
WELCOME = (
    f"<b>{TITLE}</b>\n\n"
    "Добро пожаловать! Здесь можно бесплатно играть в мини-игры "
    "и собирать виртуальные очки.\n\n"
    "⚠️ Очки игровые: их нельзя купить, продать, вывести или обменять "
    "на деньги, Telegram Stars, NFT и другие ценные призы."
)

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                points INTEGER NOT NULL DEFAULT 0,
                last_bonus TEXT,
                last_spin TEXT
            )
        """)
        await db.commit()

async def ensure_player(user):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO players(user_id, username) VALUES(?, ?)",
            (user.id, user.username or user.full_name)
        )
        await db.execute(
            "UPDATE players SET username=? WHERE user_id=?",
            (user.username or user.full_name, user.id)
        )
        await db.commit()

def main_keyboard():
    kb = InlineKeyboardBuilder()
    kb.button(text="👤 Профиль", callback_data="profile")
    kb.button(text="🎁 Ежедневный бонус", callback_data="bonus")
    kb.button(text="🎡 Колесо удачи", callback_data="wheel")
    kb.button(text="🎰 Игровой автомат", callback_data="slots")
    kb.button(text="🏆 Рейтинг", callback_data="top")
    kb.adjust(2, 1, 1, 1)
    return kb.as_markup()

async def get_player(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT points, last_bonus, last_spin FROM players WHERE user_id=?",
            (user_id,)
        )
        return await cur.fetchone()

async def add_points(user_id, amount):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE players SET points=points+? WHERE user_id=?",
            (amount, user_id)
        )
        await db.commit()

@dp.message(CommandStart())
async def start(message: Message):
    await ensure_player(message.from_user)
    await message.answer(WELCOME, reply_markup=main_keyboard())

@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "Команды:\n/start — главное меню\n/help — помощь\n"
        "/top — рейтинг\n\nВсе игровые очки виртуальные и не имеют денежной ценности."
    )

@dp.callback_query(F.data == "profile")
async def profile(call: CallbackQuery):
    await ensure_player(call.from_user)
    points, _, _ = await get_player(call.from_user.id)
    await call.message.edit_text(
        f"👤 <b>Твой профиль</b>\n\n"
        f"🆔 ID: <code>{call.from_user.id}</code>\n"
        f"⭐ Виртуальные очки: <b>{points}</b>\n\n"
        "Очки нельзя вывести или обменять на реальные ценности.",
        reply_markup=main_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data == "bonus")
async def bonus(call: CallbackQuery):
    await ensure_player(call.from_user)
    _, last_bonus, _ = await get_player(call.from_user.id)
    today = date.today().isoformat()
    if last_bonus == today:
        msg = "🎁 Ежедневный бонус уже получен. Возвращайся завтра!"
    else:
        reward = random.randint(20, 60)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE players SET points=points+?, last_bonus=? WHERE user_id=?",
                (reward, today, call.from_user.id)
            )
            await db.commit()
        msg = f"🎉 Ты получил <b>{reward}</b> виртуальных очков!"
    await call.message.edit_text(msg, reply_markup=main_keyboard())
    await call.answer()

@dp.callback_query(F.data == "wheel")
async def wheel(call: CallbackQuery):
    await ensure_player(call.from_user)
    _, _, last_spin = await get_player(call.from_user.id)
    today = date.today().isoformat()
    if last_spin == today:
        await call.answer("Бесплатное вращение уже использовано сегодня.", show_alert=True)
        return
    reward = random.choice([10, 15, 20, 25, 30, 40, 50])
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE players SET points=points+?, last_spin=? WHERE user_id=?",
            (reward, today, call.from_user.id)
        )
        await db.commit()
    await call.message.edit_text(
        f"🎡 Колесо остановилось!\n\nТы получил <b>{reward}</b> виртуальных очков.\n"
        "Следующее бесплатное вращение будет завтра.",
        reply_markup=main_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data == "slots")
async def slots(call: CallbackQuery):
    await ensure_player(call.from_user)
    symbols = ["🍒", "🍋", "🍇", "⭐", "🔔", "🍀"]
    result = [random.choice(symbols) for _ in range(3)]
    if result[0] == result[1] == result[2]:
        reward = 40
        text = f"🎉 Три совпадения! +{reward} виртуальных очков."
    elif len(set(result)) == 2:
        reward = 15
        text = f"✨ Есть совпадение! +{reward} виртуальных очков."
    else:
        reward = 5
        text = f"🙂 За игру начислено +{reward} виртуальных очков."
    await add_points(call.from_user.id, reward)
    await call.message.edit_text(
        f"🎰 <b>Игровой автомат</b>\n\n"
        f"{'  '.join(result)}\n\n{text}\n"
        "Игра бесплатная: очки не списываются и не имеют денежной ценности.",
        reply_markup=main_keyboard()
    )
    await call.answer()

async def leaderboard():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT username, points FROM players ORDER BY points DESC LIMIT 10"
        )
        return await cur.fetchall()

@dp.callback_query(F.data == "top")
async def top_callback(call: CallbackQuery):
    rows = await leaderboard()
    if not rows:
        text = "Пока рейтинг пуст."
    else:
        lines = [f"{i}. {name or 'Игрок'} — {points} очков"
                 for i, (name, points) in enumerate(rows, 1)]
        text = "🏆 <b>Топ игроков</b>\n\n" + "\n".join(lines)
    await call.message.edit_text(text, reply_markup=main_keyboard())
    await call.answer()

@dp.message(Command("top"))
async def top_command(message: Message):
    rows = await leaderboard()
    if not rows:
        await message.answer("Пока рейтинг пуст.")
        return
    lines = [f"{i}. {name or 'Игрок'} — {points} очков"
             for i, (name, points) in enumerate(rows, 1)]
    await message.answer("🏆 <b>Топ игроков</b>\n\n" + "\n".join(lines))

@dp.message(Command("stats"))
async def stats(message: Message):
    if not ADMIN_ID or message.from_user.id != ADMIN_ID:
        await message.answer("Эта команда доступна только администратору.")
        return
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*), COALESCE(SUM(points),0) FROM players")
        count, total = await cur.fetchone()
    await message.answer(f"📊 Игроков: {count}\nВсего виртуальных очков: {total}")

async def health(_request):
    return web.json_response({"status": "ok", "bot": "Missed Game Club"})

async def telegram_webhook(request):
    if request.match_info["secret"] != WEBHOOK_SECRET:
        raise web.HTTPNotFound()
    try:
        data = await request.json()
        update = Update.model_validate(data, context={"bot": bot})
        await dp.feed_update(bot, update)
    except Exception:
        logging.exception("Ошибка обработки Telegram update")
    return web.Response(text="ok")

async def on_startup(_app):
    if not TOKEN:
        raise RuntimeError("Добавь BOT_TOKEN в Render Environment.")
    if not PUBLIC_URL or not WEBHOOK_SECRET:
        raise RuntimeError("Добавь RENDER_EXTERNAL_URL и WEBHOOK_SECRET.")
    await init_db()
    await bot.set_webhook(
        url=f"{PUBLIC_URL}/webhook/{WEBHOOK_SECRET}",
        drop_pending_updates=True
    )
    logging.info("Webhook установлен: %s", PUBLIC_URL)

async def on_cleanup(_app):
    await bot.delete_webhook()
    await bot.session.close()

def create_app():
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_post("/webhook/{secret}", telegram_webhook)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app

if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    web.run_app(create_app(), host="0.0.0.0", port=port)
