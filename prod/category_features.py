"""Признаки и модель классификатора категорий (объекты сохраняются в joblib)."""
import re
from functools import lru_cache

import pymorphy3
from sklearn.ensemble import VotingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

_morph = None


@lru_cache(maxsize=200_000)
def _lemma(token):
    global _morph
    if _morph is None:
        _morph = pymorphy3.MorphAnalyzer()
    return _morph.parse(token)[0].normal_form


def lemmatize(text):
    return " ".join(_lemma(t) for t in re.findall(r"\w+", text.lower()))


def title_part(text):
    return text[:100].lower()


def intro_part(text):
    return text[:250].lower()


def _tfidf(**kwargs):
    return TfidfVectorizer(sublinear_tf=True, **kwargs)


def block(name):
    words = dict(ngram_range=(1, 2), min_df=2)
    return {
        "word": lambda: _tfidf(**words),
        "char": lambda: _tfidf(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=150_000),
        "lemma": lambda: _tfidf(preprocessor=lemmatize, **words),
        "title": lambda: _tfidf(preprocessor=title_part, ngram_range=(1, 2), min_df=1),
        "intro": lambda: _tfidf(preprocessor=intro_part, **words),
        "title_char": lambda: _tfidf(analyzer="char_wb", preprocessor=title_part, ngram_range=(2, 5), min_df=2),
    }[name]()


def union(*names):
    return FeatureUnion([(name, block(name)) for name in names])


def logreg(c):
    return LogisticRegression(C=c, class_weight="balanced", max_iter=2000)


def pipeline(names, classifier):
    return Pipeline([("features", union(*names)), ("classifier", classifier)])


def final_model(c=3):
    """Мягкое голосование трёх логистических регрессий на разных наборах признаков."""
    members = {
        "word_char": ("word", "char"),
        "all": ("word", "char", "lemma", "title", "intro", "title_char"),
        "lemma_char": ("char", "lemma", "title", "intro"),
    }
    return VotingClassifier(
        [(key, pipeline(value, logreg(c))) for key, value in members.items()], voting="soft"
    )


class ClassWeightedPredictor:
    """Apply OOF-tuned probability multipliers before selecting a class."""

    def __init__(self, estimator, class_weights):
        self.estimator = estimator
        self.class_weights = class_weights
        self.classes_ = estimator.classes_

    def predict_proba(self, texts):
        probabilities = self.estimator.predict_proba(texts)
        weights = [self.class_weights.get(label, 1.0) for label in self.classes_]
        adjusted = probabilities * weights
        return adjusted / adjusted.sum(axis=1, keepdims=True)

    def predict(self, texts):
        import numpy as np
        return self.classes_[np.argmax(self.predict_proba(texts), axis=1)]
