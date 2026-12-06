
import logging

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

# ذخیره تمام بازی‌ها
games = {}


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


def get_join_keyboard(game_id):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🎯 شرکت در بازی",
                callback_data=f"join_{game_id}"
            )
        ]
    ])


def game_text(game):
    return (
        "🎮 بازی دوز\n\n"
        f"❌ بازیکن اول: {game['p1_name']}\n"
        f"⭕ بازیکن دوم: {game['p2_name']}\n\n"
        f"🎯 نوبت: {game['turn_name']}"
    )


# ساخت بازی جدید
async def dooz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "❌ این دستور فقط داخل گروه قابل استفاده است."
        )
        return

    game_id = f"{chat.id}_{update.message.message_id}"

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

    game_id = query.data[5:]
    game = games.get(game_id)

    if not game or game["status"] != "waiting":
        await query.answer(
            "این بازی دیگر فعال نیست!",
            show_alert=True
        )
        return

    if user.id == game["p1"]:
        await query.answer(
            "شما سازنده بازی هستید!",
            show_alert=True
        )
        return

    game["p2"] = user.id
    game["p2_name"] = user.full_name
    game["status"] = "playing"

    game["turn_name"] = game["p1_name"]

    await query.answer("وارد بازی شدی! 🎮")

    await query.edit_message_text(
        game_text(game),
        reply_markup=get_board_keyboard(game)
    )


# بررسی برنده
def check_winner(board):
    wins = [
        (0, 1, 2),
        (3, 4, 5),
        (6, 7, 8),
        (0, 3, 6),
        (1, 4, 7),
        (2, 5, 8),
        (0, 4, 8),
        (2, 4, 6)
    ]

    for a, b, c in wins:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]

    return None


# حرکت بازیکنان

async def move(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user

    try:
        game_id, index = query.data[5:].rsplit("_", 1)
        index = int(index)
    except (ValueError, IndexError):
        await query.answer("اطلاعات حرکت نامعتبر است!", show_alert=True)
        return

    game = games.get(game_id)

    if not game or game["status"] != "playing":
        await query.answer("این بازی فعال نیست!", show_alert=True)
        return

    if index < 0 or index > 8:
        await query.answer("خانه نامعتبر است!", show_alert=True)
        return

    if user.id not in (game["p1"], game["p2"]):
        await query.answer("شما بازیکن این بازی نیستید!", show_alert=True)
        return

    expected_player = game["p1"] if game["turn"] == 1 else game["p2"]

    if user.id != expected_player:
        await query.answer("الان نوبت شما نیست!", show_alert=True)
        return

    if game["board"][index] != "":
        await query.answer("این خانه قبلاً انتخاب شده!", show_alert=True)
        return

    symbol = "❌" if game["turn"] == 1 else "⭕"
    game["board"][index] = symbol

    winner = check_winner(game["board"])

    if winner:
        game["status"] = "finished"

        winner_name = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
        loser_name = game["p2_name"] if game["turn"] == 1 else game["p1_name"]

        await query.answer("بازی تمام شد!")

        await query.edit_message_text(
            "🏆 بازی به پایان رسید!\n\n"
            f"🥇 برنده: {winner_name}\n"
            f"💔 بازنده: {loser_name}",
            reply_markup=get_board_keyboard(game)
        )
        return

    if all(cell != "" for cell in game["board"]):
        game["status"] = "finished"

        await query.answer("بازی مساوی شد!")

        await query.edit_message_text(
            "🤝 بازی مساوی شد!\n\n"
            f"❌ {game['p1_name']}\n"
            f"⭕ {game['p2_name']}",
            reply_markup=get_board_keyboard(game)
        )
        return

    game["turn"] = 2 if game["turn"] == 1 else 1
    game["turn_name"] = (
        game["p1_name"] if game["turn"] == 1 else game["p2_name"]
    )

    await query.answer("حرکت ثبت شد!")

    await query.edit_message_text(
        game_text(game),
        reply_markup=get_board_keyboard(game)
    )


    symbol = "❌" if game["turn"] == 1 else "⭕"
    game["board"][index] = symbol

    winner = check_winner(game["board"])

    if winner:
        game["status"] = "finished"

        winner_name = (
            game["p1_name"] if game["turn"] == 1
            else game["p2_name"]
        )

        loser_name = (
            game["p2_name"] if game["turn"] == 1
            else game["p1_name"]
        )

        await query.answer("بازی تمام شد! 🏆")

        await query.edit_message_text(
            "🏆 بازی به پایان رسید!\n\n"
            f"🥇 برنده: {winner_name}\n"
            f"💔 بازنده: {loser_name}",
            reply_markup=get_board_keyboard(game)
        )

        return

    if all(cell != "" for cell in game["board"]):
        game["status"] = "finished"

        await query.answer("بازی مساوی شد!")

        await query.edit_message_text(
            "🤝 بازی مساوی شد!\n\n"
            f"❌ {game['p1_name']}\n"
            f"⭕ {game['p2_name']}",
            reply_markup=get_board_keyboard(game)
        )

        return

    game["turn"] = 2 if game["turn"] == 1 else 1

    game["turn_name"] = (
        game["p1_name"] if game["turn"] == 1
        else game["p2_name"]
    )

    await query.answer("حرکت ثبت شد!")

    await query.edit_message_text(
        game_text(game),
        reply_markup=get_board_keyboard(game)
    )


# پایان تمام بازی‌های گروه
async def enddooz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "❌ این دستور فقط داخل گروه قابل استفاده است."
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
                text="🛑 این بازی توسط مدیر گروه به پایان رسید.\n\n❌ بازی فعال نیست."
            )
        except Exception as e:
            logging.warning(f"Could not edit game message: {e}")

    await update.message.reply_text(
        f"✅ {len(active_games)} بازی با موفقیت پایان یافت."
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logging.error("Error:", exc_info=context.error)


def main():
    if TOKEN == "YOUR_BOT_TOKEN":
        raise RuntimeError("توکن ربات را وارد کن!")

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

    print("Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
