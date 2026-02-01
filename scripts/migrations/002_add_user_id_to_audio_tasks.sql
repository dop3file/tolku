-- Миграция: Добавление user_id в таблицу audio_tasks
-- Дата: 2026-02-01

-- Проверяем, есть ли уже записи в таблице
DO $$
DECLARE
    row_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO row_count FROM audio_tasks;
    
    -- Добавляем колонку user_id
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'audio_tasks' AND column_name = 'user_id') THEN
        -- Если есть записи, сначала добавляем колонку как nullable
        IF row_count > 0 THEN
            ALTER TABLE audio_tasks ADD COLUMN user_id INTEGER;
            -- Назначаем существующим записям user_id = 1 (или можно удалить их)
            -- ВАЖНО: Это временное решение, в продакшене нужно обработать по-другому
            UPDATE audio_tasks SET user_id = 1 WHERE user_id IS NULL;
        ELSE
            -- Если записей нет, добавляем как NOT NULL
            ALTER TABLE audio_tasks ADD COLUMN user_id INTEGER NOT NULL;
        END IF;
        
        -- Добавляем внешний ключ
        ALTER TABLE audio_tasks 
            ADD CONSTRAINT fk_audio_tasks_user_id 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        
        -- Создаем индекс
        CREATE INDEX IF NOT EXISTS ix_audio_tasks_user_id ON audio_tasks(user_id);
        
        -- Если колонка была nullable, делаем её NOT NULL после заполнения
        IF row_count > 0 THEN
            ALTER TABLE audio_tasks ALTER COLUMN user_id SET NOT NULL;
        END IF;
    END IF;
END $$;

-- Комментарий для документации
COMMENT ON COLUMN audio_tasks.user_id IS 'ID пользователя, которому принадлежит задача';
