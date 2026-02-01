"""API endpoints для аутентификации."""
from datetime import timedelta, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy import and_
from pydantic import BaseModel, EmailStr

from app.models.database import get_db
from app.models.user import User
from app.auth.security import verify_password, get_password_hash, create_access_token
from app.auth.dependencies import get_current_user
from app.auth.telegram import verify_telegram_init_data, parse_telegram_init_data
from app.config import ACCESS_TOKEN_EXPIRE_MINUTES

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class UserCreate(BaseModel):
    """Модель для создания пользователя."""
    username: str
    email: EmailStr
    password: str
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "username": "testuser",
                    "email": "test@example.com",
                    "password": "securepassword123"
                }
            ]
        }
    }


class UserResponse(BaseModel):
    """Модель ответа с данными пользователя."""
    id: int
    username: str | None
    email: str | None
    telegram_user_id: int | None = None
    telegram_username: str | None = None
    telegram_first_name: str | None = None
    telegram_last_name: str | None = None
    display_name: str
    created_at: str  # Будет сериализовано как ISO строка
    
    model_config = {"from_attributes": True}
    
    @classmethod
    def from_user(cls, user: User):
        """Создает объект из модели User."""
        return cls(
            id=user.id,
            username=user.username,
            email=user.email,
            telegram_user_id=user.telegram_user_id,
            telegram_username=user.telegram_username,
            telegram_first_name=user.telegram_first_name,
            telegram_last_name=user.telegram_last_name,
            display_name=user.get_display_name(),
            created_at=user.created_at.isoformat() if user.created_at else ""
        )


class Token(BaseModel):
    """Модель ответа с токеном."""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Модель данных токена."""
    username: str | None = None


class TelegramAuthRequest(BaseModel):
    """Модель запроса аутентификации через Telegram."""
    init_data: str


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Регистрация нового пользователя (обычная регистрация).
    
    Args:
        user_data: Данные пользователя
        db: Сессия БД
        
    Returns:
        Созданный пользователь
    """
    # Валидация входных данных
    if not user_data.username or not user_data.username.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя пользователя не может быть пустым"
        )
    if not user_data.email or not user_data.email.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email не может быть пустым"
        )
    if not user_data.password or len(user_data.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пароль должен содержать минимум 6 символов"
        )
    
    # Нормализуем данные (убираем пробелы)
    username = user_data.username.strip()
    email = user_data.email.strip().lower()  # Email обычно хранится в нижнем регистре
    
    # Проверяем, существует ли пользователь с таким username (исключая None)
    result = await db.execute(
        select(User).filter(
            and_(
                User.username.isnot(None),
                User.username == username
            )
        )
    )
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким именем уже существует"
        )
    
    # Проверяем, существует ли пользователь с таким email (исключая None)
    result = await db.execute(
        select(User).filter(
            and_(
                User.email.isnot(None),
                User.email == email
            )
        )
    )
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует"
        )
    
    # Создаем нового пользователя
    try:
        hashed_password = get_password_hash(user_data.password)
        user = User(
            username=username,
            email=email,
            hashed_password=hashed_password
        )
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        return UserResponse.from_user(user)
    except Exception as e:
        await db.rollback()
        # Проверяем, не является ли ошибка нарушением уникальности
        error_str = str(e).lower()
        if "unique" in error_str or "duplicate" in error_str:
            if "username" in error_str:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Пользователь с таким именем уже существует"
                )
            elif "email" in error_str:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Пользователь с таким email уже существует"
                )
        # Для других ошибок возвращаем общее сообщение
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании пользователя: {str(e)}"
        )


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Аутентификация пользователя и получение JWT токена.
    
    Args:
        form_data: Данные формы (username и password)
        db: Сессия БД
        
    Returns:
        JWT токен
    """
    # Ищем пользователя по username
    result = await db.execute(select(User).filter(User.username == form_data.username))
    user = result.scalar_one_or_none()
    
    # Проверяем, что пользователь существует и имеет пароль (не Telegram пользователь)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Проверяем, что у пользователя есть пароль (не Telegram пользователь)
    if user.hashed_password is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Этот пользователь зарегистрирован через Telegram. Используйте Telegram Web App для входа.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Проверяем пароль
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Создаем токен
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.get_identifier()},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/telegram", response_model=Token)
async def telegram_auth(
    auth_data: TelegramAuthRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Аутентификация через Telegram Web App.
    
    Args:
        auth_data: Данные initData от Telegram Web App
        db: Сессия БД
        
    Returns:
        JWT токен
    """
    # Проверяем подпись
    if not verify_telegram_init_data(auth_data.init_data):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидная подпись Telegram данных",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Парсим данные пользователя
    telegram_user_data = parse_telegram_init_data(auth_data.init_data)
    if not telegram_user_data or not telegram_user_data.get("id"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не удалось извлечь данные пользователя из initData"
        )
    
    telegram_user_id = telegram_user_data["id"]
    
    # Ищем существующего пользователя по telegram_user_id
    result = await db.execute(select(User).filter(User.telegram_user_id == telegram_user_id))
    user = result.scalar_one_or_none()
    
    if user is None:
        # Создаем нового пользователя из Telegram данных
        user = User(
            telegram_user_id=telegram_user_id,
            telegram_username=telegram_user_data.get("username"),
            telegram_first_name=telegram_user_data.get("first_name"),
            telegram_last_name=telegram_user_data.get("last_name"),
            username=telegram_user_data.get("username") or f"tg_{telegram_user_id}",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        # Обновляем данные пользователя если они изменились
        updated = False
        
        # Обновляем username если изменился telegram username
        new_telegram_username = telegram_user_data.get("username")
        if new_telegram_username and user.telegram_username != new_telegram_username:
            user.telegram_username = new_telegram_username
            # Обновляем username если он был сгенерирован автоматически
            if user.username and user.username.startswith("tg_"):
                user.username = new_telegram_username or f"tg_{telegram_user_id}"
            updated = True
        
        new_first_name = telegram_user_data.get("first_name")
        if new_first_name and user.telegram_first_name != new_first_name:
            user.telegram_first_name = new_first_name
            updated = True
        
        new_last_name = telegram_user_data.get("last_name")
        if new_last_name is not None and user.telegram_last_name != new_last_name:
            user.telegram_last_name = new_last_name
            updated = True
        
        if updated:
            await db.commit()
            await db.refresh(user)
    
    # Создаем токен
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.get_identifier()},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Получает информацию о текущем пользователе.
    
    Args:
        current_user: Текущий пользователь из токена
        
    Returns:
        Информация о пользователе
    """
    return UserResponse.from_user(current_user)
