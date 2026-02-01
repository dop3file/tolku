"""
Скрипт для локальной обработки аудио (legacy, для совместимости).
Для продакшена используйте API и worker.
"""
import os
import json
import torch
import gigaam
from pydub import AudioSegment

from app.services.transcription import TranscriptionService
from app.services.analysis import AnalysisService

# --- ХАК ДЛЯ TORCHAUDIO ---
# (на случай если старые либы GigaAM всё еще жалуются)
import torchaudio
if not hasattr(torchaudio, "set_audio_backend"):
    torchaudio.set_audio_backend = lambda x: None
# --------------------------


def main():
    """Обработка аудиофайла локально."""
    # Инициализируем сервисы
    transcription_service = TranscriptionService()
    analysis_service = AnalysisService()

    # Имя файла
    audio_file = "test.wav"
    
    if not os.path.exists(audio_file):
        print(f"❌ Файл {audio_file} не найден!")
        return

    # 1. Speech-to-Text
    raw_text = transcription_service.transcribe(audio_file)
    print(f"\n📝 Полный текст:\n{raw_text}\n")

    # 2. LLM Analysis
    if raw_text.strip():
        result = analysis_service.analyze(raw_text)
        print("📊 Результат:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("⚠️ Текст пустой, нечего анализировать.")


if __name__ == "__main__":
    main()
