#!/bin/bash
# Скрипт для применения миграций через psql
# Использование: ./scripts/migrate_db_psql.sh

set -e

# Параметры подключения (можно переопределить через переменные окружения)
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-tolku}"
DB_USER="${DB_USER:-tolku}"
DB_PASSWORD="${DB_PASSWORD:-tolku}"

# Экспортируем пароль для psql
export PGPASSWORD="$DB_PASSWORD"

echo "🔄 Применяем миграции базы данных..."
echo "   База данных: $DB_NAME на $DB_HOST:$DB_PORT"

# Находим директорию со скриптом
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MIGRATIONS_DIR="$SCRIPT_DIR/migrations"

if [ ! -d "$MIGRATIONS_DIR" ]; then
    echo "❌ Директория миграций не найдена: $MIGRATIONS_DIR"
    exit 1
fi

# Применяем каждую миграцию
for migration_file in "$MIGRATIONS_DIR"/*.sql; do
    if [ -f "$migration_file" ]; then
        echo "📄 Применяем: $(basename "$migration_file")"
        psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$migration_file"
        echo "✅ Миграция применена: $(basename "$migration_file")"
    fi
done

echo "✅ Все миграции применены!"
