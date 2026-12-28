import logging
from pathlib import Path

log = logging.getLogger("matchwise.classifier")


class CategoryClassifier:
    """TF-IDF -> XGBoost resume category model from notebook 07 (optional at runtime)."""

    def __init__(self, vectorizer, model, encoder):
        self._vec, self._model, self._enc = vectorizer, model, encoder

    @classmethod
    def load(cls, ml_dir: Path) -> "CategoryClassifier | None":
        import joblib

        try:
            return cls(
                joblib.load(ml_dir / "tfidf_vectorizer_classifier.pkl"),
                joblib.load(ml_dir / "xgboost_classifier_smote.pkl"),
                joblib.load(ml_dir / "label_encoder.pkl"),
            )
        except Exception as exc:  # missing file / sklearn-xgboost version mismatch
            log.warning("Category classifier disabled: %s", exc)
            return None

    def predict(self, text: str) -> str:
        idx = int(self._model.predict(self._vec.transform([text]))[0])
        return str(self._enc.inverse_transform([idx])[0])
