import streamlit as st
import requests
import json
import os
import time

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

st.set_page_config(page_title="Simplified Gwent", page_icon="🎴", layout="wide")

def call_backend(endpoint, method="GET", data=None):
    url = f"{BACKEND_URL}{endpoint}"
    try:
        if method == "GET":
            response = requests.get(url, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=10)
        else:
            return {"error": "Method not supported"}
        if response.status_code == 200:
            try:
                return response.json()
            except ValueError:
                return {"error": "Invalid JSON", "text": response.text[:200]}
        else:
            return {"error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"error": f"Err: {type(e).__name__}"}

def init_session():
    if 'auth' not in st.session_state:
        st.session_state.auth = False
    if 'player' not in st.session_state:
        st.session_state.player = None
    if 'telegram_id' not in st.session_state:
        st.session_state.telegram_id = None
    if 'page' not in st.session_state:
        st.session_state.page = "auth"
    if 'game_id' not in st.session_state:
        st.session_state.game_id = None
    if 'selected_card' not in st.session_state:
        st.session_state.selected_card = None

def auth_page():
    st.title("🔐 Вход")
    tid = st.text_input("Ваш Telegram ID")
    if st.button("Войти") and tid.isdigit():
        r = call_backend(f"/api/auth?telegram_id={tid}")
        if r.get("authenticated"):
            st.session_state.auth = True
            st.session_state.player = r["player"]
            st.session_state.telegram_id = int(tid)
            st.session_state.page = "main"
            st.rerun()
    st.info("Напишите /start боту → скопируйте ID")

def main_page():
    if not st.session_state.auth:
        st.session_state.page = "auth"
        st.rerun()
    player = st.session_state.player
    with st.sidebar:
        st.title(f"👤 {player['username']}")
        st.metric("🏆 Рейтинг", player.get('rating', 1000))
        st.metric("🎮 Игр", player.get('games_played', 0))
        st.metric("✅ Побед", player.get('games_won', 0))
    st.title(f"🎴 Привет, {player['username']}!")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🎮 НОВАЯ ИГРА", type="primary"):
            st.session_state.page = "new_game"
            st.rerun()
    with col2:
        if st.button("📊 СТАТИСТИКА"):
            st.session_state.page = "stats"
            st.rerun()
    with col3:
        if st.button("🃏 КАРТЫ"):
            st.session_state.page = "cards"
            st.rerun()

def new_game_page():
    st.title("🎮 Новая игра")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("#### 🤖 ЛЁГКИЙ (800)")
        if st.button("Играть", key="easy"):
            create_game("ai_easy")
    with col2:
        st.markdown("#### 🤖 СРЕДНИЙ (1000)")
        if st.button("Играть", key="medium"):
            create_game("ai_medium")
    with col3:
        st.markdown("#### 🤖 СЛОЖНЫЙ (1200)")
        if st.button("Играть", key="hard"):
            create_game("ai_hard")
    if st.button("⬅️ Назад"):
        st.session_state.page = "main"
        st.rerun()

def create_game(difficulty):
    r = call_backend("/api/games/create", "POST", {
        "player_telegram_id": st.session_state.telegram_id,
        "opponent_type": difficulty
    })
    if r.get("status") == "created":
        st.session_state.game_id = r["game_id"]
        st.session_state.page = "game"
        st.rerun()
    else:
        st.error(f"❌ {r.get('error', 'неизвестно')}")

def render_row(cards, title, color):
    if not cards:
        st.markdown(f"<div style='background:{color};padding:8px;border-radius:4px;'>{title}: (пусто)</div>", unsafe_allow_html=True)
        return
    total = sum(c.get("power", 0) for c in cards if isinstance(c, dict))
    st.markdown(f"<div style='background:{color};padding:8px;border-radius:4px;'><b>{title}</b> — {total}💪</div>", unsafe_allow_html=True)
    for card in cards:
        if isinstance(card, dict):
            ability = f" • {card.get('ability_desc', '')}" if card.get("ability_desc") else ""
            st.caption(f"→ {card['card_name']} ({card.get('power', 0)}💪){ability}")

def game_page():
    game_id = st.session_state.game_id
    tid = st.session_state.telegram_id
    if not game_id:
        st.session_state.page = "main"
        st.rerun()
        return

    r = call_backend(f"/api/games/{game_id}?player_telegram_id={tid}")
    if "error" in r:
        st.error("❌ Игра не найдена")
        st.session_state.page = "main"
        st.rerun()
        return

    game = r["game"]
    states = r["states"]
    player_hand = r.get("player_hand") or []

    your_id = game["player1_id"] if game["player1_name"] == st.session_state.player["username"] else game["player2_id"]
    opponent_id = game["player2_id"] if your_id == game["player1_id"] else game["player1_id"]
    your_state = states.get(your_id, {})
    opp_state = states.get(opponent_id, {})

    your_melee = [c for c in your_state.get("cards_played", []) if isinstance(c, dict) and c.get("row") == "melee"]
    your_ranged = [c for c in your_state.get("cards_played", []) if isinstance(c, dict) and c.get("row") == "ranged"]
    your_siege = [c for c in your_state.get("cards_played", []) if isinstance(c, dict) and c.get("row") == "siege"]
    your_graveyard = your_state.get("graveyard", [])

    opp_melee = [c for c in opp_state.get("cards_played", []) if isinstance(c, dict) and c.get("row") == "melee"]
    opp_ranged = [c for c in opp_state.get("cards_played", []) if isinstance(c, dict) and c.get("row") == "ranged"]
    opp_siege = [c for c in opp_state.get("cards_played", []) if isinstance(c, dict) and c.get("row") == "siege"]
    opp_graveyard = opp_state.get("graveyard", [])

    your_score = game["player1_score"] if your_id == game["player1_id"] else game["player2_score"]
    opp_score = game["player2_score"] if your_id == game["player1_id"] else game["player1_score"]

    st.title("🎲 Игра")
    st.caption(f"Раунд: {game['current_round']}, Ход: {'Ваш' if game['current_turn'] == your_id else 'AI'}")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader(f"Вы: {game['player1_name'] if your_id == game['player1_id'] else game['player2_name']}")
        st.metric("Счёт", your_score)
        render_row(your_melee, "⚔️ Ближний бой", "#e3f2fd")
        render_row(your_ranged, "🏹 Дальний бой", "#e8f5e9")
        render_row(your_siege, "🏯 Осада", "#f3e5f5")
        if your_graveyard:
            st.markdown("<div style='background:#ffebee;padding:8px;border-radius:4px;'><b>💀 Кладбище</b></div>", unsafe_allow_html=True)
            for card in your_graveyard[-3:]:
                st.caption(f"→ {card.get('card_name', '??')}")
    with col2:
        st.subheader(f"AI: {game['player2_name'] if your_id == game['player1_id'] else game['player1_name']}")
        st.metric("Счёт", opp_score)
        render_row(opp_melee, "⚔️ Ближний бой", "#e3f2fd")
        render_row(opp_ranged, "🏹 Дальний бой", "#e8f5e9")
        render_row(opp_siege, "🏯 Осада", "#f3e5f5")
        if opp_graveyard:
            st.markdown("<div style='background:#ffebee;padding:8px;border-radius:4px;'><b>💀 Кладбище</b></div>", unsafe_allow_html=True)
            for card in opp_graveyard[-3:]:
                st.caption(f"→ {card.get('card_name', '??')}")

    if game["status"] == "finished":
        winner = game["player1_name"] if game["winner_id"] == game["player1_id"] else game["player2_name"]
        st.success(f"🏆 Игра окончена! Победил: **{winner}**")
        if st.button("🏠 В меню"):
            st.session_state.page = "main"
            st.rerun()
        return

    st.divider()
    st.subheader("Ваша рука")
    if player_hand:
        for card_id in player_hand:
            card_res = call_backend(f"/api/cards/{card_id}")
            if "error" not in card_res:
                btn_text = f"🃏 {card_res['name']} — {card_res['power_display']}"
                if card_res.get("ability"):
                    btn_text += f" | {card_res['ability']}"
                if st.button(btn_text, key=f"play_{card_id}"):
                    st.session_state.selected_card = card_id
                    st.rerun()
    else:
        st.info("В руке нет карт")

    if st.session_state.selected_card:
        card_id = st.session_state.selected_card
        card_res = call_backend(f"/api/cards/{card_id}")
        if "error" not in card_res:
            st.info(f"**Выбрана:** {card_res['name']} — {card_res['power_display']}\n\n{card_res.get('description', '')}")
            row = st.radio("Выберите ряд", ["melee", "ranged", "siege"], format_func=lambda x: {"melee": "⚔️ Ближний", "ranged": "🏹 Дальний", "siege": "🏯 Осада"}[x], horizontal=True)
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Играть", key="confirm_play"):
                    res = call_backend(f"/api/games/{game_id}/play", "POST", {
                        "game_id": game_id,
                        "player_telegram_id": tid,
                        "card_id": card_id,
                        "row": row
                    })
                    if "error" in res:
                        st.error(f"❌ {res['error']}")
                    else:
                        st.success(f"✅ Сыграно: {card_res['name']}")
                    st.session_state.selected_card = None
                    time.sleep(1)
                    st.rerun()
            with col2:
                if st.button("❌ Отмена"):
                    st.session_state.selected_card = None
                    st.rerun()

    if st.button("⏭️ Пропустить ход"):
        res = call_backend("/api/games/pass", "POST", {
            "game_id": game_id,
            "player_telegram_id": tid
        })
        if "error" in res:
            st.error(f"❌ {res['error']}")
        else:
            st.success("✅ Ход пропущен")
        st.rerun()

    if game["current_turn"] != your_id:
        st.info("⏳ Ход AI... Подождите 2 сек.")
        time.sleep(2)
        st.rerun()

    if st.button("🔄 Обновить"):
        st.rerun()
    if st.button("🏠 В меню"):
        st.session_state.page = "main"
        st.rerun()

def stats_page():
    player = st.session_state.player
    st.title("📊 Статистика")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🏆 Рейтинг", player.get('rating', 1000))
    with col2:
        st.metric("🎮 Игр", player.get('games_played', 0))
    with col3:
        st.metric("✅ Побед", player.get('games_won', 0))
    with col4:
        st.metric("❌ Поражений", player.get('games_lost', 0))
    if st.button("⬅️ Назад"):
        st.session_state.page = "main"
        st.rerun()

def cards_page():
    st.title("🃏 Карты (120)")
    r = call_backend("/api/cards?limit=100")
    if "cards" in r:
        cards = r["cards"]
        for i in range(0, len(cards), 3):
            cols = st.columns(3)
            for j, card in enumerate(cards[i:i+3]):
                with cols[j]:
                    img_url = card.get("image_url") or f"https://via.placeholder.com/150x200/4A4A4A/FFFFFF?text={card['name'][:10]}"
                    try:
                        st.image(img_url, width=120)
                    except:
                        st.image("https://via.placeholder.com/150x200/4A4A4A/FFFFFF?text=No+Image", width=120)
                    st.markdown(f"**{card['name']}**")
                    st.caption(card['faction_display'])
                    st.write(card['power_display'])
                    if card.get("ability"):
                        st.caption(f"✨ {card['ability']}")
                    if card.get("description"):
                        st.caption(card["description"])
            st.divider()
    if st.button("⬅️ Назад"):
        st.session_state.page = "main"
        st.rerun()

def main():
    init_session()
    pages = {
        "auth": auth_page,
        "main": main_page,
        "new_game": new_game_page,
        "game": game_page,
        "stats": stats_page,
        "cards": cards_page
    }
    page_func = pages.get(st.session_state.page, auth_page)
    page_func()

if __name__ == "__main__":
    main()