from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

try:
    from .preprocessing import (
        calculate_priority,
        predict_category,
        predict_sentiment,
    )
    from .preprocessing import _load_sentiment_model, load_category_model
    from .text_cleaning import clean_text
except ImportError:
    from preprocessing import (
        calculate_priority,
        predict_category,
        predict_sentiment,
    )
    from preprocessing import _load_sentiment_model, load_category_model
    from text_cleaning import clean_text


CATEGORY_MAP = {
    "Баг": "bug",
    "Новая функция": "feature",
    "Документация": "documentation",
}

SENTIMENT_MAP = {
    "Негативная": "negative",
    "Нейтральная": "neutral",
    "Позитивная": "positive",
}


@asynccontextmanager
async def lifespan(_app):
    # Модели загружаются при старте, чтобы первый запрос не упирался в таймаут backend.
    load_category_model()
    _load_sentiment_model()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Support Ticket Classifier API",
    description="API для определения категории, тональности и приоритета обращения в техническую поддержку.",
    version="1.2.0",
)


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20_000, description="Текст обращения")


@app.get("/health")
def health():
    return {"status": "ok", "api_version": "1.2.0"}


@app.post("/predict")
def predict(request: PredictRequest):
    if not request.text.strip():
        raise HTTPException(status_code=422, detail="Текст обращения не должен быть пустым.")
    try:
        category_ru = predict_category(request.text)
        sentiment_ru = predict_sentiment([clean_text(request.text, strip_code=True)])[0]
        priority = calculate_priority(category_ru, sentiment_ru)

        return {
            "category": CATEGORY_MAP[category_ru],
            "sentiment": SENTIMENT_MAP[sentiment_ru],
            "priority": priority,
        }
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except KeyError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Неизвестная метка модели: {error}",
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
