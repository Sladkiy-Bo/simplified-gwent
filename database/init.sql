-- ============================================
-- SIMPLIFIED GWENT - ПОЛНАЯ БАЗА ДАННЫХ
-- ============================================


-- Очисткастарых таблиц
DROP TABLE IF EXISTS game_states;
DROP TABLE IF EXISTS player_decks;
DROP TABLE IF EXISTS game_moves;
DROP TABLE IF EXISTS games;
DROP TABLE IF EXISTS cards;
DROP TABLE IF EXISTS players;

-- 1. Таблица игроков
CREATE TABLE players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE,
    username TEXT NOT NULL,
    rating INTEGER DEFAULT 1000,
    games_played INTEGER DEFAULT 0,
    games_won INTEGER DEFAULT 0,
    games_lost INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Таблица карт (с категориями)
CREATE TABLE cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    faction TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('unit', 'hero', 'special', 'leader', 'weather')),
    power INTEGER NOT NULL,
    ability TEXT,
    description TEXT,
    image_url TEXT,
    UNIQUE(name, faction)
);

-- 3. Таблица игр
CREATE TABLE games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player1_id INTEGER NOT NULL,
    player2_id INTEGER,
    player1_score INTEGER DEFAULT 0,
    player2_score INTEGER DEFAULT 0,
    current_turn INTEGER DEFAULT 1,
    current_round INTEGER DEFAULT 1,
    round1_winner INTEGER,
    round2_winner INTEGER,
    round3_winner INTEGER,
    status TEXT DEFAULT 'waiting' CHECK(status IN ('waiting', 'active', 'finished', 'cancelled')),
    winner_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    FOREIGN KEY (player1_id) REFERENCES players(id),
    FOREIGN KEY (player2_id) REFERENCES players(id),
    FOREIGN KEY (winner_id) REFERENCES players(id)
);

-- 4. Таблица состояний игры
CREATE TABLE game_states (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL,
    player_id INTEGER NOT NULL,
    cards_in_hand TEXT, -- JSON список ID карт
    cards_played TEXT, -- JSON список ID карт
    leader_played BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES games(id),
    FOREIGN KEY (player_id) REFERENCES players(id)
);

-- 5. Таблица ходов
CREATE TABLE game_moves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL,
    player_id INTEGER NOT NULL,
    round_number INTEGER NOT NULL,
    card_id INTEGER,
    card_name TEXT,
    action_type TEXT NOT NULL,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES games(id),
    FOREIGN KEY (player_id) REFERENCES players(id),
    FOREIGN KEY (card_id) REFERENCES cards(id)
);

-- 6. Таблица колод игроков
CREATE TABLE player_decks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER NOT NULL,
    deck_name TEXT DEFAULT 'Основная колода',
    card_ids TEXT NOT NULL, -- JSON список ID карт (25 карт)
    faction TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (player_id) REFERENCES players(id)
);

-- ============================================
-- 120 КАРТ - ЗАПОЛНЕНИЕ
-- ============================================

-- СЕВЕРНЫЕ КОРОЛЕВСТВА (25 карт)
INSERT INTO cards (name, faction, category, power, ability, description) VALUES
('Фольтест: Король Темерии', 'north', 'leader', 0, 'clear_weather', 'Очищает все погодные эффекты'),
('Радовид: Справедливый', 'north', 'leader', 0, 'draw_2', 'Добирает 2 дополнительные карты'),
('Весемир', 'north', 'hero', 5, 'flexible', 'Может быть сыграна в ближний или дальний бой'),
('Золтан', 'north', 'hero', 5, 'double_power', 'Удваивает силу при наличии другой карты Золтан'),
('Вернон Роше', 'north', 'hero', 10, 'immunity', 'Иммунитет к спецэффектам'),
('Синие Полоски Коммандос', 'north', 'unit', 4, 'boost_comrades', 'Усиливает всех Синих Полосок на поле'),
('Темерская Пехота', 'north', 'unit', 1, 'revive_4', 'Может воскресить карту с силой до 4'),
('Королевская Гвардия', 'north', 'unit', 5, 'boost_melee', 'Увеличивает силу всех карт ближнего боя на 1'),
('Каэдвенский Кавалерист', 'north', 'unit', 5, 'none', 'Без особых способностей'),
('Крингфридские Лучники', 'north', 'unit', 5, 'boost_archers', 'Усиливает всех Крингфридских Лучников'),
('Аретузские Лучники', 'north', 'unit', 4, 'none', 'Без особых способностей'),
('Ведьмак Школы Волка', 'north', 'unit', 6, 'destroy_strongest', 'Уничтожает самую сильную карту противника'),
('Каэдвенский Осадный Эксперт', 'north', 'unit', 6, 'boost_siege', 'Увеличивает силу всех осадных карт на 1'),
('Требушет', 'north', 'unit', 6, 'none', 'Без особых способностей'),
('Баллиста', 'north', 'unit', 6, 'none', 'Без особых способностей'),
('Осадная Башня', 'north', 'unit', 6, 'none', 'Без особых способностей'),
('Командир Роты', 'north', 'special', 0, 'double_row', 'Удваивает силу всего ряда'),
('Адреналин', 'north', 'special', 0, 'keep_card', 'Сохраняет карту на следующий раунд'),
('Промокательная Бумага', 'north', 'special', 0, 'return_to_hand', 'Возвращает карту с поля в руку'),
('Принц Стэннис', 'north', 'unit', 7, 'spy_draw_2', 'Кладется на сторону противника, вы добираете 2 карты'),
('Сигизмунд Дийкстра', 'north', 'unit', 4, 'spy_draw_1', 'Кладется на сторону противника, вы добираете 1 карту'),
('Молотобоец', 'north', 'unit', 3, 'none', 'Без особых способностей'),
('Темерский Лучник', 'north', 'unit', 4, 'none', 'Без особых способностей'),
('Реденский Воин', 'north', 'unit', 5, 'none', 'Без особых способностей'),
('Штурмовая Группа', 'north', 'unit', 6, 'boost_self_2', 'Увеличивает свою силу на 2 при розыгрыше');

-- НИЛЬФГААРД (25 карт)
INSERT INTO cards (name, faction, category, power, ability, description) VALUES
('Эмгыр вар Эмрейс', 'nilfgaard', 'leader', 0, 'redraw_3', 'Позволяет перебрать 3 карты'),
('Менно Коехорн', 'nilfgaard', 'leader', 0, 'destroy_spy', 'Уничтожает шпиона на вашей стороне'),
('Вильгефорц', 'nilfgaard', 'hero', 10, 'destroy_strongest_all', 'Уничтожает самые сильные карты на всех рядах'),
('Лето из Гулеты', 'nilfgaard', 'hero', 10, 'immunity', 'Иммунитет к спецэффектам'),
('Имперская Гвардия', 'nilfgaard', 'unit', 3, 'boost_guards', 'Усиливает всех гвардейцев'),
('Черная Пехота', 'nilfgaard', 'unit', 3, 'none', 'Без особых способностей'),
('Имперский Офицер', 'nilfgaard', 'unit', 1, 'revive_6', 'Может воскресить карту с силой до 6'),
('Имперский Лучник', 'nilfgaard', 'unit', 3, 'boost_archers', 'Усиливает всех лучников'),
('Нильфгаардский Арбалетчик', 'nilfgaard', 'unit', 5, 'none', 'Без особых способностей'),
('Имперский Осадный Мастер', 'nilfgaard', 'unit', 6, 'boost_siege', 'Увеличивает силу всех осадных карт на 1'),
('Имперская Катапульта', 'nilfgaard', 'unit', 8, 'none', 'Без особых способностей'),
('Имперская Поддержка', 'nilfgaard', 'special', 0, 'double_row', 'Удваивает силу всего ряда'),
('Имперская Тактика', 'nilfgaard', 'special', 0, 'return_to_hand', 'Возвращает карту с поля в руку'),
('Шпион Империи', 'nilfgaard', 'unit', 5, 'spy_draw_1', 'Кладется на сторону противника, вы добираете 1 карту'),
('Имперский Эмиссар', 'nilfgaard', 'unit', 6, 'spy_draw_2', 'Кладется на сторону противника, вы добираете 2 карты'),
('Каноник Веррье', 'nilfgaard', 'unit', 10, 'spy_draw_3', 'Кладется на сторону противника, вы добираете 3 карты'),
('Имперская Гвардия Дайхо', 'nilfgaard', 'unit', 4, 'revive_any', 'Может воскресить любую карту'),
('Нильфгаардский Кавалерист', 'nilfgaard', 'unit', 5, 'flexible', 'Может быть сыграна в ближний или дальний бой'),
('Альба Дивизия', 'nilfgaard', 'unit', 3, 'boost_neighbors', 'Усиливает соседние карты на 1'),
('Имперский Инженер', 'nilfgaard', 'unit', 2, 'repair', 'Восстанавливает разрушенную осадную машину'),
('Вико Медик', 'nilfgaard', 'unit', 1, 'revive_3', 'Может воскресить карту с силой до 3'),
('Имперский Шпион', 'nilfgaard', 'unit', 4, 'reveal_hand', 'Показывает случайную карту из руки противника'),
('Императорская Лейб-Гвардия', 'nilfgaard', 'unit', 6, 'immunity', 'Иммунитет к спецэффектам'),
('Нильфгаардский Дипломат', 'nilfgaard', 'unit', 3, 'cancel_ability', 'Отменяет способность карты противника'),
('Осадной Таран', 'nilfgaard', 'unit', 7, 'destroy_wall', 'Уничтожает укрепление');

-- ЧУДОВИЩА (25 карт)
INSERT INTO cards (name, faction, category, power, ability, description) VALUES
('Эредин: Король Дикой Охоты', 'monsters', 'leader', 0, 'frost', 'Накладывает мороз на ряд ближнего боя'),
('Дагон', 'monsters', 'leader', 0, 'fog', 'Накладывает туман на ряд дальнего боя'),
('Имлерих', 'monsters', 'hero', 10, 'immunity', 'Иммунитет к спецэффектам'),
('Караван', 'monsters', 'hero', 10, 'summon_dwarves', 'Призывает всех Карликов из колоды'),
('Селено Гарпия', 'monsters', 'unit', 2, 'summon_harpies', 'Призывает всех Гарпий из колоды'),
('Вампир: Каттан', 'monsters', 'unit', 6, 'summon_vampires', 'Призывает всех Вампиров из колоды'),
('Грифон', 'monsters', 'unit', 4, 'summon_griffins', 'Призывает всех Грифонов из колоды'),
('Ведьмак: Кошмар', 'monsters', 'unit', 5, 'destroy_strongest', 'Уничтожает самую сильную карту противника'),
('Стая Воронов', 'monsters', 'special', 0, 'double_row', 'Удваивает силу всего ряда'),
('Лунный Свет', 'monsters', 'special', 0, 'return_to_hand', 'Возвращает карту с поля в руку'),
('Пожиратель Трупов', 'monsters', 'unit', 1, 'revive_monster', 'Может воскресить карту чудовища'),
('Допплер', 'monsters', 'unit', 5, 'copy_ability', 'Копирует способность последней сыгранной карты'),
('Морозный Призрак', 'monsters', 'unit', 4, 'apply_frost', 'Накладывает мороз на ряд ближнего боя'),
('Туманный Призрак', 'monsters', 'unit', 4, 'apply_fog', 'Накладывает туман на ряд дальнего боя'),
('Лесная Баба', 'monsters', 'unit', 6, 'flexible', 'Может быть сыграна в ближний или дальний бой'),
('Полуночка', 'monsters', 'unit', 4, 'none', 'Без особых способностей'),
('Ледяной Гигант', 'monsters', 'unit', 6, 'frost_immunity', 'Иммунитет к морозу'),
('Циклоп', 'monsters', 'unit', 7, 'none', 'Без особых способностей'),
('Арах', 'monsters', 'unit', 3, 'summon_arachs', 'Призывает всех Арахов'),
('Гуль', 'monsters', 'unit', 4, 'eat_graveyard', 'Пожирает карту с кладбища'),
('Кикимора', 'monsters', 'unit', 5, 'weaken_row', 'Ослабляет весь ряд противника на 1'),
('Голем', 'monsters', 'unit', 8, 'none', 'Без особых способностей'),
('Призрак', 'monsters', 'unit', 3, 'return_from_graveyard', 'Возвращается из кладбища'),
('Оборотень', 'monsters', 'unit', 5, 'transform', 'Превращается в более сильное существо'),
('Баргест', 'monsters', 'unit', 4, 'scare', 'Заставляет противника сбросить карту');

-- СКОЯТАЭЛИ (25 карт)
INSERT INTO cards (name, faction, category, power, ability, description) VALUES
('Франческа Финдабаир', 'scoiatael', 'leader', 0, 'redraw_2', 'Позволяет перебрать 2 карты'),
('Эйтне', 'scoiatael', 'leader', 0, 'summon_card', 'Призывает одну карту из колоды'),
('Саския', 'scoiatael', 'hero', 10, 'destroy_row', 'Уничтожает весь ряд противника'),
('Ярпен Зигрин', 'scoiatael', 'hero', 5, 'boost_dwarves', 'Усиливает всех гномов'),
('Врихеддская Пехота', 'scoiatael', 'unit', 4, 'flexible', 'Может быть сыграна в ближний или дальний бой'),
('Дол Блатанский Защитник', 'scoiatael', 'unit', 5, 'boost_melee', 'Увеличивает силу всех карт ближнего боя на 1'),
('Гномья Пехота', 'scoiatael', 'unit', 3, 'boost_dwarves', 'Усиливает всех гномов'),
('Дол Блатанский Лучник', 'scoiatael', 'unit', 4, 'boost_archers', 'Усиливает всех лучников'),
('Врихеддский Лучник', 'scoiatael', 'unit', 5, 'flexible', 'Может быть сыграна в ближний или дальний бой'),
('Хавкаренский Лучник', 'scoiatael', 'unit', 6, 'none', 'Без особых способностей'),
('Эльфийская Катапульта', 'scoiatael', 'unit', 6, 'none', 'Без особых способностей'),
('Гномья Осадная Машина', 'scoiatael', 'unit', 7, 'none', 'Без особых способностей'),
('Лесная Засада', 'scoiatael', 'special', 0, 'double_row', 'Удваивает силу всего ряда'),
('Эльфийская Магия', 'scoiatael', 'special', 0, 'return_to_hand', 'Возвращает карту с поля в руку'),
('Партизан', 'scoiatael', 'unit', 4, 'any_row', 'Может быть сыграна в любой ряд'),
('Дриада', 'scoiatael', 'unit', 5, 'revive_elf', 'Может воскресить карту эльфа или дриады'),
('Снайпер Скоятаэли', 'scoiatael', 'unit', 3, 'destroy_strongest_row', 'Уничтожает самую сильную карту в ряду'),
('Диверсант', 'scoiatael', 'unit', 2, 'spy_draw_1', 'Кладется на сторону противника, вы добираете 1 карту'),
('Дол Блатанский Разведчик', 'scoiatael', 'unit', 6, 'scout', 'Разведчик - видит карты противника'),
('Эльфийский Воин', 'scoiatael', 'unit', 4, 'none', 'Без особых способностей'),
('Гном-Кузнец', 'scoiatael', 'unit', 2, 'repair_equipment', 'Ремонтирует оборудование'),
('Лесной Дух', 'scoiatael', 'unit', 5, 'heal_allies', 'Лечит союзников'),
('Страж Леса', 'scoiatael', 'unit', 6, 'protect_row', 'Защищает ряд от эффектов'),
('Эльфийский Маг', 'scoiatael', 'unit', 3, 'cast_spell', 'Накладывает случайный эффект'),
('Гном-Снайпер', 'scoiatael', 'unit', 4, 'precision_shot', 'Точный выстрел - игнорирует защиту');

-- НЕЙТРАЛЬНЫЕ (20 карт)
INSERT INTO cards (name, faction, category, power, ability, description) VALUES
('Геральт из Ривии', 'neutral', 'hero', 15, 'immunity', 'Ведьмак - иммунитет к спецэффектам'),
('Цири', 'neutral', 'hero', 15, 'return_to_hand_always', 'Дитя Старшей Крови - всегда возвращается в руку'),
('Йеннифэр из Венгерберга', 'neutral', 'hero', 10, 'revive_hero', 'Самая могущественная чародейка - воскрешает героя'),
('Трисс Меригольд', 'neutral', 'hero', 7, 'heal_all', 'Чародейка с добрым сердцем - лечит всех'),
('Лютик', 'neutral', 'hero', 7, 'boost_morale', 'Бард, способный на большее - повышает боевой дух'),
('Регис: Высший Вампир', 'neutral', 'hero', 10, 'drain_life', 'Высший вампир с моральными принципами - высасывает жизнь'),
('Ясная Погода', 'neutral', 'weather', 0, 'clear_weather', 'Убирает все погодные эффекты'),
('Мороз', 'neutral', 'weather', 0, 'frost_all', 'Устанавливает всем картам ближнего боя силу 1'),
('Туман', 'neutral', 'weather', 0, 'fog_all', 'Устанавливает всем картам дальнего боя силу 1'),
('Дождь', 'neutral', 'weather', 0, 'rain_all', 'Устанавливает всем осадным картам силу 1'),
('Горн Коммандо', 'neutral', 'special', 0, 'double_row', 'Удваивает силу всего ряда'),
('Медик', 'neutral', 'special', 0, 'revive_6', 'Может воскресить карту с силой до 6'),
('Приманка', 'neutral', 'special', 0, 'return_to_hand', 'Возвращает карту с поля в руку'),
('Ожог', 'neutral', 'special', 0, 'burn_strongest', 'Уничтожает самые сильные карты на всех рядах'),
('Дендроид', 'neutral', 'unit', 8, 'root', 'Древнее дерево-воин - укореняется'),
('Элементаль Огня', 'neutral', 'unit', 6, 'fire_blast', 'Уничтожает самую сильную карту в ряду'),
('Элементаль Воды', 'neutral', 'unit', 5, 'heal_5', 'Может воскресить карту с силой до 5'),
('Элементаль Земли', 'neutral', 'unit', 7, 'earth_shield', 'Непоколебимый как скала - защита'),
('Шпион', 'neutral', 'unit', 5, 'spy_draw_1', 'Кладется на сторону противника, вы добираете 1 карту'),
('Двойной Агент', 'neutral', 'unit', 7, 'spy_draw_2', 'Кладется на сторону противника, вы добираете 2 карты');

-- ИГРОКИ
INSERT INTO players (telegram_id, username, rating, games_played, games_won, games_lost) VALUES
(0, 'AI_Bot_Easy', 800, 0, 0, 0),           -- AI бот изи
(1, 'AI_Bot_Medium', 1000, 0, 0, 0),       -- AI бот медиум
(2, 'AI_Bot_Hard', 1200, 0, 0, 0);         -- AI бот хард

-- БАЗОВЫЕ КОЛОДЫ ДЛЯ AI
INSERT INTO player_decks (player_id, deck_name, card_ids, faction) VALUES
(1, 'AI Северная Колода', '[1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]', 'north'),
(2, 'AI Нильфгаард Колода', '[28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52]', 'nilfgaard'),
(3, 'AI Колода Чудовищ', '[53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77]', 'monsters');

-- ============================================
-- ИНДЕКСЫ ДЛЯ ПРОИЗВОДИТЕЛЬНОСТИ
-- ============================================
CREATE INDEX idx_players_telegram_id ON players(telegram_id);
CREATE INDEX idx_players_rating ON players(rating);
CREATE INDEX idx_cards_faction ON cards(faction);
CREATE INDEX idx_cards_category ON cards(category);
CREATE INDEX idx_games_status ON games(status);
CREATE INDEX idx_games_player1 ON games(player1_id);
CREATE INDEX idx_games_player2 ON games(player2_id);


-- заготовка для картинок (?)
ALTER TABLE cards ADD COLUMN image_url TEXT;


UPDATE cards SET image_url = 'https://gwent-cc.s3.amazonaws.com/images/cards/medium/' || 
    SUBSTR('000000' || id, -6) || '.jpg';



-- ============================================
-- ПРОВЕРочКА
-- ============================================
SELECT '✅ БАЗА ДАННЫХ СОЗДАНА УСПЕШНО!' as message;
SELECT '=== СТАТИСТИКА ===' as title;
SELECT 'Игроков: ' || COUNT(*) FROM players;
SELECT 'Карт: ' || COUNT(*) FROM cards;
SELECT '=== КАРТЫ ПО КАТЕГОРИЯМ ===' as title;
SELECT category, COUNT(*) as количество FROM cards GROUP BY category ORDER BY количество DESC;
SELECT '=== КАРТЫ ПО ФРАКЦИЯМ ===' as title;
SELECT faction, COUNT(*) as количество FROM cards GROUP BY faction ORDER BY количество DESC;



ALTER TABLE game_states ADD COLUMN graveyard TEXT DEFAULT '[]';
UPDATE game_states SET graveyard = '[]' WHERE graveyard IS NULL;