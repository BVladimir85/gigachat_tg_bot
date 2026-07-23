import logging
from telegram import Update, MessageEntity
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters
import urllib3
import requests
import json
import time
import uuid

################## Токены и ключи заменить на свои ##################
TELEGRAM_BOT_TOKEN = '8209376265:AA0GEYzih0SiSIZbIA255sB9Idn4HCDPoNtU'
GIGACHAT_API_KEY = 'DDAzMDQ4NzI4OG872C0377Q4LEIzMTktMGIyZWR0NmY2YTk2OmQ6MThm814zyTc5Y2ItNGF5My1h9mU0tTcyZ527M2Zh6TAxNQ=='
#####################################################################

# Настройка логирования
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

chat_history = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я ваш GigaChat бот.")

def get_gigachat_api_token(GIGACHAT_API_KEY):

    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'RqUID': str(uuid.uuid4()),
        'Authorization': f'Basic {GIGACHAT_API_KEY}',
    }
    data = {
        "scope": "GIGACHAT_API_PERS",
    }

    urllib3.disable_warnings(category=urllib3.exceptions.InsecureRequestWarning)
    response = requests.post('https://ngw.devices.sberbank.ru:9443/api/v2/oauth', headers=headers, data=data, verify=False)

    return response.json()['access_token']

def call_gigachat(messages, API_TOKEN):

    for i in range(1, 3):

        headers = {
            'Authorization': f'Bearer {API_TOKEN}',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
        data = {
            "model": "GigaChat-2-Pro",
            "messages": messages
        }
        
        urllib3.disable_warnings(category=urllib3.exceptions.InsecureRequestWarning)
        response = requests.post('https://gigachat.devices.sberbank.ru/api/v1/chat/completions', headers=headers, data=json.dumps(data), verify=False)
        
        if response.status_code == 401:
            API_TOKEN = get_gigachat_api_token(GIGACHAT_API_KEY)
            continue

        if response.status_code != 200:
            raise Exception(f"Ошибка, код ответа не 200 - {response.status_code}")
        return response.json()['choices'][0]['message']['content']

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_message = update.message.text
    
    history = chat_history.setdefault(chat_id, [])
    history.append({"role": "user", "content": user_message})
    
    try:
        bot_response = call_gigachat(history, API_TOKEN)
        
        history.append({"role": "assistant", "content": bot_response})
        
        await update.message.reply_text(bot_response)
    except Exception as e:
        logger.error(e)
        await update.message.reply_text("Что-то пошло не так :(. Попробуйте ещё раз позже.")

if __name__ == '__main__':

    API_TOKEN = get_gigachat_api_token(GIGACHAT_API_KEY)
    
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))

    application.run_polling()
