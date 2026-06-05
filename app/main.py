"""
pyshort — сервис сокращения ссылок.

REST API на FastAPI + SQLite (стандартная библиотека) и лёгкий веб-интерфейс.

Запуск:
    uvicorn app.main:app --reload
Документация: http://127.0.0.1:8000/docs
"""

from __future__ import annotations

import secrets
import string
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .database import get_conn, init_db
from .schemas import LinkOut, ShortenRequest

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

# Алфавит для генерации коротких кодов (base62)
_ALPHABET = string.ascii_letters + string.digits


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Инициализация БД при старте приложения."""
    init_db()
    yield


app = FastAPI(
    title="pyshort",
    description="Компактный сервис сокращения ссылок на FastAPI + SQLite",
    version="1.0.0",
    lifespan=lifespan,
)


# ---------- Вспомогательные функции -----------------------------------------
def _generate_code(length: int = 6) -> str:
    """Генерирует уникальный короткий код, которого ещё нет в БД."""
    with get_conn() as conn:
        for _ in range(20):  # практически всегда хватает первой попытки
            code = "".join(secrets.choice(_ALPHABET) for _ in range(length))
            exists = conn.execute(
                "SELECT 1 FROM links WHERE code = ?", (code,)
            ).fetchone()
            if not exists:
                return code
    raise HTTPException(status_code=500, detail="Не удалось сгенерировать код")


def _row_to_out(row, request: Request) -> LinkOut:
    base = str(request.base_url).rstrip("/")
    return LinkOut(
        code=row["code"],
        url=row["url"],
        clicks=row["clicks"],
        created_at=row["created_at"],
        short_url=f"{base}/{row['code']}",
    )


# ---------- API --------------------------------------------------------------
@app.post("/api/shorten", response_model=LinkOut, tags=["links"])
def shorten(payload: ShortenRequest, request: Request) -> LinkOut:
    """Создаёт короткую ссылку. Можно задать свой код через `custom_code`."""
    with get_conn() as conn:
        if payload.custom_code:
            taken = conn.execute(
                "SELECT 1 FROM links WHERE code = ?", (payload.custom_code,)
            ).fetchone()
            if taken:
                raise HTTPException(status_code=409, detail="Такой код уже занят")
            code = payload.custom_code
        else:
            code = _generate_code()

        created = datetime.now(timezone.utc).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO links (code, url, clicks, created_at) VALUES (?, ?, 0, ?)",
            (code, payload.url, created),
        )
        row = conn.execute("SELECT * FROM links WHERE code = ?", (code,)).fetchone()
    return _row_to_out(row, request)


@app.get("/api/links", response_model=list[LinkOut], tags=["links"])
def list_links(request: Request) -> list[LinkOut]:
    """Возвращает все ссылки, отсортированные по дате создания (сначала новые)."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM links ORDER BY created_at DESC"
        ).fetchall()
    return [_row_to_out(r, request) for r in rows]


@app.get("/api/stats/{code}", response_model=LinkOut, tags=["links"])
def stats(code: str, request: Request) -> LinkOut:
    """Статистика по конкретному коду."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM links WHERE code = ?", (code,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Код не найден")
    return _row_to_out(row, request)


@app.delete("/api/links/{code}", status_code=204, tags=["links"])
def delete_link(code: str) -> None:
    """Удаляет ссылку по коду."""
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM links WHERE code = ?", (code,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Код не найден")


# ---------- Редирект и статика ----------------------------------------------
@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Отдаёт веб-интерфейс."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/{code}", include_in_schema=False)
def follow(code: str) -> RedirectResponse:
    """Переход по короткой ссылке + инкремент счётчика кликов."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM links WHERE code = ?", (code,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Короткая ссылка не найдена")
        conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE code = ?", (code,)
        )
    return RedirectResponse(url=row["url"], status_code=307)


# Монтируем статику (css/js), если каталог существует
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
