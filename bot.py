import telebot
from openai import OpenAI
import textwrap
import time
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

# --- ЗАГЛУШКА ДЛЯ RENDER (чтобы не было ошибки с портом) ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'Bot is running')

def run_health_server():
    port = int(os.environ.get('PORT', 10000))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    server.serve_forever()

threading.Thread(target=run_health_server, daemon=True).start()
# ---------------------------------------------------------

# --- ТОКЕНЫ БЕРУТСЯ ИЗ НАСТРОЕК СЕРВЕРА ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_KEY")

if not BOT_TOKEN or not DEEPSEEK_KEY:
    print("ОШИБКА: Не заданы переменные окружения BOT_TOKEN или DEEPSEEK_KEY!")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN)
client = OpenAI(base_url="https://api.deepseek.com", api_key=DEEPSEEK_KEY)

# Память для всех команд: {chat_id: {"history": [...], "mode": "reels"}}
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
    bot.reply_to(message, "Привет! Я твой AI-контент ассистент.\n\nКоманды:\n/post <тема>\n/plan <ниша>\n/search <запрос>\n/reels <тема>\n\nПосле любой команды ты можешь просто писать мне сообщения (например: 'добавь больше динамики' или 'сделай короче'), и я буду продолжать мысль!")

@bot.message_handler(commands=['post'])
def post_message(message):
    topic = message.text.replace('/post', '').strip()
    if not topic:
        bot.reply_to(message, "Пожалуйста, укажи тему. Например: /post лайфхаки для продуктивности")
        return

    bot.reply_to(message, "⏳ Генерирую пост...")
    chat_id = message.chat.id
    
    user_memory[chat_id] = {
        "mode": "post",
        "history": [
            {"role": "system", "content": "Ты опытный SMM-специалист. Пиши цепляющие посты. Структура: Хук, Тело, CTA. Используй эмодзи. Если пользователь просит что-то поменять, перепиши текст с учетом его пожеланий."},
            {"role": "user", "content": f"Напиши пост на тему: {topic}"}
        ]
    }
    
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=user_memory[chat_id]["history"]
        )
        answer = response.choices[0].message.content
        send_long_message(chat_id, answer)
        user_memory[chat_id]["history"].append({"role": "assistant", "content": answer})
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['plan'])
def plan_message(message):
    niche = message.text.replace('/plan', '').strip()
    if not niche:
        bot.reply_to(message, "Пожалуйста, укажи нишу. Например: /plan онлайн-школа")
        return

    bot.reply_to(message, "⏳ Составляю план...")
    chat_id = message.chat.id
    
    user_memory[chat_id] = {
        "mode": "plan",
        "history": [
            {"role": "system", "content": "Ты SMM-стратег. Составь контент-план на 7 дней (Рубрика, Формат, Хук, Суть). Используй эмодзи. Если пользователь просит что-то поменять, перепиши план с учетом его пожеланий."},
            {"role": "user", "content": f"Контент-план для: {niche}"}
        ]
    }
    
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=user_memory[chat_id]["history"]
        )
        answer = response.choices[0].message.content
        send_long_message(chat_id, answer)
        user_memory[chat_id]["history"].append({"role": "assistant", "content": answer})
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['search'])
def search_message(message):
    query = message.text.replace('/search', '').strip()
    if not query:
        bot.reply_to(message, "Пожалуйста, напиши, что искать. Например: /search тренды SMM")
        return

    bot.reply_to(message, "🔎 Ищу...")
    chat_id = message.chat.id
    
    user_memory[chat_id] = {
        "mode": "search",
        "history": [
            {"role": "system", "content": "Ты профессиональный исследователь и аналитик. Твоя задача — дать исчерпывающий, структурированный ответ. Разбивай текст на логические блоки, используй списки и ключевые тезисы. Если пользователь задает уточняющие вопросы, продолжай диалог, опираясь на предыдущий ответ."},
            {"role": "user", "content": f"Найди информацию: {query}"}
        ]
    }
    
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=user_memory[chat_id]["history"]
        )
        answer = response.choices[0].message.content
        send_long_message(chat_id, answer)
        user_memory[chat_id]["history"].append({"role": "assistant", "content": answer})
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
    
    user_memory[chat_id] = {
        "mode": "reels",
        "history": [
            {"role": "system", "content": "Ты профессиональный сценарист Reels (no-face видео). Разбей сценарий на 3-5 сцен. Для каждой: 1. Визуал (AI-картинки). 2. Текст озвучки. 3. Субтитры. Добавь хук и CTA. Если пользователь просит что-то поменять, перепиши сценарий с учетом его пожеланий, сохраняя структуру."},
            {"role": "user", "content": f"Напиши сценарий Reels на тему: {topic}"}
        ]
    }
    
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=user_memory[chat_id]["history"]
        )
        answer = response.choices[0].message.content
        send_long_message(chat_id, answer)
        user_memory[chat_id]["history"].append({"role": "assistant", "content": answer})
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

# --- ОБРАБОТЧИК ОБЫЧНЫХ СООБЩЕНИЙ (ДЛЯ ПРОДОЛЖЕНИЯ ДИАЛОГА) ---
@bot.message_handler(func=lambda message: True)
def continue_dialog(message):
    chat_id = message.chat.id
    
    # Проверяем, есть ли история для этого чата
    if chat_id in user_memory and user_memory[chat_id]["history"]:
        mode = user_memory[chat_id]["mode"]
        bot.reply_to(message, f"✍️ Дорабатываю {mode} с учетом твоих правок...")
        
        # Добавляем сообщение пользователя в историю
        user_memory[chat_id]["history"].append({"role": "user", "content": message.text})
        
        try:
            # Отправляем всю историю (включая новый запрос) в DeepSeek
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=user_memory[chat_id]["history"]
            )
            answer = response.choices[0].message.content
            send_long_message(chat_id, answer)
            
            # Сохраняем новый ответ бота в память
            user_memory[chat_id]["history"].append({"role": "assistant", "content": answer})
            
        except Exception as e:
            bot.reply_to(message, f"Ошибка: {e}")
    else:
        # Если истории нет, подсказываем пользователю
        bot.reply_to(message, "Я не понял команду. Используй /start, чтобы увидеть доступные команды. Или сначала вызови /reels, /post, /plan или /search с темой, чтобы мы начали диалог.")

# --- ЗАЩИТА ОТ ПАДЕНИЙ ---
print("Бот запущен и слушает сообщения...")
while True:
    try:
        bot.polling(none_stop=True, timeout=60)
    except Exception as e:
        print(f"Ошибка сети: {e}. Перезапуск через 5 секунд...")
        time.sleep(5)
