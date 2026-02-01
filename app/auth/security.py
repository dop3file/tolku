"""Функции безопасности для работы с паролями и JWT."""
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Максимальная длина пароля для bcrypt (72 байта)
BCRYPT_MAX_PASSWORD_LENGTH = 72


def _prepare_password_for_bcrypt(password: str) -> str:
    """
    Подготавливает пароль для bcrypt.
    Если пароль длиннее 72 байт, предварительно хеширует его через SHA-256.
    
    Args:
        password: Исходный пароль
        
    Returns:
        Пароль, готовый для bcrypt (не более 72 байт)
    """
    if not password:
        return password
    
    # Кодируем пароль в байты для проверки длины
    password_bytes = password.encode('utf-8')
    
    # Если пароль длиннее 72 байт, предварительно хешируем через SHA-256
    # Это стандартная практика для работы с длинными паролями
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_LENGTH:
        sha256_hash = hashlib.sha256(password_bytes).hexdigest()
        # Проверяем, что хеш тоже не превышает лимит (должно быть 64 символа, что меньше 72)
        hash_bytes = sha256_hash.encode('utf-8')
        if len(hash_bytes) > BCRYPT_MAX_PASSWORD_LENGTH:
            # Если по какой-то причине хеш длиннее, обрезаем его
            return sha256_hash[:BCRYPT_MAX_PASSWORD_LENGTH]
        return sha256_hash
    
    return password


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Проверяет пароль.
    
    Поддерживает пароли длиннее 72 байт через предварительное хеширование SHA-256.
    
    Args:
        plain_password: Обычный пароль
        hashed_password: Хешированный пароль
        
    Returns:
        True если пароль верный
    """
    # Подготавливаем пароль для проверки
    prepared_password = _prepare_password_for_bcrypt(plain_password)
    return pwd_context.verify(prepared_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Хеширует пароль.
    
    Поддерживает пароли длиннее 72 байт через предварительное хеширование SHA-256.
    Это стандартная практика для работы с длинными паролями в bcrypt.
    
    Args:
        password: Пароль для хеширования
        
    Returns:
        Хешированный пароль
        
    Raises:
        ValueError: Если пароль слишком длинный (после всех обработок)
    """
    if not password:
        raise ValueError("Пароль не может быть пустым")
    
    # Подготавливаем пароль для хеширования
    prepared_password = _prepare_password_for_bcrypt(password)
    
    # Дополнительная проверка перед передачей в bcrypt
    prepared_bytes = prepared_password.encode('utf-8')
    if len(prepared_bytes) > BCRYPT_MAX_PASSWORD_LENGTH:
        # Если даже после подготовки пароль слишком длинный, обрезаем его по байтам
        # Это не должно происходить, но на всякий случай
        # Обрезаем до 72 байт безопасным способом
        truncated_bytes = prepared_bytes[:BCRYPT_MAX_PASSWORD_LENGTH]
        try:
            prepared_password = truncated_bytes.decode('utf-8')
        except UnicodeDecodeError:
            # Если обрезали посередине символа, обрезаем до последнего полного символа
            for i in range(BCRYPT_MAX_PASSWORD_LENGTH - 1, max(0, BCRYPT_MAX_PASSWORD_LENGTH - 4), -1):
                try:
                    prepared_password = prepared_bytes[:i].decode('utf-8')
                    break
                except UnicodeDecodeError:
                    continue
            else:
                # Если ничего не помогло, используем errors='ignore'
                prepared_password = truncated_bytes.decode('utf-8', errors='ignore')
    
    try:
        return pwd_context.hash(prepared_password)
    except (ValueError, TypeError) as e:
        # Если все еще возникает ошибка, пробуем обрезать
        error_str = str(e).lower()
        if "72 bytes" in error_str or "longer than" in error_str:
            # Последняя попытка - обрезаем до 72 байт безопасным способом
            prepared_bytes = prepared_password.encode('utf-8')
            if len(prepared_bytes) > BCRYPT_MAX_PASSWORD_LENGTH:
                # Обрезаем до 72 байт, но стараемся не обрезать посередине символа
                truncated_bytes = prepared_bytes[:BCRYPT_MAX_PASSWORD_LENGTH]
                # Пытаемся декодировать, если не получается - обрезаем еще немного
                try:
                    truncated = truncated_bytes.decode('utf-8')
                except UnicodeDecodeError:
                    # Если обрезали посередине символа, обрезаем до последнего полного символа
                    # Ищем последний полный байт, который является началом символа
                    for i in range(BCRYPT_MAX_PASSWORD_LENGTH - 1, max(0, BCRYPT_MAX_PASSWORD_LENGTH - 4), -1):
                        try:
                            truncated = prepared_bytes[:i].decode('utf-8')
                            break
                        except UnicodeDecodeError:
                            continue
                    else:
                        # Если ничего не помогло, используем errors='ignore'
                        truncated = truncated_bytes.decode('utf-8', errors='ignore')
                return pwd_context.hash(truncated)
        # Если это не ошибка длины, пробрасываем дальше
        raise


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Создает JWT токен.
    
    Args:
        data: Данные для включения в токен
        expires_delta: Время жизни токена
        
    Returns:
        JWT токен
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """
    Декодирует JWT токен.
    
    Args:
        token: JWT токен
        
    Returns:
        Данные из токена или None если токен невалидный
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
