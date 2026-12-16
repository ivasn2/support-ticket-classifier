from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

try:
    from .preprocessing import predict_category
except ImportError:
    from preprocessing import predict_category


app = FastAPI(
    title="Support Ticket Classifier API",
    description="API для определения категории обращения в техническую поддержку.",
    version="1.0.0",
)


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Текст обращения")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(request: PredictRequest):
    try:
        category = predict_category(request.text)
        return {
            "category": category,
        }
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
