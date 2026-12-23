"""Готовит 200 случайных обращений для РУЧНОЙ разметки тональности (без подсказок моделей)."""
from pathlib import Path

import pandas as pd

base = Path(__file__).resolve().parent
df = pd.read_csv(base / "prepared_dataset.csv")
sample = df.sample(200, random_state=42)[["id", "text_sentiment"]]
sample = sample.rename(columns={"text_sentiment": "translated_text"})
sample["true_sentiment"] = ""
sample.to_csv(base / "sentiment_to_label.csv", index=False, encoding="utf-8-sig")
print("Заполните столбец true_sentiment и сохраните файл как sentiment_test.csv")
