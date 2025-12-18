"""
Simplified Gwent - Telegram Bot (ИСПРАВЛЕННАЯ ВЕРСИЯ)
"""

import os
import logging
import requests
import time
from typing import Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, ContextTypes, 
    CallbackQueryHandler, MessageHandler, filters
)

# ==================== КОНФИГУРАЦИЯ ====================

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")
WEB_URL = os.getenv("WEB_URL", "http://localhost:8501")

if not TELEGRAM_TOKEN or "your_telegram_bot_token" in TELEGRAM_TOKEN:
    logger.error("❌ TELEGRAM_TOKEN не установлен!")
    exit(1)

logger.info(f"✅ Bot configured. Backend URL: {BACKEND_URL}")
logger.info(f"✅ Web URL: {WEB_URL}")

# ==================== ПОМОЩНИКИ API ====================

def wait_for_backend(max_attempts=30, delay=2):
    """Ждем пока бэкенд станет доступен"""
    for attempt in range(max_attempts):
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=5)
            if response.status_code == 200:
                logger.info("✅ Бэкенд доступен!")
                return True
        except requests.exceptions.RequestException as e:
            logger.info(f"⏳ Попытка {attempt + 1}/{max_attempts}: Бэкенд еще не готов...")
            time.sleep(delay)
    
    logger.error("❌ Бэкенд не стал доступен за отведенное время")
    return False

def call_backend(endpoint: str, method: str = "GET", data: Optional[dict] = None) -> dict:
    """Универсальный вызов API бэкенда"""
    url = f"{BACKEND_URL}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, timeout=10)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, timeout=10)
        else:
            return {"error": f"Метод {method} не поддерживается"}
        
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"API Error {response.status_code}: {response.text[:100]}")
            return {"error": f"API ошибка {response.status_code}"}
            
    except requests.exceptions.ConnectionError:
        logger.error("Не удалось подключиться к бэкенду")
        return {"error": "Бэкенд не отвечает. Попробуйте позже."}
    except requests.exceptions.Timeout:
        logger.error("Таймаут при подключении к бэкенду")
        return {"error": "Таймаут соединения. Попробуйте позже."}
    except Exception as e:
        logger.error(f"Ошибка API вызова: {str(e)}")
        return {"error": f"Внутренняя ошибка: {str(e)[:100]}"}

def get_player_info(telegram_id: int) -> Optional[dict]:
    """Получить информацию об игроке"""
    result = call_backend(f"/api/auth?telegram_id={telegram_id}")
    
    if result.get("authenticated"):
        return result.get("player")
    elif "error" in result:
        logger.error(f"Ошибка получения игрока: {result['error']}")
        return None
    else:
        return None

def create_player(telegram_id: int, username: str) -> Optional[dict]:
    """Создать нового игрока"""
    result = call_backend("/api/players", "POST", {
        "telegram_id": telegram_id,
        "username": username
    })
    
    if result.get("status") in ["created", "exists"]:
        return result.get("player")
    elif "error" in result:
        logger.error(f"Ошибка создания игрока: {result['error']}")
        return None
    else:
        return None

# ==================== КОМАНДЫ БОТА ====================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start - начало работы"""
    user = update.effective_user
    
    # Ожидание доступности бэка
    if not wait_for_backend():
        await update.message.reply_text(
            "⏳ Сервис запускается. Пожалуйста, попробуйте через минуту."
        )
        return
    
    # Регистрируем/получаем игрока
    player = get_player_info(user.id)
    
    if not player:
        player = create_player(
            telegram_id=user.id,
            username=user.username or user.first_name or f"Игрок_{user.id}"
        )
    
    if player:
        await menu_main_callback(update, context)
    else:
        await update.message.reply_text(
            "❌ Не удалось создать профиль. Попробуйте позже."
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help - помощь"""
    help_text = f"""
🎴 *Simplified Gwent - Помощь*

*Основные команды:*
/start - Главное меню
/stats - Моя статистика
/cards - Просмотр карт
/ranking - Рейтинг игроков
/help - Эта справка

*Как начать играть:*
1. Используйте /start для регистрации
2. Перейдите на сайт: {WEB_URL}
3. Войдите по вашему Telegram ID: `{update.effective_user.id}`
4. Нажмите "НОВАЯ ИГРА" на сайте

*Правила игры:*
• Игра состоит из раундов
• Карты имеют силу (💪) и способности
• Побеждает игрок с большей суммарной силой

*Ссылка на сайт:* {WEB_URL}
    """
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /stats - статистика"""
    await menu_stats_callback(update, context)

async def cards_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /cards - карты"""
    await menu_cards_callback(update, context)

async def ranking_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /ranking - рейтинг"""
    await menu_ranking_callback(update, context)

# ==================== МЕНЮ БОТА ====================

async def menu_main_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Главное меню"""
    query = update.callback_query
    if query:
        await query.answer()
        user = query.from_user
    else:
        user = update.effective_user
    
    player = get_player_info(user.id)
    
    if not player:
        # Попытка создать игрока
        player = create_player(
            telegram_id=user.id,
            username=user.username or user.first_name or f"Игрок_{user.id}"
        )
    
    if player:
        username = player['username']
        safe_username = username.replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
        
        keyboard = [
            [InlineKeyboardButton("📊 МОЯ СТАТИСТИКА", callback_data="menu_stats")],
            [InlineKeyboardButton("🃏 КОЛЛЕКЦИЯ КАРТ", callback_data="menu_cards")],
            [InlineKeyboardButton("🏆 РЕЙТИНГ", callback_data="menu_ranking")],
            [InlineKeyboardButton("🌐 ИНФОРМАЦИЯ О САЙТЕ", callback_data="menu_website_info")],
            [InlineKeyboardButton("❓ ПОМОЩЬ", callback_data="menu_help")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Спавн текста
        text = f"🎴 *Добро пожаловать в Simplified Gwent!*\n\n"
        text += f"*Игрок:* {safe_username}\n"
        text += f"*🏆 Рейтинг:* {player['rating']}\n"
        text += f"*🎮 Игр:* {player['games_played']}\n"
        text += f"*✅ Побед:* {player['games_won']}\n\n"
        
        if player['games_played'] > 0:
            win_rate = (player['games_won'] / player['games_played']) * 100
            text += f"*📈 Процент побед:* {win_rate:.1f}%\n\n"
        
        text += f"*🔗 Веб-интерфейс:*\n"
        text += f"`{WEB_URL}`\n\n"
        text += f"*🆔 Ваш Telegram ID:*\n"
        text += f"`{user.id}`\n\n"
        text += f"_Используйте этот ID для входа на сайте_"
        
        if query:
            await query.edit_message_text(
                text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
    else:
        error_text = "❌ Не удалось загрузить профиль. Попробуйте команду /start снова."
        if query:
            await query.edit_message_text(error_text)
        else:
            await update.message.reply_text(error_text)

async def menu_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Меню статистики"""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    player = get_player_info(user.id)
    
    if player:
        username = player['username']
        safe_username = username.replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
        
        text = f"📊 *СТАТИСТИКА ИГРОКА*\n"
        text += f"*{safe_username}*\n\n"
        text += f"🏆 *Рейтинг:* {player['rating']}\n"
        text += f"🎮 *Игр сыграно:* {player['games_played']}\n"
        text += f"✅ *Побед:* {player['games_won']}\n"
        text += f"❌ *Поражений:* {player.get('games_lost', 0)}\n\n"
        
        if player['games_played'] > 0:
            win_rate = (player['games_won'] / player['games_played']) * 100
            text += f"📈 *Процент побед:* {win_rate:.1f}%\n\n"
        
        text += f"🆔 *Telegram ID:* `{user.id}`\n"
        text += f"🔗 *Сайт:* {WEB_URL}\n\n"
        text += "_Используйте Telegram ID для входа на сайте_"
        
        keyboard = [
            [InlineKeyboardButton("🔄 ОБНОВИТЬ", callback_data="menu_stats")],
            [InlineKeyboardButton("🏠 ГЛАВНАЯ", callback_data="menu_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    else:
        await query.edit_message_text("❌ Не удалось загрузить статистику")

async def menu_cards_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Меню карт"""
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("🛡️ СЕВЕРНЫЕ КОРОЛЕВСТВА", callback_data="cards_north")],
        [InlineKeyboardButton("⚫ НИЛЬФГААРД", callback_data="cards_nilfgaard")],
        [InlineKeyboardButton("👹 ЧУДОВИЩА", callback_data="cards_monsters")],
        [InlineKeyboardButton("🌿 СКОЯТАЭЛИ", callback_data="cards_scoiatael")],
        [InlineKeyboardButton("⚪ НЕЙТРАЛЬНЫЕ", callback_data="cards_neutral")],
        [InlineKeyboardButton("📊 СТАТИСТИКА КАРТ", callback_data="cards_stats")],
        [InlineKeyboardButton("⬅️ НАЗАД", callback_data="menu_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🃏 *КОЛЛЕКЦИЯ КАРТ*\n\nВыберите фракцию для просмотра карт:",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def cards_faction_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать карты фракции"""
    query = update.callback_query
    await query.answer()
    
    faction_map = {
        "cards_north": "north",
        "cards_nilfgaard": "nilfgaard",
        "cards_monsters": "monsters",
        "cards_scoiatael": "scoiatael",
        "cards_neutral": "neutral"
    }
    
    faction = faction_map.get(query.data)
    if not faction:
        await query.edit_message_text("❌ Ошибка выбора фракции")
        return
    
    result = call_backend(f"/api/cards?faction={faction}&limit=20")
    
    if "cards" in result:
        cards = result["cards"]
    elif "error" in result:
        await query.edit_message_text(f"❌ Ошибка загрузки карт: {result['error']}")
        return
    else:
        cards = []
    
    if cards:
        # Карты по категориям
        categories = {}
        for card in cards:
            category = card.get("category_display", "Другие")
            if category not in categories:
                categories[category] = []
            categories[category].append(card)
        
        # Названия фракций
        faction_names = {
            "north": "🛡️ СЕВЕРНЫЕ КОРОЛЕВСТВА",
            "nilfgaard": "⚫ НИЛЬФГААРД", 
            "monsters": "👹 ЧУДОВИЩА",
            "scoiatael": "🌿 СКОЯТАЭЛИ",
            "neutral": "⚪ НЕЙТРАЛЬНЫЕ"
        }
        
        text = f"*{faction_names.get(faction, faction.upper())}*\n"
        text += f"*Всего карт:* {len(cards)}\n\n"
        
        # Порядок категорий для отображения
        category_order = ["Лидер 👑", "Герой 🦸", "Юнит ⚔️", "Специальная ✨", "Погода 🌨️"]
        
        for category_name in category_order:
            if category_name in categories and categories[category_name]:
                cat_cards = categories[category_name]
                text += f"*{category_name}:*\n"
                
                for card in cat_cards[:10]:  # Ограничено кол-во
                    power_display = card.get("power_display", f"{card.get('power', 0)}💪")
                    text += f"• *{card['name']}* - {power_display}\n"
                
                if len(cat_cards) > 10:
                    text += f"  ... и ещё {len(cat_cards) - 10} карт\n"
                
                text += "\n"
        
        keyboard = [
            [InlineKeyboardButton("⬅️ НАЗАД", callback_data="menu_cards"),
             InlineKeyboardButton("🏠 ГЛАВНАЯ", callback_data="menu_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text[:4000],  # Ограничение Telegram =(
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    else:
        await query.edit_message_text(f"❌ В фракции {faction} пока нет карт")

async def cards_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика карт"""
    query = update.callback_query
    await query.answer()
    
    result = call_backend("/api/cards/stats")
    
    if result and not "error" in result:
        text = "📊 *СТАТИСТИКА КАРТ*\n\n"
        
        if "by_category" in result and result["by_category"]:
            text += "*ПО КАТЕГОРИЯМ:*\n"
            for cat in result["by_category"]:
                cat_name = cat.get('category', 'Другие')
                count = cat.get('count', 0)
                avg_power = cat.get('avg_power', 0)
                text += f"• {cat_name}: {count} карт (ср. сила: {avg_power:.1f})\n"
            text += "\n"
        
        if "by_faction" in result and result["by_faction"]:
            text += "*ПО ФРАКЦИЯМ:*\n"
            for fac in result["by_faction"]:
                faction_names = {
                    "north": "🛡️ Северные",
                    "nilfgaard": "⚫ Нильфгаард",
                    "monsters": "👹 Чудовища", 
                    "scoiatael": "🌿 Скоятаэли",
                    "neutral": "⚪ Нейтральные"
                }
                fac_name = faction_names.get(fac.get('faction', ''), fac.get('faction', 'Другие'))
                count = fac.get('count', 0)
                avg_power = fac.get('avg_power', 0)
                text += f"• {fac_name}: {count} карт (ср. сила: {avg_power:.1f})\n"
        
        keyboard = [
            [InlineKeyboardButton("🔄 ОБНОВИТЬ", callback_data="cards_stats"),
             InlineKeyboardButton("⬅️ К КАРТАМ", callback_data="menu_cards")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    else:
        error_msg = "❌ Статистика карт временно недоступна"
        if "error" in result:
            error_msg += f"\n{result['error']}"
        
        keyboard = [
            [InlineKeyboardButton("🔄 ПОВТОРИТЬ", callback_data="cards_stats"),
             InlineKeyboardButton("⬅️ НАЗАД", callback_data="menu_cards")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            error_msg,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

async def menu_ranking_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Рейтинг игроков"""
    query = update.callback_query
    await query.answer()
    
    result = call_backend("/api/players?limit=10&order_by=rating_desc")
    
    if isinstance(result, list) and len(result) > 0:
        text = "🏆 *ТОП-10 ИГРОКОВ ПО РЕЙТИНГУ*\n\n"
        
        for i, player in enumerate(result, 1):
            medal = ""
            if i == 1: medal = "🥇"
            elif i == 2: medal = "🥈"
            elif i == 3: medal = "🥉"
            else: medal = f"{i}."
            
            username = player['username'].replace('*', '\\*').replace('_', '\\_')
            win_rate = player.get('win_rate', 0)
            text += f"{medal} *{username}*\n"
            text += f"   Рейтинг: {player['rating']}⭐\n"
            text += f"   Игр: {player['games_played']} | Побед: {player['games_won']} ({win_rate}%)\n\n"
        
        user = query.from_user
        player_info = get_player_info(user.id)
        
        if player_info:
            # Позиция игрока в рейтинге
            player_position = None
            for i, player in enumerate(result, 1):
                if player["telegram_id"] == user.id:
                    player_position = i
                    break
            
            if player_position:
                text += f"*ВАША ПОЗИЦИЯ:* #{player_position}\n"
                text += f"Рейтинг: {player_info['rating']}⭐\n"
            else:
                text += f"*ВАШ РЕЙТИНГ:* {player_info['rating']}⭐\n"
        
        keyboard = [
            [InlineKeyboardButton("🔄 ОБНОВИТЬ", callback_data="menu_ranking")],
            [InlineKeyboardButton("🏠 ГЛАВНАЯ", callback_data="menu_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    else:
        await query.edit_message_text(
            "❌ Не удалось загрузить рейтинг. Попробуйте позже.",
            parse_mode='Markdown'
        )

async def menu_website_info_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Информация о сайте"""
    query = update.callback_query
    await query.answer()
    
    text = f"""🌐 *Информация о веб-интерфейсе*

*Ссылка на сайт:*
`{WEB_URL}`

*Как войти:*
1. Откройте ссылку в браузере
2. Введите ваш Telegram ID: `{query.from_user.id}`
3. Нажмите "Войти"

*Функции сайта:*
• 🎮 Создание новой игры
• 🤖 Игра против AI разных уровней
• 📊 Подробная статистика
• 🃏 Просмотр всех карт

*Ваш Telegram ID для входа:*
`{query.from_user.id}`"""
    
    keyboard = [
        [InlineKeyboardButton("⬅️ НАЗАД", callback_data="menu_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def menu_help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Меню помощи"""
    query = update.callback_query
    await query.answer()
    
    help_text = f"""🎴 *Simplified Gwent - Помощь*

*Основные команды:*
/start - Главное меню
/stats - Моя статистика
/cards - Просмотр карт
/ranking - Рейтинг игроков
/help - Эта справка

*Как начать играть:*
1. Используйте /start для регистрации
2. Перейдите на сайт: {WEB_URL}
3. Войдите по вашему Telegram ID: `{query.from_user.id}`
4. Нажмите "НОВАЯ ИГРА" на сайте

*Правила игры:*
• Игра состоит из раундов
• Карты имеют силу (💪) и способности
• Побеждает игрок с большей суммарной силой

*Ссылка на сайт:* {WEB_URL}"""
    
    keyboard = [
        [InlineKeyboardButton("🌐 ИНФОРМАЦИЯ О САЙТЕ", callback_data="menu_website_info")],
        [InlineKeyboardButton("🏠 ГЛАВНАЯ", callback_data="menu_main")]
    ]
    
    await query.edit_message_text(
        help_text,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Главный обработчик callback запросов"""
    query = update.callback_query
    data = query.data
    
    if data == "menu_main":
        await menu_main_callback(update, context)
    elif data == "menu_stats":
        await menu_stats_callback(update, context)
    elif data == "menu_cards":
        await menu_cards_callback(update, context)
    elif data == "menu_ranking":
        await menu_ranking_callback(update, context)
    elif data == "menu_help":
        await menu_help_callback(update, context)
    elif data == "menu_website_info":
        await menu_website_info_callback(update, context)
    
    elif data.startswith("cards_"):
        if data in ["cards_north", "cards_nilfgaard", "cards_monsters", "cards_scoiatael", "cards_neutral"]:
            await cards_faction_callback(update, context)
        elif data == "cards_stats":
            await cards_stats_callback(update, context)
    
    else:
        await query.answer("❌ Неизвестная команда")

# ==================== ЗАПУСК БОТА ====================

def main():
    """Основная функция запуска бота"""
    logger.info("🤖 Запускаю Telegram Bot...")
    
    # Спавн приложения
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Обработчики команд
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("cards", cards_command))
    application.add_handler(CommandHandler("ranking", ranking_command))
    application.add_handler(CommandHandler("help", help_command))
    
    # Обработчик callback запросов
    application.add_handler(CallbackQueryHandler(callback_handler))
    
    logger.info("✅ Telegram Bot готов к работе!")
    logger.info(f"🌐 Веб-интерфейс доступен по адресу: {WEB_URL}")
    logger.info(f"🔗 API доступен по адресу: {BACKEND_URL}")
    
    # ВЫПУСКАЕМ ЧУДОВИЩЕ
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()