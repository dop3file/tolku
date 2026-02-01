"""API маршруты."""
import os
import uuid
from datetime import date
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.config import UPLOAD_DIR, MAX_FILE_SIZE
from app.models.database import get_db
from app.models.day_note import DayNote, NoteStatus
from app.models.user import User
from app.services.queue import QueueService
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/api/v1", tags=["day_notes"])


@router.post("/upload", response_model=dict)
async def upload_audio(
    file: UploadFile = File(...),
    note_date: Optional[str] = Query(None, description="Дата записи в формате YYYY-MM-DD (по умолчанию сегодня)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Загружает аудиофайл и создает/обновляет дневниковую запись за день.
    Если запись за этот день уже существует, она будет заменена.
    
    Args:
        file: Аудиофайл
        note_date: Дата записи в формате YYYY-MM-DD (по умолчанию сегодня)
        
    Returns:
        Информация о созданной/обновленной записи
    """
    # Проверка наличия имени файла
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя файла не указано"
        )
    
    # Проверка размера файла
    file_content = await file.read()
    if len(file_content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл пустой"
        )
    
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Файл слишком большой. Максимальный размер: {MAX_FILE_SIZE / 1024 / 1024} MB"
        )
    
    # Создаем директорию для загрузок, если её нет
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    
    # Генерируем уникальное имя файла
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Проверка расширения файла
    allowed_extensions = {'.wav', '.mp3', '.m4a', '.ogg', '.flac', '.webm'}
    if file_extension.lower() not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неподдерживаемый формат файла. Разрешенные форматы: {', '.join(allowed_extensions)}"
        )
    
    # Определяем дату записи
    try:
        if note_date:
            note_date_obj = date.fromisoformat(note_date)
        else:
            note_date_obj = date.today()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный формат даты. Используйте формат YYYY-MM-DD"
        )
    
    # Сохраняем файл
    try:
        with open(file_path, "wb") as f:
            f.write(file_content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при сохранении файла: {str(e)}"
        )
    
    # Проверяем, существует ли запись за этот день
    try:
        result = await db.execute(
            select(DayNote).filter(
                and_(
                    DayNote.user_id == current_user.id,
                    DayNote.note_date == note_date_obj
                )
            )
        )
        existing_note = result.scalar_one_or_none()
        
        if existing_note:
            # Если запись существует, удаляем старый файл и обновляем запись
            if os.path.exists(existing_note.file_path):
                try:
                    os.remove(existing_note.file_path)
                except Exception:
                    pass  # Игнорируем ошибки удаления старого файла
            
            # Обновляем существующую запись
            existing_note.filename = file.filename
            existing_note.file_path = file_path
            existing_note.status = NoteStatus.PENDING
            existing_note.transcript = None
            existing_note.analysis_result = None
            existing_note.error_message = None
            
            note = existing_note
        else:
            # Создаем новую запись
            note = DayNote(
                filename=file.filename,
                file_path=file_path,
                status=NoteStatus.PENDING,
                user_id=current_user.id,
                note_date=note_date_obj
            )
            db.add(note)
        
        await db.commit()
        await db.refresh(note)
    except Exception as e:
        # Удаляем файл при ошибке создания/обновления записи
        if os.path.exists(file_path):
            os.remove(file_path)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании/обновлении записи: {str(e)}"
        )
    
    # Отправляем запись в очередь
    try:
        queue_service = QueueService()
        await queue_service.send_task(note.id, file_path)
    except Exception as e:
        # Если очередь недоступна, обновляем статус записи
        note.status = NoteStatus.FAILED
        note.error_message = f"Ошибка отправки в очередь: {str(e)}"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Очередь сообщений недоступна: {str(e)}"
        )
    
    return {
        "id": note.id,
        "filename": note.filename,
        "note_date": note.note_date.isoformat(),
        "status": note.status.value,
        "created_at": note.created_at.isoformat() if note.created_at else None,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None
    }


@router.get("/day_notes/completed", response_model=List[dict])
async def get_completed_day_notes(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получает все завершенные дневниковые записи текущего пользователя с полной информацией.
    
    Args:
        skip: Количество пропущенных записей
        limit: Максимальное количество записей
        current_user: Текущий пользователь
        
    Returns:
        Список завершенных записей с полной информацией (transcript, analysis)
        Отсортированы по дате, новые первыми
    """
    result = await db.execute(
        select(DayNote)
        .filter(
            and_(
                DayNote.user_id == current_user.id,
                DayNote.status == NoteStatus.COMPLETED
            )
        )
        .offset(skip)
        .limit(limit)
        .order_by(DayNote.note_date.desc())
    )
    notes = result.scalars().all()
    
    return [
        {
            "id": note.id,
            "filename": note.filename,
            "file_path": note.file_path,
            "note_date": note.note_date.isoformat(),
            "status": note.status.value,
            "transcript": note.transcript,
            "analysis": note.get_analysis_result() or {},
            "created_at": note.created_at.isoformat() if note.created_at else None,
            "updated_at": note.updated_at.isoformat() if note.updated_at else None,
        }
        for note in notes
    ]


@router.get("/day_notes/{note_id}", response_model=dict)
async def get_day_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получает дневниковую запись по ID.
    
    Args:
        note_id: ID записи
        current_user: Текущий пользователь
        
    Returns:
        Информация о записи
    """
    result = await db.execute(
        select(DayNote).filter(
            DayNote.id == note_id,
            DayNote.user_id == current_user.id
        )
    )
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Запись не найдена"
        )
    
    response = {
        "id": note.id,
        "filename": note.filename,
        "note_date": note.note_date.isoformat(),
        "status": note.status.value,
        "created_at": note.created_at.isoformat() if note.created_at else None,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }
    
    if note.status == NoteStatus.COMPLETED:
        response["transcript"] = note.transcript
        analysis = note.get_analysis_result()
        if analysis:
            response["analysis"] = analysis
    elif note.status == NoteStatus.FAILED:
        response["error"] = note.error_message or "Неизвестная ошибка"
    
    return response


@router.get("/day_notes/by_date/{note_date}", response_model=dict)
async def get_day_note_by_date(
    note_date: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получает дневниковую запись по дате.
    
    Args:
        note_date: Дата в формате YYYY-MM-DD
        current_user: Текущий пользователь
        
    Returns:
        Информация о записи
    """
    try:
        note_date_obj = date.fromisoformat(note_date)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный формат даты. Используйте формат YYYY-MM-DD"
        )
    
    result = await db.execute(
        select(DayNote).filter(
            and_(
                DayNote.user_id == current_user.id,
                DayNote.note_date == note_date_obj
            )
        )
    )
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Запись за {note_date} не найдена"
        )
    
    response = {
        "id": note.id,
        "filename": note.filename,
        "note_date": note.note_date.isoformat(),
        "status": note.status.value,
        "created_at": note.created_at.isoformat() if note.created_at else None,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }
    
    if note.status == NoteStatus.COMPLETED:
        response["transcript"] = note.transcript
        analysis = note.get_analysis_result()
        if analysis:
            response["analysis"] = analysis
    elif note.status == NoteStatus.FAILED:
        response["error"] = note.error_message or "Неизвестная ошибка"
    
    return response


@router.get("/day_notes", response_model=List[dict])
async def list_day_notes(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получает список дневниковых записей текущего пользователя.
    
    Args:
        skip: Количество пропущенных записей
        limit: Максимальное количество записей
        current_user: Текущий пользователь
        
    Returns:
        Список записей пользователя (отсортированы по дате, новые первыми)
    """
    result = await db.execute(
        select(DayNote)
        .filter(DayNote.user_id == current_user.id)
        .offset(skip)
        .limit(limit)
        .order_by(DayNote.note_date.desc())
    )
    notes = result.scalars().all()
    return [
        {
            "id": note.id,
            "filename": note.filename,
            "note_date": note.note_date.isoformat(),
            "status": note.status.value,
            "created_at": note.created_at.isoformat() if note.created_at else None,
            "updated_at": note.updated_at.isoformat() if note.updated_at else None,
        }
        for note in notes
    ]
