"""Модель пользователя."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship

from app.models.database import Base


class User(Base):
    """Модель пользователя."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=True)
    email = Column(String, unique=True, index=True, nullable=True)
    hashed_password = Column(String, nullable=True)  # Может быть None для Telegram пользователей
    
    # Telegram данные
    telegram_user_id = Column(Integer, unique=True, index=True, nullable=True)
    telegram_username = Column(String, nullable=True)
    telegram_first_name = Column(String, nullable=True)
    telegram_last_name = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Связь с дневниковыми записями
    day_notes = relationship("DayNote", back_populates="owner", cascade="all, delete-orphan")
    
    def get_display_name(self) -> str:
        """Возвращает отображаемое имя пользователя."""
        if self.telegram_first_name:
            name = self.telegram_first_name
            if self.telegram_last_name:
                name += f" {self.telegram_last_name}"
            return name
        elif self.username:
            return self.username
        elif self.email:
            return self.email
        return f"User {self.id}"
    
    def get_identifier(self) -> str:
        """Возвращает уникальный идентификатор для JWT токена."""
        if self.telegram_user_id:
            return f"tg_{self.telegram_user_id}"
        elif self.username:
            return self.username
        elif self.email:
            return self.email
        return str(self.id)
