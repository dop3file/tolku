"""Конфигурация приложения."""
import os
from typing import Dict

# LLM настройки
MODEL_LLM = os.getenv("MODEL_LLM", "qwen2.5:7b")
CHUNK_LENGTH_MS = 60 * 1000  # Режем по 60 сек

# База данных
# Формат для asyncpg: postgresql+asyncpg://user:password@host:port/database
# Для Docker Compose: postgresql+asyncpg://tolku:tolku@localhost:5432/tolku
# Если указан postgresql://, будет автоматически преобразован в postgresql+asyncpg://
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://tolku:tolku@localhost:5432/tolku"
)

# RabbitMQ/Kafka настройки
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# Используем RabbitMQ по умолчанию (можно переключить на Kafka)
MESSAGE_BROKER = os.getenv("MESSAGE_BROKER", "rabbitmq")  # "rabbitmq" или "kafka"

# Настройки загрузки файлов
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB

# Конфигурация привычек
HABITS_CONFIG: Dict[str, str] = {
    "Спорт": "бег, зарядка, зал, тренировка, йога, отжимания, турник",
    "Чтение": "книга, читал, аудиокнига, статья",
    "Английский": "учил слова, урок, english, дуолинго",
    "Вода": "пил воду, стакан воды",
    "Медитация": "медитировал, дыхание, осознанность"
}

# JWT настройки
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 дней

# Telegram Web App настройки
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
