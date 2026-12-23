import asyncio
import io
import logging
from PIL import Image
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from google import genai
from duckduckgo_search import DDGS

TELEGRAM_TOKEN = "9131606631:AAEsxTiFOpfaOcLchQIHaFn-Ta_qNvBtAp8"
GEMINI_API_KEY = "AQ.Ab8RN6LE9ytsCfiXqGfjXJGDxsA_8Vg7yHWzqpC_iT9Ff2vloA"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
client = genai.Client(api_key=GEMINI_API_KEY)

def search_marketplaces(query_cn: str, query_jp: str) -> str:
sites = {
"Taobao": f"{query_cn} site:taobao.com",
"Xianyu (Рыбка)": f"{query_cn} site:goofish.com",
"Poizon (Dewu)": f"{query_cn} site:dewu.com OR site:poizon.com",
"95 (95分)": f"{query_cn} site:95fen.com",
"Mercari Japan": f"{query_jp} site:https://mercari.com",
}
found_links = []
with DDGS() as ddgs:
for name, q in sites.items():
try:
results = list(ddgs.text(q, max_results=2))
for r in results:
found_links.append(f"• <b>{name}</b>: <a href='{r['href']}'>{r['title'][:45]}...</a>")
except Exception:
continue
return "\n".join(found_links) if found_links else "Прямых веб-ссылок не найдено — используй иероглифы ниже для поиска внутри приложений."

@dp.message(CommandStart())
async def cmd_start(message: Message):
await message.answer(
"👋 <b>SOPRANO.STORE Search Bot готов к работе!</b>\n\n"
"Отправь мне <b>фото вещи</b> (можешь добавить подпись: <i>нужно 1:1 качество, бюджет до 300 юаней</i>).\n"
"Я определю модель, дам теги лучшего качества для <b>Pinduoduo, 1688, Xianyu и 95</b> и найду ссылки.",
parse_mode="HTML"
)

@dp.message(F.photo)
async def handle_photo(message: Message):
wait_msg = await message.answer("🔍 Анализирую вещь и проверяю площадки...")
user_note = message.caption or "Максимальное качество 1:1"

photo = message.photo[-1]
file_info = await bot.get_file(photo.file_id)
photo_bytes = await bot.download_file(file_info.file_path)
img = Image.open(io.BytesIO(photo_bytes.read()))

prompt = f"""
Ты байер люксового стритвира (Bape, Amiri, Stone Island, Corteiz и др.).
Пожелание покупателя: {user_note}.
Изучи фото и верни ответ СТРОГО в таком формате без лишних вступлений:
МОДЕЛЬ: [Точный бренд, название модели, цвет, коллекция]
ЦЕНА: [Ориентир цены в юанях CNY за топовую реплику 1:1 и оригинал]
CN_ПОИСК: [Только поисковый запрос на китайском + теги лучшего качества: 正确版本 顶版 1:1 纯原]
JP_ПОИСК: [Только поисковый запрос на японском для Mercari + 美品]
СОВЕТ: [1 короткое предложение, на что смотреть на бирках или материале при выкупе]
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

    links_block = await asyncio.to_thread(search_marketplaces, cn_query, jp_query)

    reply = (
        f"📦 <b>Результат разбора SOPRANO.STORE</b>\n\n"
        f"{text}\n\n"
        f"📋 <b>Скопируй для Pinduoduo / 1688 / Xianyu / 95:</b>\n"
        f"<code>{cn_query}</code>\n\n"
        f"🇯🇵 <b>Для Mercari Japan:</b>\n"
        f"<code>{jp_query}</code>\n\n"
        f"🔗 <b>Найденные лоты в сети:</b>\n{links_block}"
    )
    await wait_msg.edit_text(reply, parse_mode="HTML", disable_web_page_preview=True)
except Exception as e:
    await wait_msg.edit_text(f"❌ Ошибка при обработке: {e}")
async def main():
await dp.start_polling(bot)
asyncio.run(main())
