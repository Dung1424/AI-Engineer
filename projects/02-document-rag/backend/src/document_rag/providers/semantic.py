"""Sentence Transformers/E5 chỉ nạp model đã chuẩn bị local, không tải ngầm trong request."""

import hashlib
import importlib.util
import json
from threading import Lock

import numpy as np

from document_rag.domain.entities import EncodedCorpus
from document_rag.domain.errors import ConflictError, ProviderError


def directory_fingerprint(path):
    digest = hashlib.sha256()
    for file in sorted(path.rglob("*")):
        if not file.is_file() or file.name == "rag-model-manifest.json":
            continue
        digest.update(str(file.relative_to(path)).encode())
        with file.open("rb") as handle:
            for piece in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(piece)
    return digest.hexdigest()


class SemanticEmbedder:
    def __init__(self, settings):
        self.settings = settings
        self._model = None
        self._fingerprint = None
        self._lock = Lock()

    def status(self):
        available = importlib.util.find_spec("sentence_transformers") is not None
        prepared = (self.settings.model_directory / "rag-model-manifest.json").is_file()
        return {
            "dependency_installed": available,
            "model_prepared": prepared,
            "state": "prepared" if available and prepared else "not_prepared",
            "model": self.settings.embedding_model,
        }

    def _load(self):
        if self.settings.embedding_model != "intfloat/multilingual-e5-small":
            raise ProviderError(
                "unsupported_embedding_recipe",
                "Recipe hiện chỉ hỗ trợ multilingual-e5-small. Cần recipe riêng nếu đổi model.",
            )
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            status = self.status()
            if status["state"] != "prepared":
                raise ProviderError(
                    "embedding_not_prepared",
                    "Chưa chuẩn bị embedding model. Dùng TF-IDF hoặc làm theo hướng dẫn MODEL_SETUP.md.",
                )
            try:
                from sentence_transformers import SentenceTransformer

                manifest = json.loads(
                    (self.settings.model_directory / "rag-model-manifest.json").read_text()
                )
                fingerprint = directory_fingerprint(self.settings.model_directory)
                if (
                    manifest["model"] != self.settings.embedding_model
                    or manifest["fingerprint"] != fingerprint
                ):
                    raise ValueError("Model bundle không khớp manifest.")
                model = SentenceTransformer(
                    str(self.settings.model_directory),
                    device="cpu",
                    local_files_only=True,
                    trust_remote_code=False,
                )
            except Exception as exc:
                raise ProviderError(
                    "embedding_load_failed",
                    "Không nạp được bundle embedding local. Kiểm tra dependency và chuẩn bị lại model.",
                ) from exc
            self._model, self._fingerprint = model, fingerprint

    def _encode(self, texts):
        self._load()
        try:
            with self._lock:
                vectors = self._model.encode(
                    texts,
                    normalize_embeddings=True,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                    batch_size=16,
                )
            vectors = np.asarray(vectors, dtype="<f4")
            if (
                vectors.ndim != 2
                or vectors.shape[0] != len(texts)
                or not np.isfinite(vectors).all()
                or np.any(np.linalg.norm(vectors, axis=1) == 0)
            ):
                raise ValueError("Vectors không hợp lệ.")
            return vectors
        except Exception as exc:
            raise ProviderError(
                "embedding_failed", "Model embedding không trả vector hợp lệ."
            ) from exc

    def can_reuse(self, recipe):
        self._load()
        return (
            recipe.get("backend") == "sentence_transformers"
            and recipe.get("recipe_version") == 1
            and recipe.get("model") == self.settings.embedding_model
            and recipe.get("model_fingerprint") == self._fingerprint
            and recipe.get("query_prefix") == "query: "
            and recipe.get("document_prefix") == "passage: "
        )

    def build(self, texts):
        matrix = self._encode(["passage: " + text for text in texts])
        return EncodedCorpus(
            matrix,
            {
                "backend": "sentence_transformers",
                "recipe_version": 1,
                "model": self.settings.embedding_model,
                "model_fingerprint": self._fingerprint,
                "dimension": matrix.shape[1],
                "query_prefix": "query: ",
                "document_prefix": "passage: ",
            },
        )

    def query(self, text, recipe):
        self._load()
        if (
            recipe.get("recipe_version") != 1
            or recipe.get("model") != self.settings.embedding_model
            or recipe.get("model_fingerprint") != self._fingerprint
            or recipe.get("query_prefix") != "query: "
            or recipe.get("document_prefix") != "passage: "
        ):
            raise ConflictError(
                "embedding_recipe_changed",
                "Model hoặc recipe embedding đã đổi. Hãy lập lại chỉ mục.",
            )
        return self._encode(["query: " + text])[0]
