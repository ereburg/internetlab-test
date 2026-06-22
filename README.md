# Contact Form API

Backend-сервис для лендинг-презентации разработчика с AI-интеграцией.

## Стек технологий

| Компонент | Технология |
|---|---|
| **Язык** | Python 3.11 |
| **Фреймворк** | FastAPI 0.138 |
| **Валидация** | Pydantic 2.13 |
| **ORM** | SQLAlchemy 2.0 + SQLite |
| **AI** | OpenAI SDK 2.43 (Chat Completions API) |
| **ASGI сервер** | Uvicorn |
| **Документация** | OpenAPI/Swagger (автоматически) |
| **Тесты** | pytest + httpx |
| **Почта (dev)** | Mailpit (SMTP-перехватчик) |
| **Инфраструктура** | Docker / docker-compose |

### Почему именно эти технологии

- **Python + FastAPI** — требование ТЗ (PHP или Python), FastAPI даёт типизацию, автодокументацию и асинхронность «из коробки»
- **SQLite** — не требует отдельного СУБД-сервера, файл хранится рядом с приложением, идеально для тестового задания
- **SQLAlchemy** — стандарт де-факто для ORM в Python, миграции не нужны для такого объёма данных
- **OpenAI SDK** — универсальный клиент для любого OpenAI-совместимого API (OpenAI, llama.cpp, Ollama, omlx)
- **Mailpit** — SMTP-перехватчик для разработки, не требует регистрации, работает локально

## Быстрый старт

### Требования

- Docker и docker-compose
- OpenAI-совместимый API (локально или облачный)

### Запуск

```bash
# 1. Настроить окружение
cp .env.example .env
# Отредактировать .env (OPENAI_API_KEY, OPENAI_BASE_URL и т.д.)

# 2. Запустить
docker compose up --build
```

### После запуска

| Адрес | Назначение |
|---|---|
| `http://localhost:8000` | Форма обратной связи |
| `http://localhost:8000/docs` | Swagger-документация API |
| `http://localhost:8025` | Mailpit — просмотр отправленных писем |
| `http://localhost:8000/api/health` | Статус сервера |
| `http://localhost:8000/api/metrics` | Статистика обращений |

### Без Docker

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Конфигурация (.env)

| Переменная | По умолчанию | Описание |
|---|---|---|
| `OPENAI_API_KEY` | `sk-no-key-required` | API ключ OpenAI (или заглушка для локальной LLM) |
| `OPENAI_BASE_URL` | `http://host.docker.internal:8080/v1` | Базовый URL OpenAI-совместимого API |
| `OPENAI_MODEL` | `local-model` | Название модели |
| `SMTP_HOST` | — | SMTP сервер (пусто — почта отключена) |
| `SMTP_PORT` | `587` | Порт SMTP |
| `SMTP_USER` | — | Логин SMTP |
| `SMTP_PASSWORD` | — | Пароль SMTP |
| `OWNER_EMAIL` | — | Email владельца для уведомлений |
| `CORS_ORIGINS` | `http://localhost:8000` | Разрешённые источники CORS |
| `MAX_REQUESTS_PER_MINUTE` | `10` | Лимит запросов на IP |

### Пример для omlx (локальная LLM)

```env
OPENAI_API_KEY=omlx
OPENAI_BASE_URL=http://host.docker.internal:8001/v1
OPENAI_MODEL=local-model
SMTP_HOST=mailpit
SMTP_PORT=1025
OWNER_EMAIL=owner@test.local
```

## Архитектура

### Структура проекта

```
app/
├── main.py                    # FastAPI app, lifespan, CORS, error handlers
├── config.py                  # Pydantic Settings из .env
├── api/
│   ├── contact.py             # POST /api/contact
│   ├── health.py              # GET /api/health
│   ├── metrics.py             # GET /api/metrics
│   └── test_email.py          # POST /api/test-email
├── schemas/
│   ├── contact.py             # ContactForm, AIResult, ContactResponse
│   └── common.py              # SuccessResponse, ErrorResponse
├── services/
│   ├── ai_service.py          # OpenAI анализ + fallback
│   ├── email_service.py       # SMTP отправка (BackgroundTasks)
│   ├── metrics_service.py     # Статистика in-memory + сброс в JSON
│   └── contact_service.py     # Оркестратор: save → AI → metrics → email
├── middleware/
│   ├── rate_limiter.py        # Rate limiting (in-memory sliding window)
│   ├── logger_middleware.py   # JSON-логирование с PII-маскировкой
│   └── security_middleware.py # Лимит тела запроса + real IP
├── database/
│   ├── database.py            # SQLAlchemy engine + init
│   └── models.py              # ContactRequest модель
├── utils/
│   ├── logger.py              # RotatingFileHandler + JSON formatter
│   └── errors.py              # Глобальный exception handler
│
static/                        # Фронтенд
├── index.html                 # Форма обратной связи (русский язык)
├── css/style.css              # Стили
└── js/app.js                  # Клиентская логика
```

### Паттерны

- **Layered architecture**: Controllers (`api/`) → Services (`services/`) → Database (`database/`)
- **Dependency Injection**: FastAPI `Depends()` для сессий БД, `BackgroundTasks` для асинхронной отправки
- **BackgroundTasks**: Email отправка не блокирует ответ клиенту (fire-and-forget)
- **Graceful fallback**: При недоступности AI используются шаблонные ответы, бизнес-логика не прерывается
- **Structured logging**: JSON-формат с PII-маскировкой, ротация файлов
- **Middleware chain**: Security → Rate Limiter → Logger (каждый слой отвечает за свою зону ответственности)

### Полный цикл обработки запроса

```
Форма → POST /api/contact → Валидация (Pydantic) → Сохранение в SQLite →
AI-анализ (sentiment + category + reply) → Обновление записи →
Метрики (in-memory) → Email владельцу (BackgroundTasks) →
Email пользователю (BackgroundTasks) → Ответ клиенту
```

## API Endpoints

### POST /api/contact

Отправка формы обратной связи. Основной эндпоинт.

**Request:**
```json
{
  "name": "Иван",
  "email": "ivan@example.com",
  "phone": "+7 999 123-45-67",
  "comment": "Не работает кнопка входа, ошибка 500"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "request_id": 1,
    "sentiment": "negative",
    "category": "bug",
    "reply": "Приносим извинения за неудобства! Наша команда уже исправляет ошибку на странице входа. Мы уведомим вас, как только всё заработает."
  }
}
```

**Validation errors (422):**
```json
{
  "detail": [{
    "loc": ["body", "email"],
    "msg": "value is not a valid email address",
    "type": "value_error"
  }]
}
```

**Rate limit (429):**
```json
{
  "success": false,
  "error": "Too many requests. Try again later."
}
```

### GET /api/health

Проверка статуса всех зависимостей.

```json
{
  "status": "ok",
  "checks": {
    "database": { "status": "ok" },
    "openai": { "status": "ok" },
    "smtp": { "status": "not_configured" }
  }
}
```

### GET /api/metrics

Статистика обращений (in-memory, сбрасывается при перезапуске).

```json
{
  "success": true,
  "data": {
    "total_requests": 42,
    "by_category": {
      "question": 20,
      "complaint": 5,
      "feature": 10,
      "bug": 3,
      "other": 4
    },
    "by_sentiment": {
      "positive": 25,
      "neutral": 12,
      "negative": 5
    }
  }
}
```

### POST /api/test-email

Отправляет тестовые письма в Mailpit (для отладки почты).

```json
{
  "success": true,
  "owner_email_sent": true,
  "user_confirmation_sent": true
}
```

### Статус-коды

| Код | Описание |
|---|---|
| `200 OK` | Успешный запрос |
| `422 Unprocessable Entity` | Ошибка валидации полей |
| `429 Too Many Requests` | Превышен лимит запросов |
| `413 Payload Too Large` | Тело запроса > 100KB |
| `500 Internal Server Error` | Внутренняя ошибка (логируется, клиенту без traceback) |

## AI-интеграция

### Что делает AI

Один запрос к LLM возвращает JSON с тремя полями:

| Поле | Описание | Возможные значения |
|---|---|---|
| `sentiment` | Тональность сообщения | `positive`, `neutral`, `negative` |
| `category` | Категория обращения | `bug`, `feature`, `question`, `complaint`, `other` |
| `reply` | Сгенерированный ответ пользователю | Текст на языке пользователя |

### Промпт

Системный промпт (передаётся с `role: "system"` для совместимости с локальными LLM):

```text
You are a customer support assistant.
Analyze the user's message below (between the --- markers).
Return ONLY valid JSON with exactly three keys:
  "sentiment": "positive", "neutral", or "negative"
  "category": "bug", "feature", "question", "complaint", or "other"
  "reply": a friendly, professional response (at least 30 characters) to the user in their language
No other text, no markdown.
```

### Почему один запрос, а не три

- Один проход LLM быстрее, чем три последовательных
- Меньше расход токенов
- Единый fallback (всё или ничего)
- Модель видит полный контекст для тональности, категории и ответа одновременно

### Fallback-механизм

Если AI недоступен (или возвращает некорректный ответ), срабатывает каскад fallback'ов:

1. **Таймаут** (30s) → rule-based fallback
2. **Ошибка сети/API** → rule-based fallback
3. **Невалидный JSON** → повторный запрос с `response_format: json_object`
4. **Всё ещё невалидный JSON** → rule-based fallback
5. **Короткий reply** (< 10 символов, например `"..."`) → подставляется шаблонный ответ (тональность и категория сохраняются)

Rule-based fallback определяет язык комментария по юникод-диапазону и возвращает ответ на русском или английском.

### Провайдер

Любой OpenAI-совместимый API через смену `OPENAI_BASE_URL`:

- **OpenAI** (gpt-4o, gpt-4o-mini)
- **llama.cpp / llama-server** (локально)
- **Ollama**
- **omlx** (локально, `http://127.0.0.1:8001/v1`)
- **vLLM**, **Together**, **Groq** и т.д.

## Безопасность

- **Prompt injection**: user input экранируется (`{` → `{{`, `}` → `}}`) перед подстановкой в промпт
- **Лимит тела**: 100KB максимум (413 Entity Too Large)
- **CORS**: строго из `CORS_ORIGINS`, не `*`
- **PII маскировка**: email и телефон маскируются в логах (например, `i***@example.com`)
- **Ошибки клиенту**: только `error_id`, никогда полный traceback
- **Rate limiting**: 10 запросов/IP/минута (429 Too Many Requests)
- **SMTP**: экранирование через стандартную `email` библиотеку Python

## Хранение данных

| Данные | Где | Формат | Когда очищается |
|---|---|---|---|
| Обращения | `data/app.db` | SQLite | При удалении volume |
| Статистика | In-memory + `data/metrics.json` | JSON | При перезапуске (in-memory) / сохраняется в JSON при shutdown |
| Логи | `logs/app.log`, `logs/error.log` | JSON-строки (ротация 5×10MB) | Автоматическая ротация |
| Rate limit | In-memory | Sliding window с TTL-чисткой | Каждые 100 запросов |
| Письма (dev) | In-memory (Mailpit) | Web UI на `localhost:8025` | При перезапуске Mailpit |

## Тестирование

```bash
pytest tests/ -v
```

Запускаются изолированно от БД (тестовая SQLite in-memory).

## Что сделано с помощью AI

Весь код сгенерирован AI-ассистентом (opencode) и проверен/доработан разработчиком:

| Компонент | Промпт | Правки |
|---|---|---|
| Структура проекта | «Создай структуру FastAPI проекта с ...» | Согласована с ТЗ |
| API эндпоинты | «Напиши POST /api/contact с валидацией...» | Исправлены статус-коды, добавлен health |
| AI-сервис | «Интегрируй OpenAI SDK для анализа тональности...» | Добавлен fallback, `role: system` для локальных LLM |
| Email-сервис | «Добавь отправку писем через SMTP...» | BackgroundTasks, skip при отсутствии SMTP |
| Фронтенд | «Сделай простую форму...» | Переведён на русский |
| Rate limiter | «Напиши middleware для rate limiting...» | In-memory вместо Redis, TTL-чистка |
| README | «Напиши README для проекта...» | Дополнен под требования ТЗ |
| Docker | «Создай Dockerfile и docker-compose...» | Multi-stage, env fallbacks, Mailpit |

### Клиентские промпты (примеры)

- «Напиши FastAPI приложение с формой обратной связи, AI-анализом и отправкой email»
- «Добавь middleware для rate limiting, логирования и безопасности»
- «Пересобери фронтенд на русском языке»
- «Добавь fallback, если AI вернул пустой ответ»

## Разработка

```bash
# Линтер
ruff check .

# Типы
mypy app/

# Тесты
pytest tests/ -v --cov=app
```
