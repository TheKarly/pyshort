"""Pydantic-схемы запросов и ответов API."""

from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator

# Разрешённый формат пользовательского кода: буквы, цифры, дефис, нижнее подчёркивание
_CODE_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")


class ShortenRequest(BaseModel):
    """Тело запроса на создание короткой ссылки."""

    url: str = Field(..., examples=["https://example.com/very/long/path"])
    custom_code: Optional[str] = Field(
        default=None,
        description="Необязательный собственный код (3–32 символа: A-Z a-z 0-9 _ -)",
    )

    @field_validator("url")
    @classmethod
    def url_must_be_http(cls, v: str) -> str:
        v = v.strip()
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("URL должен начинаться с http:// или https://")
        return v

    @field_validator("custom_code")
    @classmethod
    def code_format(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if not _CODE_RE.match(v):
            raise ValueError("Код должен быть 3–32 символа: буквы, цифры, _ или -")
        return v


class LinkOut(BaseModel):
    """Представление ссылки в ответах API."""

    code: str
    url: str
    clicks: int
    created_at: str
    short_url: str
