"""Форматы данных: что приходит от браузера и что возвращает сервер."""

from pydantic import BaseModel, Field, field_validator

MAX_TEXT_LENGTH = 60_000  # примерно час разговора; защищает от слишком длинных запросов


class MeetingRequest(BaseModel):
    text: str = Field(max_length=MAX_TEXT_LENGTH)


class Task(BaseModel):
    title: str
    assignee: str | None = None  # только если ответственного назвали
    deadline: str | None = None  # только если срок назвали именно для этой задачи

    @field_validator("assignee", "deadline", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        # Модель иногда пишет "" или "не указан" вместо null — приводим к одному виду.
        if value is None:
            return None
        value = str(value).strip()
        if not value or value.lower() in {"null", "none", "не указан", "не указано", "нет", "-", "—"}:
            return None
        return value


class MeetingSummary(BaseModel):
    summary: str
    tasks: list[Task]
