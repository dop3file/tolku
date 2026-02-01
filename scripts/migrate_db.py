#!/usr/bin/env python3
"""Скрипт для применения миграций базы данных."""
import sys
import asyncio
import os
from pathlib import Path
from sqlalchemy import text
from app.config import DATABASE_URL
from app.models.database import engine


async def apply_migration(migration_file: Path):
    """
    Применяет SQL миграцию из файла.
    
    Args:
        migration_file: Путь к файлу миграции
    """
    if not migration_file.exists():
        print(f"❌ Файл миграции не найден: {migration_file}")
        return False
    
    print(f"📄 Применяем миграцию: {migration_file.name}")
    
    try:
        # Читаем SQL из файла
        sql_content = migration_file.read_text(encoding='utf-8')
        
        # Применяем миграцию
        async with engine.begin() as connection:
            # Разбиваем на отдельные команды (разделитель ';')
            commands = [cmd.strip() for cmd in sql_content.split(';') if cmd.strip()]
            
            for i, command in enumerate(commands, 1):
                if command:
                    try:
                        await connection.execute(text(command))
                        print(f"   ✅ Команда {i}/{len(commands)} выполнена")
                    except Exception as e:
                        # Игнорируем ошибки "already exists" для некоторых команд
                        if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                            print(f"   ⚠️  Команда {i}/{len(commands)} пропущена (уже существует): {str(e)[:100]}")
                        else:
                            raise
        
        print(f"✅ Миграция {migration_file.name} успешно применена!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при применении миграции {migration_file.name}: {str(e)}")
        return False


async def main():
    """Основная функция."""
    # Определяем путь к директории с миграциями
    migrations_dir = Path(__file__).parent / "migrations"
    
    if not migrations_dir.exists():
        print(f"❌ Директория миграций не найдена: {migrations_dir}")
        print("   Создайте директорию и добавьте файлы миграций")
        return False
    
    # Получаем список файлов миграций, отсортированных по имени
    migration_files = sorted(migrations_dir.glob("*.sql"))
    
    if not migration_files:
        print(f"ℹ️  Файлы миграций не найдены в {migrations_dir}")
        return False
    
    print(f"🔍 Найдено миграций: {len(migration_files)}")
    
    # Применяем каждую миграцию
    success_count = 0
    for migration_file in migration_files:
        if await apply_migration(migration_file):
            success_count += 1
        else:
            print(f"⚠️  Миграция {migration_file.name} не применена")
            # Можно добавить опцию --continue для продолжения при ошибке
            # break
    
    print(f"\n📊 Результат: применено {success_count}/{len(migration_files)} миграций")
    
    return success_count == len(migration_files)


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
