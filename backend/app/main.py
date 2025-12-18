import sqlite3
import json
import logging
import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import random

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Simplified Gwent API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

DATABASE_PATH = os.getenv("DATABASE_PATH", "/app/database/gwent.db")

class PlayerCreate(BaseModel):
    telegram_id: int
    username: str

class GameCreate(BaseModel):
    player_telegram_id: int
    opponent_type: str = "ai_easy"

class CardPlay(BaseModel):
    game_id: int
    player_telegram_id: int
    card_id: int
    row: Optional[str] = "melee"

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def execute_query(query, params=(), fetch_one=False, fetch_all=False):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        if fetch_one:
            result = cursor.fetchone()
        elif fetch_all:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.lastrowid
        conn.close()
        return result
    except Exception as e:
        conn.close()
        raise HTTPException(500, f"Database error: {str(e)}")

@app.get("/")
def root():
    return {"message": "Simplified Gwent API", "status": "running"}

@app.get("/health")
def health_check():
    try:
        execute_query("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except:
        return {"status": "unhealthy", "database": "error"}

@app.get("/api/auth")
def authenticate_user(telegram_id: int = Query(...)):
    player = execute_query("SELECT id, telegram_id, username, rating, games_played, games_won, games_lost FROM players WHERE telegram_id = ?", (telegram_id,), fetch_one=True)
    if player:
        return {"authenticated": True, "player": dict(player)}
    return {"authenticated": False}

@app.get("/api/players")
def get_players(telegram_id: Optional[int] = None, limit: int = 100, order_by: str = "rating_desc"):
    order_clause = {
        "rating_desc": "ORDER BY rating DESC",
        "games_desc": "ORDER BY games_played DESC",
        "wins_desc": "ORDER BY games_won DESC",
        "name_asc": "ORDER BY username ASC"
    }.get(order_by, "ORDER BY rating DESC")
    query = f"""
        SELECT id, telegram_id, username, rating, games_played, games_won, games_lost
        FROM players WHERE telegram_id > 0 {order_clause} LIMIT ?
    """
    params = (limit,)
    if telegram_id:
        query = f"SELECT * FROM players WHERE telegram_id = ? {order_clause} LIMIT ?"
        params = (telegram_id, limit)
    players = execute_query(query, params, fetch_all=True)
    result = []
    for p in players:
        win_rate = (p["games_won"] / p["games_played"] * 100) if p["games_played"] > 0 else 0
        result.append({
            "id": p["id"],
            "telegram_id": p["telegram_id"],
            "username": p["username"],
            "rating": p["rating"],
            "games_played": p["games_played"],
            "games_won": p["games_won"],
            "games_lost": p["games_lost"],
            "win_rate": round(win_rate, 1)
        })
    return result

@app.post("/api/players")
def create_or_get_player(player: PlayerCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM players WHERE telegram_id = ?", (player.telegram_id,))
    existing = cursor.fetchone()
    if existing:
        conn.close()
        return {"status": "exists", "player": dict(existing)}
    cursor.execute("INSERT INTO players (telegram_id, username, rating) VALUES (?, ?, 1000)", (player.telegram_id, player.username))
    player_id = cursor.lastrowid
    cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
    new_player = cursor.fetchone()
    conn.commit()
    conn.close()
    return {"status": "created", "player": dict(new_player)}

@app.get("/api/cards")
def get_cards(faction: Optional[str] = None, category: Optional[str] = None, limit: int = 100, search: Optional[str] = None):
    query = "SELECT * FROM cards WHERE 1=1"
    params = []
    if faction:
        query += " AND faction = ?"
        params.append(faction)
    if category:
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    query += " ORDER BY faction, category, name LIMIT ?"
    params.append(limit)
    cards = execute_query(query, tuple(params), fetch_all=True)
    category_names = {
        'leader': 'Лидер 👑',
        'hero': 'Герой 🦸',
        'unit': 'Юнит ⚔️',
        'special': 'Специальная ✨',
        'weather': 'Погода 🌨️'
    }
    faction_names = {
        'north': 'Северные королевства 🛡️',
        'nilfgaard': 'Нильфгаард ⚫',
        'monsters': 'Чудовища 👹',
        'scoiatael': "Скоя'таэли 🌿",
        'neutral': 'Нейтральные ⚪'
    }
    result = []
    for card in cards:
        result.append({
            "id": card["id"],
            "name": card["name"],
            "faction": card["faction"],
            "faction_display": faction_names.get(card["faction"], card["faction"]),
            "category": card["category"],
            "category_display": category_names.get(card["category"], card["category"]),
            "power": card["power"],
            "ability": card.get("ability", ""),
            "description": card.get("description", ""),
            "image_url": card["image_url"],
            "power_display": f"{card['power']}💪" if card['power'] > 0 else "🌨️"
        })
    return {"cards": result}

@app.get("/api/cards/{card_id}")
def get_card_by_id(card_id: int):
    card = execute_query("SELECT * FROM cards WHERE id = ?", (card_id,), fetch_one=True)
    if not card:
        raise HTTPException(404, "Card not found")
    category_names = {
        'leader': 'Лидер 👑',
        'hero': 'Герой 🦸',
        'unit': 'Юнит ⚔️',
        'special': 'Специальная ✨',
        'weather': 'Погода 🌨️'
    }
    faction_names = {
        'north': 'Северные королевства 🛡️',
        'nilfgaard': 'Нильфгаард ⚫',
        'monsters': 'Чудовища 👹',
        'scoiatael': "Скоя'таэли 🌿",
        'neutral': 'Нейтральные ⚪'
    }
    return {
        "id": card["id"],
        "name": card["name"],
        "faction": card["faction"],
        "faction_display": faction_names.get(card["faction"], card["faction"]),
        "category": card["category"],
        "category_display": category_names.get(card["category"], card["category"]),
        "power": card["power"],
        "ability": card["ability"],
        "description": card["description"],
        "image_url": card["image_url"],
        "power_display": f"{card['power']}💪" if card['power'] > 0 else "🌨️"
    }

@app.post("/api/games/create")
def create_new_game(game_data: GameCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM players WHERE telegram_id = ?", (game_data.player_telegram_id,))
    player = cursor.fetchone()
    if not player:
        conn.close()
        raise HTTPException(404, "Player not found")
    player_id = player["id"]
    ai_difficulty = {
        "ai_easy": 1,
        "ai_medium": 2,
        "ai_hard": 3
    }.get(game_data.opponent_type, 2)
    cursor.execute("SELECT id FROM players WHERE id = ?", (ai_difficulty,))
    ai = cursor.fetchone()
    if not ai:
        conn.close()
        raise HTTPException(404, "AI player not found")
    ai_id = ai["id"]
    cursor.execute("""
        INSERT INTO games (player1_id, player2_id, status, created_at, current_turn, current_round)
        VALUES (?, ?, 'active', ?, ?, 1)
    """, (player_id, ai_id, datetime.now().isoformat(), player_id))
    game_id = cursor.lastrowid
    cursor.execute("SELECT id FROM cards ORDER BY RANDOM() LIMIT 10")
    player_cards = cursor.fetchall()
    player_hand = [card["id"] for card in player_cards]
    cursor.execute("SELECT id FROM cards ORDER BY RANDOM() LIMIT 10")
    ai_cards = cursor.fetchall()
    ai_hand = [card["id"] for card in ai_cards]
    cursor.execute("""
        INSERT INTO game_states (game_id, player_id, cards_in_hand, cards_played, graveyard)
        VALUES (?, ?, ?, ?, ?)
    """, (game_id, player_id, json.dumps(player_hand), json.dumps([]), json.dumps([])))
    cursor.execute("""
        INSERT INTO game_states (game_id, player_id, cards_in_hand, cards_played, graveyard)
        VALUES (?, ?, ?, ?, ?)
    """, (game_id, ai_id, json.dumps(ai_hand), json.dumps([]), json.dumps([])))
    conn.commit()
    conn.close()
    return {"status": "created", "game_id": game_id, "player_id": player_id}

@app.get("/api/games/{game_id}")
def get_game_state(game_id: int, player_telegram_id: Optional[int] = None):
    game = execute_query("""
        SELECT g.*, p1.username as player1_name, p2.username as player2_name
        FROM games g
        JOIN players p1 ON g.player1_id = p1.id
        JOIN players p2 ON g.player2_id = p2.id
        WHERE g.id = ?
    """, (game_id,), fetch_one=True)
    if not game:
        raise HTTPException(404, "Game not found")
    player_states = execute_query("SELECT * FROM game_states WHERE game_id = ?", (game_id,), fetch_all=True)
    states = {}
    for state in player_states:
        states[state["player_id"]] = {
            "cards_in_hand": json.loads(state["cards_in_hand"]) if state["cards_in_hand"] else [],
            "cards_played": json.loads(state["cards_played"]) if state["cards_played"] else [],
            "graveyard": json.loads(state["graveyard"]) if state["graveyard"] else [],
            "hand_size": len(json.loads(state["cards_in_hand"])) if state["cards_in_hand"] else 0
        }
    player_hand = None
    if player_telegram_id is not None:
        player_db_id = execute_query("SELECT id FROM players WHERE telegram_id = ?", (player_telegram_id,), fetch_one=True)
        if player_db_id:
            for state in player_states:
                if state["player_id"] == player_db_id["id"]:
                    player_hand = json.loads(state["cards_in_hand"]) if state["cards_in_hand"] else []
                    break
    player1_score = sum(card.get("power", 0) for card in states.get(game["player1_id"], {}).get("cards_played", []) if isinstance(card, dict))
    player2_score = sum(card.get("power", 0) for card in states.get(game["player2_id"], {}).get("cards_played", []) if isinstance(card, dict))
    return {
        "game": {
            "id": game["id"],
            "player1_id": game["player1_id"],
            "player1_name": game["player1_name"],
            "player2_id": game["player2_id"],
            "player2_name": game["player2_name"],
            "player1_score": player1_score,
            "player2_score": player2_score,
            "current_turn": game["current_turn"],
            "current_round": game["current_round"],
            "status": game["status"],
            "created_at": game["created_at"]
        },
        "states": states,
        "player_hand": player_hand
    }

@app.post("/api/games/pass")
def pass_turn(play: CardPlay):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM games WHERE id = ? AND status = 'active'", (play.game_id,))
    game = cursor.fetchone()
    if not game:
        conn.close()
        raise HTTPException(404, "Game not found")
    cursor.execute("SELECT id FROM players WHERE telegram_id = ?", (play.player_telegram_id,))
    player_row = cursor.fetchone()
    if not player_row:
        conn.close()
        raise HTTPException(404, "Player not found")
    player_id = player_row["id"]
    if player_id != game["current_turn"]:
        conn.close()
        raise HTTPException(400, "Not your turn")
    opponent_id = game["player2_id"] if player_id == game["player1_id"] else game["player1_id"]
    cursor.execute("UPDATE games SET current_turn = ? WHERE id = ?", (opponent_id, play.game_id))
    conn.commit()
    conn.close()
    return {"status": "passed"}

def get_round_winner(game):
    if game["player1_score"] > game["player2_score"]:
        return game["player1_id"]
    elif game["player2_score"] > game["player1_score"]:
        return game["player2_id"]
    return None

def advance_round(game_id, game):
    cr = game["current_round"]
    rw = get_round_winner(game)
    with get_db_connection() as conn:
        cur = conn.cursor()
        if cr == 1:
            cur.execute("UPDATE games SET round1_winner = ? WHERE id = ?", (rw, game_id))
        elif cr == 2:
            cur.execute("UPDATE games SET round2_winner = ? WHERE id = ?", (rw, game_id))
        wins_p1 = sum(1 for r in [game["round1_winner"], game["round2_winner"], rw] if r == game["player1_id"])
        wins_p2 = sum(1 for r in [game["round1_winner"], game["round2_winner"], rw] if r == game["player2_id"])
        if wins_p1 >= 2:
            cur.execute("UPDATE games SET status = 'finished', winner_id = ? WHERE id = ?", (game["player1_id"], game_id))
            return
        if wins_p2 >= 2:
            cur.execute("UPDATE games SET status = 'finished', winner_id = ? WHERE id = ?", (game["player2_id"], game_id))
            return
        new_round = cr + 1
        cur.execute("""
            UPDATE games SET current_round = ?, player1_score = 0, player2_score = 0,
                             current_turn = ?, round1_winner = ?, round2_winner = ?
            WHERE id = ?
        """, (new_round, game["player1_id"], game["round1_winner"], game["round2_winner"], game_id))
        cur.execute("UPDATE game_states SET cards_played = '[]' WHERE game_id = ?", (game_id,))
        conn.commit()

@app.post("/api/games/{game_id}/play")
def play_card(game_id: int, play: CardPlay):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM games WHERE id = ? AND status = 'active'", (game_id,))
    game = cursor.fetchone()
    if not game:
        conn.close()
        raise HTTPException(404, "Game not found or not active")
    cursor.execute("SELECT id FROM players WHERE telegram_id = ?", (play.player_telegram_id,))
    player = cursor.fetchone()
    if not player:
        conn.close()
        raise HTTPException(404, "Player not found")
    player_id = player["id"]
    if player_id != game["current_turn"]:
        conn.close()
        raise HTTPException(400, "Not your turn")
    cursor.execute("SELECT * FROM game_states WHERE game_id = ? AND player_id = ?", (game_id, player_id))
    player_state = cursor.fetchone()
    if not player_state:
        conn.close()
        raise HTTPException(404, "Player state not found")
    cursor.execute("SELECT * FROM cards WHERE id = ?", (play.card_id,))
    card = cursor.fetchone()
    if not card:
        conn.close()
        raise HTTPException(404, "Card not found")
    cards_in_hand = json.loads(player_state["cards_in_hand"]) if player_state["cards_in_hand"] else []
    if play.card_id not in cards_in_hand:
        conn.close()
        raise HTTPException(400, "Card not in hand")
    cards_in_hand.remove(play.card_id)
    cards_played = json.loads(player_state["cards_played"]) if player_state["cards_played"] else []
    cards_played.append({
        "card_id": play.card_id,
        "card_name": card["name"],
        "row": play.row,
        "power": card["power"],
        "ability": card["ability"],
        "ability_desc": card["description"],
        "played_at": datetime.now().isoformat()
    })
    cursor.execute("""
        UPDATE game_states 
        SET cards_in_hand = ?, cards_played = ?
        WHERE game_id = ? AND player_id = ?
    """, (json.dumps(cards_in_hand), json.dumps(cards_played), game_id, player_id))
    player_score = sum(c.get("power", 0) for c in cards_played)
    opponent_id = game["player2_id"] if player_id == game["player1_id"] else game["player1_id"]
    if player_id == game["player1_id"]:
        cursor.execute("UPDATE games SET player1_score = ?, current_turn = ? WHERE id = ?", (player_score, opponent_id, game_id))
    else:
        cursor.execute("UPDATE games SET player2_score = ?, current_turn = ? WHERE id = ?", (player_score, opponent_id, game_id))
    conn.commit()
    conn.close()
    game = execute_query("SELECT * FROM games WHERE id = ?", (game_id,), fetch_one=True)
    if game["current_round"] > 1:
        player_states = execute_query("SELECT * FROM game_states WHERE game_id = ?", (game_id,), fetch_all=True)
        p1_state = next((s for s in player_states if s["player_id"] == game["player1_id"]), None)
        p2_state = next((s for s in player_states if s["player_id"] == game["player2_id"]), None)
        if p1_state and p2_state:
            p1_played = json.loads(p1_state["cards_played"])
            p2_played = json.loads(p2_state["cards_played"])
            if len(p1_played) == 0 and len(p2_played) == 0:
                advance_round(game_id, game)
    return {
        "status": "played",
        "card": {"id": card["id"], "name": card["name"], "power": card["power"]},
        "player_hand": cards_in_hand,
        "player_score": player_score
    }

@app.get("/api/games")
def get_games(player_telegram_id: Optional[int] = None, status: Optional[str] = None, limit: int = 20):
    if player_telegram_id:
        player = execute_query("SELECT id FROM players WHERE telegram_id = ?", (player_telegram_id,), fetch_one=True)
        if not player:
            return {"games": []}
        player_id = player["id"]
        query = """
            SELECT g.*, p1.username as player1_name, p2.username as player2_name
            FROM games g
            JOIN players p1 ON g.player1_id = p1.id
            JOIN players p2 ON g.player2_id = p2.id
            WHERE (g.player1_id = ? OR g.player2_id = ?)
        """
        params = (player_id, player_id)
        if status:
            query += " AND g.status = ?"
            params = params + (status,)
        query += " ORDER BY g.created_at DESC LIMIT ?"
        params = params + (limit,)
    else:
        query = """
            SELECT g.*, p1.username as player1_name, p2.username as player2_name
            FROM games g
            JOIN players p1 ON g.player1_id = p1.id
            JOIN players p2 ON g.player2_id = p2.id
            WHERE 1=1
        """
        params = ()
        if status:
            query += " AND g.status = ?"
            params = (status,)
        query += " ORDER BY g.created_at DESC LIMIT ?"
        params = params + (limit,)
    games = execute_query(query, params, fetch_all=True)
    result = []
    for game in games:
        result.append({
            "id": game["id"],
            "player1_id": game["player1_id"],
            "player1_name": game["player1_name"],
            "player2_id": game["player2_id"],
            "player2_name": game["player2_name"],
            "player1_score": game["player1_score"],
            "player2_score": game["player2_score"],
            "current_round": game["current_round"],
            "status": game["status"],
            "winner_id": game["winner_id"],
            "created_at": game["created_at"]
        })
    return {"games": result}

@app.get("/api/stats")
def get_system_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM players WHERE telegram_id > 0")
    total_players = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM cards")
    total_cards = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM games")
    total_games = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM games WHERE status = 'active'")
    active_games = cursor.fetchone()[0]
    cursor.execute("SELECT username, rating, games_played, games_won FROM players WHERE telegram_id > 0 ORDER BY rating DESC LIMIT 5")
    top_players = cursor.fetchall()
    conn.close()
    return {
        "system": {
            "total_players": total_players,
            "total_cards": total_cards,
            "total_games": total_games,
            "active_games": active_games
        },
        "top_players": [
            {"username": p[0], "rating": p[1], "games_played": p[2], "games_won": p[3]} for p in top_players
        ]
    }