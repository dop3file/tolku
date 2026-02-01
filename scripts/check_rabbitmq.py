#!/usr/bin/env python3
"""Скрипт для проверки подключения к RabbitMQ."""
import sys
import asyncio
from app.config import RABBITMQ_URL


async def check_rabbitmq():
    """Проверяет подключение к RabbitMQ."""
    try:
        import aio_pika
        
        print(f"🔍 Проверяем подключение к RabbitMQ: {RABBITMQ_URL}")
        connection = await aio_pika.connect_robust(RABBITMQ_URL)
        
        try:
            channel = await connection.channel()
            await channel.declare_queue("audio_processing", durable=True)
            print("✅ Подключение к RabbitMQ успешно!")
            print("✅ Очередь 'audio_processing' создана/проверена")
            return True
        finally:
            await connection.close()
            
    except Exception as e:
        print(f"❌ Ошибка подключения к RabbitMQ: {str(e)}")
        print(f"   Убедитесь, что RabbitMQ запущен:")
        print(f"   docker-compose up -d rabbitmq")
        return False


if __name__ == "__main__":
    success = asyncio.run(check_rabbitmq())
    sys.exit(0 if success else 1)
