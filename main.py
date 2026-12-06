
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


async def dooz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "❌ این دستور فقط داخل گروه قابل استفاده است."
        )
        return

    if chat.id in games:
        await update.message.reply_text(
            "⚠️ در این گروه یک بازی فعال وجود دارد."
        )
        return

    game_id = f"{chat.id}_{update.message.message_id}"

    game = {
        "id": game_id,
        "p1": user.id,
        "p1_name": user.full_name,
        "p2": None,
        "p2_name": None,
        "board": [""] * 9,
        "turn": 1,
        "turn_name": user.full_name,
        "status": "waiting"
    }

    games[chat.id] = game

    await update.message.reply_text(
        "🎮 بازی دوز جدید!\n\n"
        f"👤 سازنده: {user.full_name}\n\n"
        "برای ورود به بازی روی دکمه زیر بزنید:",
        reply_markup=get_join_keyboard(game_id)
    )


async def join_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user

    game = next(
        (g for g in games.values() if g["id"] == query.data[5:]),
        None
    )

    if not game or game["status"] != "waiting":
        await query.answer(
            "این بازی دیگر در دسترس نیست!",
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

    await query.answer("وارد بازی شدی! 🎮")

    await query.edit_message_text(
        game_text(game),
        reply_markup=get_board_keyboard(game)
    )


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


async def move(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user

    parts = query.data.split("_")
    game_id = parts[1]
    index = int(parts[2])

    game = next(
        (g for g in games.values() if g["id"] == game_id),
        None
    )

    if not game or game["status"] != "playing":
        await query.answer("این بازی فعال نیست!", show_alert=True)
        return

    if user.id not in (game["p1"], game["p2"]):
        await query.answer("شما بازیکن این بازی نیستید!", show_alert=True)
        return

    expected_player = (
        game["p1"] if game["turn"] == 1 else game["p2"]
    )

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


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logging.error("Error:", exc_info=context.error)


def main():
    if TOKEN == "YOUR_BOT_TOKEN":
        raise RuntimeError("توکن ربات را داخل کد وارد کن!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("dooz", dooz))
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
