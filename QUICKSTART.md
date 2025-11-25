# Быстрый старт Mini-CRM

## 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

## 2. Запуск сервера

### Способ 1: Используя uvicorn напрямую
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Способ 2: Используя скрипт
```bash
python run.py
```

## 3. Проверка работы

Откройте в браузере:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health check**: http://localhost:8000/health

## 4. Тестирование функциональности

Запустите демо-скрипт:
```bash
python demo.py
```

## 5. Основные API endpoints

### Создание оператора
```bash
curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Иван", "max_active_contacts": 10, "is_active": true}'
```

### Создание источника
```bash
curl -X POST http://localhost:8000/api/sources/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Telegram", "description": "Main Telegram bot", "is_active": true}'
```

### Установка веса оператора для источника
```bash
curl -X POST http://localhost:8000/api/sources/1/operators/1/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 1, "weight": 50.0}'
```

### Создание обращения (с автоматическим распределением)
```bash
curl -X POST http://localhost:8000/api/contacts/ \
  -H "Content-Type: application/json" \
  -d '{"lead_external_id": "+79991234567", "source_id": 1, "message": "Привет"}'
```

### Просмотр статистики оператора
```bash
curl http://localhost:8000/api/operators/1/stats
```

### Просмотр статистики распределения источника
```bash
curl http://localhost:8000/api/sources/1/stats
```

## 6. Структура проекта

```
mini-crm/
├── main.py                 # Entry point
├── run.py                  # Скрипт быстрого старта
├── demo.py                 # Демонстрационный скрипт
├── requirements.txt        # Зависимости
├── README.md              # Полная документация
├── QUICKSTART.md          # Этот файл
├── .gitignore
└── app/
    ├── __init__.py
    ├── database.py        # Конфигурация БД
    ├── models.py          # SQLAlchemy модели
    ├── schemas.py         # Pydantic валидация
    ├── services.py        # Бизнес-логика
    └── routes/
        ├── __init__.py
        ├── operators.py   # API для операторов
        ├── sources.py     # API для источников
        ├── leads.py       # API для лидов
        └── contacts.py    # API для контактов
```

## 7. Алгоритм работы

При создании нового обращения:

1. **Поиск/создание лида** — по `external_id` (телефон, email, уникальный ID)
2. **Проверка источника** — источник должен существовать
3. **Получение доступных операторов**:
   - Активные (`is_active=true`)
   - Не переполненные (`current_load < max_active_contacts`)
   - Настроенные на этот источник
4. **Взвешенный выбор** — оператор выбирается с вероятностью = `его_вес / сумма_всех_весов`
5. **Создание контакта** — связь Lead ↔ Source ↔ Operator

**Если нет доступных операторов** → контакт создаётся с `operator_id=NULL`

## 8. Примеры использования

### Сценарий: Распределение обращений между 3 операторами

```bash
# 1. Создаём операторов
curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Оп1", "max_active_contacts": 10}'

curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Оп2", "max_active_contacts": 15}'

curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Оп3", "max_active_contacts": 12}'

# 2. Создаём источник
curl -X POST http://localhost:8000/api/sources/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Telegram Bot"}'

# 3. Настраиваем веса (30%, 50%, 20%)
curl -X POST http://localhost:8000/api/sources/1/operators/1/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 1, "weight": 30}'

curl -X POST http://localhost:8000/api/sources/1/operators/2/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 2, "weight": 50}'

curl -X POST http://localhost:8000/api/sources/1/operators/3/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 3, "weight": 20}'

# 4. Создаём обращение (система автоматически распределит оператора)
curl -X POST http://localhost:8000/api/contacts/ \
  -H "Content-Type: application/json" \
  -d '{"lead_external_id": "+79991234567", "source_id": 1, "message": "Помощь нужна"}'

# 5. Смотрим статистику
curl http://localhost:8000/api/operators/1/stats
curl http://localhost:8000/api/sources/1/stats
```

## 9. Поля ответа при создании контакта

```json
{
  "id": 42,
  "lead_id": 5,
  "lead_external_id": "+79991234567",
  "source_id": 1,
  "source_name": "Telegram Bot",
  "operator_id": 2,
  "operator_name": "Оп2",
  "status": "active",
  "message": "Помощь нужна",
  "created_at": "2025-11-25T12:34:56.789Z",
  "assigned_at": "2025-11-25T12:34:56.800Z"
}
```

## 10. Решение проблем

**Проблема**: `Error: Port 8000 already in use`
```bash
# Измените порт:
uvicorn main:app --port 8001
```

**Проблема**: `ModuleNotFoundError: No module named 'fastapi'`
```bash
# Переустановите зависимости:
pip install --upgrade -r requirements.txt
```

**Проблема**: База данных нарушена
```bash
# Удалите и пересоздайте:
rm mini_crm.db
python -c "from app.models import *; from main import app"
```

## 11. Дальнейшее развитие

- [ ] Добавить аутентификацию (JWT)
- [ ] Миграции БД (Alembic)
- [ ] Асинхронность (async SQLAlchemy)
- [ ] Кэширование статистики
- [ ] Логирование всех операций
- [ ] Unit-тесты и интеграционные тесты
- [ ] Docker контейнеризация
- [ ] Переназначение контактов между операторами

Для подробной информации см. `README.md`
