import asyncio
import time
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ChatPermissions
from datetime import timedelta
import db

TOKEN = "8556773360:AAFv-5DzMWbkBZrd6KdTBTlIYyG9orT7R9g"
MAIN_CHAT_ID = -1003745163060
LOG_GROUP_ID = -5127016581  # Твоя группа для логов

bot = Bot(token=TOKEN)
dp = Dispatcher()

MUTE_WORDS = ["лох", "заработок", "подпишись", "t.me/", "http", "деньги", "нах", "работа", "хер"]
LOG_WORDS = ["еду", "в пути", "по пути", "довезу", "дешево"]

user_messages = {}

# Функция для отправки лога в Телеграм-группу
async def send_telegram_log(text):
    try:
        await bot.send_message(LOG_GROUP_ID, f"🔔 <b>ЛОГ:</b>\n{text}", parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка логирования в группу: {e}")

@dp.message(F.chat.id == MAIN_CHAT_ID)
async def protector(message: Message):
    if not message.from_user or message.from_user.is_bot: return
    uid, name = message.from_user.id, message.from_user.full_name
    text = (message.text or message.caption or "").lower()

    if db.is_driver(uid): return

    # 1. АНТИФЛУД
    now = time.time()
    user_messages.setdefault(uid, [])
    user_messages[uid] = [t for t in user_messages[uid] if now - t < 10]
    user_messages[uid].append(now)
    
    if len(user_messages[uid]) > 5:
        await bot.restrict_chat_member(MAIN_CHAT_ID, uid, permissions=ChatPermissions(can_send_messages=False), until_date=timedelta(hours=1))
        log_msg = f"👤 {name} ({uid})\n🚫 <b>МУТ:</b> Флуд\n⏳ Срок: 1 час"
        db.add_log(uid, name, "МУТ (1ч)", "Флуд")
        await send_telegram_log(log_msg)
        return await message.delete()

    # 2. МУТ-СЛОВА
    if any(word in text for word in MUTE_WORDS):
        await bot.restrict_chat_member(MAIN_CHAT_ID, uid, permissions=ChatPermissions(can_send_messages=False), until_date=timedelta(hours=1))
        log_msg = f"👤 {name} ({uid})\n🚫 <b>МУТ:</b> Запрещенка\n📝 Текст: {text[:50]}"
        db.add_log(uid, name, "МУТ (1ч)", f"Слово: {text[:20]}")
        await send_telegram_log(log_msg)
        return await message.delete()

    # 3. ЛОГ-СЛОВА (Еду/В пути)
    if any(word in text for word in LOG_WORDS):
        db.add_log(uid, name, "ИНФО", f"Писал: {text}")
        await send_telegram_log(f"🚕 <b>Статус:</b> {name} пишет: <i>{text}</i>")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())