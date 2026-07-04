import telebot
from telebot import types
import json
import os
import zipfile
from flask import Flask
import threading

TOKEN = "8894431212:AAEW3UF0JOXSCV_JjAk-ASslKK2N-YA46DA"
bot = telebot.TeleBot(TOKEN, threaded=False)

user_files = {}
USERS_FILE = "bot_users.json"

app = Flask('')
@app.route('/')
def home(): return "Bot is Running!"

def run_flask(): app.run(host='0.0.0.0', port=8080)

def log_user(message):
    chat_id = message.chat.id
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            try: users = json.load(f)
            except: users = {}
    else: users = {}
    if str(chat_id) not in users:
        users[str(chat_id)] = {"name": message.from_user.first_name}
        with open(USERS_FILE, 'w', encoding='utf-8') as f: json.dump(users, f)

@bot.message_handler(commands=['start'])
def start(message):
    log_user(message)
    bot.reply_to(message, "👋 أهلاً بك في بوت تعديل المودات السريع أونلاين!\n\n📥 أرسل لي ملف (.mcpack / .mcaddon) الآن.")

@bot.message_handler(content_types=['document'])
def handle_docs(message):
    log_user(message)
    file_name = message.document.file_name
    user_files[message.chat.id] = {"file_id": message.document.file_id, "file_name": file_name}
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("⚙️ إصلاح المود وتوحيد الإصدارات تلقائياً", callback_data="fix"))
    bot.reply_to(message, f"📥 تم استلام: `{file_name}`\n\nاختر التعديل:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    chat_id = call.message.chat.id
    file_data = user_files.get(chat_id)
    if not file_data: return
    bot.answer_callback_query(call.id)
    msg = bot.send_message(chat_id, "⚡ جاري معالجة وتحديث الملف داخلياً الحين...")
    
    file_id, file_name = file_data["file_id"], file_data["file_name"]
    out_name = "Fixed_" + file_name
    
    try:
        file_info = bot.get_file(file_id)
        downloaded = bot.download_file(file_info.file_path)
        with open(file_name, 'wb') as f: f.write(downloaded)
            
        with zipfile.ZipFile(file_name, 'r') as zin:
            with zipfile.ZipFile(out_name, 'w', zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    file_content = zin.read(item.filename)
                    if item.filename.endswith("manifest.json"):
                        try:
                            data = json.loads(file_content.decode('utf-8'))
                            data["format_version"] = 2
                            if "header" not in data: data["header"] = {}
                            data["header"]["min_engine_version"] = [1, 20, 0]
                            data["header"]["version"] = [1, 0, 0]
                            if "modules" in data and isinstance(data["modules"], list):
                                            for m in data["modules"]: m["version"] = [1, 0, 0]
                            file_content = json.dumps(data, indent=4).encode('utf-8')
                        except: pass
                    zout.writestr(item, file_content)

        with open(out_name, 'rb') as doc:
            bot.send_document(chat_id, doc, caption="✅ تم الإصلاح بنجاح وبدون برامج على الموبايل!")
        bot.delete_message(chat_id, msg.message_id)
    except Exception as e: bot.send_message(chat_id, f"❌ خطأ: {str(e)}")
    finally:
        if os.path.exists(file_name): os.remove(file_name)
        if os.path.exists(out_name): os.remove(out_name)

if __name__ == '__main__':
    threading.Thread(target=run_flask).start()
    print("Bot started...")
    bot.infinity_polling(skip_pending=True)
  
