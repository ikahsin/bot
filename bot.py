import telebot
from telebot.types import BotCommand
from openai import OpenAI
import textwrap
import time
import os
import threading
import requests
from http.server import HTTPServer, BaseHTTPRequestHandler

# --- ЗАГЛУШКА ДЛЯ RENDER ---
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

# --- ТОКЕНЫ ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_KEY")

# --- ВАШ TELEGRAM ID (вставьте цифры, которые получили от @userinfobot) ---
ADMIN_ID = 123456789  # ЗАМЕНИТЕ НА ВАШ ID!

if not BOT_TOKEN or not DEEPSEEK_KEY:
    print("ОШИБКА: Не заданы переменные окружения!")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN)
client = OpenAI(base_url="https://api.deepseek.com", api_key=DEEPSEEK_KEY)

user_memory = {}

def set_bot_commands():
    commands = [
        BotCommand('start', 'Запустить бота и показать меню'),
        BotCommand('post', 'Написать пост для соцсетей'),
        BotCommand('plan', 'Составить контент-план на неделю'),
        BotCommand('search', 'Найти информацию по запросу'),
        BotCommand('reels', 'Придумать сценарий для Reels'),
        BotCommand('balance', 'Проверить баланс DeepSeek (только для админа)')
    ]
    bot.set_my_commands(commands)

set_bot_commands()

def send_long_message(chat_id, text):
    max_length = 4000
    if len(text) <= max_length:
        bot.send_message(chat_id, text)
    else:
        chunks = textwrap.wrap(text, width=max_length, break_long_words=False, replace_whitespace=False)
        for chunk in chunks:
            bot.send_message(chat_id, chunk)

# --- НОВАЯ КОМАНДА /balance ---
@bot.message_handler(commands=['balance'])
def balance_message(message):
    # Проверка на администратора
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "⛔ У вас нет прав для просмотра баланса.")
        return

    bot.reply_to(message, "💰 Запрашиваю баланс DeepSeek...")
    
    try:
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_KEY}",
            "Accept": "application/json"
        }
        response = requests.get("https://api.deepseek.com/user/balance", headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("is_available"):
            balance_info = data.get("balance_infos", [])
            if balance_info:
                info = balance_info[0]
                currency = "₽" if info.get("currency") == "CNY" else "$"
                total = info.get("total_balance", "0.00")
                granted = info.get("granted_balance", "0.00")
                topped_up = info.get("topped_up_balance", "0.00")
                
                text = (f"📊 **Баланс DeepSeek:**\n\n"
                        f"💵 Всего доступно: {total} {currency}\n"
                        f"🎁 Бонусный баланс: {granted} {currency}\n"
                        f"💳 Пополненный баланс: {topped_up} {currency}")
                bot.reply_to(message, text, parse_mode="Markdown")
            else:
                bot.reply_to(message, "Баланс пуст или данные недоступны.")
        else:
            bot.reply_to(message, "⚠️ Баланс закончился. API не может выполнять запросы. Пополните счет.")
            
    except Exception as e:
        bot.reply_to(message, f"Ошибка при запросе баланса: {e}")

@bot.message_handler(commands=['start'])
def start_message(message):
    bot.reply_to(message, "Привет! Я твой AI-контент ассистент.\n\nКоманды:\n/post <тема>\n/plan <ниша>\n/search <запрос>\n/reels <тема>\n\nПосле любой команды ты можешь просто писать мне сообщения, и я буду продолжать мысль!")

# (Остальные функции post, plan, search, reels и continue_dialog остаются без изменений)
# ... вставьте их сюда из предыдущего кода ...

# Для краткости я не дублирую их здесь, но в вашем файле они должны быть.
# Просто добавьте функцию balance_message в начало файла, а остальные оставьте как были.

print("Бот запущен и слушает сообщения...")
while True:
    try:
        bot.polling(none_stop=True, timeout=60)
    except Exception as e:
        print(f"Ошибка сети: {e}. Перезапуск через 5 секунд...")
        time.sleep(5)
