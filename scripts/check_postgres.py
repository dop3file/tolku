#!/usr/bin/env python3
"""Скрипт для проверки подключения к PostgreSQL."""
import sys
import asyncio
from app.config import DATABASE_URL
from app.models.database import engine


async def check_postgres():
    """Проверяет подключение к PostgreSQL."""
    try:
        print(f"🔍 Проверяем подключение к PostgreSQL...")
        print(f"   URL: {DATABASE_URL.replace('tolku:tolku@', '***:***@')}")
        
        # Пытаемся подключиться
        from sqlalchemy import text
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT version();"))
            version = result.scalar()
            print(f"✅ Подключение к PostgreSQL успешно!")
            print(f"   Версия: {version}")
            
            # Проверяем существование таблиц
            result = await connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            tables = [row[0] for row in result.fetchall()]
            
            if tables:
                print(f"✅ Найдено таблиц: {len(tables)}")
                for table in tables:
                    print(f"   - {table}")
            else:
                print("ℹ️  Таблицы не найдены. Запустите приложение для создания таблиц.")
            
            return True
            
    except Exception as e:
        print(f"❌ Ошибка подключения к PostgreSQL: {str(e)}")
        print(f"   Убедитесь, что PostgreSQL запущен:")
        print(f"   docker-compose up -d postgres")
        return False


if __name__ == "__main__":
    success = asyncio.run(check_postgres())
    sys.exit(0 if success else 1)
