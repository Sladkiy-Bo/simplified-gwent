"""
AI для игры в Gwent
"""

import random
from typing import List, Dict

class GwentAI:
    def __init__(self, difficulty="medium"):
        self.difficulty = difficulty
        self.strategies = {
            "easy": self.easy_strategy,
            "medium": self.medium_strategy, 
            "hard": self.hard_strategy
        }
    
    def choose_move(self, game_state: Dict, ai_hand: List[int], played_cards: List[Dict]) -> Dict:
        """Выбрать ход для AI"""
        strategy = self.strategies.get(self.difficulty, self.medium_strategy)
        return strategy(game_state, ai_hand, played_cards)
    
    def easy_strategy(self, game_state, ai_hand, played_cards):
        """Лёгкий AI: случайные ходы"""
        if not ai_hand:
            return {"action": "pass"}
        
        # Случайная карта
        card_id = random.choice(ai_hand)
        
        # Случайный ряд
        rows = ["melee", "ranged", "siege"]
        row = random.choice(rows)
        
        return {
            "action": "play_card",
            "card_id": card_id,
            "row": row
        }
    
    def medium_strategy(self, game_state, ai_hand, played_cards):
        """Средний AI: базовая стратегия"""
        if not ai_hand:
            return {"action": "pass"}
        
        # Инфа о картах
        from .main import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Самая сильная
        strongest_card = None
        strongest_power = -1
        
        for card_id in ai_hand:
            cursor.execute("SELECT power FROM cards WHERE id = ?", (card_id,))
            result = cursor.fetchone()
            if result and result["power"] > strongest_power:
                strongest_power = result["power"]
                strongest_card = card_id
        
        conn.close()
        
        if not strongest_card:
            return self.easy_strategy(game_state, ai_hand, played_cards)
        
        # Ряд с наименьшей силой
        rows_power = {
            "melee": sum(c.get("power", 0) for c in played_cards if c.get("row") == "melee"),
            "ranged": sum(c.get("power", 0) for c in played_cards if c.get("row") == "ranged"),
            "siege": sum(c.get("power", 0) for c in played_cards if c.get("row") == "siege")
        }
        
        # Находим ряд с минимальной силой
        weakest_row = min(rows_power, key=rows_power.get)
        
        return {
            "action": "play_card",
            "card_id": strongest_card,
            "row": weakest_row
        }
    
    def hard_strategy(self, game_state, ai_hand, played_cards):
        """Сложный AI: продвинутая стратегия"""
        # TODO: более сложная логика
        # 1. Анализ карт противника
        # 2. Сохранение сильных карт на поздние раунды
        # 3. Использование спецспособностей
        
        # Пока используем улучшенную среднюю стратегию
        if random.random() < 0.3:  # 30% шанс использовать улучшенную логику
            return self.medium_strategy(game_state, ai_hand, played_cards)
        else:
            # Иногда пропускает ход, чтобы сохранить карты
            if len(ai_hand) > 3 and random.random() < 0.4:
                return {"action": "pass"}
            else:
                return self.medium_strategy(game_state, ai_hand, played_cards)