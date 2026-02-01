"""Настройка базы данных."""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import create_engine

from app.config import DATABASE_URL

# Определяем, используем ли мы async драйвер
USE_ASYNC = "asyncpg" in DATABASE_URL or "postgresql+asyncpg" in DATABASE_URL

if USE_ASYNC:
    # Для asyncpg используем async engine
    # Преобразуем URL для asyncpg если нужно
    if DATABASE_URL.startswith("postgresql://"):
        async_database_url = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    elif DATABASE_URL.startswith("postgresql+asyncpg://"):
        async_database_url = DATABASE_URL
    else:
        async_database_url = DATABASE_URL
    
    engine = create_async_engine(
        async_database_url,
        pool_pre_ping=True,  # Проверка соединения перед использованием
        echo=False,  # Установите True для отладки SQL запросов
    )
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
else:
    # Для синхронных драйверов (SQLite и т.д.)
    from sqlalchemy.orm import sessionmaker
    
    connect_args = {}
    if "sqlite" in DATABASE_URL:
        connect_args = {"check_same_thread": False}
    
    sync_engine = create_engine(
        DATABASE_URL,
        connect_args=connect_args,
        pool_pre_ping=True,
        echo=False
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)
    engine = sync_engine  # Для совместимости

Base = declarative_base()

# Для синхронных БД создаем заглушку
if not USE_ASYNC:
    AsyncSessionLocal = None


async def get_db():
    """Генератор async сессий базы данных."""
    if USE_ASYNC:
        async with AsyncSessionLocal() as session:
            yield session
    else:
        # Fallback для синхронных БД (не рекомендуется)
        from contextlib import contextmanager
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()


async def init_db():
    """Инициализация базы данных (создание таблиц)."""
    if USE_ASYNC:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    else:
        Base.metadata.create_all(bind=engine)
