# API Endpoints

## Публичные endpoints

### `GET /`
Корневой endpoint с информацией об API.

**Ответ:**
```json
{
  "message": "Tolku API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

### `GET /health`
Health check endpoint.

**Ответ:**
```json
{
  "status": "ok"
}
```

## Аутентификация

### `POST /api/v1/auth/register`
Регистрация нового пользователя.

**Тело запроса:**
```json
{
  "username": "testuser",
  "email": "test@example.com",
  "password": "securepassword123"
}
```

**Валидация:**
- Username не может быть пустым
- Email должен быть валидным и не пустым
- Пароль должен содержать минимум 6 символов
- Username и email должны быть уникальными

**Ответ:**
```json
{
  "id": 1,
  "username": "testuser",
  "email": "test@example.com",
  "telegram_user_id": null,
  "telegram_username": null,
  "telegram_first_name": null,
  "telegram_last_name": null,
  "display_name": "testuser",
  "created_at": "2026-02-01T12:00:00"
}
```

### `POST /api/v1/auth/login`
Вход пользователя и получение JWT токена.

**Тело запроса (form-data):**
```
username=testuser&password=securepassword123
```

**Особенности:**
- Telegram пользователи не могут войти через этот endpoint
- Для Telegram пользователей используйте `/api/v1/auth/telegram`

**Ответ:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### `POST /api/v1/auth/telegram`
Аутентификация через Telegram Web App.

**Тело запроса:**
```json
{
  "init_data": "user=...&auth_date=...&hash=..."
}
```

**Ответ:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### `GET /api/v1/auth/me`
Получение информации о текущем пользователе.

**Требуется аутентификация:** Да

**Ответ:**
```json
{
  "id": 1,
  "username": "testuser",
  "email": "test@example.com",
  "telegram_user_id": null,
  "telegram_username": null,
  "telegram_first_name": null,
  "telegram_last_name": null,
  "display_name": "testuser",
  "created_at": "2026-02-01T12:00:00"
}
```

## Работа с задачами

### `POST /api/v1/upload`
Загрузка аудиофайла и создание задачи на обработку.

**Требуется аутентификация:** Да

**Тело запроса:** multipart/form-data
- `file`: аудиофайл (wav, mp3, m4a, ogg, flac, webm)

**Валидация:**
- Файл не может быть пустым
- Максимальный размер: 100 MB
- Поддерживаемые форматы: wav, mp3, m4a, ogg, flac, webm

**Ответ:**
```json
{
  "task_id": 1,
  "filename": "test.wav",
  "status": "pending",
  "created_at": "2026-02-01T12:00:00"
}
```

### `GET /api/v1/tasks/{task_id}`
Получение информации о задаче.

**Требуется аутентификация:** Да

**Особенности:**
- Пользователь может видеть только свои задачи
- Если задача завершена, возвращается transcript и analysis
- Если задача провалилась, возвращается error

**Ответ (завершенная задача):**
```json
{
  "id": 1,
  "filename": "test.wav",
  "status": "completed",
  "created_at": "2026-02-01T12:00:00",
  "updated_at": "2026-02-01T12:05:00",
  "transcript": "Текст транскрипции...",
  "analysis": {
    "habits": [...],
    "summary": "..."
  }
}
```

**Ответ (провалившаяся задача):**
```json
{
  "id": 1,
  "filename": "test.wav",
  "status": "failed",
  "created_at": "2026-02-01T12:00:00",
  "updated_at": "2026-02-01T12:01:00",
  "error": "Описание ошибки"
}
```

### `GET /api/v1/tasks`
Получение списка задач текущего пользователя.

**Требуется аутентификация:** Да

**Параметры запроса:**
- `skip`: количество пропущенных записей (по умолчанию: 0)
- `limit`: максимальное количество записей (по умолчанию: 100)

**Ответ:**
```json
[
  {
    "id": 1,
    "filename": "test.wav",
    "status": "completed",
    "created_at": "2026-02-01T12:00:00",
    "updated_at": "2026-02-01T12:05:00"
  },
  {
    "id": 2,
    "filename": "test2.wav",
    "status": "pending",
    "created_at": "2026-02-01T13:00:00",
    "updated_at": "2026-02-01T13:00:00"
  }
]
```

## Коды ошибок

- `400 Bad Request` - Неверные данные запроса
- `401 Unauthorized` - Требуется аутентификация или неверный токен
- `404 Not Found` - Ресурс не найден
- `413 Request Entity Too Large` - Файл слишком большой
- `500 Internal Server Error` - Внутренняя ошибка сервера
- `503 Service Unavailable` - Сервис недоступен (например, очередь сообщений)
