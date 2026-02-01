# Исправление ошибки bcrypt

## Проблема

Ошибка: `AttributeError: module 'bcrypt' has no attribute '__about__'`

Это происходит из-за несовместимости между `passlib` и `bcrypt` версии 4.1.0+. В bcrypt 4.1.0+ был удален атрибут `__about__`, который `passlib` все еще пытается использовать.

## Решение

Зафиксирована версия `bcrypt` до 4.0.1 в `pyproject.toml` и `requirements.txt`.

### Обновите зависимости:

**Если используете Poetry:**
```bash
poetry update bcrypt
# или
poetry install
```

**Если используете pip:**
```bash
pip install bcrypt==4.0.1
# или
pip install -r requirements.txt
```

### Проверка версии:

```bash
python -c "import bcrypt; print(bcrypt.__version__)"
```

Должно быть: `4.0.1` (или ниже, но не 4.1.0+)

## Альтернативное решение

Если проблема сохраняется, можно использовать bcrypt напрямую вместо passlib, но это потребует изменения кода в `app/auth/security.py`.

## Примечание

Эта ошибка не критична - она "trapped" (перехвачена) и не мешает работе хеширования паролей, но создает предупреждения в логах.
