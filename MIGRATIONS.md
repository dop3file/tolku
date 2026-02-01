# Миграции базы данных

## Применение миграций

После добавления новых полей в модели SQLAlchemy необходимо применить миграции к базе данных.

### Способ 1: Через psql (рекомендуется)

```bash
# Убедитесь, что PostgreSQL запущен
make postgres-up

# Примените миграции
./scripts/migrate_db_psql.sh
```

Или вручную через psql:

```bash
psql -h localhost -p 5432 -U tolku -d tolku -f scripts/migrations/001_add_telegram_fields.sql
```

### Способ 2: Через Python скрипт

```bash
# Убедитесь, что все зависимости установлены
poetry install

# Примените миграции
make migrate
# или
poetry run python scripts/migrate_db.py
```

### Способ 3: Через Docker

Если PostgreSQL запущен в Docker:

```bash
docker-compose exec postgres psql -U tolku -d tolku -f /path/to/migrations/001_add_telegram_fields.sql
```

Или скопируйте файл в контейнер:

```bash
docker cp scripts/migrations/001_add_telegram_fields.sql $(docker-compose ps -q postgres):/tmp/
docker-compose exec postgres psql -U tolku -d tolku -f /tmp/001_add_telegram_fields.sql
```

## Текущие миграции

### 001_add_telegram_fields.sql

Добавляет поддержку Telegram Web App аутентификации:
- Делает `username`, `email` и `hashed_password` nullable
- Добавляет поля: `telegram_user_id`, `telegram_username`, `telegram_first_name`, `telegram_last_name`
- Создает индекс на `telegram_user_id`

## Создание новых миграций

1. Создайте новый файл в `scripts/migrations/` с именем `XXX_description.sql`
2. Используйте инкрементальный номер (002, 003, и т.д.)
3. Добавьте комментарии с описанием изменений
4. Используйте `IF NOT EXISTS` и `IF EXISTS` для безопасности
5. Протестируйте миграцию на тестовой базе данных

## Откат миграций

Для отката миграции создайте файл `XXX_description_rollback.sql` с обратными операциями.

Пример отката для 001:

```sql
-- Откат миграции 001
ALTER TABLE users 
    DROP COLUMN IF EXISTS telegram_user_id,
    DROP COLUMN IF EXISTS telegram_username,
    DROP COLUMN IF EXISTS telegram_first_name,
    DROP COLUMN IF EXISTS telegram_last_name;

ALTER TABLE users 
    ALTER COLUMN username SET NOT NULL,
    ALTER COLUMN email SET NOT NULL,
    ALTER COLUMN hashed_password SET NOT NULL;
```
