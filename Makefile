.PHONY: help postgres-up postgres-down postgres-logs postgres-check rabbitmq-up rabbitmq-down rabbitmq-logs rabbitmq-check rabbitmq-clean services-up services-down api worker install test test-api migrate

help:
	@echo "Доступные команды:"
	@echo "  make services-up    - Запустить все сервисы (PostgreSQL + RabbitMQ)"
	@echo "  make services-down  - Остановить все сервисы"
	@echo ""
	@echo "PostgreSQL:"
	@echo "  make postgres-up     - Запустить PostgreSQL"
	@echo "  make postgres-down   - Остановить PostgreSQL"
	@echo "  make postgres-logs   - Показать логи PostgreSQL"
	@echo "  make postgres-check  - Проверить подключение к PostgreSQL"
	@echo ""
	@echo "RabbitMQ:"
	@echo "  make rabbitmq-up     - Запустить RabbitMQ"
	@echo "  make rabbitmq-down   - Остановить RabbitMQ"
	@echo "  make rabbitmq-logs   - Показать логи RabbitMQ"
	@echo "  make rabbitmq-check  - Проверить подключение к RabbitMQ"
	@echo "  make rabbitmq-clean   - Удалить очередь audio_processing"
	@echo ""
	@echo "Приложение:"
	@echo "  make api             - Запустить API сервер"
	@echo "  make worker          - Запустить worker"
	@echo "  make install         - Установить зависимости через Poetry"
	@echo "  make test            - Запустить тесты"
	@echo "  make test-api        - Тестировать API endpoints"
	@echo "  make migrate         - Применить миграции базы данных"

services-up:
	docker-compose up -d
	@echo "✅ Все сервисы запущены"
	@echo "   PostgreSQL: localhost:5432"
	@echo "   RabbitMQ: http://localhost:15672 (guest/guest)"

services-down:
	docker-compose down

postgres-up:
	docker-compose up -d postgres
	@echo "PostgreSQL запущен на localhost:5432"

postgres-down:
	docker-compose down postgres

postgres-logs:
	docker-compose logs -f postgres

postgres-check:
	poetry run python scripts/check_postgres.py

rabbitmq-up:
	docker-compose up -d rabbitmq
	@echo "RabbitMQ запущен. Веб-интерфейс: http://localhost:15672 (guest/guest)"

rabbitmq-down:
	docker-compose down rabbitmq

rabbitmq-logs:
	docker-compose logs -f rabbitmq

rabbitmq-check:
	poetry run python scripts/check_rabbitmq.py

rabbitmq-clean:
	poetry run python scripts/clean_rabbitmq.py

api:
	poetry run python -m app.main

worker:
	poetry run python -m app.worker

install:
	poetry install

test:
	poetry run pytest

test-api:
	poetry run python scripts/test_api.py

migrate:
	@echo "🔄 Применяем миграции базы данных..."
	poetry run python scripts/migrate_db.py
