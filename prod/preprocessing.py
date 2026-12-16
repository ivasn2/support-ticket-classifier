import re
import time
from pathlib import Path

import joblib
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

SOURCE = "old_dataset.csv"
TARGET = "prepared_dataset.csv"
MODEL_NAME = "cointegrated/rubert-tiny-sentiment-balanced"

BASE_DIR = Path(__file__).resolve().parent
CATEGORY_MODEL_PATH = BASE_DIR / "models" / "category_model.joblib"

# ОЧИСТКА
FENCE = "`" * 3
RE_COMMENT      = re.compile(r"<!-{1,2}.*?-{1,2}!?>", re.S)
RE_COMMENT_OLD  = re.compile(r"<![^>]{0,3000}>")
RE_CODE_FENCE   = re.compile(FENCE + r".*?" + FENCE, re.S)
RE_CODE_INLINE  = re.compile(r"`[^`\n]{1,300}`")
RE_MD_IMAGE     = re.compile(r"!\[[^\]]*\]\([^)]*\)")
RE_MD_IMAGE_BAD = re.compile(r"!\[[^\]]*\]\(")
RE_MD_LINK      = re.compile(r"\[([^\]\n]{0,120})\]\([^)]*\)")
RE_MD_LINK_BAD  = re.compile(r"\[([^\]\n]{0,120})\]\(")
RE_HTML_TAG     = re.compile(r"</?[a-zA-Z][^>]{0,200}>")
RE_URL          = re.compile(r"https?://\S+|www\.\S+")
RE_PLACEHOLDER  = re.compile(r"_No response_|_Нет ответа_|\bN/A\b|Н/Д")
RE_CHECKLIST    = re.compile(r"-\s*\[[ Xx]\][^\n]{0,200}")
RE_TEMPLATE     = re.compile(r"ТЕМА:|\|\s*ОПИСАНИЕ:")
RE_DECOR        = re.compile(r"[-#*]{2,}")
RE_WS           = re.compile(r"\s+")


def clean_text(text, strip_code=True):
    """strip_code=True — для тональности; strip_code=False — для категории."""
    if not isinstance(text, str):
        return ""

    text = RE_COMMENT.sub(" ", text)
    text = RE_COMMENT_OLD.sub(" ", text)

    if strip_code:
        text = RE_CODE_FENCE.sub(" ", text)
        text = RE_CODE_INLINE.sub(" ", text)

    text = RE_MD_IMAGE.sub(" ", text)
    text = RE_MD_IMAGE_BAD.sub(" ", text)
    text = RE_MD_LINK.sub(r"\1", text)
    text = RE_MD_LINK_BAD.sub(r"\1", text)
    text = RE_HTML_TAG.sub(" ", text)
    text = RE_URL.sub(" ", text)
    text = RE_PLACEHOLDER.sub(" ", text)
    text = RE_CHECKLIST.sub(" ", text)
    text = RE_TEMPLATE.sub(" ", text)
    text = RE_DECOR.sub(" ", text)
    text = text.replace("|", " ")
    text = RE_WS.sub(" ", text)
    return text.strip()


# Загрузка классификатора категорий выполняется только при первом запросе.
_category_bundle = None


def load_category_model():
    """Загружает сохранённые классификатор категорий и TF-IDF-векторизатор."""
    global _category_bundle

    if _category_bundle is None:
        if not CATEGORY_MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Файл модели не найден: {CATEGORY_MODEL_PATH}. "
                "Сначала запустите train_model.py."
            )
        _category_bundle = joblib.load(CATEGORY_MODEL_PATH)

        if "model" not in _category_bundle or "vectorizer" not in _category_bundle:
            raise ValueError("Файл модели имеет неверный формат.")

    return _category_bundle


def predict_category(text):
    """Определяет категорию нового обращения и возвращает её строковое название."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Текст обращения не должен быть пустым.")

    bundle = load_category_model()
    cleaned = clean_text(text, strip_code=False)
    features = bundle["vectorizer"].transform([cleaned])
    prediction = bundle["model"].predict(features)
    return str(prediction[0])


# ТОНАЛЬНОСТЬ: ruBERT. Загружаем тяжёлую модель только при вызове predict_sentiment.
EN2RU = {"negative": "Негативная", "neutral": "Нейтральная", "positive": "Позитивная"}
device = "cuda" if torch.cuda.is_available() else "cpu"
tokenizer = None
sentiment_model = None
ID2LABEL = None


def _load_sentiment_model():
    global tokenizer, sentiment_model, ID2LABEL

    if sentiment_model is None:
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


@torch.no_grad()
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


# ПРИОРИТЕТ
priority_rules = {
    "Баг": {"Негативная": "Критический", "default": "Высокий"},
    "Документация": {"Негативная": "Высокий", "default": "Средний"},
    "Новая функция": {"default": "Низкий"},
}


def calculate_priority(category, sentiment):
    rules = priority_rules.get(category)
    if rules is None:
        raise ValueError(f"нет правила для категории: {category!r}")
    return rules.get(sentiment, rules["default"])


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
