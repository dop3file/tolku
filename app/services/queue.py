"""Сервис для работы с очередью сообщений."""
import json

from app.config import MESSAGE_BROKER, RABBITMQ_URL, KAFKA_BOOTSTRAP_SERVERS


class QueueService:
    """Сервис для отправки задач в очередь."""
    
    def __init__(self):
        """Инициализация сервиса очереди."""
        self.broker = MESSAGE_BROKER.lower()
    
    async def send_task(self, note_id: int, file_path: str):
        """
        Отправляет дневниковую запись в очередь на обработку (async версия).
        
        Args:
            note_id: ID записи в БД
            file_path: Путь к аудиофайлу
        """
        message = {
            "note_id": note_id,
            "file_path": file_path
        }
        
        if self.broker == "rabbitmq":
            # Для RabbitMQ используем aio-pika напрямую
            import aio_pika
            
            connection = await aio_pika.connect_robust(RABBITMQ_URL)
            try:
                channel = await connection.channel()
                await channel.declare_queue("audio_processing", durable=True)
                await channel.default_exchange.publish(
                    aio_pika.Message(
                        json.dumps(message).encode(),
                        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                    ),
                    routing_key="audio_processing",
                )
            finally:
                await connection.close()
            
        elif self.broker == "kafka":
            # Для Kafka используем aiokafka
            from aiokafka import AIOKafkaProducer
            
            producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
            await producer.start()
            try:
                await producer.send_and_wait(
                    "audio_processing",
                    json.dumps(message).encode()
                )
            finally:
                await producer.stop()
        else:
            raise ValueError(f"Неподдерживаемый брокер: {self.broker}")
