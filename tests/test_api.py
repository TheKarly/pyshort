"""
Smoke-тесты API через FastAPI TestClient.

Запуск:
    pip install -r requirements-dev.txt
    pytest
"""

import importlib

from fastapi.testclient import TestClient


def _fresh_client(tmp_path, monkeypatch):
    """Создаёт клиент с изолированной временной БД."""
    import app.database as database

    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")

    # Переимпортируем main, чтобы он подхватил пропатченный путь к БД
    import app.main as main
    importlib.reload(main)
    # TestClient без контекст-менеджера не запускает lifespan,
    # поэтому инициализируем схему тестовой БД явно
    main.init_db()
    return TestClient(main.app)


def test_shorten_and_redirect(tmp_path, monkeypatch):
    client = _fresh_client(tmp_path, monkeypatch)

    # Создаём короткую ссылку
    r = client.post("/api/shorten", json={"url": "https://example.com"})
    assert r.status_code == 200
    data = r.json()
    assert data["url"] == "https://example.com"
    assert data["clicks"] == 0
    code = data["code"]

    # Переход увеличивает счётчик и редиректит
    r = client.get(f"/{code}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "https://example.com"

    # Статистика отражает клик
    r = client.get(f"/api/stats/{code}")
    assert r.json()["clicks"] == 1


def test_custom_code_and_conflict(tmp_path, monkeypatch):
    client = _fresh_client(tmp_path, monkeypatch)

    r = client.post(
        "/api/shorten",
        json={"url": "https://python.org", "custom_code": "py"},
    )
    # "py" — короче 3 символов → ошибка валидации
    assert r.status_code == 422

    r = client.post(
        "/api/shorten",
        json={"url": "https://python.org", "custom_code": "lang"},
    )
    assert r.status_code == 200

    # Повторный тот же код → конфликт
    r = client.post(
        "/api/shorten",
        json={"url": "https://other.org", "custom_code": "lang"},
    )
    assert r.status_code == 409


def test_invalid_url(tmp_path, monkeypatch):
    client = _fresh_client(tmp_path, monkeypatch)
    r = client.post("/api/shorten", json={"url": "ftp://nope"})
    assert r.status_code == 422


def test_delete(tmp_path, monkeypatch):
    client = _fresh_client(tmp_path, monkeypatch)
    code = client.post("/api/shorten", json={"url": "https://a.com"}).json()["code"]

    assert client.delete(f"/api/links/{code}").status_code == 204
    assert client.get(f"/api/stats/{code}").status_code == 404
