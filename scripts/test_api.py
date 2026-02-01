#!/usr/bin/env python3
"""Скрипт для тестирования API endpoints."""
import requests
import sys
import os
from pathlib import Path

BASE_URL = "http://localhost:8000"


def test_health():
    """Тест health check endpoint."""
    print("🔍 Тестируем /health...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
        print("✅ /health работает")
        return True
    except Exception as e:
        print(f"❌ /health не работает: {str(e)}")
        return False


def test_root():
    """Тест root endpoint."""
    print("🔍 Тестируем /...")
    try:
        response = requests.get(f"{BASE_URL}/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        print("✅ / работает")
        return True
    except Exception as e:
        print(f"❌ / не работает: {str(e)}")
        return False


def test_list_tasks():
    """Тест получения списка задач."""
    print("🔍 Тестируем GET /api/v1/tasks...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        print("✅ GET /api/v1/tasks работает")
        return True
    except Exception as e:
        print(f"❌ GET /api/v1/tasks не работает: {str(e)}")
        return False


def test_get_task_not_found():
    """Тест получения несуществующей задачи."""
    print("🔍 Тестируем GET /api/v1/tasks/99999 (несуществующая задача)...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/tasks/99999")
        assert response.status_code == 404
        print("✅ GET /api/v1/tasks/{id} правильно обрабатывает 404")
        return True
    except Exception as e:
        print(f"❌ GET /api/v1/tasks/{id} не работает: {str(e)}")
        return False


def test_upload_invalid_format():
    """Тест загрузки файла с неправильным форматом."""
    print("🔍 Тестируем POST /api/v1/upload с неправильным форматом...")
    try:
        # Создаем временный файл с неправильным расширением
        test_file = Path("/tmp/test.txt")
        test_file.write_text("test content")
        
        with open(test_file, "rb") as f:
            files = {"file": ("test.txt", f, "text/plain")}
            response = requests.post(f"{BASE_URL}/api/v1/upload", files=files)
        
        test_file.unlink()
        assert response.status_code == 400
        print("✅ POST /api/v1/upload правильно валидирует формат файла")
        return True
    except Exception as e:
        print(f"❌ POST /api/v1/upload не работает: {str(e)}")
        if test_file.exists():
            test_file.unlink()
        return False


def main():
    """Запуск всех тестов."""
    print("🚀 Начинаем тестирование API...\n")
    
    tests = [
        test_health,
        test_root,
        test_list_tasks,
        test_get_task_not_found,
        test_upload_invalid_format,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
            print()
        except Exception as e:
            print(f"❌ Ошибка при выполнении теста {test.__name__}: {str(e)}\n")
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    print(f"📊 Результаты: {passed}/{total} тестов прошли успешно")
    
    if passed == total:
        print("✅ Все тесты прошли успешно!")
        return 0
    else:
        print("❌ Некоторые тесты не прошли")
        return 1


if __name__ == "__main__":
    sys.exit(main())
