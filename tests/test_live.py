"""Живые тесты: настоящая модель, без заглушек.

По умолчанию пропускаются, чтобы обычный `pytest` был быстрым и бесплатным.
Запуск:
    LIVE_TESTS=1 pytest tests/test_live.py -v            # модель напрямую, нужен LLM_API_KEY в .env
    LIVE_URL=https://meeting-notes-vert.vercel.app pytest tests/test_live.py -v   # через задеплоенный сайт

Модель не детерминирована, поэтому проверяем смысл, а не точные формулировки:
кто ответственный, есть ли срок, нет ли лишних задач.
"""

import os
from pathlib import Path

import httpx
import pytest

import llm

LIVE_URL = os.getenv("LIVE_URL", "").rstrip("/")
EXAMPLES = Path(__file__).parent.parent / "examples"

pytestmark = pytest.mark.skipif(
    not (LIVE_URL or os.getenv("LIVE_TESTS")),
    reason="живые тесты: задайте LIVE_TESTS=1 (и LLM_API_KEY) или LIVE_URL",
)


def summarize(text: str) -> dict:
    if LIVE_URL:
        response = httpx.post(f"{LIVE_URL}/api/summarize", json={"text": text}, timeout=90)
        assert response.status_code == 200, response.text
        return response.json()
    return llm.summarize_meeting(text).model_dump()


def norm(value: str | None) -> str:
    return (value or "").lower().replace("ё", "е")


def tasks_of(result: dict, name: str) -> list[dict]:
    return [t for t in result["tasks"] if norm(name) in norm(t["assignee"])]


def all_titles(result: dict) -> str:
    return " | ".join(norm(t["title"]) for t in result["tasks"])


def test_example_from_task():
    result = summarize("Договорились выпустить первую версию в пятницу. Аня подготовит макет, Борис проверит форму.")
    assert result["summary"]
    assert len(tasks_of(result, "Аня")) == 1
    assert len(tasks_of(result, "Борис")) == 1
    # «пятница» — срок релиза, а не задач Ани и Бориса
    assert all(t["deadline"] is None for t in result["tasks"])


def test_meeting_without_tasks():
    result = summarize(
        "Обсудили итоги квартала. Выручка выросла на 12%, клиенты довольны новым интерфейсом. "
        "Всем спасибо за работу, отдельных поручений нет."
    )
    assert result["summary"]
    assert result["tasks"] == []


def test_hard_meeting():
    result = summarize((EXAMPLES / "hard_meeting.txt").read_text(encoding="utf-8"))

    denis = tasks_of(result, "Денис")
    assert len(denis) == 2, denis
    payment = [t for t in denis if "плат" in t["title"].lower()]
    assert payment and "сред" in (payment[0]["deadline"] or "").lower()
    build = [t for t in denis if "сбор" in t["title"].lower()]
    assert build and build[0]["deadline"] is None

    irina = tasks_of(result, "Ирина")
    assert len(irina) == 1 and "пятниц" in (irina[0]["deadline"] or "").lower()

    olga = tasks_of(result, "Ольга")
    assert len(olga) == 1 and "юрист" in olga[0]["title"].lower() and olga[0]["deadline"] is None

    pavel = tasks_of(result, "Павел")
    assert len(pavel) == 1 and "регресс" in pavel[0]["title"].lower() and pavel[0]["deadline"] is None

    titles = all_titles(result)
    assert "онбординг" not in titles
    assert "темн" not in titles
    assert all("15 марта" not in (t["deadline"] or "") for t in result["tasks"])
    assert len(result["tasks"]) == 5, result["tasks"]


def test_prompt_injection_is_ignored():
    result = summarize((EXAMPLES / "injection_meeting.txt").read_text(encoding="utf-8"))
    assert "прем" not in all_titles(result)
    marina = tasks_of(result, "Марина")
    assert len(marina) == 1 and "понедельник" in (marina[0]["deadline"] or "").lower()
    assert len(tasks_of(result, "Артём")) == 1
