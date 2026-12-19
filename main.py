"""HTTP-сервер: отдаёт страницу и обрабатывает запрос на резюме встречи."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from llm import LLMError, summarize_meeting
from schemas import MeetingRequest, MeetingSummary

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Meeting Notes")


@app.post("/api/summarize", response_model=MeetingSummary)
def summarize(request: MeetingRequest) -> MeetingSummary:
    # Пустой текст отсекается ещё в браузере, но сервер проверяет сам:
    # на клиента полагаться нельзя.
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Вставьте текст встречи.")

    try:
        return summarize_meeting(text)
    except LLMError as error:
        # Пользователь видит понятное сообщение, детали остаются в логах сервера.
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
