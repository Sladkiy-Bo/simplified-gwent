# Simplified Gwent - Упрощенная карточная игра

## Описание проекта
Упрощенная версия карточной игры Gwent (из вселенной Ведьмака) с возможностью игры через Telegram бот и веб-интерфейс.

## Технологии
- **Backend**: FastAPI (Python)
- **Database**: SQLite
- **Telegram Bot**: python-telegram-bot
- **Web Interface**: Streamlit
- **Containerization**: Docker + Docker Compose
- **AI Worker**: Python (логика игры против ИИ)

## Быстрый запуск

### Предварительные требования
- Docker и Docker Compose установлены
- Telegram Bot Token (от @BotFather)

### Шаги запуска
1. Клонировать репозиторий
2. Создать файл `.env` на основе `.env.example`
3. Запустить: `docker-compose up --build`

### Доступ к сервисам
- **Бэкенд API**: http://localhost:8000
- **Веб-интерфейс**: http://localhost:8501
- **Документация API**: http://localhost:8000/docs

## Структура проекта
simplified-gwent/
├── backend/ # FastAPI сервер
├── bot/ # Telegram бот
├── web/ # Streamlit веб-интерфейс
├── worker/ # Воркер для логики игры
├── database/ # База данных и инициализация
└── docs/ # Документация

## Команды разработки
```bash
# Запуск всего проекта
docker-compose up --build

# Запуск в фоновом режиме
docker-compose up -d

# Остановка проекта
docker-compose down

# Просмотр логов
docker-compose logs -f

# Пересборка конкретного сервиса
docker-compose up --build backend
