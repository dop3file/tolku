-- Миграция: Переименование audio_tasks в day_notes и добавление поля note_date
-- Дата: 2026-02-01

-- Переименовываем таблицу
ALTER TABLE IF EXISTS audio_tasks RENAME TO day_notes;

-- Переименовываем индексы
ALTER INDEX IF EXISTS audio_tasks_pkey RENAME TO day_notes_pkey;
ALTER INDEX IF EXISTS ix_audio_tasks_id RENAME TO ix_day_notes_id;
ALTER INDEX IF EXISTS ix_audio_tasks_filename RENAME TO ix_day_notes_filename;
ALTER INDEX IF EXISTS ix_audio_tasks_user_id RENAME TO ix_day_notes_user_id;

-- Переименовываем внешний ключ
ALTER TABLE day_notes 
    DROP CONSTRAINT IF EXISTS fk_audio_tasks_user_id;

ALTER TABLE day_notes 
    ADD CONSTRAINT fk_day_notes_user_id 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;

-- Переименовываем enum тип (если нужно)
-- В PostgreSQL enum типы сохраняются, но можно оставить как есть или переименовать
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'taskstatus') THEN
        ALTER TYPE taskstatus RENAME TO notestatus;
    END IF;
END $$;

-- Добавляем поле note_date (дата без времени)
ALTER TABLE day_notes 
    ADD COLUMN IF NOT EXISTS note_date DATE;

-- Заполняем note_date для существующих записей (используем дату из created_at)
UPDATE day_notes 
SET note_date = created_at::date 
WHERE note_date IS NULL;

-- Делаем note_date обязательным после заполнения
ALTER TABLE day_notes 
    ALTER COLUMN note_date SET NOT NULL;

-- Создаем индекс для note_date
CREATE INDEX IF NOT EXISTS ix_day_notes_note_date ON day_notes(note_date);

-- Создаем уникальное ограничение: один пользователь - одна запись в день
-- Сначала удаляем дубликаты, если они есть (оставляем самую новую запись)
DO $$
DECLARE
    dup_record RECORD;
BEGIN
    FOR dup_record IN 
        SELECT user_id, note_date, COUNT(*) as cnt, MAX(id) as max_id
        FROM day_notes
        GROUP BY user_id, note_date
        HAVING COUNT(*) > 1
    LOOP
        -- Удаляем все записи кроме самой новой
        DELETE FROM day_notes 
        WHERE user_id = dup_record.user_id 
          AND note_date = dup_record.note_date 
          AND id != dup_record.max_id;
    END LOOP;
END $$;

-- Создаем уникальное ограничение
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'uq_user_date'
    ) THEN
        ALTER TABLE day_notes 
            ADD CONSTRAINT uq_user_date 
            UNIQUE (user_id, note_date);
    END IF;
END $$;

-- Комментарии для документации
COMMENT ON TABLE day_notes IS 'Дневниковые записи пользователей (одна запись на день)';
COMMENT ON COLUMN day_notes.note_date IS 'Дата записи (без времени)';
COMMENT ON COLUMN day_notes.user_id IS 'ID пользователя, которому принадлежит запись';
