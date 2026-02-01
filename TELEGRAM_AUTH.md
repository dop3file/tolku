# Telegram Web App Аутентификация

## Настройка

1. Создайте бота через [@BotFather](https://t.me/BotFather) в Telegram
2. Получите токен бота
3. Установите переменную окружения:

```bash
export TELEGRAM_BOT_TOKEN="your-bot-token-from-botfather"
```

Или добавьте в `.env`:
```
TELEGRAM_BOT_TOKEN=your-bot-token-from-botfather
```

## Использование

### 1. В Telegram Web App

В вашем Telegram Web App получите `initData`:

```javascript
// В Telegram Web App
const initData = window.Telegram.WebApp.initData;
```

### 2. Отправка на сервер

```bash
curl -X POST "http://localhost:8000/api/v1/auth/telegram" \
  -H "Content-Type: application/json" \
  -d '{
    "init_data": "user=%7B%22id%22%3A123456789%2C%22first_name%22%3A%22John%22%2C%22last_name%22%3A%22Doe%22%2C%22username%22%3A%22johndoe%22%2C%22language_code%22%3A%22en%22%7D&auth_date=1234567890&hash=..."
  }'
```

Ответ:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
```

### 3. Использование токена

Используйте полученный токен как обычно:

```bash
TOKEN="your-jwt-token"

curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test.wav"
```

## Пример интеграции в HTML

```html
<!DOCTYPE html>
<html>
<head>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
</head>
<body>
    <script>
        const tg = window.Telegram.WebApp;
        tg.ready();
        
        // Получаем initData
        const initData = tg.initData;
        
        // Отправляем на сервер для аутентификации
        fetch('http://localhost:8000/api/v1/auth/telegram', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                init_data: initData
            })
        })
        .then(response => response.json())
        .then(data => {
            // Сохраняем токен
            localStorage.setItem('token', data.access_token);
            console.log('Аутентификация успешна!');
        })
        .catch(error => {
            console.error('Ошибка аутентификации:', error);
        });
    </script>
</body>
</html>
```

## Безопасность

- Подпись initData проверяется на сервере
- Только валидные данные от Telegram принимаются
- Пользователи автоматически создаются при первом входе
- Данные пользователя обновляются при каждом входе

## Особенности

- Telegram пользователи не требуют пароля
- Автоматическая регистрация при первом входе
- Обновление данных пользователя при каждом входе
- Поддержка как Telegram, так и обычной аутентификации
