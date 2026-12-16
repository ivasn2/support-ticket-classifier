from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

try:
    from .preprocessing import (
        calculate_priority,
        predict_category,
        predict_sentiment,
    )
except ImportError:
    from preprocessing import (
        calculate_priority,
        predict_category,
        predict_sentiment,
    )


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


app = FastAPI(
    title="Support Ticket Classifier API",
    description="API для определения категории, тональности и приоритета обращения в техническую поддержку.",
    version="1.1.0",
)


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Текст обращения")


@app.get("/health")
def health():
    return {"status": "ok", "api_version": "1.1.0"}


@app.post("/predict")
def predict(request: PredictRequest):
    try:
        category_ru = predict_category(request.text)
        sentiment_ru = predict_sentiment([request.text])[0]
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
