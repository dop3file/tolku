# Tolku - Система обработки аудио и анализа дневника

Система для автоматической обработки аудиозаписей дневника: транскрибация речи в текст и анализ через LLM с извлечением привычек, событий и тегов.

## Архитектура

- **REST API** (FastAPI) - загрузка аудиофайлов и получение результатов
- **Очередь сообщений** (FastStream + RabbitMQ/Kafka) - асинхронная обработка задач
- **Worker** - обработка аудио: транскрибация и анализ
- **База данных** (SQLite/PostgreSQL) - хранение задач и результатов

## Структура проекта

```
tolku/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI приложение
│   ├── config.py            # Конфигурация
│   ├── utils.py             # Утилиты
│   ├── worker.py            # Worker для обработки задач
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py        # API endpoints
│   ├── models/
│   │   ├── __init__.py
│   │   ├── database.py      # Настройка БД
│   │   └── audio_task.py    # Модель задачи
│   └── services/
│       ├── __init__.py
│       ├── transcription.py # Сервис транскрибации
│       ├── analysis.py      # Сервис анализа LLM
│       └── queue.py         # Сервис очереди
├── docker-compose.yml       # Docker Compose конфигурация
├── pyproject.toml           # Poetry конфигурация
├── Makefile                 # Удобные команды
├── main.py                  # Legacy скрипт для локальной обработки
├── requirements.txt
└── README.md
```

## Установка

1. **Установите зависимости через Poetry:**

```bash
poetry install
```

Или через pip:
```bash
pip install -r requirements.txt
pip install -e ./app/GigaAM
```

2. **Настройте переменные окружения (опционально):**

Скопируйте `.env.example` в `.env` и настройте:
```bash
cp .env.example .env
```

Или экспортируйте переменные:
```bash
export MODEL_LLM="qwen2.5:7b"
export DATABASE_URL="postgresql+asyncpg://tolku:tolku@localhost:5432/tolku"
export RABBITMQ_URL="amqp://guest:guest@localhost:5672/"
export MESSAGE_BROKER="rabbitmq"
export UPLOAD_DIR="./uploads"
```

## Запуск

### 1. Запустите сервисы через Docker Compose

```bash
# Запустить все сервисы (PostgreSQL + RabbitMQ)
make services-up

# Или отдельно:
make postgres-up      # PostgreSQL
make rabbitmq-up      # RabbitMQ
```

**PostgreSQL:**
- Хост: localhost:5432
- База данных: tolku
- Пользователь/Пароль: tolku/tolku

**RabbitMQ:**
- Веб-интерфейс: http://localhost:15672 (guest/guest)

### 2. Запустите API сервер

```bash
poetry run python -m app.main
```

Или через uvicorn напрямую:
```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Или используйте Makefile:
```bash
make api
```

API будет доступен по адресу: http://localhost:8000
Документация: http://localhost:8000/docs

### 3. Запустите Worker

В отдельном терминале:

```bash
poetry run python -m app.worker
```

Или используйте Makefile:
```bash
make worker
```

## Аутентификация

API использует JWT аутентификацию. Сначала зарегистрируйтесь и получите токен:

```bash
# Регистрация
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "email": "user@example.com", "password": "password123"}'

# Вход
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user&password=password123"
```

Подробнее см. [AUTH.md](AUTH.md)

## Использование API

### Загрузка аудиофайла

```bash
# Сначала получите токен через /api/v1/auth/login
TOKEN="your-jwt-token-here"

curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test.wav"
```

Ответ:
```json
{
  "task_id": 1,
  "filename": "test.wav",
  "status": "pending",
  "created_at": "2026-02-01T12:00:00"
}
```

### Проверка статуса задачи

```bash
curl "http://localhost:8000/api/v1/tasks/1" \
  -H "Authorization: Bearer $TOKEN"
```

Ответ (завершено):
```json
{
  "id": 1,
  "filename": "test.wav",
  "status": "completed",
  "transcript": "Сегодня я бегал...",
  "analysis": {
    "summary": "...",
    "habits": [...],
    "events": [...],
    "tags": [...]
  }
}
```

### Список задач

```bash
curl "http://localhost:8000/api/v1/tasks?skip=0&limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

**Важно:** Каждый пользователь видит только свои задачи.

## Локальная обработка (legacy)

Для локальной обработки без API и очереди:

```bash
python main.py
```

## Конфигурация привычек

Привычки настраиваются в `app/config.py`:

```python
HABITS_CONFIG = {
    "Спорт": "бег, зарядка, зал, тренировка...",
    "Чтение": "книга, читал, аудиокнига...",
    # ...
}
```

## Разработка

### Структура модулей

- **`app/services/transcription.py`** - Транскрибация через GigaAM
- **`app/services/analysis.py`** - Анализ текста через Ollama LLM
- **`app/services/queue.py`** - Отправка задач в очередь
- **`app/worker.py`** - Обработчик задач из очереди
- **`app/api/routes.py`** - REST API endpoints

### Добавление новых эндпоинтов

Добавьте новые маршруты в `app/api/routes.py`:

```python
@router.get("/new-endpoint")
async def new_endpoint():
    return {"message": "Hello"}
```

## Troubleshooting

1. **Ошибка подключения к RabbitMQ/Kafka:**
   - Убедитесь, что брокер запущен
   - Проверьте URL в переменных окружения

2. **Ошибка загрузки модели GigaAM:**
   - Убедитесь, что GigaAM установлен: `pip install -e ./GigaAM`
   - Проверьте наличие CUDA (для GPU) или используйте CPU

3. **Ошибка подключения к Ollama:**
   - Убедитесь, что Ollama запущен: `ollama serve`
   - Проверьте наличие модели: `ollama list`

## Лицензия

MIT
