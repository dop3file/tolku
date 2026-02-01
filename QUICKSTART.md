# Быстрый старт

## Установка зависимостей

```bash
# Установите через Poetry (рекомендуется)
poetry install

# Или через pip
pip install -r requirements.txt
pip install -e ./app/GigaAM
```

## Запуск сервисов (Docker Compose)

```bash
# Запустить все сервисы (PostgreSQL + RabbitMQ)
make services-up

# Или запустить отдельно:
make postgres-up      # PostgreSQL
make rabbitmq-up      # RabbitMQ

# Проверка подключений
make postgres-check   # Проверить PostgreSQL
make rabbitmq-check   # Проверить RabbitMQ
```

**PostgreSQL:**
- Хост: localhost:5432
- База данных: tolku
- Пользователь: tolku
- Пароль: tolku

**RabbitMQ:**
- Веб-интерфейс: http://localhost:15672 (guest/guest)
- AMQP порт: 5672

## Запуск приложения

### 1. Примените миграции базы данных (если нужно)

Если вы обновили модели базы данных или это первый запуск после изменений:

```bash
# Способ 1: Через psql (рекомендуется)
./scripts/migrate_db_psql.sh

# Способ 2: Через Python скрипт
make migrate
```

Подробнее см. [MIGRATIONS.md](MIGRATIONS.md)

### 2. Запустите API сервер (терминал 1)

```bash
# Через Makefile
make api

# Или через Poetry
poetry run python -m app.main

# Или через uvicorn напрямую
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API будет доступен на: http://localhost:8000
Документация: http://localhost:8000/docs

### 3. Запустите Worker (терминал 2)

```bash
# Через Makefile
make worker

# Или через Poetry
poetry run python -m app.worker
```

## Тестирование

### Загрузка файла через curl

```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test.wav"
```

### Проверка статуса

```bash
curl "http://localhost:8000/api/v1/tasks/1"
```

### Через веб-интерфейс

Откройте http://localhost:8000/docs и используйте интерактивную документацию Swagger.

## Переменные окружения

Создайте файл `.env` (опционально):

```bash
MODEL_LLM=qwen2.5:7b
DATABASE_URL=postgresql://tolku:tolku@localhost:5432/tolku
RABBITMQ_URL=amqp://guest:guest@localhost:5672/
MESSAGE_BROKER=rabbitmq
UPLOAD_DIR=./uploads
```
