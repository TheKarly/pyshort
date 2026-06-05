"""
Тонкая обёртка над SQLite из стандартной библиотеки.

Намеренно без ORM — чтобы зависимости остались минимальными
(только FastAPI и uvicorn), а код был прозрачным.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

# Файл БД лежит рядом с пакетом приложения
DB_PATH = Path(__file__).resolve().parent.parent / "pyshort.db"


def init_db() -> None:
    """Создаёт таблицу ссылок, если её ещё нет."""
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS links (
                code       TEXT PRIMARY KEY,
                url        TEXT NOT NULL,
                clicks     INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    """Контекстный менеджер соединения с автокоммитом и Row-фабрикой."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
