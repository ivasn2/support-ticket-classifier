import time
from pathlib import Path

import joblib
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

try:
    from .prioritization import calculate_priority
    from .text_cleaning import clean_text
except ImportError:
    from prioritization import calculate_priority
    from text_cleaning import clean_text

SOURCE = "old_dataset.csv"
TARGET = "prepared_dataset.csv"
MODEL_NAME = "cointegrated/rubert-tiny-sentiment-balanced"

BASE_DIR = Path(__file__).resolve().parent
CATEGORY_MODEL_PATH = BASE_DIR / "models" / "category_model.joblib"


# Загрузка классификатора категорий выполняется только при первом запросе.
_category_bundle = None


def _train_category_model():
    """Пересобирает отсутствующую или несовместимую модель из подготовленного датасета."""
    global _category_bundle

    try:
        from .train_model import main as train
    except ImportError:
        from train_model import main as train

    train(argv=[])
    _category_bundle = joblib.load(CATEGORY_MODEL_PATH)
    if not isinstance(_category_bundle, dict) or "model" not in _category_bundle:
        _category_bundle = None
        raise ValueError("Обучение завершилось, но файл модели имеет неверный формат.")
    return _category_bundle


def _check_category_model(bundle):
    """Проверяет, что артефакт принимает исходные тексты, а не только готовые признаки."""
    try:
        bundle["model"].predict(["проверка совместимости модели"])
    except ValueError as error:
        if "Expected 2D array, got 1D array" not in str(error):
            raise
        return False
    return True


def load_category_model():
    """Загружает модель; устаревший артефакт автоматически переобучается."""
    global _category_bundle

    if _category_bundle is None:
        if not CATEGORY_MODEL_PATH.exists():
            return _train_category_model()

        _category_bundle = joblib.load(CATEGORY_MODEL_PATH)
        if not isinstance(_category_bundle, dict) or "model" not in _category_bundle:
            _category_bundle = None
            return _train_category_model()

        if not _check_category_model(_category_bundle):
            _category_bundle = None
            return _train_category_model()

    return _category_bundle


def predict_category(text):
    """Определяет категорию нового обращения и возвращает её строковое название."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Текст обращения не должен быть пустым.")

    bundle = load_category_model()
    cleaned = clean_text(text, strip_code=False)
    prediction = bundle["model"].predict([cleaned])
    return str(prediction[0])


# ТОНАЛЬНОСТЬ: ruBERT. Загружаем тяжёлую модель только при вызове predict_sentiment.
EN2RU = {"negative": "Негативная", "neutral": "Нейтральная", "positive": "Позитивная"}
device = "cpu"
tokenizer = None
sentiment_model = None
ID2LABEL = None


def _load_sentiment_model():
    global tokenizer, sentiment_model, ID2LABEL, device

    if sentiment_model is None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        device = "cuda" if torch.cuda.is_available() else "cpu"
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        sentiment_model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_NAME
        ).to(device)
        sentiment_model.eval()
        ID2LABEL = {
            int(k): str(v).lower()
            for k, v in sentiment_model.config.id2label.items()
        }
        print("id2label:", ID2LABEL, "| device:", device)


def predict_sentiment(texts, batch_size=32, max_length=512):
    _load_sentiment_model()

    out = []
    t0 = time.time()
    for start in range(0, len(texts), batch_size):
        batch = [t if t else "пусто" for t in texts[start:start + batch_size]]
        enc = tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        ).to(device)
        import torch

        with torch.no_grad():
            idx = sentiment_model(**enc).logits.argmax(dim=-1).tolist()
        out.extend(EN2RU[ID2LABEL[i]] for i in idx)
        if (start // batch_size) % 20 == 0:
            print(f"  {start + len(batch)}/{len(texts)}  {time.time() - t0:.1f}s")

    print(f"  готово за {time.time() - t0:.1f}s")
    return out


# ТОНАЛЬНОСТЬ: VADER (для сравнения)
vader = SentimentIntensityAnalyzer()


def vader_sentiment(text):
    if not isinstance(text, str) or not text:
        return "Нейтральная"
    compound = vader.polarity_scores(text)["compound"]
    if compound >= 0.05:
        return "Позитивная"
    if compound <= -0.05:
        return "Негативная"
    return "Нейтральная"


def run_preprocessing():
    """Полный исходный пайплайн подготовки датасета."""
    source_path = BASE_DIR / SOURCE
    target_path = BASE_DIR / TARGET
    df = pd.read_csv(source_path)
    print("загружено:", len(df), "строк из", source_path)

    df["text_sentiment"] = df["translated_text"].apply(
        lambda value: clean_text(value, strip_code=True)
    )
    df["translated_text"] = df["translated_text"].apply(
        lambda value: clean_text(value, strip_code=False)
    )
    df["original_text"] = df["original_text"].apply(
        lambda value: clean_text(value, strip_code=False)
    )

    print("\nruBERT по русскому тексту:")
    df["sentiment"] = predict_sentiment(df["text_sentiment"].tolist())

    print("\nVADER по английскому оригиналу:")
    df["sentiment_vader"] = df["original_text"].apply(vader_sentiment)

    df["true_priority"] = [
        calculate_priority(category, sentiment)
        for category, sentiment in zip(df["true_category"], df["sentiment"])
    ]

    print("\n=== тональность ruBERT, % ===")
    print((df["sentiment"].value_counts(normalize=True) * 100).round(1))
    print("\n=== тональность VADER, % ===")
    print((df["sentiment_vader"].value_counts(normalize=True) * 100).round(1))
    print("\n=== согласны между собой, % ===")
    print(round((df["sentiment"] == df["sentiment_vader"]).mean() * 100, 1))
    print("\n=== категория x тональность (ruBERT) ===")
    print(pd.crosstab(df["true_category"], df["sentiment"]))
    print("\n=== приоритеты, % ===")
    print((df["true_priority"].value_counts(normalize=True) * 100).round(1))
    print("\n=== длины текста ===")
    print(df[["translated_text", "text_sentiment"]].apply(lambda s: s.str.len().mean()).round(0))

    df.to_csv(target_path, index=False, encoding="utf-8")
    print("\nсохранено:", target_path, "| колонки:", df.columns.tolist())


if __name__ == "__main__":
    run_preprocessing()
