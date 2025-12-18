# bot/app/main_simple.py
import os
import logging
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_TOKEN")
BACKEND = "http://backend:8000"

async def start(update: Update, context):
    """Простая команда старт"""
    await update.message.reply_text(
        "🎴 Simplified Gwent Bot\n\n"
        "Команды:\n"
        "/test - Проверить API\n"
        "/cards - Карты\n"
        "/newgame - Новая игра\n"
        "/play1 - Сделать ход\n"
        "/stats - Статистика"
    )

async def test(update: Update, context):
    """Тест API"""
    try:
        await update.message.reply_text("🧪 Тестирую API...")
        
        # Health check
        health = requests.get(f"{BACKEND}/health", timeout=5)
        await update.message.reply_text(f"✅ Health: {health.status_code}")
        
        # Карты
        cards = requests.get(f"{BACKEND}/api/cards", timeout=5)
        if cards.status_code == 200:
            cards_data = cards.json()
            count = len(cards_data) if isinstance(cards_data, list) else "?"
            await update.message.reply_text(f"✅ Карт в базе: {count}")
        else:
            await update.message.reply_text(f"❌ Карты: {cards.status_code}")
        
        # Создание игры
        game = requests.post(
            f"{BACKEND}/api/games/create",
            json={"opponent_type": "ai"},
            timeout=5
        )
        
        if game.status_code == 200:
            game_data = game.json()
            await update.message.reply_text(f"✅ Игра создана: ID {game_data.get('id')}")
        else:
            await update.message.reply_text(f"❌ Игра: {game.status_code} - {game.text}")
            
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

async def cards(update: Update, context):
    """Показать карты"""
    try:
        response = requests.get(f"{BACKEND}/api/cards", timeout=5)
        
        if response.status_code == 200:
            cards_data = response.json()
            if isinstance(cards_data, list) and cards_data:
                text = f"🃏 Карт: {len(cards_data)}\n\nПервые 5:\n"
                for card in cards_data[:5]:
                    text += f"• {card.get('name', '?')} - {card.get('power', 0)}💪\n"
                await update.message.reply_text(text)
            else:
                await update.message.reply_text(f"📦 Ответ: {cards_data}")
        else:
            await update.message.reply_text(f"❌ Ошибка: {response.status_code}")
    except Exception as e:
        await update.message.reply_text(f"❌ Исключение: {e}")

async def newgame(update: Update, context):
    """Новая игра"""
    try:
        await update.message.reply_text("🎮 Создаю игру...")
        
        response = requests.post(
            f"{BACKEND}/api/games/create",
            json={"opponent_type": "ai"},
            timeout=5
        )
        
        if response.status_code == 200:
            game_data = response.json()
            game_id = game_data.get('id')
            context.user_data['game_id'] = game_id
            
            await update.message.reply_text(
                f"✅ Игра #{game_id} создана!\n\n"
                f"Сделать ход:\n"
                f"/play1 - Карта #1\n"
                f"/play2 - Карта #2\n"
                f"/play3 - Карта #3"
            )
        else:
            await update.message.reply_text(f"❌ Ошибка: {response.status_code} - {response.text}")
    except Exception as e:
        await update.message.reply_text(f"❌ Исключение: {e}")

async def play1(update: Update, context):
    """Ход картой 1"""
    await play_card(update, context, card_id=1)

async def play2(update: Update, context):
    """Ход картой 2"""
    await play_card(update, context, card_id=2)

async def play3(update: Update, context):
    """Ход картой 3"""
    await play_card(update, context, card_id=3)

async def play_card(update: Update, context, card_id: int):
    """Общий ход"""
    game_id = context.user_data.get('game_id')
    
    if not game_id:
        await update.message.reply_text("Сначала создай игру: /newgame")
        return
    
    try:
        await update.message.reply_text(f"🎴 Играю карту #{card_id}...")
        
        response = requests.post(
            f"{BACKEND}/api/games/play_card",
            json={"game_id": game_id, "card_id": card_id},
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            text = f"✅ Ход выполнен!\n"
            text += f"Счет: {result.get('player_score', 0)}💪\n"
            
            if result.get('ai_played'):
                text += f"🤖 AI: {result['ai_played']}\n"
                text += f"Счет AI: {result.get('ai_score', 0)}💪\n"
            
            if result.get('game_finished'):
                text += "\n🎮 Игра завершена!\n"
                text += "Новая игра: /newgame"
            else:
                text += "\n🔄 Продолжить: /play1 /play2 /play3"
            
            await update.message.reply_text(text)
        else:
            await update.message.reply_text(f"❌ Ошибка хода: {response.status_code}")
    except Exception as e:
        await update.message.reply_text(f"❌ Исключение: {e}")

async def stats(update: Update, context):
    """Статистика"""
    try:
        response = requests.get(f"{BACKEND}/api/stats", timeout=5)
        
        if response.status_code == 200:
            stats_data = response.json()
            text = f"📊 Статистика:\n\n"
            text += f"👥 Игроков: {stats_data.get('players', 0)}\n"
            text += f"🃏 Карт: {stats_data.get('cards', 0)}\n"
            text += f"🎮 Игр: {stats_data.get('games_total', 0)}\n"
            await update.message.reply_text(text)
        else:
            await update.message.reply_text(f"❌ Ошибка: {response.status_code}")
    except Exception as e:
        await update.message.reply_text(f"❌ Исключение: {e}")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("test", test))
    app.add_handler(CommandHandler("cards", cards))
    app.add_handler(CommandHandler("newgame", newgame))
    app.add_handler(CommandHandler("play1", play1))
    app.add_handler(CommandHandler("play2", play2))
    app.add_handler(CommandHandler("play3", play3))
    app.add_handler(CommandHandler("stats", stats))
    logger.info("🚀 Запускаю простого бота...")
    app.run_polling()

if __name__ == "__main__":
    main()