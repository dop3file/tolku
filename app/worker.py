"""Worker для обработки задач из очереди."""
import json
import os
import sys
import asyncio
from contextlib import asynccontextmanager

from app.config import MESSAGE_BROKER, RABBITMQ_URL, KAFKA_BOOTSTRAP_SERVERS
from app.models.database import AsyncSessionLocal, engine
from app.models.day_note import DayNote, NoteStatus
from app.services.transcription import TranscriptionService
from app.services.analysis import AnalysisService
from sqlalchemy import select


@asynccontextmanager
async def get_db_session():
    """Асинхронный контекстный менеджер для сессии БД."""
    if AsyncSessionLocal is None:
        raise RuntimeError("AsyncSessionLocal не инициализирован. Используйте asyncpg для PostgreSQL.")
    async with AsyncSessionLocal() as db:
        try:
            yield db
            await db.commit()
        except Exception:
            await db.rollback()
            raise


async def process_day_note(note_id: int, file_path: str):
    """
    Обрабатывает дневниковую запись: транскрибация и анализ.
    
    Args:
        note_id: ID записи в БД
        file_path: Путь к аудиофайлу
    """
    print(f"🔄 Начинаем обработку записи {note_id}: {file_path}")
    
    async with get_db_session() as db:
        result = await db.execute(select(DayNote).filter(DayNote.id == note_id))
        note = result.scalar_one_or_none()
        if not note:
            print(f"❌ Запись {note_id} не найдена в БД")
            return
        
        # Обновляем статус на "обработка"
        note.status = NoteStatus.PROCESSING
        await db.commit()
    
    try:
        # Инициализируем сервисы
        transcription_service = TranscriptionService()
        analysis_service = AnalysisService()
        
        # 1. Транскрибация
        print(f"📝 Транскрибируем аудио...")
        transcript = transcription_service.transcribe(file_path)
        print(f"✅ Транскрибация завершена: {transcript[:100]}...")
        
        # 2. Анализ
        if transcript.strip():
            print(f"🧠 Анализируем текст...")
            analysis_result = analysis_service.analyze(transcript)
            print(f"✅ Анализ завершен")
        else:
            print("⚠️ Текст пустой, пропускаем анализ")
            analysis_result = {"error": "Empty transcript"}
        
        # 3. Сохраняем результаты в БД
        async with get_db_session() as db:
            result = await db.execute(select(DayNote).filter(DayNote.id == note_id))
            note = result.scalar_one()
            note.transcript = transcript
            note.set_analysis_result(analysis_result)
            note.status = NoteStatus.COMPLETED
            await db.commit()
        
        print(f"✅ Запись {note_id} успешно обработана")
        
    except Exception as e:
        print(f"❌ Ошибка при обработке записи {note_id}: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Сохраняем ошибку в БД
        async with get_db_session() as db:
            result = await db.execute(select(DayNote).filter(DayNote.id == note_id))
            note = result.scalar_one_or_none()
            if note:
                note.status = NoteStatus.FAILED
                note.error_message = str(e)
                await db.commit()


async def process_message_rabbitmq(message):
    """Обработчик сообщений из RabbitMQ."""
    try:
        # FastStream автоматически десериализует JSON в словарь
        # Если сообщение уже словарь, используем его напрямую
        if isinstance(message, dict):
            data = message
        elif isinstance(message, bytes):
            data = json.loads(message.decode())
        elif isinstance(message, str):
            data = json.loads(message)
        else:
            # Если это объект сообщения FastStream или другой тип
            if hasattr(message, 'body'):
                body = message.body
                if isinstance(body, bytes):
                    data = json.loads(body.decode())
                elif isinstance(body, str):
                    data = json.loads(body)
                elif isinstance(body, dict):
                    data = body
                else:
                    data = json.loads(str(body))
            elif hasattr(message, 'data'):
                # Альтернативный способ получения данных
                data = message.data if isinstance(message.data, dict) else json.loads(str(message.data))
            else:
                # Последняя попытка - преобразовать в строку и распарсить
                data = json.loads(str(message))
        
        # Валидация данных
        if not isinstance(data, dict):
            raise ValueError(f"Ожидался словарь, получен {type(data)}")
        
        if "note_id" not in data or "file_path" not in data:
            raise ValueError(f"Отсутствуют обязательные поля в сообщении: {data.keys()}")
        
        note_id = int(data["note_id"])
        file_path = str(data["file_path"])
        
        # Проверка существования файла
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Файл не найден: {file_path}")
        
        await process_day_note(note_id, file_path)
    except KeyError as e:
        print(f"❌ Ошибка: отсутствует обязательное поле в сообщении: {str(e)}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"❌ Ошибка обработки сообщения: {str(e)}")
        import traceback
        traceback.print_exc()


async def process_message_kafka(message):
    """Обработчик сообщений из Kafka."""
    try:
        # FastStream передает сообщение
        if isinstance(message, bytes):
            data = json.loads(message.decode())
        elif isinstance(message, str):
            data = json.loads(message)
        else:
            # Если это объект сообщения FastStream
            data = json.loads(message.value.decode() if hasattr(message, 'value') else str(message))
        
        note_id = data["note_id"]
        file_path = data["file_path"]
        await process_day_note(note_id, file_path)
    except Exception as e:
        print(f"❌ Ошибка обработки сообщения: {str(e)}")
        import traceback
        traceback.print_exc()


async def run_app():
    """Асинхронная функция для запуска приложения."""
    broker = MESSAGE_BROKER.lower()
    
    if broker == "rabbitmq":
        from faststream import FastStream
        from faststream.rabbit import RabbitBroker, RabbitQueue
        
        broker_instance = RabbitBroker(RABBITMQ_URL)
        
        # Создаем очередь с durable=True для соответствия настройкам в queue.py
        queue = RabbitQueue("audio_processing", durable=True)
        
        @broker_instance.subscriber(queue)
        async def handle_message(message):
            """
            Обработчик сообщений из RabbitMQ.
            FastStream автоматически десериализует JSON.
            """
            await process_message_rabbitmq(message)
        
        app = FastStream(broker_instance)
        print("🚀 Запускаем worker для RabbitMQ...")
        await app.run()
        
    elif broker == "kafka":
        from faststream import FastStream
        from faststream.kafka import KafkaBroker
        
        broker_instance = KafkaBroker(KAFKA_BOOTSTRAP_SERVERS)
        
        @broker_instance.subscriber("audio_processing")
        async def handle_message(message):
            await process_message_kafka(message)
        
        app = FastStream(broker_instance)
        print("🚀 Запускаем worker для Kafka...")
        await app.run()
    else:
        print(f"❌ Неподдерживаемый брокер: {broker}")
        sys.exit(1)


def main():
    """Запуск worker."""
    import asyncio
    asyncio.run(run_app())


if __name__ == "__main__":
    main()
