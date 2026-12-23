import asyncio
import io
import logging
import urllib.parse
from PIL import Image
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from google import genai

TELEGRAM_TOKEN = "9131606631:AAEsxTiFOpfaOcLchQIHaFn-Ta_qNvBtAp8"
GEMINI_API_KEY = "AQ.Ab8RN6LE9ytsCfiXqGfjXJGDxsA_8Vg7yHWzqpC_iT9Ff2vloA"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
client = genai.Client(api_key=GEMINI_API_KEY)

@dp.message(CommandStart())
async def cmd_start(message: Message):
await message.answer(
"👋 <b>Syndicate.Store Search Bot готов к работе!</b>\n\n"
"Отправь мне <b>фото вещи</b> и в подписи укажи:\n"
"1. <b>Оригинал</b> или <b>реплика 1:1</b>\n"
"2. <b>Лимит цены в юанях</b> (например: <i>реплика 1:1, до 850 юаней</i>)\n\n"
"Я определю модель, подберу запросы только под проверенных селлеров с большими продажами и дам ссылки.",
parse_mode="HTML"
)

@dp.message(F.photo)
async def handle_photo(message: Message):
wait_msg = await message.answer("🔍 Анализирую вещь и подбираю проверенных поставщиков...")
user_note = message.caption or "Топовая реплика 1:1, без жёсткого лимита цены"

photo = message.photo[-1]
file_info = await bot.get_file(photo.file_id)
photo_bytes = await bot.download_file(file_info.file_path)
img = Image.open(io.BytesIO(photo_bytes.read()))

prompt = f"""
Ты профессиональный байер и сорсер для магазина Syndicate.Store (Bape, Amiri, Stone Island, Corteiz и др.).
Запрос владельца (тип вещи и бюджет в юанях CNY): {user_note}.

Изучи фото и верни ответ СТРОГО по пунктам без лишней воды:
МОДЕЛЬ: [Точный бренд, название модели, цвет, коллекция]
ВЕРДИКТ ПО БЮДЖЕТУ: [Хватит ли указанного бюджета в юанях для оригинала или 1:1 реплики; реальный диапазон цен в CNY]
CN_ПОИСК: [Поисковый запрос на китайском. Если нужен ОРИГИНАЛ — добавь: 正品 专柜 现货 95分. Если РЕПЛИКА 1:1 — добавь: 正确版本 顶版 1:1 纯原]
JP_ПОИСК: [Поисковый запрос на японском для Mercari + 美品 или 正規品]
ОТБОР СЕЛЛЕРОВ: [Конкретные критерии, как отфильтровать лучших поставщиков на Pinduoduo/1688/Xianyu/95 именно по этой вещи: минимальное кол-во продаж, рейтинг магазина в коронах/бриллиантах, процент повторных покупок и на что смотреть на фото отзывов]
"""

try:
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[img, prompt]
    )
    text = response.text

    cn_query = ""
    jp_query = ""
    for line in text.splitlines():
        if line.startswith("CN_ПОИСК:"):
            cn_query = line.replace("CN_ПОИСК:", "").strip()
        elif line.startswith("JP_ПОИСК:"):
            jp_query = line.replace("JP_ПОИСК:", "").strip()

    q_cn = urllib.parse.quote(cn_query)
    q_jp = urllib.parse.quote(jp_query)

    reply = (
        f"📦 <b>Разбор для Syndicate.Store</b>\n\n"
        f"{text}\n\n"
        f"📋 <b>Скопируй для Pinduoduo / 1688 / Xianyu / 95:</b>\n"
        f"<code>{cn_query}</code>\n\n"
        f"🇯🇵 <b>Для Mercari Japan:</b>\n"
        f"<code>{jp_query}</code>\n\n"
        f"🔗 <b>Поиск проверенных лотов:</b>\n"
        f"• <a href='https://taobao.com{q_cn}&sort=sale-desc'>Taobao (по продажам)</a> | "
        f"<a href='https://goofish.com{q_cn}'>Xianyu (Рыбка)</a>\n"
        f"• <a href='https://mercari.com{q_jp}'>Mercari Japan</a> | "
        f"<a href='https://google.com{q_cn}+site:dewu.com+OR+site:95fen.com'>Poizon / 95</a>"
    )
    await wait_msg.edit_text(reply, parse_mode="HTML", disable_web_page_preview=True)
except Exception as e:
    await wait_msg.edit_text(f"❌ Ошибка при обработке: {e}")
async def main():
await dp.start_polling(bot)

asyncio.run(main())
