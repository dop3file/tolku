"""Функции для работы с Telegram Web App аутентификацией."""
import hmac
import hashlib
import json
from urllib.parse import parse_qs, unquote
from typing import Optional, Dict
from fastapi import HTTPException, status

from app.config import TELEGRAM_BOT_TOKEN


def verify_telegram_init_data(init_data: str) -> bool:
    """
    Проверяет подпись Telegram Web App initData.
    
    Алгоритм проверки согласно документации Telegram:
    1. Создать секретный ключ из токена бота
    2. Извлечь hash из initData
    3. Создать data-check-string из всех параметров кроме hash
    4. Вычислить HMAC-SHA256 и сравнить с полученным hash
    
    Args:
        init_data: Строка initData от Telegram Web App
        
    Returns:
        True если подпись валидна
        
    Raises:
        HTTPException: Если TELEGRAM_BOT_TOKEN не настроен
    """
    if not TELEGRAM_BOT_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="TELEGRAM_BOT_TOKEN не настроен"
        )
    
    try:
        # Парсим параметры
        parsed_data = parse_qs(init_data, keep_blank_values=True)
        
        # Извлекаем hash и остальные данные
        received_hash = parsed_data.get('hash', [None])[0]
        if not received_hash:
            return False
        
        # Создаем секретный ключ из токена бота
        # Используем алгоритм: HMAC-SHA256("WebAppData", bot_token)
        secret_key = hmac.new(
            b"WebAppData",
            TELEGRAM_BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()
        
        # Формируем строку для проверки (все параметры кроме hash, отсортированные по ключу)
        data_check_string_parts = []
        for key in sorted(parsed_data.keys()):
            if key != 'hash':
                value = parsed_data[key][0] if parsed_data[key] else ''
                data_check_string_parts.append(f"{key}={value}")
        
        data_check_string = '\n'.join(data_check_string_parts)
        
        # Вычисляем hash используя секретный ключ
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return calculated_hash == received_hash
        
    except Exception:
        return False


def parse_telegram_init_data(init_data: str) -> Optional[Dict]:
    """
    Парсит и извлекает данные пользователя из Telegram initData.
    
    Args:
        init_data: Строка initData от Telegram Web App
        
    Returns:
        Словарь с данными пользователя или None
    """
    try:
        parsed_data = parse_qs(init_data)
        user_data_str = parsed_data.get('user', [None])[0]
        
        if not user_data_str:
            return None
        
        # Декодируем URL-encoded строку
        user_data_str = unquote(user_data_str)
        user_data = json.loads(user_data_str)
        
        return {
            "id": user_data.get("id"),
            "first_name": user_data.get("first_name"),
            "last_name": user_data.get("last_name"),
            "username": user_data.get("username"),
            "language_code": user_data.get("language_code"),
            "is_premium": user_data.get("is_premium", False),
        }
    except Exception:
        return None


def get_telegram_user_id(init_data: str) -> Optional[int]:
    """
    Извлекает Telegram user ID из initData.
    
    Args:
        init_data: Строка initData от Telegram Web App
        
    Returns:
        Telegram user ID или None
    """
    user_data = parse_telegram_init_data(init_data)
    if user_data:
        return user_data.get("id")
    return None
