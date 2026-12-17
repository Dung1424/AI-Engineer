"""Dịch vụ tìm kiếm đa phương thức: Incremental Auto-Indexing, Hybrid BM25+RRF, Dịch CLIP Việt-Anh và Visual Search."""

import json
import time

from semantic_search.config import BACKEND_ROOT
from semantic_search.domain.errors import AppError
from semantic_search.domain.ranking import rank, rank_hybrid
from semantic_search.domain.schemas import TextInput


class SearchService:
    def __init__(self, repository, encoder, translator=None, settings=None):
        self.repository = repository
        self.encoder = encoder
        self.translator = translator
        self.settings = settings

    @property
    def _auto_index(self) -> bool:
        return bool(self.settings is None or self.settings.auto_index_on_write)

    def workspace(self, owner, actor=None):
        return {
            "user": actor,
            **self.repository.workspace(owner),
            "models": self.encoder.status(),
            "translator": (
                self.translator.status()
                if self.translator is not None
                else {"state": "offline_glossary", "message": "Dùng từ điển offline."}
            ),
            "auto_index_on_write": self._auto_index,
        }

    def _try_incremental_index(self, owner, kind, asset_payload, expected_revision) -> bool:
        if not self._auto_index:
            return False
        model_info = self.encoder.status().get(kind, {})
        if not model_info.get("ready"):
            return False
        try:
            entries = self.encoder.index(kind, [asset_payload])
            return self.repository.upsert_asset_vectors(
                owner,
                kind,
                asset_payload["id"],
                expected_revision,
                model_info["fingerprint"],
                entries,
            )
        except AppError:
            return False

    def add_text(self, owner, data):
        data = TextInput.model_validate(data)
        result = self.repository.add(owner, "text", data.title, data.body, tags=data.tags)
        auto_indexed = False
        if not result["duplicate"]:
            asset = result["asset"]
            auto_indexed = self._try_incremental_index(owner, "text", asset, result["revision"])
        return {**result, "auto_indexed": auto_indexed}

    def add_image(self, owner, title, data, tags=None):
        title = title.strip()
        if not title or len(title) > 120:
            raise AppError("invalid_title", "Tên ảnh cần từ 1 đến 120 ký tự.", 422)
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("image_too_large", "Ảnh phải có dữ liệu và không quá 5 MiB.", 413)
        canonical = self.encoder.sanitize(data)
        result = self.repository.add(owner, "image", title, image=canonical, tags=tags)
        auto_indexed = False
        if not result["duplicate"]:
            asset_with_bytes = {**result["asset"], "image": canonical}
            auto_indexed = self._try_incremental_index(
                owner, "image", asset_with_bytes, result["revision"]
            )
        return {**result, "auto_indexed": auto_indexed}

    def remove(self, owner, asset_id, revision):
        self.repository.remove(owner, asset_id, revision, keep_indexed=self._auto_index)

    def seed(self, owner):
        directory = BACKEND_ROOT / "data/samples"
        added = 0
        for note in json.loads((directory / "notes.json").read_text()):
            res = self.repository.add(
                owner, "text", note["title"], note["body"], tags=note.get("tags") or []
            )
            added += not res["duplicate"]
        for name, title, tags in [
            ("flower.jpg", "Hoa giữa khu vườn", ["thiên nhiên", "hoa"]),
            ("architecture.jpg", "Sân và kiến trúc truyền thống", ["kiến trúc", "truyền thống"]),
            ("blurred-flower.jpg", "Hoa — phiên bản ảnh mờ", ["thiên nhiên", "hoa", "ảnh mờ"]),
            ("astronaut.png", "Chân dung phi hành gia", ["chân dung", "vũ trụ"]),
        ]:
            canonical = self.encoder.sanitize((directory / name).read_bytes())
            res = self.repository.add(owner, "image", title, image=canonical, tags=tags)
            added += not res["duplicate"]

        auto_indexed = {}
        if self._auto_index:
            ws = self.repository.workspace(owner)
            models = self.encoder.status()
            for col in ws["collections"]:
                kind = col["kind"]
                if (
                    models[kind]["ready"]
                    and col["revision"] > 0
                    and (
                        col["indexed_revision"] != col["revision"]
                        or col["fingerprint"] != models[kind]["fingerprint"]
                    )
                ):
                    try:
                        auto_indexed[kind] = self.index(owner, kind, col["revision"])
                    except AppError:
                        pass
        return {"added": added, "auto_indexed": auto_indexed}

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

    def _translate_image_query(self, query: str) -> dict:
        if self.translator is not None:
            return self.translator.translate_for_clip(query)
        return {
            "original": query,
            "translated": query,
            "used": False,
            "provider": "passthrough",
            "latency_ms": 0,
        }

    def _search_single_kind(self, owner, kind, mode, data):
        fingerprint = self.require_model(kind)
        state, assets, entries = self.repository.snapshot(owner, kind)
        if not assets:
            raise AppError("empty_collection", "Thêm dữ liệu trước khi tìm kiếm.", 422)
        if state["indexed_revision"] != state["revision"] or state["fingerprint"] != fingerprint:
            raise AppError("index_stale", "Cần tạo lại chỉ mục cho thư viện hiện tại.", 409)

        excluded_id = None
        translation = None
        auto_filtered = data.min_score is None
        if mode == "similar":
            effective_min = (
                self.settings.image_visual_min_score if auto_filtered else data.min_score
            )
            if not data.asset_id:
                raise AppError(
                    "image_required", "Chọn ảnh trong thư viện để tìm ảnh tương tự.", 422
                )
            source = next((entry for entry in entries if entry["asset_id"] == data.asset_id), None)
            if source is None:
                raise AppError("not_found", "Không có ảnh nguồn trong chỉ mục của phiên này.", 404)
            query_vec = source["vector"]
            excluded_id = data.asset_id
            results = rank(
                query_vec,
                entries,
                data.top_k,
                effective_min,
                excluded_id=excluded_id,
                filter_tags=data.tags,
            )
            metric = "cosine"
            dimension = len(query_vec)
        elif kind == "text":
            effective_min = (
                self.settings.text_min_score
                if (auto_filtered and data.strategy != "lexical")
                else (0.0 if auto_filtered else data.min_score)
            )
            if not data.query:
                raise AppError("query_required", "Nhập câu muốn tìm.", 422)
            query_vec = (
                None if data.strategy == "lexical" else self.encoder.query("text", data.query)
            )
            results = rank_hybrid(
                query_vec,
                data.query,
                entries,
                data.top_k,
                effective_min,
                strategy=data.strategy,
                filter_tags=data.tags,
                min_bm25_override=self.settings.lexical_min_bm25 if auto_filtered else None,
            )
            metric = (
                "bm25"
                if data.strategy == "lexical"
                else ("cosine" if data.strategy == "dense" else "hybrid_rrf")
            )
            dimension = len(query_vec) if query_vec is not None else 0
        else:
            effective_min = (
                self.settings.image_desc_min_score
                if (auto_filtered and data.strategy != "lexical")
                else (0.0 if auto_filtered else data.min_score)
            )
            if not data.query:
                raise AppError("query_required", "Nhập mô tả ảnh muốn tìm.", 422)
            translation = self._translate_image_query(data.query)
            clip_query = translation["translated"] or data.query
            query_vec = self.encoder.query("image", clip_query)
            # Kết hợp CLIP thị giác (75%) + BM25 tiêu đề/tags tiếng Việt (25%) khi dùng hybrid.
            results = rank_hybrid(
                query_vec,
                data.query,
                entries,
                data.top_k,
                effective_min,
                strategy=data.strategy,
                filter_tags=data.tags,
                dense_weight=0.75,
                lexical_weight=0.25,
                min_bm25_override=self.settings.lexical_min_bm25 if auto_filtered else None,
            )
            metric = "cosine" if data.strategy == "dense" else "clip_hybrid_rrf"
            dimension = len(query_vec)

        self.repository.confirm_snapshot(owner, kind, state["revision"], fingerprint)
        return {
            "results": results,
            "source_id": excluded_id,
            "revision": state["revision"],
            "fingerprint": fingerprint,
            "candidate_assets": len(assets) - bool(excluded_id),
            "candidate_vectors": sum(entry["asset_id"] != excluded_id for entry in entries),
            "dimension": dimension,
            "metric": metric,
            "translation": translation,
            "applied_min_score": effective_min,
            "auto_filtered": auto_filtered,
        }

    def search(self, owner, data):
        started = time.perf_counter()
        if data.mode == "all":
            if not data.query:
                raise AppError("query_required", "Nhập từ khóa hoặc câu mô tả muốn tìm.", 422)
            merged_results = []
            total_assets = 0
            total_vectors = 0
            translation = None
            revisions = {}
            fingerprints = []
            last_error = None
            for kind, sub_mode in [("text", "text"), ("image", "description")]:
                try:
                    sub = self._search_single_kind(owner, kind, sub_mode, data)
                    merged_results.extend(sub["results"])
                    total_assets += sub["candidate_assets"]
                    total_vectors += sub["candidate_vectors"]
                    revisions[kind] = sub["revision"]
                    fingerprints.append(sub["fingerprint"])
                    if sub["translation"] is not None:
                        translation = sub["translation"]
                except AppError as err:
                    last_error = err
                    continue
            if not fingerprints and last_error is not None:
                raise last_error
            merged_results.sort(key=lambda item: (-item["score"], item["asset_id"]))
            return {
                "results": merged_results[: data.top_k],
                "mode": "all",
                "strategy": data.strategy,
                "query": data.query,
                "source_id": None,
                "revision": sum(revisions.values()),
                "fingerprint": " + ".join(fingerprints),
                "candidate_assets": total_assets,
                "candidate_vectors": total_vectors,
                "dimension": 0,
                "duration_ms": round((time.perf_counter() - started) * 1000),
                "metric": f"unified_{data.strategy}",
                "aggregation": "unified_multimodal",
                "translation": translation,
                "applied_min_score": (
                    self.settings.text_min_score if data.min_score is None else data.min_score
                ),
                "auto_filtered": data.min_score is None,
            }

        kind = "text" if data.mode == "text" else "image"
        sub = self._search_single_kind(owner, kind, data.mode, data)
        return {
            "results": sub["results"],
            "mode": data.mode,
            "strategy": data.strategy,
            "query": data.query,
            "source_id": sub["source_id"],
            "revision": sub["revision"],
            "fingerprint": sub["fingerprint"],
            "candidate_assets": sub["candidate_assets"],
            "candidate_vectors": sub["candidate_vectors"],
            "dimension": sub["dimension"],
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "metric": sub["metric"],
            "aggregation": "max_chunk_score" if kind == "text" else "image_score",
            "translation": sub["translation"],
            "applied_min_score": sub["applied_min_score"],
            "auto_filtered": sub["auto_filtered"],
        }

    def search_by_image(self, owner, data: bytes, top_k: int = 6, min_score=None, tags=None):
        """Visual Search kiểu Google Lens: kéo thả ảnh tạm để tìm ảnh tương tự, KHÔNG lưu rác vào kho."""
        started = time.perf_counter()
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("image_too_large", "Ảnh truy vấn phải có dữ liệu và tối đa 5 MiB.", 413)
        fingerprint = self.require_model("image")
        state, assets, entries = self.repository.snapshot(owner, "image")
        if not assets:
            raise AppError("empty_collection", "Thư viện chưa có ảnh nào để đối chiếu.", 422)
        if state["indexed_revision"] != state["revision"] or state["fingerprint"] != fingerprint:
            raise AppError("index_stale", "Cần tạo lại chỉ mục ảnh trước khi tìm bằng ảnh.", 409)
        auto_filtered = min_score is None
        effective_min = self.settings.image_visual_min_score if auto_filtered else float(min_score)
        query_vec = self.encoder.query_image(data)
        results = rank(query_vec, entries, top_k, effective_min, filter_tags=tags)
        self.repository.confirm_snapshot(owner, "image", state["revision"], fingerprint)
        return {
            "results": results,
            "mode": "visual",
            "strategy": "dense",
            "query": "[Ảnh tải lên trực tiếp]",
            "source_id": None,
            "revision": state["revision"],
            "fingerprint": fingerprint,
            "candidate_assets": len(assets),
            "candidate_vectors": len(entries),
            "dimension": len(query_vec),
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "metric": "clip_cosine",
            "aggregation": "image_score",
            "translation": None,
            "applied_min_score": effective_min,
            "auto_filtered": auto_filtered,
        }
