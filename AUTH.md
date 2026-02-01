# JWT Аутентификация

## Способы аутентификации

1. **Обычная регистрация/вход** - через username и password
2. **Telegram Web App** - через Telegram initData (см. [TELEGRAM_AUTH.md](TELEGRAM_AUTH.md))

## Обычная регистрация пользователя

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "securepassword123"
  }'
```

Ответ:
```json
{
  "id": 1,
  "username": "testuser",
  "email": "test@example.com",
  "created_at": "2026-02-01T12:00:00"
}
```

## Вход и получение токена

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=testuser&password=securepassword123"
```

Ответ:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

## Использование токена

Все защищенные endpoints требуют заголовок `Authorization: Bearer <token>`:

```bash
# Загрузка файла
curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -F "file=@test.wav"

# Получение списка задач
curl "http://localhost:8000/api/v1/tasks" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

# Получение информации о текущем пользователе
curl "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

## Защищенные endpoints

Все следующие endpoints требуют аутентификации:
- `POST /api/v1/upload` - загрузка аудиофайла
- `GET /api/v1/tasks` - список задач пользователя
- `GET /api/v1/tasks/{task_id}` - информация о задаче
- `GET /api/v1/auth/me` - информация о текущем пользователе

## Публичные endpoints

- `POST /api/v1/auth/register` - регистрация (обычная)
- `POST /api/v1/auth/login` - вход (обычный)
- `POST /api/v1/auth/telegram` - аутентификация через Telegram Web App
- `GET /health` - health check
- `GET /` - информация об API

## Telegram Web App

Для аутентификации через Telegram Web App см. [TELEGRAM_AUTH.md](TELEGRAM_AUTH.md)

## Безопасность

- Пароли хешируются с помощью bcrypt
- JWT токены имеют срок действия (по умолчанию 7 дней)
- Каждый пользователь видит только свои задачи
- SECRET_KEY должен быть изменен в продакшене
