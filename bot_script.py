import asyncio
import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from dotenv import load_dotenv
import google.generativeai as genai

# Loading configuration from .env
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Logging settings (to see errors in the console)
logging.basicConfig(level=logging.INFO)

# Configuring Gemini AI
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("models/gemini-3-flash-preview")

# Processing the /start command
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Processing the /start command
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    welcome_text = (
        "Привіт! Я ваш AI-дієтолог.\n\n"
        "Надішліть мені фото своєї страви, і я розрахую її калорійність (КБЖУ).\n"
        "Порада: найкраще працює фото однієї тарілки при доброму освітленні."
    )
    await message.answer(welcome_text, parse_mode="Markdown")

# Photo processing
@dp.message(F.photo)
async def handle_food_photo(message: types.Message):
    # Notify the user that the process has finished
    status_msg = await message.answer("Аналізую страву, зачекайте кілька секунд...")

    try:
        # Get the photo file
        photo = message.photo[-1]  # Take the last (largest) photo
        file_info = await bot.get_file(photo.file_id)
        file_content = await bot.download_file(file_info.file_path)
        
        # Convert the photo to byte format for Gemini
        image_data = file_content.getvalue()
        image_parts = [
            {
                "mime_type": "image/jpeg",
                "data": image_data
            }
        ]
        
        prompt = (
            "Ти — професійний дієтолог. Проаналізуй фото та надай відповідь українською мовою у такому форматі:\n\n"
            " **Назва страви:** [назва]\n\n"
            " **Оцінка розміру порції:**\n\n"
            " **Інгредієнти:**\n"
            "• [продукт 1]\n"
            "• [продукт 2]\n\n"
            " **Харчова цінність (на всю порцію):**\n"
            "• Калорії: [число] ккал\n"
            "• Білки: [число] г\n"
            "• Жири: [число] г\n"
            "• Вуглеводи: [число] г\n\n"
            " **Порада від дієтолога:** \n"
            "[короткий коментар про страву]"
        )
        
       # Response from Gemini
        response = model.generate_content([
            prompt, 
            {"mime_type": "image/jpeg", "data": image_data}
        ])
        
        final_text = response.text 

        try:
            await status_msg.edit_text(final_text, parse_mode="Markdown")
        except Exception as e:
            logging.error(f"Помилка відправки: {e}")
            await status_msg.edit_text("Виникла помилка при відображенні тексту.")

    except Exception as e:
        logging.error(f"Помилка аналізу: {e}")
        await status_msg.edit_text("Не вдалося проаналізувати фото. Спробуйте інше зображення.")    

# Processing plain text (if the user is just typing)
@dp.message(F.text)
async def handle_text(message: types.Message):
    await message.answer("Надішліть саме фото страви, щоб я міг її проаналізувати.")

# Starting the bot
async def main():
    logging.info("Бот запускається...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот зупинений.")