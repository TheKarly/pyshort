# 🔗 pyshort

Компактный сервис сокращения ссылок на **FastAPI + SQLite** с минимумом зависимостей
(вся работа с БД — на стандартной библиотеке `sqlite3`, без ORM).

Есть REST API с автодокументацией Swagger и лёгкий веб-интерфейс на ванильном JS.

## Возможности
- `POST /api/shorten` — создать короткую ссылку (можно задать свой `custom_code`)
- `GET /{code}` — редирект на оригинал + подсчёт кликов
- `GET /api/links` — список всех ссылок
- `GET /api/stats/{code}` — статистика по коду
- `DELETE /api/links/{code}` — удалить ссылку
- Веб-интерфейс на `/` (создание, список, удаление, копирование в буфер)
- Swagger UI на `/docs`

## Запуск

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Открыть: <http://127.0.0.1:8000> · документация: <http://127.0.0.1:8000/docs>

## Пример запроса

```bash
curl -X POST http://127.0.0.1:8000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.python.org/dev/peps/pep-0008/"}'
# -> {"code": "aZ3k9p", "short_url": "http://127.0.0.1:8000/aZ3k9p", ...}
```

## Тесты

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Стек
Python 3.11+ · FastAPI · Uvicorn · SQLite (stdlib) · Pydantic v2

## Структура
```
pyshort/
├─ app/
│  ├─ main.py       # маршруты FastAPI + lifespan
│  ├─ database.py   # обёртка над sqlite3
│  └─ schemas.py    # Pydantic-схемы
├─ static/
│  └─ index.html    # веб-интерфейс
├─ tests/
│  └─ test_api.py   # smoke-тесты через TestClient
└─ requirements.txt
```
