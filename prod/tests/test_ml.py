import pytest
from fastapi.testclient import TestClient

import api
import preprocessing
from category_features import lemmatize, union
from priority_test_cases import PRIORITY_TEST_CASES
from text_cleaning import clean_text

LABELS = {"Баг", "Новая функция", "Документация"}
needs_model = pytest.mark.skipif(not preprocessing.CATEGORY_MODEL_PATH.exists(),
                                 reason="сначала python train_model.py")


@pytest.mark.parametrize("raw, expected", [
    ("Смотри https://example.com тут", "Смотри тут"),
    ("<!-- шаблон --> Ошибка", "Ошибка"),
    ("[документ](http://x.ru) <b>важно</b>", "документ важно"),
    (None, ""),
])
def test_clean_text(raw, expected):
    assert clean_text(raw) == expected


def test_code_is_kept_only_for_category():
    assert "traceback" in clean_text("`traceback` тут", strip_code=False)
    assert "traceback" not in clean_text("`traceback` тут", strip_code=True)


def test_lemmatization_and_vectorization():
    assert lemmatize("Ошибки приложения") == "ошибка приложение"
    matrix = union("word", "title").fit_transform(["ошибка при запуске"] * 2)
    assert matrix.shape[0] == 2 and matrix.nnz > 0


@needs_model
@pytest.mark.parametrize("text, expected", [
    ("Приложение вылетает с ошибкой при запуске, в логах исключение NullPointerException", "Баг"),
    ("Добавьте, пожалуйста, поддержку тёмной темы. Было бы удобно иметь такую возможность", "Новая функция"),
    ("Опечатка в документации: в разделе установки неверный пример, обновите README", "Документация"),
])
def test_control_examples(text, expected):
    assert preprocessing.predict_category(text) == expected


@needs_model
@pytest.mark.parametrize("text", ["x", "12345 !!!", "https://example.com", "word " * 2000])
def test_unusual_input_returns_known_label(text):
    assert preprocessing.predict_category(text) in LABELS


@pytest.mark.parametrize("text", ["", "   ", None])
def test_empty_text_rejected(text):
    with pytest.raises(ValueError):
        preprocessing.predict_category(text)


# Тональность подменяется: эти тесты проверяют контракт API, а не качество ruBERT.
@pytest.mark.parametrize("category, sentiment, priority", PRIORITY_TEST_CASES)
def test_api_contract_for_all_combinations(monkeypatch, category, sentiment, priority):
    monkeypatch.setattr(api, "predict_category", lambda text: category)
    monkeypatch.setattr(api, "predict_sentiment", lambda texts: [sentiment])
    body = TestClient(api.app).post("/predict", json={"text": "текст"}).json()
    assert body == {"category": api.CATEGORY_MAP[category],
                    "sentiment": api.SENTIMENT_MAP[sentiment], "priority": priority}


@pytest.mark.parametrize("payload", [{}, {"text": ""}, {"text": "   "}, {"text": 5}, {"text": "a" * 20_001}])
def test_api_rejects_invalid_input(payload):
    assert TestClient(api.app).post("/predict", json=payload).status_code == 422
