-- Миграция: Добавление полей Telegram в таблицу users
-- Дата: 2026-02-01

-- Делаем username и email nullable (для Telegram пользователей)
-- Используем IF EXISTS для безопасности
DO $$ 
BEGIN
    -- Проверяем и изменяем колонки только если они существуют
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'users' AND column_name = 'username' AND is_nullable = 'NO') THEN
        ALTER TABLE users ALTER COLUMN username DROP NOT NULL;
    END IF;
    
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'users' AND column_name = 'email' AND is_nullable = 'NO') THEN
        ALTER TABLE users ALTER COLUMN email DROP NOT NULL;
    END IF;
    
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'users' AND column_name = 'hashed_password' AND is_nullable = 'NO') THEN
        ALTER TABLE users ALTER COLUMN hashed_password DROP NOT NULL;
    END IF;
END $$;

-- Добавляем поля для Telegram
ALTER TABLE users 
    ADD COLUMN IF NOT EXISTS telegram_user_id INTEGER UNIQUE,
    ADD COLUMN IF NOT EXISTS telegram_username VARCHAR,
    ADD COLUMN IF NOT EXISTS telegram_first_name VARCHAR,
    ADD COLUMN IF NOT EXISTS telegram_last_name VARCHAR;

-- Создаем индекс для telegram_user_id (если еще не существует)
CREATE INDEX IF NOT EXISTS ix_users_telegram_user_id ON users(telegram_user_id);

-- Комментарии для документации
COMMENT ON COLUMN users.telegram_user_id IS 'Telegram user ID для пользователей, зашедших через Telegram Web App';
COMMENT ON COLUMN users.telegram_username IS 'Telegram username (@username)';
COMMENT ON COLUMN users.telegram_first_name IS 'Имя пользователя из Telegram';
COMMENT ON COLUMN users.telegram_last_name IS 'Фамилия пользователя из Telegram';
