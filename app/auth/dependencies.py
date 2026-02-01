"""Зависимости для аутентификации."""
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.database import get_db
from app.models.user import User
from app.auth.security import decode_access_token

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Получает текущего пользователя из JWT токена.
    Поддерживает как обычных пользователей, так и Telegram пользователей.
    
    Args:
        credentials: HTTP Bearer токен
        db: Сессия БД
        
    Returns:
        Объект пользователя
        
    Raises:
        HTTPException: Если токен невалидный или пользователь не найден
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный токен аутентификации",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    identifier: str = payload.get("sub")
    if identifier is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный токен аутентификации",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Проверяем, это Telegram пользователь (начинается с "tg_") или обычный
    if identifier.startswith("tg_"):
        telegram_user_id = int(identifier.replace("tg_", ""))
        result = await db.execute(select(User).filter(User.telegram_user_id == telegram_user_id))
    else:
        # Обычный пользователь по username
        result = await db.execute(select(User).filter(User.username == identifier))
    
    user = result.scalar_one_or_none()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Получает текущего пользователя из JWT токена (опционально).
    Возвращает None если токен отсутствует или невалидный.
    
    Args:
        credentials: HTTP Bearer токен (опционально)
        db: Сессия БД
        
    Returns:
        Объект пользователя или None
    """
    if credentials is None:
        return None
    
    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None
