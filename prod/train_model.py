from pathlib import Path

import joblib
import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "prepared_dataset.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "category_model.joblib"


def main():
    df = pd.read_csv(DATASET_PATH)

    pd.set_option("display.max_colwidth", None)
    pd.set_option("display.width", 1000)
    pd.set_option("display.colheader_justify", "left")

    # Обучение классификатора категорий
    X = df["translated_text"]
    y = df["true_category"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
    )

    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)

    model = LogisticRegression()

    param_grid = {
        "C": [0.01, 0.1, 1, 10, 100],
        "class_weight": [None, "balanced"],
    }

    grid_search = GridSearchCV(
        estimator=model,
        param_grid=param_grid,
        cv=5,
        scoring="f1_macro",
        n_jobs=-1,
    )

    grid_search.fit(X_train_tfidf, y_train)

    prediction = grid_search.predict(X_test_tfidf)
    cm = confusion_matrix(y_test, prediction)

    print(accuracy_score(y_test, prediction) * 100)
    print(grid_search.best_params_)
    print(classification_report(y_test, prediction))
    print(cm)
    if "sentiment" in df.columns:
        print(df["sentiment"].value_counts(normalize=True) * 100)

    # Сохраняем лучшую модель и обученный TF-IDF-векторизатор вместе.
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": grid_search.best_estimator_,
            "vectorizer": vectorizer,
        },
        MODEL_PATH,
    )
    print(f"Модель и векторизатор сохранены: {MODEL_PATH}")


if __name__ == "__main__":
    main()
