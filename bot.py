# ===============================
# 🔥 ZEDOX ULTIMATE PREMIUM BOT
# ===============================

import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time

# ===============================
# ⚙️ CONFIG
# ===============================
TOKEN = "PUT_YOUR_BOT_TOKEN_HERE"
ADMIN_ID = 123456789

bot = telebot.TeleBot(TOKEN, threaded=True)

USERS_FILE = "users.json"
PRODUCTS_FILE = "products.json"
CONFIG_FILE = "config.json"

PAGE_SIZE = 10
REFERRAL_BONUS = 10

CATEGORIES = ["Apps", "Mods", "Courses", "Movies", "Tools"]

PREMIUM_TIERS = {
    "free": 0,
    "bronze": 1,
    "silver": 2,
    "gold": 3
}

# ===============================
# 📦 FILE HELPERS
# ===============================
def load_json(file, default):
    if not os.path.exists(file):
        with open(file, "w") as f:
            json.dump(default, f, indent=4)
        return default
    try:
        with open(file, "r") as f:
            return json.load(f)
    except:
        return default

def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=4)

# ===============================
# 📂 LOAD DATA
# ===============================
users = load_json(USERS_FILE, {})
products = load_json(PRODUCTS_FILE, {})
config = load_json(CONFIG_FILE, {
    "required_joins": [],
    "welcome": "🔥 Welcome to ZEDOX PREMIUM BOT 🔥"
})

# ===============================
# 🧠 STATES
# ===============================
state = {
    "autosave": {},
    "edit_price": {},
    "broadcast": False,
    "give_premium": False
}

# ===============================
# 🧑 USER HELPERS
# ===============================
def ensure_user(uid, username=""):
    uid = str(uid)
    if uid not in users:
        users[uid] = {
            "points": 0,
            "username": username,
            "premium": "free",
            "premium_expiry": 0,
            "joined": int(time.time())
        }
        save_json(USERS_FILE, users)

def is_premium(uid):
    u = users.get(str(uid))
    if not u:
        return False
    if u["premium"] == "free":
        return False
    if u["premium_expiry"] == 0:
        return True
    return time.time() < u["premium_expiry"]

# ===============================
# 🔒 FORCE JOIN SYSTEM
# ===============================
def is_joined(uid, chat):
    try:
        m = bot.get_chat_member(chat, uid)
        return m.status in ("member", "administrator", "creator")
    except:
        return False

def check_join(uid):
    missing = []
    for j in config["required_joins"]:
        if not is_joined(uid, j["username"]):
            missing.append(j)
    return missing

def join_markup(missing):
    kb = InlineKeyboardMarkup()
    for m in missing:
        kb.add(InlineKeyboardButton(f"Join {m['username']}", url=m["link"]))
    kb.add(InlineKeyboardButton("🔄 I Joined", callback_data="recheck"))
    return kb

# ===============================
# 📁 FILE SENDER
# ===============================
def send_product(chat_id, name):
    for f in products[name]["files"]:
        bot.copy_message(chat_id, f["chat"], f["msg"])

# ===============================
# 🏠 MENUS
# ===============================
def main_menu(uid):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("📁 Files", callback_data="files"),
        InlineKeyboardButton("💰 Balance", callback_data="balance")
    )
    kb.row(
        InlineKeyboardButton("👑 Premium", callback_data="premium"),
        InlineKeyboardButton("🆔 Chat ID", callback_data="chatid")
    )
    if uid == ADMIN_ID:
        kb.add(InlineKeyboardButton("⚙️ Admin Panel", callback_data="admin"))
    return kb

# ===============================
# 🚀 START
# ===============================
@bot.message_handler(commands=["start"])
def start(m):
    uid = m.from_user.id
    ensure_user(uid, m.from_user.username or "")

    missing = check_join(uid)
    if missing:
        bot.send_message(m.chat.id, "🚫 Join required:", reply_markup=join_markup(missing))
        return

    bot.send_message(
        m.chat.id,
        config["welcome"],
        reply_markup=main_menu(uid)
    )

# ===============================
# 🔘 CALLBACKS
# ===============================
@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid = c.from_user.id
    ensure_user(uid)

    if c.data == "recheck":
        missing = check_join(uid)
        if not missing:
            bot.send_message(c.message.chat.id, "✅ Verified! /start")
        else:
            bot.answer_callback_query(c.id, "❌ Still missing")
        return

    if c.data == "files":
        kb = InlineKeyboardMarkup()
        for name, p in products.items():
            label = name if is_premium(uid) or p["price"] == 0 else f"{name} ({p['price']} pts)"
            kb.add(InlineKeyboardButton(label, callback_data=f"buy_{name}"))
        bot.send_message(c.message.chat.id, "📁 Files:", reply_markup=kb)
        return

    if c.data.startswith("buy_"):
        name = c.data.replace("buy_", "")
        if is_premium(uid) or products[name]["price"] == 0:
            send_product(c.message.chat.id, name)
            return
        if users[str(uid)]["points"] < products[name]["price"]:
            bot.send_message(c.message.chat.id, "❌ Not enough points")
            return
        users[str(uid)]["points"] -= products[name]["price"]
        save_json(USERS_FILE, users)
        send_product(c.message.chat.id, name)
        return

    if c.data == "admin" and uid == ADMIN_ID:
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("📥 Add Product", callback_data="addprod"))
        kb.add(InlineKeyboardButton("👑 Give Premium", callback_data="giveprem"))
        kb.add(InlineKeyboardButton("📢 Broadcast", callback_data="broadcast"))
        bot.send_message(c.message.chat.id, "⚙️ Admin Panel", reply_markup=kb)
        return

    if c.data == "giveprem":
        state["give_premium"] = True
        bot.send_message(c.message.chat.id, "Send:\nuser_id tier days(0=lifetime)")
        return

    if c.data == "broadcast":
        state["broadcast"] = True
        bot.send_message(c.message.chat.id, "Send broadcast message")
        return

# ===============================
# 👑 ADMIN TEXT HANDLER
# ===============================
@bot.message_handler(content_types=["text"])
def admin_text(m):
    if m.from_user.id != ADMIN_ID:
        return

    txt = m.text.strip()

    if state["give_premium"]:
        uid, tier, days = txt.split()
        ensure_user(uid)
        users[str(uid)]["premium"] = tier
        users[str(uid)]["premium_expiry"] = 0 if days == "0" else int(time.time()) + int(days)*86400
        save_json(USERS_FILE, users)
        state["give_premium"] = False
        bot.send_message(m.chat.id, "✅ Premium granted")
        return

    if state["broadcast"]:
        for uid in users:
            try:
                bot.send_message(int(uid), txt)
            except:
                pass
        state["broadcast"] = False
        bot.send_message(m.chat.id, "✅ Broadcast sent")

# ===============================
# ▶️ RUN
# ===============================
print("🤖 ZEDOX PREMIUM BOT RUNNING...")
bot.infinity_polling(skip_pending=True)
