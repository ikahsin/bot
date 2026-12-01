import telebot
from openai import OpenAI
import textwrap
import time
import os

# --- ТОКЕНЫ БЕРУТСЯ ИЗ НАСТРОЕК СЕРВЕРА (Environment Variables) ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_KEY")

# Проверка, что токены вообще есть (чтобы бот не упал молча)
if not BOT_TOKEN or not DEEPSEEK_KEY:
    print("ОШИБКА: Не заданы переменные окружения BOT_TOKEN или DEEPSEEK_KEY!")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN)
client = OpenAI(base_url="https://api.deepseek.com", api_key=DEEPSEEK_KEY)

# Память для диалога
user_memory = {}

# --- ФУНКЦИЯ ДЛЯ ОТПРАВКИ ДЛИННЫХ СООБЩЕНИЙ ---
def send_long_message(chat_id, text):
    max_length = 4000
    if len(text) <= max_length:
        bot.send_message(chat_id, text)
    else:
        chunks = textwrap.wrap(text, width=max_length, break_long_words=False, replace_whitespace=False)
        for chunk in chunks:
            bot.send_message(chat_id, chunk)

@bot.message_handler(commands=['start'])
def start_message(message):
    bot.reply_to(message, "Привет! Я твой AI-контент ассистент.\n\nКоманды:\n/post <тема>\n/plan <ниша>\n/search <запрос>\n/reels <тема>\n\nПосле команды /reels ты можешь просто писать мне сообщения (например: 'добавь больше динамики'), и я буду продолжать мысль!")

@bot.message_handler(commands=['post'])
def post_message(message):
    topic = message.text.replace('/post', '').strip()
    if not topic:
        bot.reply_to(message, "Пожалуйста, укажи тему. Например: /post лайфхаки для продуктивности")
        return

    bot.reply_to(message, "⏳ Генерирую пост...")
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "Ты опытный SMM-специалист. Пиши цепляющие посты. Структура: Хук, Тело, CTA. Используй эмодзи."},
                {"role": "user", "content": f"Напиши пост на тему: {topic}"}
            ]
        )
        send_long_message(message.chat.id, response.choices[0].message.content)
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['plan'])
def plan_message(message):
    niche = message.text.replace('/plan', '').strip()
    if not niche:
        bot.reply_to(message, "Пожалуйста, укажи нишу. Например: /plan онлайн-школа")
        return

    bot.reply_to(message, "⏳ Составляю план...")
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "Ты SMM-стратег. Составь контент-план на 7 дней (Рубрика, Формат, Хук, Суть). Используй эмодзи."},
                {"role": "user", "content": f"Контент-план для: {niche}"}
            ]
        )
        send_long_message(message.chat.id, response.choices[0].message.content)
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['search'])
def search_message(message):
    query = message.text.replace('/search', '').strip()
    if not query:
        bot.reply_to(message, "Пожалуйста, напиши, что искать. Например: /search тренды SMM")
        return

    bot.reply_to(message, "🔎 Ищу...")
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "Ты аналитик. Дай структурированный ответ."},
                {"role": "user", "content": f"Найди информацию: {query}"}
            ]
        )
        send_long_message(message.chat.id, response.choices[0].message.content)
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['reels'])
def reels_message(message):
    topic = message.text.replace('/reels', '').strip()
    if not topic:
        bot.reply_to(message, "Пожалуйста, укажи тему. Например: /reels 3 лайфхака")
        return

    bot.reply_to(message, "🎬 Придумываю сценарий Reels...")
    
    chat_id = message.chat.id
    user_memory[chat_id] = [
        {"role": "system", "content": "Ты профессиональный сценарист Reels (no-face видео). Разбей сценарий на 3-5 сцен. Для каждой: 1. Визуал (AI-картинки). 2. Текст озвучки. 3. Субтитры. Добавь хук и CTA. Если пользователь просит что-то поменять, перепиши сценарий с учетом его пожеланий, сохраняя структуру."},
        {"role": "user", "content": f"Напиши сценарий Reels на тему: {topic}"}
    ]

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=user_memory[chat_id]
        )
        answer = response.choices[0].message.content
        send_long_message(chat_id, answer)
        user_memory[chat_id].append({"role": "assistant", "content": answer})
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(func=lambda message: True)
def continue_dialog(message):
    chat_id = message.chat.id
    if chat_id in user_memory:
        bot.reply_to(message, "✍️ Дорабатываю сценарий...")
        user_memory[chat_id].append({"role": "user", "content": message.text})
        try:
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=user_memory[chat_id]
            )
            answer = response.choices[0].message.content
            send_long_message(chat_id, answer)
            user_memory[chat_id].append({"role": "assistant", "content": answer})
        except Exception as e:
            bot.reply_to(message, f"Ошибка: {e}")
    else:
        bot.reply_to(message, "Я не понял команду. Используй /start, чтобы увидеть доступные команды. Или сначала вызови /reels <тема>, чтобы мы начали сценарий.")

# --- ЗАЩИТА ОТ ПАДЕНИЙ ---
print("Бот запущен и слушает сообщения...")
while True:
    try:
        bot.polling(none_stop=True, timeout=60)
    except Exception as e:
        print(f"Ошибка сети: {e}. Перезапуск через 5 секунд...")
        time.sleep(5)