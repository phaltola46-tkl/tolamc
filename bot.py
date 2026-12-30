import os
import sqlite3
import telebot
from telebot import types

# អាន Token ពី Environment ឬកែដាក់ Token ផ្ទាល់នៅទីនេះ
BOT_TOKEN = os.getenv("BOT_TOKEN", "9077028359:AAEBbXxzdmJ4iEkPk33LqG9ql8OPxQX3vAk")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

if not BOT_TOKEN or "ដាក់_TOKEN" in BOT_TOKEN:
    print("❌ Error: សូមដាក់ BOT_TOKEN ជាមុនសិន!")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")

# បង្កើត Database
conn = sqlite3.connect("smm_bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    balance REAL DEFAULT 0.0,
    lang TEXT DEFAULT 'km'
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    service TEXT,
    link TEXT,
    quantity INTEGER,
    price REAL,
    status TEXT DEFAULT 'Pending'
)
""")
conn.commit()


def main_menu(lang="km"):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    if lang == "km":
        buttons = [
            types.KeyboardButton("👤 គណនី"),
            types.KeyboardButton("💳 បញ្ចូលទឹកប្រាក់"),
            types.KeyboardButton("🛍️ សេវាកម្ម"),
            types.KeyboardButton("📥 ប្រវត្តិកម្មង់"),
            types.KeyboardButton("📩 ជំនួយ"),
            types.KeyboardButton("🌐 ភាសា"),
            types.KeyboardButton("📖 របៀបប្រើ"),
        ]
    else:
        buttons = [
            types.KeyboardButton("👤 Account"),
            types.KeyboardButton("💳 Deposit"),
            types.KeyboardButton("🛍️ Services"),
            types.KeyboardButton("📥 Order History"),
            types.KeyboardButton("📩 Support"),
            types.KeyboardButton("🌐 Language"),
            types.KeyboardButton("📖 How to use"),
        ]

    markup.row(buttons[0], buttons[1])
    markup.row(buttons[2])
    markup.row(buttons[3], buttons[4])
    markup.row(buttons[5])
    markup.row(buttons[6])
    return markup


def get_user(uid):
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (uid,))
    conn.commit()
    cursor.execute("SELECT balance, lang FROM users WHERE user_id=?", (uid,))
    return cursor.fetchone()


@bot.message_handler(commands=["start"])
def send_welcome(message):
    uid = message.from_user.id
    get_user(uid)
    text = (
        "👋 សូមស្វាគមន៍មកកាន់ ND SMM Bot!\n\n"
        "🔥 TikTok Khmer view + like\n"
        "📦 សូមជ្រើសរើសម៉ឺនុយខាងក្រោមដើម្បីប្រើប្រាស់ 👇"
    )
    bot.send_message(uid, text, reply_markup=main_menu("km"))


@bot.message_handler(func=lambda m: m.text in ["👤 គណនី", "👤 Account"])
def show_account(message):
    uid = message.from_user.id
    balance, lang = get_user(uid)
    text = f"👤 *ព័ត៌មានគណនី*\n\n🆔 ID: `{uid}`\n💰 ទឹកប្រាក់: *${balance:.2f}*"
    bot.send_message(uid, text)


@bot.message_handler(func=lambda m: m.text in ["💳 បញ្ចូលទឹកប្រាក់", "💳 Deposit"])
def show_deposit(message):
    text = (
        "💳 *បញ្ចូលទឹកប្រាក់*\n\n"
        "សូមផ្ញើប្រាក់មកគណនីខាងក្រោម៖\n"
        "🏦 ABA: `000 000 000` (ND SMM)\n"
        "រួចផ្ញើរូបភាព Slip មក Admin ដើម្បីបញ្ជាក់។"
    )
    bot.send_message(message.chat.id, text)


@bot.message_handler(func=lambda m: m.text in ["🛍️ សេវាកម្ម", "🛍️ Services"])
def show_services(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔥 TikTok Khmer view + like", callback_data="srv_tiktok"))
    bot.send_message(
        message.chat.id,
        "🛍️ *សេវាកម្ម*\n\n🔥 TikTok Khmer view + like\n\n📦 សូមជ្រើសរើសខាងក្រោម 👇",
        reply_markup=markup,
    )


@bot.callback_query_handler(func=lambda call: call.data == "srv_tiktok")
def select_tiktok(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "🔗 សូមផ្ញើ Link វីដេអូ TikTok របស់អ្នក៖")
    bot.register_next_step_handler(msg, ask_quantity)


def ask_quantity(message):
    if not message.text:
        bot.send_message(message.chat.id, "❌ សូមផ្ញើជាអក្សរ Link!")
        return
    link = message.text.strip()
    msg = bot.send_message(message.chat.id, "🔢 សូមបញ្ចូលចំនួន View/Like (ឧ. 1000):")
    bot.register_next_step_handler(msg, confirm_order, link)


def confirm_order(message, link):
    try:
        qty = int(message.text.strip())
        if qty <= 0:
            raise ValueError
    except (ValueError, AttributeError):
        bot.send_message(message.chat.id, "❌ សូមបញ្ចូលជាលេខវិជ្ជមានតែប៉ុណ្ណោះ!", reply_markup=main_menu())
        return

    uid = message.from_user.id
    balance, lang = get_user(uid)
    price = (qty / 1000) * 0.50

    if balance < price:
        bot.send_message(
            uid,
            f"❌ ទឹកប្រាក់មិនគ្រប់គ្រាន់! តម្លៃ ${price:.2f} តែអ្នកមាន ${balance:.2f}",
            reply_markup=main_menu(lang),
        )
        return

    new_balance = balance - price
    cursor.execute("UPDATE users SET balance=? WHERE user_id=?", (new_balance, uid))
    cursor.execute(
        "INSERT INTO orders (user_id, service, link, quantity, price) VALUES (?, ?, ?, ?, ?)",
        (uid, "TikTok Khmer view + like", link, qty, price),
    )
    conn.commit()

    bot.send_message(
        uid,
        f"✅ កម្មង់បានជោគជ័យ!\n🔗 Link: {link}\n🔢 ចំនួន: {qty}\n💵 តម្លៃ: ${price:.2f}\n💰 ទឹកប្រាក់នៅសល់: ${new_balance:.2f}",
        reply_markup=main_menu(lang),
    )


@bot.message_handler(func=lambda m: m.text in ["📥 ប្រវត្តិកម្មង់", "📥 Order History"])
def order_history(message):
    uid = message.from_user.id
    cursor.execute(
        "SELECT service, quantity, price, status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5",
        (uid,),
    )
    rows = cursor.fetchall()
    if not rows:
        bot.send_message(uid, "📭 មិនទាន់មានប្រវត្តិកម្មង់នៅឡើយទេ។")
        return
    text = "📥 *ប្រវត្តិកម្មង់ ៥ ចុងក្រោយ*\n\n"
    for srv, qty, price, status in rows:
        text += f"• {srv} | {qty} | ${price:.2f} | {status}\n"
    bot.send_message(uid, text)


@bot.message_handler(func=lambda m: m.text in ["📩 ជំនួយ", "📩 Support"])
def support(message):
    bot.send_message(message.chat.id, "📩 សម្រាប់ជំនួយ សូមទាក់ទង Admin៖ @YourAdminUsername")


@bot.message_handler(func=lambda m: m.text in ["🌐 ភាសា", "🌐 Language"])
def change_lang(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("🇰🇭 ខ្មែរ", callback_data="lang_km"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
    )
    bot.send_message(message.chat.id, "🌐 សូមជ្រើសរើសភាសា / Choose language:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
def set_lang(call):
    lang = call.data.split("_")[1]
    uid = call.from_user.id
    get_user(uid)
    cursor.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, uid))
    conn.commit()
    bot.answer_callback_query(call.id)
    bot.send_message(
        uid,
        "✅ បានប្តូរភាសារួចរាល់!" if lang == "km" else "✅ Language changed!",
        reply_markup=main_menu(lang),
    )


@bot.message_handler(func=lambda m: m.text in ["📖 របៀបប្រើ", "📖 How to use"])
def guide(message):
    text = (
        "📖 *របៀបប្រើប្រាស់*\n\n"
        "១. ចុច 💳 បញ្ចូលទឹកប្រាក់ ដើម្បីដាក់ប្រាក់ចូលគណនី\n"
        "២. ចូល 🛍️ សេវាកម្ម រួចជ្រើសរើស TikTok Khmer view + like\n"
        "៣. ផ្ញើ Link និងចំនួនដែលចង់បាន\n"
        "៤. រង់ចាំប្រព័ន្ធដំណើរការ"
    )
    bot.send_message(message.chat.id, text)


if __name__ == "__main__":
    print("✅ Bot កំពុងដំណើរការ...")
    bot.infinity_polling(timeout=10, long_polling_timeout=5)