"""Модель дневниковой записи."""
import json
from datetime import datetime, date
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Enum as SQLEnum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
import enum

from app.models.database import Base


class NoteStatus(str, enum.Enum):
    """Статусы обработки записи."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DayNote(Base):
    """Модель дневниковой записи за день."""
    __tablename__ = "day_notes"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    status = Column(SQLEnum(NoteStatus), default=NoteStatus.PENDING, nullable=False)
    
    # Дата записи (без времени)
    note_date = Column(Date, nullable=False, index=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Связь с пользователем
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    owner = relationship("User", back_populates="day_notes")
    
    # Результаты обработки
    transcript = Column(Text, nullable=True)
    analysis_result = Column(Text, nullable=True)  # JSON строка
    
    # Ошибки
    error_message = Column(Text, nullable=True)
    
    # Уникальное ограничение: один пользователь - одна запись в день
    __table_args__ = (
        UniqueConstraint('user_id', 'note_date', name='uq_user_date'),
    )

    def set_analysis_result(self, result: dict):
        """Сохраняет результат анализа как JSON строку."""
        self.analysis_result = json.dumps(result, ensure_ascii=False)

    def get_analysis_result(self) -> Optional[dict]:
        """Получает результат анализа как словарь."""
        if self.analysis_result:
            return json.loads(self.analysis_result)
        return None
