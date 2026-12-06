
import logging
from uuid import uuid4

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# توکن ربات
TOKEN = "8879737533:AAGncD04wYhpget-nWqeaScvbDhaIC2DrOE"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

games = {}


# صفحه بازی
def get_board_keyboard(game):
    keyboard = []

    for row in range(3):
        buttons = []

        for col in range(3):
            index = row * 3 + col
            cell = game["board"][index]

            buttons.append(
                InlineKeyboardButton(
                    cell if cell else "▫️",
                    callback_data=f"move_{game['id']}_{index}"
                )
            )

        keyboard.append(buttons)

    return InlineKeyboardMarkup(keyboard)


# دکمه ورود
def get_join_keyboard(game_id):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🎯 شرکت در بازی",
                callback_data=f"join_{game_id}"
            )
        ]
    ])


# متن بازی
def game_text(game):
    symbol = "❌" if game["turn"] == 1 else "⭕"

    return (
        "🎮 بازی دوز\n\n"
        f"❌ بازیکن اول: {game['p1_name']}\n"
        f"⭕ بازیکن دوم: {game['p2_name']}\n\n"
        f"🎯 نوبت: {symbol} {game['turn_name']}"
    )


# ساخت بازی
async def dooz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "❌ این دستور فقط داخل گروه قابل استفاده است."
        )
        return

    game_id = uuid4().hex

    game = {
        "id": game_id,
        "chat_id": chat.id,
        "p1": user.id,
        "p1_name": user.full_name,
        "p2": None,
        "p2_name": None,
        "board": [""] * 9,
        "turn": 1,
        "turn_name": user.full_name,
        "status": "waiting",
        "message_id": None
    }

    games[game_id] = game

    msg = await update.message.reply_text(
        "🎮 بازی دوز جدید!\n\n"
        f"👤 سازنده: {user.full_name}\n\n"
        "برای ورود به بازی روی دکمه زیر بزنید:",
        reply_markup=get_join_keyboard(game_id)
    )

    game["message_id"] = msg.message_id


# ورود بازیکن دوم
async def join_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user

    game_id = query.data[len("join_"):]
    game = games.get(game_id)

    if not game or game["status"] != "waiting":
        await query.answer("این بازی فعال نیست!", show_alert=True)
        return

    if query.message.chat.id != game["chat_id"]:
        await query.answer("این بازی متعلق به این گروه نیست!", show_alert=True)
        return

    if user.id == game["p1"]:
        await query.answer("شما سازنده بازی هستید!", show_alert=True)
        return

    game["p2"] = user.id
    game["p2_name"] = user.full_name
    game["status"] = "playing"
    game["turn"] = 1
    game["turn_name"] = game["p1_name"]

    await query.answer("بازی شروع شد! 🎮")

    await query.edit_message_text(
        game_text(game),
        reply_markup=get_board_keyboard(game)
    )


# تشخیص برنده
def check_winner(board):
    winning_lines = [
        (0, 1, 2),
        (3, 4, 5),
        (6, 7, 8),

        (0, 3, 6),
        (1, 4, 7),
        (2, 5, 8),

        (0, 4, 8),
        (2, 4, 6)
    ]

    for a, b, c in winning_lines:
        if (
            board[a] != ""
            and board[a] == board[b]
            and board[b] == board[c]
        ):
            return board[a]

    return None


# انجام حرکت
async def move(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user

    try:
        game_id, index_text = query.data[len("move_"):].rsplit("_", 1)
        index = int(index_text)
    except (ValueError, IndexError):
        await query.answer("حرکت نامعتبر است!", show_alert=True)
        return

    game = games.get(game_id)

    if not game or game["status"] != "playing":
        await query.answer("این بازی فعال نیست!", show_alert=True)
        return

    if query.message.chat.id != game["chat_id"]:
        await query.answer("این بازی متعلق به این گروه نیست!", show_alert=True)
        return

    if index < 0 or index > 8:
        await query.answer("خانه نامعتبر است!", show_alert=True)
        return

    if user.id == game["p1"]:
        player_turn = 1
    elif user.id == game["p2"]:
        player_turn = 2
    else:
        await query.answer("شما بازیکن این بازی نیستید!", show_alert=True)
        return

    # بررسی نوبت
    if player_turn != game["turn"]:
        await query.answer("الان نوبت شما نیست! ⏳", show_alert=True)
        return

    # بررسی خانه
    if game["board"][index] != "":
        await query.answer("این خانه قبلاً انتخاب شده!", show_alert=True)
        return

    # ثبت حرکت
    symbol = "❌" if player_turn == 1 else "⭕"
    game["board"][index] = symbol

    # بررسی برنده
    winner = check_winner(game["board"])

    if winner:
        game["status"] = "finished"

        if winner == "❌":
            winner_name = game["p1_name"]
            loser_name = game["p2_name"]
        else:
            winner_name = game["p2_name"]
            loser_name = game["p1_name"]

        await query.answer("بازی تمام شد! 🏆")

        await query.edit_message_text(
            "🏆 بازی به پایان رسید!\n\n"
            f"🥇 برنده: {winner_name}\n"
            f"💔 بازنده: {loser_name}\n\n"
            "🎮 برای بازی جدید دستور /dooz را بفرستید.",
            reply_markup=get_board_keyboard(game)
        )
        return

    # بررسی مساوی
    if all(cell != "" for cell in game["board"]):
        game["status"] = "finished"

        await query.answer("بازی مساوی شد! 🤝")

        await query.edit_message_text(
            "🤝 بازی مساوی شد!\n\n"
            f"❌ {game['p1_name']}\n"
            f"⭕ {game['p2_name']}\n\n"
            "🎮 برای بازی جدید دستور /dooz را بفرستید.",
            reply_markup=get_board_keyboard(game)
        )
        return

    # تغییر نوبت
    game["turn"] = 2 if player_turn == 1 else 1

    game["turn_name"] = (
        game["p1_name"] if game["turn"] == 1
        else game["p2_name"]
    )

    await query.answer("حرکت ثبت شد! ✅")

    await query.edit_message_text(
        game_text(game),
        reply_markup=get_board_keyboard(game)
    )


# پایان بازی‌های گروه
async def enddooz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "❌ این دستور فقط داخل گروه قابل استفاده است."
        )
        return

    # فقط مدیران گروه اجازه پایان بازی دارند
    member = await context.bot.get_chat_member(chat.id, update.effective_user.id)

    if member.status not in ("administrator", "creator"):
        await update.message.reply_text(
            "⛔ فقط مدیران گروه می‌توانند بازی‌ها را پایان دهند."
        )
        return

    active_games = [
        game for game in games.values()
        if game["chat_id"] == chat.id
        and game["status"] in ("waiting", "playing")
    ]

    if not active_games:
        await update.message.reply_text(
            "⚠️ هیچ بازی فعالی در این گروه وجود ندارد."
        )
        return

    for game in active_games:
        game["status"] = "ended"

        try:
            await context.bot.edit_message_text(
                chat_id=chat.id,
                message_id=game["message_id"],
                text="🛑 این بازی توسط مدیر گروه پایان یافت.\n\n❌ بازی فعال نیست."
            )
        except Exception as error:
            logging.warning("Could not edit game message: %s", error)

    await update.message.reply_text(
        f"✅ تعداد {len(active_games)} بازی پایان یافت."
    )


# مدیریت خطاها
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logging.error("Bot error:", exc_info=context.error)


def main():
    if TOKEN == "YOUR_BOT_TOKEN":
        raise RuntimeError("توکن ربات را داخل کد وارد کن!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("dooz", dooz))
    app.add_handler(CommandHandler("enddooz", enddooz))

    app.add_handler(
        CallbackQueryHandler(join_game, pattern=r"^join_")
    )

    app.add_handler(
        CallbackQueryHandler(move, pattern=r"^move_")
    )

    app.add_error_handler(error_handler)

    print("Dooz Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
