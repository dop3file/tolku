"""Сервис транскрибации аудио."""
import os
from pydub import AudioSegment
import gigaam
import torch
import torchaudio

# --- ХАК ДЛЯ TORCHAUDIO ---
# (на случай если старые либы GigaAM всё еще жалуются)
if not hasattr(torchaudio, "set_audio_backend"):
    torchaudio.set_audio_backend = lambda x: None
# --------------------------

from app.config import CHUNK_LENGTH_MS


class TranscriptionService:
    """Сервис для преобразования речи в текст."""
    
    def __init__(self, device: str = None):
        """
        Инициализация сервиса транскрибации.
        
        Args:
            device: Устройство для обработки ("cuda", "cpu", "mps")
        """
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            if torch.backends.mps.is_available():
                device = "cpu"  # MPS нестабилен для аудио
        
        self.device = device
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Загружает модель GigaAM."""
        print(f"🚀 Загружаем модель GigaAM на {self.device}...")
        self.model = gigaam.load_model("ctc", device=self.device)
    
    def transcribe(self, audio_path: str) -> str:
        """
        Безопасная транскрибация. Если файл длинный — режет на куски.
        
        Args:
            audio_path: Путь к аудиофайлу
            
        Returns:
            Полный транскрибированный текст
        """
        print(f"🎙️ Загружаем аудио: {audio_path}...")
        
        # Конвертируем всё в wav 16k mono (GigaAM любит такой формат)
        audio = AudioSegment.from_file(audio_path)
        audio = audio.set_frame_rate(16000).set_channels(1)
        
        full_text = []
        
        # Режем на куски (GigaAM CTC лучше ест куски до 30-60 сек)
        # Если файл короче 1 минуты, цикл выполнится 1 раз
        for i, chunk in enumerate(audio[::CHUNK_LENGTH_MS]):
            chunk_name = f"temp_chunk_{i}.wav"
            chunk.export(chunk_name, format="wav")
            
            try:
                # Обычный transcribe не требует pyannote!
                text_chunk = self.model.transcribe(chunk_name)
                full_text.append(text_chunk)
                print(f"   ✅ Кусок {i+1}: {text_chunk[:50]}...")
            finally:
                if os.path.exists(chunk_name):
                    os.remove(chunk_name)
        
        return " ".join(full_text)
