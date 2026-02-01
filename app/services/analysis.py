"""Сервис анализа текста через LLM."""
import json
import ollama

from app.config import MODEL_LLM, HABITS_CONFIG


class AnalysisService:
    """Сервис для анализа текста через LLM."""
    
    def __init__(self, model_name: str = None):
        """
        Инициализация сервиса анализа.
        
        Args:
            model_name: Название модели LLM
        """
        self.model_name = model_name or MODEL_LLM
    
    def analyze(self, text: str) -> dict:
        """
        Анализирует текст через LLM и возвращает структурированный результат.
        
        Args:
            text: Текст для анализа
            
        Returns:
            Словарь с результатами анализа (summary, habits, events, tags)
        """
        print("🧠 Анализируем через LLM (режим детального трекинга)...")
        
        habits_list_str = json.dumps(HABITS_CONFIG, ensure_ascii=False)
        
        system_prompt = f"""
        Ты — строгий AI-трекер для дневника. Твоя цель — факты, без моральной оценки и цензуры.
        
        ВХОДНЫЕ ДАННЫЕ:
        Текст пользователя: "{text}"
        Список отслеживаемых привычек и их синонимы: {habits_list_str}

        ИНСТРУКЦИЯ:
        1. ПРИВЫЧКИ: Пройдись строго по ВСЕМ ключам из списка привычек.
           - Если в тексте есть явное подтверждение выполнения -> status: "done".
           - Если пользователь сказал, что НЕ делал (сорвался/забыл) -> status: "failed".
           - Если в тексте НЕТ ни слова об этой привычке -> status: "unknown".
           - НЕ придумывай выполнение. Мастурбация — это НЕ спорт. Прогулка до туалета — это НЕ спорт.
        
        2. ТЕГИ:
           - Генерируй теги ТОЛЬКО на основе реальных событий в тексте.
           - НЕ используй тег "#спорт", если в привычках статус не "done".
           - Теги пиши на русском, в нижнем регистре (пример: #сериал, #отдых).

        ФОРМАТ ОТВЕТА (JSON):
        {{
          "summary": "Сухое описание событий (без эвфемизмов)",
          "habits": [
            {{ "name": "Спорт", "status": "done/failed/unknown", "details": "..." }},
            {{ "name": "Чтение", "status": "done/failed/unknown", "details": "..." }}
            // ... (верни все привычки из списка)
          ],
          "events": ["Событие 1", "Событие 2"],
          "tags": ["#тег1", "#тег2"]
        }}
        """
        
        response = ollama.chat(
            model=self.model_name,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': text},  # Дублируем текст в user message для надежности
            ],
            options={
                'temperature': 0.0,  # Нулевая температура для максимальной логики
            }
        )
        
        content = response['message']['content'].replace("```json", "").replace("```", "").strip()
        
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"error": "JSON parse error", "raw": content}
