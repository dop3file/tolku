#!/usr/bin/env python3
"""Скрипт для очистки очереди RabbitMQ."""
import sys
import asyncio
from app.config import RABBITMQ_URL


async def clean_queue():
    """Удаляет очередь audio_processing из RabbitMQ."""
    try:
        import aio_pika
        
        print(f"🔍 Подключаемся к RabbitMQ: {RABBITMQ_URL}")
        connection = await aio_pika.connect_robust(RABBITMQ_URL)
        
        try:
            channel = await connection.channel()
            print("🗑️  Удаляем очередь 'audio_processing'...")
            await channel.queue_delete("audio_processing")
            print("✅ Очередь 'audio_processing' успешно удалена!")
            return True
        finally:
            await connection.close()
            
    except Exception as e:
        if "NOT_FOUND" in str(e):
            print("ℹ️  Очередь 'audio_processing' не существует")
            return True
        print(f"❌ Ошибка: {str(e)}")
        return False


if __name__ == "__main__":
    success = asyncio.run(clean_queue())
    sys.exit(0 if success else 1)
