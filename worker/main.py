import time
import random
import json
import os
import sqlite3
from typing import Dict, List, Optional

DATABASE_PATH = os.getenv("DATABASE_PATH", "/app/database/gwent.db")
AI_PLAYER_IDS = {1: "ai_easy", 2: "ai_medium", 3: "ai_hard"}

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_active_ai_games() -> List[Dict]:
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT g.id, g.current_turn, g.player1_id, g.player2_id,
                   g.round1_winner, g.round2_winner, g.current_round,
                   g.player1_score, g.player2_score, g.status
            FROM games g
            JOIN players p ON g.current_turn = p.id
            WHERE g.status = 'active' AND p.id IN (1, 2, 3)
        """)
        return [dict(row) for row in cur.fetchall()]

def get_game_state(game_id: int) -> Optional[Dict]:
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM game_states WHERE game_id = ?", (game_id,))
        states_raw = cur.fetchall()
        return {s["player_id"]: dict(s) for s in states_raw}

def end_game(game_id: int, winner_id: int):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE games SET status = 'finished', winner_id = ?, finished_at = datetime('now') WHERE id = ?", (winner_id, game_id))
        cur.execute("UPDATE players SET games_played = games_played + 1 WHERE id IN (?, ?)", (winner_id, get_opponent_id(game_id, winner_id)))
        cur.execute("UPDATE players SET games_won = games_won + 1 WHERE id = ?", (winner_id,))
        cur.execute("UPDATE players SET games_lost = games_lost + 1 WHERE id = ?", (get_opponent_id(game_id, winner_id),))
        conn.commit()
    print(f"🎉 Игра {game_id} завершена! Победитель: игрок {winner_id}")

def get_opponent_id(game_id: int, player_id: int) -> int:
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT player1_id, player2_id FROM games WHERE id = ?", (game_id,))
        row = cur.fetchone()
        return row["player2_id"] if row["player1_id"] == player_id else row["player1_id"]

def both_players_passed(states: Dict, p1_id: int, p2_id: int) -> bool:
    p1_played = json.loads(states.get(p1_id, {}).get("cards_played", "[]"))
    p2_played = json.loads(states.get(p2_id, {}).get("cards_played", "[]"))
    return len(p1_played) == 0 and len(p2_played) == 0

def advance_to_next_round(game_id: int, game: Dict):
    cr = game["current_round"]
    p1s, p2s = game["player1_score"], game["player2_score"]
    p1i, p2i = game["player1_id"], game["player2_id"]
    rw = p1i if p1s > p2s else (p2i if p2s > p1s else None)
    with get_db() as conn:
        cur = conn.cursor()
        if cr == 1:
            cur.execute("UPDATE games SET round1_winner = ? WHERE id = ?", (rw, game_id))
        elif cr == 2:
            cur.execute("UPDATE games SET round2_winner = ? WHERE id = ?", (rw, game_id))
        wins_p1 = sum(1 for r in [game["round1_winner"], game["round2_winner"], rw] if r == p1i)
        wins_p2 = sum(1 for r in [game["round1_winner"], game["round2_winner"], rw] if r == p2i)
        if wins_p1 >= 2:
            end_game(game_id, p1i)
            return
        if wins_p2 >= 2:
            end_game(game_id, p2i)
            return
        new_round = cr + 1
        if new_round <= 3:
            cur.execute("UPDATE games SET current_round = ?, player1_score = 0, player2_score = 0, current_turn = ? WHERE id = ?", (new_round, p1i, game_id))
            cur.execute("UPDATE game_states SET cards_played = '[]' WHERE game_id = ?", (game_id,))
        else:
            w = p1i if wins_p1 > wins_p2 else (p2i if wins_p2 > wins_p1 else p1i)
            end_game(game_id, w)
        conn.commit()

def should_ai_pass(difficulty: str, hand: List[int], current_round: int, player_score: int, opponent_score: int) -> bool:
    if difficulty == "easy":
        return len(hand) == 0 or random.random() < 0.2
    elif difficulty == "medium":
        return len(hand) <= 2 or (current_round == 1 and player_score > opponent_score + 5)
    elif difficulty == "hard":
        if current_round == 1 and player_score > opponent_score + 3 and len(hand) > 4:
            return True
        if current_round == 2 and player_score > opponent_score and len(hand) > 3:
            return True
        return len(hand) == 0
    return False

def ai_choose_card_and_row(difficulty: str, hand: List[int], opponent_played: List[Dict]) -> tuple[int, str]:
    rows = ["melee", "ranged", "siege"]
    if difficulty == "easy":
        return random.choice(hand), random.choice(rows)
    card_powers = {}
    with get_db() as conn:
        cur = conn.cursor()
        for cid in hand:
            cur.execute("SELECT power FROM cards WHERE id = ?", (cid,))
            row = cur.fetchone()
            card_powers[cid] = row["power"] if row else 0
    opponent_rows = {r: 0 for r in rows}
    for card in opponent_played:
        if isinstance(card, dict):
            r = card.get("row", "melee")
            opponent_rows[r] += card.get("power", 0)
    if difficulty == "hard" and len(hand) > 5:
        sorted_hand = sorted(hand, key=lambda x: card_powers[x], reverse=True)
        card_id = random.choice(sorted_hand[1:3] if len(sorted_hand) > 3 else sorted_hand)
    else:
        card_id = max(hand, key=lambda x: card_powers[x])
    weakest_row = min(opponent_rows, key=opponent_rows.get)
    return card_id, weakest_row

def ai_make_move(game_id: int, ai_player_id: int, difficulty: str, game: Dict):
    states = get_game_state(game_id)
    if not states:
        return
    ai_state = states.get(ai_player_id)
    opponent_id = game["player1_id"] if ai_player_id == game["player2_id"] else game["player1_id"]
    opponent_state = states.get(opponent_id, {"cards_played": "[]"})
    ai_hand = json.loads(ai_state.get("cards_in_hand", "[]"))
    opponent_played = json.loads(opponent_state.get("cards_played", "[]"))
    ai_score = sum(c.get("power", 0) for c in json.loads(ai_state.get("cards_played", "[]")) if isinstance(c, dict))
    opponent_score = sum(c.get("power", 0) for c in opponent_played if isinstance(c, dict))
    if should_ai_pass(difficulty, ai_hand, game["current_round"], ai_score, opponent_score):
        next_player = opponent_id
        with get_db() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE games SET current_turn = ? WHERE id = ?", (next_player, game_id))
            conn.commit()
        print(f"🤖 AI ({difficulty}) пропустил ход в игре {game_id}")
        return
    if not ai_hand:
        next_player = opponent_id
        with get_db() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE games SET current_turn = ? WHERE id = ?", (next_player, game_id))
            conn.commit()
        return
    card_id, row = ai_choose_card_and_row(difficulty, ai_hand, opponent_played)
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name, power, ability, description FROM cards WHERE id = ?", (card_id,))
        card_row = cur.fetchone()
        card_name = card_row["name"] if card_row else f"Card #{card_id}"
        card_power = card_row["power"] if card_row else 0
        ability = card_row["ability"] if card_row else ""
        description = card_row["description"] if card_row else ""
        ai_hand.remove(card_id)
        ai_played = json.loads(ai_state.get("cards_played", "[]"))
        ai_played.append({
            "card_id": card_id,
            "card_name": card_name,
            "power": card_power,
            "row": row,
            "ability": ability,
            "ability_desc": description,
            "played_at": time.strftime("%Y-%m-%d %H:%M:%S")
        })
        new_score = sum(c.get("power", 0) for c in ai_played)
        cur.execute("UPDATE game_states SET cards_in_hand = ?, cards_played = ? WHERE game_id = ? AND player_id = ?", (json.dumps(ai_hand), json.dumps(ai_played), game_id, ai_player_id))
        if ai_player_id == game["player1_id"]:
            cur.execute("UPDATE games SET player1_score = ?, current_turn = ? WHERE id = ?", (new_score, opponent_id, game_id))
        else:
            cur.execute("UPDATE games SET player2_score = ?, current_turn = ? WHERE id = ?", (new_score, opponent_id, game_id))
        cur.execute("INSERT INTO game_moves (game_id, player_id, round_number, card_id, card_name, action_type, details) VALUES (?, ?, ?, ?, ?, ?, ?)", (game_id, ai_player_id, game["current_round"], card_id, card_name, "play_card", json.dumps({"row": row, "power": card_power})))
        conn.commit()
    print(f"✅ AI ({difficulty}) сыграл {card_name} ({card_power}💪) в ряд {row}")

def main():
    print("✅ Worker запущен. Обработка ходов AI...")
    while True:
        try:
            games = get_active_ai_games()
            for game in games:
                game_id = game["id"]
                ai_id = game["current_turn"]
                difficulty = AI_PLAYER_IDS.get(ai_id, "ai_medium")
                states = get_game_state(game_id)
                if not states:
                    continue
                with get_db() as conn:
                    cur = conn.cursor()
                    cur.execute("SELECT player1_id, player2_id FROM games WHERE id = ?", (game_id,))
                    g = cur.fetchone()
                    p1_id, p2_id = g["player1_id"], g["player2_id"]
                if both_players_passed(states, p1_id, p2_id):
                    advance_to_next_round(game_id, game)
                    continue
                ai_make_move(game_id, ai_id, difficulty, game)
                time.sleep(1.5)
            time.sleep(2)
        except Exception as e:
            print(f"⚠️ Ошибка: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()