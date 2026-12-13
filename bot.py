import os
import sqlite3
import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8535792361
CHANNEL = "@OTPOfficial24"

logging.basicConfig(level=logging.INFO)

db = sqlite3.connect("users.db", check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    blocked INTEGER DEFAULT 0
)
""")
db.commit()


def is_admin(user_id):
    return user_id == ADMIN_ID


async def check_join(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            CHANNEL, user_id
        )
        return member.status in (
            "member", "administrator", "creator"
        )
    except Exception:
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return

    db.execute(
        "INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)",
        (user.id, user.username or "")
    )
    db.commit()

    blocked = db.execute(
        "SELECT blocked FROM users WHERE user_id=?",
        (user.id,)
    ).fetchone()

    if blocked and blocked[0]:
        await update.message.reply_text("আপনার অ্যাক্সেস বন্ধ করা হয়েছে।")
        return

    if not await check_join(user.id, context):
        await update.message.reply_text(
            "প্রথমে আমাদের চ্যানেলে Join করুন:\n"
            "https://t.me/OTPOfficial24\n\n"
            "তারপর আবার /start দিন।"
        )
        return

    await update.message.reply_text(
        f"স্বাগতম {user.first_name}!\n"
        "PAKISTAN BOT চালু হয়েছে।"
    )


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    await update.message.reply_text(
        "🇵🇰 PAKISTAN BOT ADMIN PANEL\n\n"
        "/stats - User Statistics\n"
        "/users - User List\n"
        "/ban USER_ID - Block User\n"
        "/unban USER_ID - Unblock User\n"
        "/broadcast MESSAGE - Send Notice"
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    total = db.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    blocked = db.execute(
        "SELECT COUNT(*) FROM users WHERE blocked=1"
    ).fetchone()[0]

    await update.message.reply_text(
        f"📊 BOT STATISTICS\n\n"
        f"Total Users: {total}\n"
        f"Blocked Users: {blocked}\n"
        f"Active Records: {total - blocked}"
    )


async def users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    rows = db.execute(
        "SELECT user_id, username FROM users LIMIT 30"
    ).fetchall()

    if not rows:
        await update.message.reply_text("কোনো User নেই।")
        return

    message = "👥 USER LIST\n\n"
    for uid, username in rows:
        message += f"{uid} - @{username or 'NoUsername'}\n"

    await update.message.reply_text(message)


async def block_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    if not context.args:
        await update.message.reply_text("ব্যবহার: /ban USER_ID")
        return

    try:
        uid = int(context.args[0])
        db.execute(
            "UPDATE users SET blocked=1 WHERE user_id=?",
            (uid,)
        )
        db.commit()
        await update.message.reply_text("User block করা হয়েছে।")
    except ValueError:
        await update.message.reply_text("সঠিক User ID দিন।")


async def unblock_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    if not context.args:
        await update.message.reply_text("ব্যবহার: /unban USER_ID")
        return

    try:
        uid = int(context.args[0])
        db.execute(
            "UPDATE users SET blocked=0 WHERE user_id=?",
            (uid,)
        )
        db.commit()
        await update.message.reply_text("User unblock করা হয়েছে।")
    except ValueError:
        await update.message.reply_text("সঠিক User ID দিন।")


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    message = " ".join(context.args)
    if not message:
        await update.message.reply_text(
            "ব্যবহার: /broadcast আপনার নোটিশ"
        )
        return

    rows = db.execute(
        "SELECT user_id FROM users WHERE blocked=0"
    ).fetchall()

    sent = 0
    failed = 0

    for (uid,) in rows:
        try:
            await context.bot.send_message(uid, message)
            sent += 1
        except Exception:
            failed += 1

    await update.message.reply_text(
        f"Broadcast Complete!\n"
        f"Sent: {sent}\nFailed: {failed}"
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable missing")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("users", users))
    app.add_handler(CommandHandler("ban", block_user))
    app.add_handler(CommandHandler("unban", unblock_user))
    app.add_handler(CommandHandler("broadcast", broadcast))

    print("PAKISTAN BOT is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
