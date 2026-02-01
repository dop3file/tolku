"""Утилиты для обработки тегов и других вспомогательных функций."""
import re
from typing import List


def clean_tags(tags: List[str]) -> List[str]:
    """
    Очищает теги от недопустимых символов.
    
    Args:
        tags: Список тегов
        
    Returns:
        Очищенный список тегов
    """
    cleaned = []
    # Регулярка: только решетка + буквы (рус/англ) + цифры
    regex = re.compile(r"^#[а-яёa-z0-9_]+$")
    for t in tags:
        t = t.strip().lower()
        if not t.startswith("#"):
            t = "#" + t
        if regex.match(t):
            cleaned.append(t)
    return cleaned
