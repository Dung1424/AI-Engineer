import json
import time

from semantic_search.config import BACKEND_ROOT
from semantic_search.domain.errors import AppError
from semantic_search.domain.ranking import rank
from semantic_search.domain.schemas import TextInput


class SearchService:
    def __init__(self, repository, encoder):
        self.repository, self.encoder = repository, encoder

    def workspace(self, owner):
        return {**self.repository.workspace(owner), "models": self.encoder.status()}

    def add_text(self, owner, data):
        data = TextInput.model_validate(data)
        return self.repository.add(owner, "text", data.title, data.body)

    def add_image(self, owner, title, data):
        title = title.strip()
        if not title or len(title) > 120:
            raise AppError("invalid_title", "Tên ảnh cần từ 1 đến 120 ký tự.", 422)
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("image_too_large", "Ảnh phải có dữ liệu và không quá 5 MiB.", 413)
        canonical = self.encoder.sanitize(data)
        return self.repository.add(owner, "image", title, image=canonical)

    def seed(self, owner):
        directory = BACKEND_ROOT / "data/samples"
        added = 0
        for note in json.loads((directory / "notes.json").read_text()):
            added += not self.add_text(owner, note)["duplicate"]
        for name, title in [
            ("flower.jpg", "Hoa giữa khu vườn"),
            ("architecture.jpg", "Sân và kiến trúc truyền thống"),
            ("blurred-flower.jpg", "Hoa — phiên bản ảnh mờ"),
            ("astronaut.png", "Chân dung phi hành gia"),
        ]:
            added += not self.add_image(owner, title, (directory / name).read_bytes())["duplicate"]
        return {"added": added}

    def require_model(self, kind):
        model = self.encoder.status()[kind]
        if not model["ready"]:
            raise AppError(
                "model_unavailable", "Model chưa sẵn sàng. Xem hướng dẫn chuẩn bị model.", 503
            )
        return model["fingerprint"]

    def index(self, owner, kind, revision):
        fingerprint = self.require_model(kind)
        state, assets, _ = self.repository.snapshot(owner, kind)
        if state["revision"] != revision:
            raise AppError(
                "revision_conflict", "Thư viện đã thay đổi. Tải lại trước khi tạo chỉ mục.", 409
            )
        started = time.perf_counter()
        entries = self.encoder.index(kind, assets) if assets else []
        self.repository.replace_index(owner, kind, revision, fingerprint, entries)
        return {
            "assets": len(assets),
            "vectors": len(entries),
            "revision": revision,
            "duration_ms": round((time.perf_counter() - started) * 1000),
        }

    def search(self, owner, data):
        started = time.perf_counter()
        kind = "text" if data.mode == "text" else "image"
        fingerprint = self.require_model(kind)
        state, assets, entries = self.repository.snapshot(owner, kind)
        if not assets:
            raise AppError("empty_collection", "Thêm dữ liệu trước khi tìm kiếm.", 422)
        if state["indexed_revision"] != state["revision"] or state["fingerprint"] != fingerprint:
            raise AppError("index_stale", "Cần tạo lại chỉ mục cho thư viện hiện tại.", 409)
        excluded_id = None
        if data.mode == "similar":
            if not data.asset_id:
                raise AppError(
                    "image_required", "Chọn ảnh trong thư viện để tìm ảnh tương tự.", 422
                )
            source = next((entry for entry in entries if entry["asset_id"] == data.asset_id), None)
            if source is None:
                raise AppError("not_found", "Không có ảnh nguồn trong chỉ mục của phiên này.", 404)
            query = source["vector"]
            excluded_id = data.asset_id
        else:
            if not data.query:
                raise AppError("query_required", "Nhập câu muốn tìm.", 422)
            query = self.encoder.query(kind, data.query)
        results = rank(query, entries, data.top_k, data.min_score, excluded_id)
        self.repository.confirm_snapshot(owner, kind, state["revision"], fingerprint)
        return {
            "results": results,
            "mode": data.mode,
            "query": data.query,
            "source_id": excluded_id,
            "revision": state["revision"],
            "fingerprint": fingerprint,
            "candidate_assets": len(assets) - bool(excluded_id),
            "candidate_vectors": sum(entry["asset_id"] != excluded_id for entry in entries),
            "dimension": len(query),
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "metric": "cosine",
            "aggregation": "max_chunk_score" if kind == "text" else "image_score",
        }
