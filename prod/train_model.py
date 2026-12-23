"""Эксперименты, обучение и независимая оценка классификатора категорий.

python train_model.py          — обучить итоговую модель и оценить на тесте
python train_model.py --full   — дополнительно повторить сравнение моделей на CV
"""
import argparse
import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report,
                             confusion_matrix, f1_score)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.svm import LinearSVC

from category_features import final_model, logreg, pipeline

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "prepared_dataset.csv"
MODEL_PATH = BASE_DIR / "models" / "category_model.joblib"
REPORT_DIR = BASE_DIR.parent / "docs" / "ml"
SEED = 42


def load_data():
    df = pd.read_csv(DATASET_PATH).dropna(subset=["translated_text", "true_category"])
    return df.drop_duplicates(subset=["translated_text"]).reset_index(drop=True)


def split(df):
    """80% — обучение и валидация (5 фолдов), 20% — независимый тест."""
    return train_test_split(df, test_size=0.2, random_state=SEED, stratify=df["true_category"])


def training_pairs(frame, augment):
    """Английские оригиналы добавляются только к обучающим обращениям."""
    texts, labels = list(frame["translated_text"]), list(frame["true_category"])
    if augment:
        texts += list(frame["original_text"].fillna(""))
        labels += list(frame["true_category"])
    return texts, labels


def cross_validate(model, train, augment):
    scores = []
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    for fit_idx, val_idx in folds.split(train, train["true_category"]):
        fitted = clone(model).fit(*training_pairs(train.iloc[fit_idx], augment))
        val = train.iloc[val_idx]
        scores.append(f1_score(val["true_category"], fitted.predict(list(val["translated_text"])),
                               average="macro"))
    return float(np.mean(scores)), float(np.std(scores))


def experiments(train):
    """Select a classifier using CV on the training partition only."""
    full_features = ("word", "char", "lemma", "title", "intro", "title_char")
    wc_lemma = ("word", "char", "lemma")
    wc = ("word", "char")
    lemma = ("char", "lemma", "title", "intro")

    configs = [
        ("Baseline: TF-IDF слова + LogReg", pipeline(("word",), logreg(10)), False),
        ("Слова + LinearSVC", pipeline(("word",), LinearSVC(C=0.3, class_weight="balanced")), False),
        ("Слова + ComplementNB", pipeline(("word",), ComplementNB(alpha=0.3)), False),
        ("Символы + LogReg", pipeline(("char",), logreg(10)), False),
        ("Слова и символы + LogReg", pipeline(wc, logreg(8)), False),
        ("Леммы, символы, заголовок + LogReg", pipeline(lemma, logreg(3)), False),
        ("То же + английские оригиналы", pipeline(lemma, logreg(3)), True),
        ("Ансамбль трёх LogReg C=3 + оригиналы", final_model(3), True),
        ("Все признаки + LogReg C=3 + оригиналы", pipeline(full_features, logreg(3)), True),
        ("Все признаки + LogReg C=5 + оригиналы", pipeline(full_features, logreg(5)), True),
        ("Все признаки + LogReg C=3 без class_weight", pipeline(full_features, logreg(3, None)), True),
        ("Все признаки + LinearSVC C=0.3 + оригиналы",
         pipeline(full_features, LinearSVC(C=0.3, class_weight="balanced")), True),
        ("Слова, символы, леммы + LinearSVC C=0.3",
         pipeline(wc_lemma, LinearSVC(C=0.3, class_weight="balanced")), True),
        ("Ансамбль трёх LogReg C=2 + оригиналы", final_model(2), True),
        ("Ансамбль трёх LogReg C=5 + оригиналы", final_model(5), True),
    ]

    rows = []
    for name, model, augment in configs:
        mean, std = cross_validate(model, train, augment)
        rows.append({
            "model": name,
            "cv_macro_f1": round(mean, 4),
            "std": round(std, 4),
        })
        print(f"{name:52} {mean:.4f} ± {std:.4f}", flush=True)

    pd.DataFrame(rows).to_csv(REPORT_DIR / "experiments.csv", index=False)

    best_index = max(
        range(len(rows)),
        key=lambda i: (rows[i]["cv_macro_f1"], -rows[i]["std"]),
    )
    best_name, best_model, best_augment = configs[best_index]
    best_mean = rows[best_index]["cv_macro_f1"]
    best_std = rows[best_index]["std"]

    plt.figure(figsize=(10, 6))
    plt.barh(
        [row["model"] for row in rows],
        [row["cv_macro_f1"] for row in rows],
        xerr=[row["std"] for row in rows],
        color="#4472c4",
    )
    plt.gca().invert_yaxis()
    plt.axvline(0.80, color="red", linestyle="--")
    plt.xlim(0.70, 0.85)
    plt.xlabel("Macro F1 (5-fold CV на обучающей части)")
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "model_comparison.png", dpi=150)
    plt.close()

    print(
        f"Selected model: {best_name}; CV Macro F1={best_mean:.4f} ± {best_std:.4f}",
        flush=True,
    )
    return best_name, best_model, best_augment, float(best_mean), float(best_std)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="устаревший флаг; CV-поиск выполняется всегда")
    args = parser.parse_args()
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    train, test = split(load_data())
    selected_name, selected_model, selected_augment, selected_cv_f1, selected_cv_std = experiments(train)

    model = selected_model.fit(*training_pairs(train, augment=selected_augment))
    predicted = model.predict(list(test["translated_text"]))
    actual = test["true_category"]
    labels = list(model.classes_)
    report = classification_report(actual, predicted, output_dict=True)

    # 95% доверительный интервал Macro F1 (bootstrap по тестовой выборке).
    rng = np.random.default_rng(SEED)
    a = np.asarray(actual)
    boot = []
    for _ in range(2000):
        idx = rng.integers(0, len(a), len(a))
        boot.append(f1_score(a[idx], predicted[idx], average="macro"))

    metrics = {
        "train_size": len(train), "test_size": len(test), "seed": SEED,
        "selected_model": selected_name,
        "selected_cv_macro_f1": selected_cv_f1,
        "selected_cv_macro_f1_std": selected_cv_std,
        "training_augmentation": selected_augment,
        "accuracy": accuracy_score(actual, predicted),
        "macro_f1": report["macro avg"]["f1-score"],
        "macro_precision": report["macro avg"]["precision"],
        "macro_recall": report["macro avg"]["recall"],
        "weighted_f1": report["weighted avg"]["f1-score"],
        "macro_f1_ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
        "per_class": {k: report[k] for k in labels},
        "labels": labels,
        "confusion_matrix": confusion_matrix(actual, predicted, labels=labels).tolist(),
    }
    (REPORT_DIR / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    ConfusionMatrixDisplay.from_predictions(actual, predicted, labels=labels, cmap="Blues")
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "confusion_matrix.png", dpi=150)
    plt.close()

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "metrics": metrics}, MODEL_PATH, compress=3)
    print(classification_report(actual, predicted, digits=4))
    print(f"Accuracy={metrics['accuracy']:.4f}  Macro F1={metrics['macro_f1']:.4f}  "
          f"95% CI={metrics['macro_f1_ci95']}")
    print(f"Модель сохранена: {MODEL_PATH}")


if __name__ == "__main__":
    main()
