"""Оценивает ruBERT на независимой CSV-выборке с ручной разметкой."""
import argparse
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

try:
    from .preprocessing import clean_text, predict_sentiment
except ImportError:
    from preprocessing import clean_text, predict_sentiment


BASE_DIR = Path(__file__).resolve().parent
LABELS = ["negative", "neutral", "positive"]
LABEL_ALIASES = {
    "negative": "negative",
    "негативная": "negative",
    "neutral": "neutral",
    "нейтральная": "neutral",
    "positive": "positive",
    "позитивная": "positive",
}
RU_LABELS = {
    "negative": "Негативная",
    "neutral": "Нейтральная",
    "positive": "Позитивная",
}


def normalize_label(value: object, row_number: int) -> str:
    if pd.isna(value):
        raise ValueError(f"В строке {row_number} отсутствует целевая метка тональности.")

    label = str(value).strip().lower()
    normalized = LABEL_ALIASES.get(label)
    if normalized is None:
        raise ValueError(
            f"Неизвестная метка тональности {value!r} в строке {row_number}. "
            "Допустимы negative/neutral/positive или их русские эквиваленты."
        )
    return normalized


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Проверка точности sentiment-модели на вручную размеченной выборке."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=BASE_DIR / "sentiment_test.csv",
        help="CSV с независимой ручной разметкой (по умолчанию prod/sentiment_test.csv).",
    )
    parser.add_argument(
        "--text-column",
        default="translated_text",
        help="Столбец с русским текстом обращения.",
    )
    parser.add_argument(
        "--label-column",
        default="true_sentiment",
        help="Столбец с правильной, вручную проверенной тональностью.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=BASE_DIR / "sentiment_evaluation_report.txt",
        help="Путь для текстового отчёта.",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        default=BASE_DIR / "sentiment_predictions.csv",
        help="Путь для CSV с правильными и предсказанными метками.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.data.is_file():
        raise FileNotFoundError(
            f"Тестовый набор не найден: {args.data}. Создайте CSV с независимой "
            "ручной разметкой и столбцами текста и true_sentiment."
        )

    data = pd.read_csv(args.data)
    required_columns = {args.text_column, args.label_column}
    missing_columns = required_columns - set(data.columns)
    if missing_columns:
        raise ValueError(f"В CSV отсутствуют обязательные столбцы: {sorted(missing_columns)}")
    if data.empty:
        raise ValueError("Тестовая выборка пуста.")

    texts = data[args.text_column]
    if texts.isna().any():
        row_number = int(texts[texts.isna()].index[0]) + 2
        raise ValueError(f"В столбце текста есть пустое значение (строка CSV {row_number}).")

    cleaned_texts = [clean_text(str(text), strip_code=True) for text in texts]
    empty_rows = [index + 2 for index, value in enumerate(cleaned_texts) if not value]
    if empty_rows:
        raise ValueError(f"После очистки остался пустой текст в строках CSV: {empty_rows[:10]}")

    y_true = [
        normalize_label(value, index + 2)
        for index, value in enumerate(data[args.label_column].tolist())
    ]

    # predict_sentiment возвращает русские названия классов; приводим их к единому виду.
    ru_to_en = {value: key for key, value in RU_LABELS.items()}
    predicted_ru = predict_sentiment(cleaned_texts)
    y_pred = [ru_to_en[value] for value in predicted_ru]

    accuracy = accuracy_score(y_true, y_pred)
    report_body = classification_report(
        y_true,
        y_pred,
        labels=LABELS,
        target_names=LABELS,
        zero_division=0,
        digits=4,
    )
    matrix = confusion_matrix(y_true, y_pred, labels=LABELS)
    threshold_reached = accuracy >= 0.80

    report_lines = [
        "ОТЧЁТ О ТОЧНОСТИ SENTIMENT-МОДЕЛИ",
        "=" * 42,
        f"Файл тестовой выборки: {args.data}",
        f"Количество примеров: {len(y_true)}",
        f"Текстовый столбец: {args.text_column}",
        f"Столбец истинной метки: {args.label_column}",
        "",
        f"Accuracy: {accuracy:.4f} ({accuracy * 100:.2f}%)",
        "Целевой порог по ТЗ: 0.80",
        f"Результат: {'ПОРОГ ДОСТИГНУТ' if threshold_reached else 'ПОРОГ НЕ ДОСТИГНУТ'}",
        "",
        "Classification report:",
        report_body,
        "Матрица ошибок (строки — истинный класс, столбцы — предсказанный):",
        "Порядок классов: negative, neutral, positive",
        str(matrix),
        "",
        "Важно: правильные метки должны быть назначены человеком независимо от ruBERT и VADER.",
    ]

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    predictions = pd.DataFrame({
        "row_number": range(2, len(data) + 2),
        "true_sentiment": y_true,
        "predicted_sentiment": y_pred,
        "correct": [true == predicted for true, predicted in zip(y_true, y_pred)],
    })
    args.predictions.parent.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(args.predictions, index=False, encoding="utf-8-sig")

    print("\n".join(report_lines))
    print(f"\nОтчёт сохранён: {args.report}")
    print(f"Предсказания сохранены: {args.predictions}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
