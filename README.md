# Mini-CRM Lead Distribution Service

Мини-CRM сервис для автоматического распределения лидов (обращений) между операторами с учётом весов (компетенций) и лимитов нагрузки.

## Запуск проекта

### Установка зависимостей

```bash
pip install -r requirements.txt
```

### Запуск сервера

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Сервер запустится на `http://localhost:8000`

### Документация API

Интерактивная документация доступна по адресам:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Архитектура системы

### Модель данных

Система состоит из четырёх основных сущностей:

#### 1. **Operator** (Оператор)
- **Поля:**
  - `id` — уникальный идентификатор
  - `name` — имя оператора (уникально)
  - `is_active` — активен ли оператор (может ли получать новые обращения)
  - `max_active_contacts` — максимальное количество активных обращений
  - `created_at` — дата создания

- **Связи:**
  - многие-ко-многим с `Source` через `SourceOperatorWeight` (веса для каждого источника)
  - один-ко-многим с `Contact` (обслуживаемые контакты)

#### 2. **Lead** (Лид)
- **Поля:**
  - `id` — уникальный идентификатор
  - `external_id` — внешний уникальный идентификатор (телефон, email, ID в CRM, т.п.)
  - `name` — имя лида (опционально)
  - `created_at` — дата создания

- **Логика:**
  - Один и тот же лид может создать несколько обращений из разных источников
  - Идентификация лида происходит по `external_id` для гарантии уникальности

#### 3. **Source** (Источник/Бот)
- **Поля:**
  - `id` — уникальный идентификатор
  - `name` — название источника (бота)
  - `description` — описание
  - `is_active` — активен ли источник
  - `created_at` — дата создания

- **Связи:**
  - многие-ко-многим с `Operator` через `SourceOperatorWeight` (конфигурация операторов для источника)

#### 4. **Contact** (Обращение)
- **Поля:**
  - `id` — уникальный идентификатор
  - `lead_id` — ссылка на лида
  - `source_id` — ссылка на источник обращения
  - `operator_id` — ссылка на назначенного оператора (может быть NULL)
  - `status` — статус: `new`, `active`, `closed`
  - `message` — сообщение/описание обращения (опционально)
  - `created_at` — время создания обращения
  - `assigned_at` — время назначения оператора

#### 5. **SourceOperatorWeight** (Вес оператора для источника)
- **Поля:**
  - `id` — уникальный идентификатор
  - `source_id` — ссылка на источник
  - `operator_id` — ссылка на оператора
  - `weight` — числовой вес (вероятность/доля трафика)
  - `created_at` — дата создания

**Связи в схеме БД:**

```
Lead (1) ←→ (∞) Contact
Source (1) ←→ (∞) Contact
Operator (1) ←→ (∞) Contact
Operator (∞) ←→ (∞) Source (через SourceOperatorWeight)
```

## Алгоритм распределения обращений

### Общий процесс

При создании нового обращения (Contact) система выполняет следующие шаги:

```
1. Определение/создание лида
   ├─ Поиск существующего лида по external_id
   └─ Если не найден → создание нового лида

2. Определение доступных операторов
   ├─ Получить всех операторов, настроенных для этого источника
   ├─ Отфильтровать по условиям:
   │  ├─ is_active = true
   │  └─ текущая_нагрузка < max_active_contacts
   └─ Получить их веса

3. Распределение с учётом весов
   ├─ Использовать взвешенный случайный выбор
   │  └─ Вероятность выбора оператора = его_вес / сумма_всех_весов
   └─ При необходимости выбрать другого, если первый переполнен

4. Создание обращения
   ├─ Записать связь: Lead ↔ Source ↔ Operator
   └─ Установить статус 'active' (если оператор найден) или 'new' (если нет)
```

### Определение нагрузки оператора

**Нагрузка** — это количество активных обращений оператора.

- **Активные обращения**: контакты со статусом `"new"` или `"active"`
- **Считаются ко всем источникам**: текущая_нагрузка = COUNT(Contact) WHERE operator_id=X AND status IN ('new', 'active')
- **Оператор имеет доступность**, если: текущая_нагрузка < max_active_contacts

### Взвешенное распределение

Каждый оператор имеет **вес** для каждого источника (настраивается отдельно).

**Пример:**
```
Источник: Telegram Bot
├─ Оператор 1: вес = 10
├─ Оператор 2: вес = 30
└─ Оператор 3: вес = 60

Сумма весов = 100

Вероятность выбора:
├─ Оператор 1: 10/100 = 10%
├─ Оператор 2: 30/100 = 30%
└─ Оператор 3: 60/100 = 60%
```

**Алгоритм выбора:**
1. Берём список доступных операторов (активные + не переполненные) с их весами
2. Используем `random.choices()` с весами для вероятностного выбора
3. Это гарантирует, что в среднем распределение будет близко к заданным процентам

### Обработка крайних случаев

| Сценарий | Обработка |
|---------|-----------|
| Нет доступных операторов | Обращение создаётся с `operator_id=NULL` и статусом `'new'` |
| Оператор достиг лимита | Выбирается следующий из доступных согласно весам |
| Оператор неактивен | Исключается из списка доступных |
| Источник не существует | Возвращается HTTP 404 |
| Лид уже существует | Используется существующий лид, новый контакт привязывается к нему |

## API Endpoints

### Операторы

#### Создание оператора
```
POST /api/operators/
Content-Type: application/json

{
  "name": "Иван Петров",
  "max_active_contacts": 15,
  "is_active": true
}
```

#### Получение списка операторов
```
GET /api/operators/?skip=0&limit=100
```

#### Получение оператора по ID
```
GET /api/operators/{operator_id}
```

#### Обновление оператора
```
PUT /api/operators/{operator_id}
Content-Type: application/json

{
  "is_active": false,
  "max_active_contacts": 20
}
```

#### Получение статистики оператора
```
GET /api/operators/{operator_id}/stats

Ответ:
{
  "operator_id": 1,
  "operator_name": "Иван Петров",
  "is_active": true,
  "max_active_contacts": 15,
  "current_active_contacts": 8,
  "total_contacts": 25,
  "contacts_by_source": {
    "Telegram Bot": 10,
    "WhatsApp": 15
  }
}
```

### Источники

#### Создание источника
```
POST /api/sources/
Content-Type: application/json

{
  "name": "Telegram Bot",
  "description": "Основной telegram бот",
  "is_active": true
}
```

#### Получение списка источников
```
GET /api/sources/?skip=0&limit=100
```

#### Получение источника по ID
```
GET /api/sources/{source_id}
```

#### Обновление источника
```
PUT /api/sources/{source_id}
Content-Type: application/json

{
  "name": "Telegram Bot Updated"
}
```

#### Установка веса оператора для источника
```
POST /api/sources/{source_id}/operators/{operator_id}/weight
Content-Type: application/json

{
  "operator_id": 1,
  "weight": 50.0
}
```

#### Получение весов операторов для источника
```
GET /api/sources/{source_id}/weights
```

#### Получение статистики распределения источника
```
GET /api/sources/{source_id}/stats

Ответ:
{
  "source_id": 1,
  "source_name": "Telegram Bot",
  "total_contacts": 100,
  "contacts_by_operator": {
    "Иван Петров": 30,
    "Мария Сидорова": 70
  }
}
```

### Лиды

#### Получение списка лидов
```
GET /api/leads/?skip=0&limit=100
```

#### Получение лида по ID
```
GET /api/leads/{lead_id}
```

#### Получение всех обращений лида
```
GET /api/leads/{lead_id}/contacts
```

### Контакты (Обращения)

#### Создание обращения с автоматическим распределением
```
POST /api/contacts/
Content-Type: application/json

{
  "lead_external_id": "+79991234567",
  "source_id": 1,
  "message": "Здравствуйте, интересует тариф"
}

Ответ:
{
  "id": 42,
  "lead_id": 5,
  "lead_external_id": "+79991234567",
  "source_id": 1,
  "source_name": "Telegram Bot",
  "operator_id": 2,
  "operator_name": "Мария Сидорова",
  "status": "active",
  "message": "Здравствуйте, интересует тариф",
  "created_at": "2025-11-25T12:34:56.789Z",
  "assigned_at": "2025-11-25T12:34:56.800Z"
}
```

#### Получение списка обращений
```
GET /api/contacts/?skip=0&limit=100
```

#### Получение обращения по ID
```
GET /api/contacts/{contact_id}
```

#### Обновление статуса обращения
```
PUT /api/contacts/{contact_id}?status=closed
```

## Пример использования

### 1. Создание операторов
```bash
curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Иван", "max_active_contacts": 10}'

curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Мария", "max_active_contacts": 15}'

curl -X POST http://localhost:8000/api/operators/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Сергей", "max_active_contacts": 12}'
```

### 2. Создание источников
```bash
curl -X POST http://localhost:8000/api/sources/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Telegram", "description": "Telegram Bot"}'

curl -X POST http://localhost:8000/api/sources/ \
  -H "Content-Type: application/json" \
  -d '{"name": "WhatsApp", "description": "WhatsApp Bot"}'
```

### 3. Настройка весов операторов для Telegram
```bash
# Иван: 30%
curl -X POST http://localhost:8000/api/sources/1/operators/1/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 1, "weight": 30}'

# Мария: 50%
curl -X POST http://localhost:8000/api/sources/1/operators/2/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 2, "weight": 50}'

# Сергей: 20%
curl -X POST http://localhost:8000/api/sources/1/operators/3/weight \
  -H "Content-Type: application/json" \
  -d '{"operator_id": 3, "weight": 20}'
```

### 4. Регистрация обращений
```bash
# Обращение от лида +79991234567 через Telegram
curl -X POST http://localhost:8000/api/contacts/ \
  -H "Content-Type: application/json" \
  -d '{
    "lead_external_id": "+79991234567",
    "source_id": 1,
    "message": "Привет, нужна помощь"
  }'

# То же лид, но через WhatsApp (другой контакт)
curl -X POST http://localhost:8000/api/contacts/ \
  -H "Content-Type: application/json" \
  -d '{
    "lead_external_id": "+79991234567",
    "source_id": 2,
    "message": "Повторный запрос через WhatsApp"
  }'
```

### 5. Просмотр статистики
```bash
# Статистика по оператору
curl http://localhost:8000/api/operators/1/stats

# Статистика распределения по источнику
curl http://localhost:8000/api/sources/1/stats

# Все обращения лида
curl http://localhost:8000/api/leads/1/contacts
```

## Особенности реализации

### Алгоритм распределения
- **Взвешенный случайный выбор**: используется `random.choices()` для выбора оператора с вероятностью, пропорциональной его весу
- **Проверка лимитов**: перед распределением проверяется, что оператор не превышает `max_active_contacts`
- **Гибкость**: если оператор "выиграл" по весам, но переполнен, система автоматически выбирает другого доступного

### Идентификация лидов
- Лиды идентифицируются по **unique** полю `external_id`
- Может быть телефон, email, user_id, telegram_id, или другой уникальный идентификатор
- Один лид может создать несколько обращений (Contact) из разных источников

### Определение нагрузки
- **Активные обращения** = контакты со статусом `new` или `active`
- Нагрузка считается **по всем источникам** (операторы работают со всеми ботами)
- Когда контакт закрывается (`status='closed'`), он перестаёт считаться в нагрузке

### Обработка ошибок
- Если источник не найден → HTTP 404
- Если нет доступных операторов → контакт создаётся без оператора (`operator_id=NULL`, статус `new`)
- Если лид уже существует → используется существующий лид (idempotent)

## Структура проекта

```
mini-crm/
├── main.py                 # Entry point приложения
├── requirements.txt        # Зависимости
├── README.md              # Этот файл
├── app/
│   ├── __init__.py
│   ├── database.py        # Настройки БД и зависимость для сессии
│   ├── models.py          # SQLAlchemy модели (ORM)
│   ├── schemas.py         # Pydantic схемы для валидации запросов/ответов
│   ├── services.py        # Бизнес-логика (DistributionService)
│   └── routes/
│       ├── __init__.py
│       ├── operators.py   # CRUD для операторов + статистика
│       ├── sources.py     # CRUD для источников + управление весами
│       ├── leads.py       # CRUD для лидов
│       └── contacts.py    # CRUD для обращений + распределение
└── mini_crm.db           # SQLite база данных (создаётся автоматически)
```

## Технологический стек

- **Python 3.7+**
- **FastAPI** 0.104.1 — веб-фреймворк
- **SQLAlchemy** 2.0.23 — ORM
- **Pydantic** 2.5.0 — валидация данных
- **SQLite** — база данных (в файле `mini_crm.db`)

## Возможные улучшения

1. **Детерминированное распределение**: вместо случайного выбора использовать алгоритм, который запоминает историю и точнее соблюдает доли
2. **Миграции**: добавить Alembic для управления версиями схемы БД
3. **Тесты**: написать unit-тесты и интеграционные тесты
4. **Логирование**: добавить логирование всех распределений для аудита
5. **Кэширование**: кэшировать доступных операторов и их нагрузку для оптимизации
6. **Асинхронность**: переключиться на async SQLAlchemy для лучшей масштабируемости
7. **Docker**: добавить Dockerfile для контейнеризации
8. **Переназначение**: добавить возможность переназначить обращение другому оператору

## Контакты / Вопросы

Если у вас есть вопросы по архитектуре или использованию — обратитесь к документации API через `/docs`.
