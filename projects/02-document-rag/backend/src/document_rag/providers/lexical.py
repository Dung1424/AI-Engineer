"""Baseline TF-IDF có recipe JSON; không pickle và không fit lại trên câu hỏi."""

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer

from document_rag.domain.entities import EncodedCorpus
from document_rag.domain.errors import ConflictError, InputError


class TfidfEmbedder:
    def build(self, texts):
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", max_features=4096)
        try:
            matrix = vectorizer.fit_transform(texts).toarray().astype("<f4")
        except ValueError as exc:
            raise InputError("empty_vocabulary", "Văn bản chưa đủ từ để lập chỉ mục.") from exc
        recipe = {
            "backend": "tfidf",
            "recipe_version": 1,
            "sklearn_version": sklearn.__version__,
            "vocabulary": {
                word: int(position) for word, position in vectorizer.vocabulary_.items()
            },
            "idf": vectorizer.idf_.tolist(),
            "dimension": matrix.shape[1],
        }
        return EncodedCorpus(matrix, recipe)

    def query(self, text, recipe):
        if (
            recipe.get("recipe_version") != 1
            or recipe.get("sklearn_version") != sklearn.__version__
        ):
            raise ConflictError(
                "embedding_recipe_changed", "Thư viện hoặc recipe đã đổi. Hãy lập lại chỉ mục."
            )
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            strip_accents="unicode",
            max_features=4096,
            vocabulary=recipe["vocabulary"],
        )
        idf = np.asarray(recipe["idf"], dtype=float)
        if idf.ndim != 1 or len(idf) != recipe["dimension"] or not np.isfinite(idf).all():
            raise ConflictError("invalid_index", "Chỉ mục không hợp lệ. Hãy lập lại.")
        vectorizer.idf_ = idf
        return vectorizer.transform([text]).toarray()[0].astype("<f4")
