"""Dịch vụ tìm kiếm đa phương thức chuẩn thực tế: Offline Enrichment đa tín hiệu + Online 3 tầng (Crop, Multisearch, Multi-Path Recall, VLM Re-rank)."""

import hashlib
import ipaddress
import json
import socket
import time
from urllib.parse import urlsplit

import httpx
import numpy as np

from semantic_search.config import BACKEND_ROOT
from semantic_search.domain.errors import AppError
from semantic_search.domain.ranking import (
    normalize,
    rank_hybrid,
    rank_visual_multipath,
)
from semantic_search.domain.schemas import TextInput
from semantic_search.domain.visual import analyze_image_local, crop_image_bytes


def _safe_analyze_local(raw_bytes: bytes) -> dict:
    try:
        return analyze_image_local(raw_bytes)
    except Exception:
        return {}


def _validate_public_image_url(url: str) -> str:
    cleaned = (url or "").strip()
    parts = urlsplit(cleaned)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise AppError("invalid_url", "Chỉ hỗ trợ URL ảnh công khai http:// hoặc https://.", 422)
    host = parts.hostname.lower()
    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local"):
        raise AppError("blocked_url", "Chặn truy cập địa chỉ nội bộ (SSRF Guard).", 403)
    try:
        infos = socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80))
    except OSError as exc:
        raise AppError("url_unreachable", "Không phân giải được tên miền của URL ảnh.", 422) from exc
    for _, _, _, _, sockaddr in infos:
        ip = ipaddress.ip_address(sockaddr[0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise AppError("blocked_url", "Chặn tải ảnh từ dải IP nội bộ (SSRF Guard).", 403)
    return cleaned


class SearchService:
    def __init__(self, repository, encoder, translator=None, vision=None, settings=None):
        self.repository = repository
        self.encoder = encoder
        self.translator = translator
        self.vision = vision
        self.settings = settings
        # Cache vector ngữ nghĩa tiếng Việt (MiniLM 384d) cho caption ảnh theo (owner, image_revision).
        self._caption_cache: dict[tuple[str, int], tuple[list[str], np.ndarray]] = {}

    @property
    def _auto_index(self) -> bool:
        return bool(self.settings is None or self.settings.auto_index_on_write)

    def workspace(self, owner):
        return {
            **self.repository.workspace(owner),
            "models": self.encoder.status(),
            "translator": (
                self.translator.status()
                if self.translator is not None
                else {"state": "offline_glossary", "message": "Dùng từ điển offline."}
            ),
            "vision": (
                self.vision.status()
                if self.vision is not None
                else {
                    "state": "offline_local",
                    "provider": "local_cv",
                    "message": "Phân tích thị giác cục bộ (dHash, màu sắc, Multi-Region CLIP).",
                }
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

    def add_image(
        self,
        owner,
        title,
        data,
        tags=None,
        category: str = "",
        auto_enrich: bool = False,
        extra_meta: dict = None,
    ):
        title = title.strip()
        if not title or len(title) > 120:
            raise AppError("invalid_title", "Tên ảnh cần từ 1 đến 120 ký tự.", 422)
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("image_too_large", "Ảnh phải có dữ liệu và không quá 5 MiB.", 413)
        canonical = self.encoder.sanitize(data)

        # Luồng Offline: phân tích cục bộ (<15ms) tạo dHash, bảng màu, HSV histogram và đề xuất vùng vật thể.
        visual_meta = _safe_analyze_local(canonical)
        merged_tags = list(tags or [])
        final_category = (category or "").strip().lower()
        if extra_meta:
            visual_meta.update({k: v for k, v in extra_meta.items() if v is not None})
        visual_meta.setdefault("enriched_by", "local_cv")

        if auto_enrich and self.vision is not None:
            enriched = self.vision.enrich_image(canonical, title=title)
            if enriched.get("caption_vi"):
                visual_meta["caption_vi"] = enriched["caption_vi"]
            if enriched.get("ocr_text"):
                visual_meta["ocr_text"] = enriched["ocr_text"]
            if enriched.get("category") and not final_category:
                final_category = enriched["category"]
            if enriched.get("tags"):
                merged_tags = list(dict.fromkeys([*merged_tags, *enriched["tags"]]))
            if enriched.get("provider"):
                visual_meta["enriched_by"] = enriched["provider"]

        result = self.repository.add(
            owner,
            "image",
            title,
            image=canonical,
            tags=merged_tags,
            category=final_category,
            visual_meta=visual_meta,
        )
        auto_indexed = False
        if not result["duplicate"]:
            asset_with_bytes = {
                **result["asset"],
                "image": canonical,
                "visual_meta_full": visual_meta,
            }
            auto_indexed = self._try_incremental_index(
                owner, "image", asset_with_bytes, result["revision"]
            )
        return {**result, "auto_indexed": auto_indexed}

    def add_images_batch(self, owner, items: list[tuple[str, bytes]], tags=None, category="", auto_enrich=False):
        """Nạp hàng loạt tối đa 20 ảnh một lúc — chuẩn Offline Batch Ingestion."""
        if not items:
            raise AppError("empty_batch", "Chọn ít nhất 1 ảnh để tải lên.", 422)
        if len(items) > 20:
            raise AppError("batch_too_large", "Mỗi lượt nạp hàng loạt tối đa 20 ảnh.", 422)
        started = time.perf_counter()
        added = 0
        duplicates = 0
        errors = []
        created_assets = []
        for title, raw in items:
            try:
                res = self.add_image(
                    owner,
                    title,
                    raw,
                    tags=tags,
                    category=category,
                    auto_enrich=auto_enrich,
                )
                if res["duplicate"]:
                    duplicates += 1
                else:
                    added += 1
                    created_assets.append(res["asset"])
            except AppError as err:
                errors.append({"title": title, "code": err.code, "message": err.message})
        return {
            "added": added,
            "duplicates": duplicates,
            "errors": errors,
            "assets": created_assets,
            "duration_ms": round((time.perf_counter() - started) * 1000),
        }

    def remove(self, owner, asset_id, revision):
        self.repository.remove(owner, asset_id, revision, keep_indexed=self._auto_index)

    def seed(self, owner):
        directory = BACKEND_ROOT / "data/samples"
        added = 0
        for note in json.loads((directory / "notes.json").read_text()):
            res = self.repository.add(
                owner,
                "text",
                note["title"],
                note["body"],
                tags=note.get("tags") or [],
                category="tài liệu",
            )
            added += not res["duplicate"]

        catalog_path = directory / "images.json"
        if catalog_path.exists():
            image_specs = json.loads(catalog_path.read_text())
        else:
            image_specs = [
                {"file": "flower.jpg", "title": "Hoa giữa khu vườn", "category": "thiên nhiên", "tags": ["thiên nhiên", "hoa"]},
                {"file": "architecture.jpg", "title": "Sân và kiến trúc truyền thống", "category": "kiến trúc", "tags": ["kiến trúc", "truyền thống"]},
                {"file": "blurred-flower.jpg", "title": "Hoa — phiên bản ảnh mờ", "category": "thiên nhiên", "tags": ["thiên nhiên", "hoa", "ảnh mờ"]},
                {"file": "astronaut.png", "title": "Chân dung phi hành gia", "category": "chân dung", "tags": ["chân dung", "vũ trụ"]},
            ]

        for spec in image_specs:
            file_path = directory / spec["file"]
            if not file_path.exists():
                continue
            canonical = self.encoder.sanitize(file_path.read_bytes())
            visual_meta = _safe_analyze_local(canonical)
            if spec.get("caption_vi"):
                visual_meta["caption_vi"] = spec["caption_vi"]
            if spec.get("ocr_text"):
                visual_meta["ocr_text"] = spec["ocr_text"]
            visual_meta["enriched_by"] = "curated_offline"
            res = self.repository.add(
                owner,
                "image",
                spec["title"],
                image=canonical,
                tags=spec.get("tags") or [],
                category=spec.get("category") or "",
                visual_meta=visual_meta,
            )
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

    def _caption_semantic_scores(self, owner, revision: int, assets: list[dict], query_text: str) -> dict[str, float]:
        """Nhánh ngữ nghĩa tiếng Việt (MiniLM 384d) trên tiêu đề + mô tả + danh mục + thẻ của ảnh."""
        if not query_text.strip():
            return {}
        if not hasattr(self.encoder, "encode_texts"):
            return {}
        text_model = self.encoder.status().get("text", {})
        if not text_model.get("ready"):
            return {}
        cache_key = (owner, revision)
        cached = self._caption_cache.get(cache_key)
        if cached is None:
            ids = []
            docs = []
            for asset in assets:
                meta = asset.get("visual_meta_full") or asset.get("visual_meta") or {}
                parts = [
                    asset.get("title", ""),
                    asset.get("category", ""),
                    " ".join(asset.get("tags") or []),
                    meta.get("caption_vi", ""),
                    meta.get("ocr_text", ""),
                ]
                doc = " · ".join(p.strip() for p in parts if p and p.strip())
                if doc:
                    ids.append(asset["id"])
                    docs.append(doc)
            if not docs:
                return {}
            try:
                vecs = self.encoder.encode_texts(docs)
                mat = np.vstack([normalize(v, 384) for v in vecs])
                # Giữ cache gọn (chỉ lưu tối đa 4 revision gần nhất).
                if len(self._caption_cache) >= 4:
                    self._caption_cache.clear()
                self._caption_cache[cache_key] = (ids, mat)
                cached = (ids, mat)
            except Exception:
                return {}
        ids, mat = cached
        try:
            q_vec = normalize(self.encoder.query("text", query_text), 384)
            dots = np.clip(mat @ q_vec, -1.0, 1.0)
            return {aid: float(score) for aid, score in zip(ids, dots)}
        except Exception:
            return {}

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

    def detect_query_regions(self, data: bytes) -> dict:
        """Online Stage 1 preview: tự đề xuất khung vật thể (Google Lens style) + bảng màu ảnh truy vấn."""
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("image_too_large", "Ảnh truy vấn phải có dữ liệu và tối đa 5 MiB.", 413)
        started = time.perf_counter()
        canonical = self.encoder.sanitize(data)
        analysis = _safe_analyze_local(canonical)
        return {
            "regions": analysis.get("regions")
            or [{"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]}],
            "palette": analysis.get("palette") or [],
            "color_names": analysis.get("color_names") or [],
            "dhash": analysis.get("dhash", ""),
            "width": analysis.get("width", 0),
            "height": analysis.get("height", 0),
            "duration_ms": round((time.perf_counter() - started) * 1000),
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
        filter_category = getattr(data, "category", None)
        filter_color = getattr(data, "color", None)
        pipeline_trace = []
        query_signature = ""

        if mode == "similar":
            effective_min = (
                self.settings.image_visual_min_score if auto_filtered else data.min_score
            )
            if not data.asset_id:
                raise AppError(
                    "image_required", "Chọn ảnh trong thư viện để tìm ảnh tương tự.", 422
                )
            # Ưu tiên vector vùng toàn ảnh ("full") của ảnh nguồn.
            source_entries = [entry for entry in entries if entry["asset_id"] == data.asset_id]
            source = next(
                (entry for entry in source_entries if (entry.get("region") or {}).get("id") == "full"),
                source_entries[0] if source_entries else None,
            )
            if source is None:
                raise AppError("not_found", "Không có ảnh nguồn trong chỉ mục của phiên này.", 404)
            query_vec = source["vector"]
            excluded_id = data.asset_id
            source_meta = source.get("visual_meta") or {}
            query_signature = f"similar:{data.asset_id[:16]}"
            fb_map = self.repository.feedback_map(owner, query_signature)

            t0 = time.perf_counter()
            results = rank_visual_multipath(
                query_vec,
                entries,
                data.top_k,
                effective_min,
                query_dhash=source_meta.get("dhash", ""),
                query_color_hist=source_meta.get("color_hist"),
                excluded_id=excluded_id,
                filter_tags=data.tags,
                filter_category=filter_category,
                filter_color=filter_color,
                feedback_map=fb_map,
            )
            pipeline_trace.append(
                {
                    "stage": "recall",
                    "label": "Truy hồi đa nhánh (Multi-Region + Màu + dHash)",
                    "duration_ms": round((time.perf_counter() - t0) * 1000),
                    "detail": f"Quét {sum(entry['asset_id'] != excluded_id for entry in entries)} vector vùng từ {len(assets) - 1} ảnh",
                }
            )
            metric = "multipath_visual"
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
                filter_category=filter_category,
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
            t_exp = time.perf_counter()
            translation = self._translate_image_query(data.query)
            clip_query = translation["translated"] or data.query
            expansions = list(translation.get("expansions") or [])
            extra_vecs = []
            if expansions and hasattr(self.encoder, "query_image_texts"):
                all_vecs = self.encoder.query_image_texts([clip_query, *expansions])
                query_vec = all_vecs[0]
                extra_vecs = all_vecs[1:]
            else:
                query_vec = self.encoder.query("image", clip_query)
            exp_ms = round((time.perf_counter() - t_exp) * 1000)

            t_dual = time.perf_counter()
            caption_scores = (
                self._caption_semantic_scores(owner, state["revision"], assets, data.query)
                if data.strategy != "lexical"
                else {}
            )
            results = rank_hybrid(
                query_vec,
                data.query,
                entries,
                data.top_k,
                effective_min,
                strategy=data.strategy,
                filter_tags=data.tags,
                filter_category=filter_category,
                filter_color=filter_color,
                dense_weight=0.75,
                lexical_weight=0.25,
                min_bm25_override=self.settings.lexical_min_bm25 if auto_filtered else None,
                extra_query_vecs=extra_vecs or None,
                caption_scores=caption_scores or None,
            )
            dual_ms = round((time.perf_counter() - t_dual) * 1000)
            pipeline_trace.append(
                {
                    "stage": "expand",
                    "label": "Tầng 1 · Hiểu ý định & Mở rộng truy vấn",
                    "duration_ms": exp_ms,
                    "detail": (
                        f"Mở rộng thêm {len(extra_vecs)} góc nhìn thị giác cho CLIP"
                        if extra_vecs
                        else f"Dịch chuẩn CLIP: {clip_query}"
                    ),
                }
            )
            pipeline_trace.append(
                {
                    "stage": "dual_recall",
                    "label": "Tầng 2 · Ngữ nghĩa kép (CLIP 512d + MiniLM Việt 384d)",
                    "duration_ms": dual_ms,
                    "detail": (
                        f"So {len(entries)} vector vùng ảnh"
                        + (" + ngữ nghĩa caption tiếng Việt" if caption_scores else "")
                    ),
                }
            )
            metric = (
                "cosine"
                if data.strategy == "dense"
                else ("dual_clip_minilm_rrf" if caption_scores else "clip_hybrid_rrf")
            )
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
            "pipeline_trace": pipeline_trace,
            "query_signature": query_signature or None,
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
            merged_trace = []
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
                    if sub.get("pipeline_trace"):
                        merged_trace.extend(sub["pipeline_trace"])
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
                "pipeline_trace": merged_trace,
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
            "aggregation": "max_chunk_score" if kind == "text" else "multi_region_fusion",
            "translation": sub["translation"],
            "applied_min_score": sub["applied_min_score"],
            "auto_filtered": sub["auto_filtered"],
            "pipeline_trace": sub["pipeline_trace"],
            "query_signature": sub["query_signature"],
        }

    def search_by_image(
        self,
        owner,
        data: bytes,
        top_k: int = 6,
        min_score=None,
        tags=None,
        *,
        crop_box=None,
        refine_text: str = "",
        text_weight: float = 0.35,
        category: str = "",
        color: str = "",
        use_rerank: bool = False,
    ):
        """Online Visual Search 3 tầng: (1) Crop & Hiểu truy vấn → (2) Truy hồi đa nhánh → (3) VLM Re-rank & Giải thích."""
        started = time.perf_counter()
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("image_too_large", "Ảnh truy vấn phải có dữ liệu và tối đa 5 MiB.", 413)
        fingerprint = self.require_model("image")
        state, assets, entries = self.repository.snapshot(owner, "image")
        if not assets:
            raise AppError("empty_collection", "Thư viện chưa có ảnh nào để đối chiếu.", 422)
        if state["indexed_revision"] != state["revision"] or state["fingerprint"] != fingerprint:
            raise AppError("index_stale", "Cần tạo lại chỉ mục ảnh trước khi tìm bằng ảnh.", 409)

        pipeline_trace = []

        # --- TẦNG 1: Hiểu truy vấn (Crop vùng vật thể + màu chủ đạo + dHash + Multisearch vector) ---
        t1 = time.perf_counter()
        cropped_bytes = data
        if crop_box and len(crop_box) == 4:
            try:
                cropped_bytes = crop_image_bytes(data, crop_box)
            except Exception:
                cropped_bytes = data

        query_analysis = _safe_analyze_local(cropped_bytes)
        full_analysis = _safe_analyze_local(data) if crop_box else query_analysis

        # Encode ảnh (đã crop nếu có).
        try:
            img_vec = self.encoder.query_image(cropped_bytes)
        except TypeError:
            img_vec = self.encoder.query_image(cropped_bytes)

        clean_refine = (refine_text or "").strip()
        translation = None
        w_text = max(0.0, min(0.75, float(text_weight)))
        if clean_refine and w_text > 0.0:
            translation = self._translate_image_query(clean_refine)
            clip_text = translation["translated"] or clean_refine
            txt_vec = self.encoder.query("image", clip_text)
            composed = (1.0 - w_text) * np.asarray(img_vec, dtype=np.float32) + w_text * np.asarray(
                txt_vec, dtype=np.float32
            )
            query_vec = normalize(composed, len(img_vec)).tolist()
            strategy_label = "multisearch_composed"
        else:
            query_vec = img_vec
            strategy_label = "multipath_visual"

        stage1_ms = round((time.perf_counter() - t1) * 1000)
        stage1_parts = ["Crop vùng chọn" if crop_box else "Toàn ảnh"]
        if query_analysis.get("color_names"):
            stage1_parts.append(f"Màu: {', '.join(query_analysis['color_names'][:2])}")
        if clean_refine:
            stage1_parts.append(f"Multisearch +{round(w_text * 100)}% chữ")
        pipeline_trace.append(
            {
                "stage": "understand",
                "label": "Tầng 1 · Hiểu truy vấn & Crop",
                "duration_ms": stage1_ms,
                "detail": " · ".join(stage1_parts),
            }
        )

        # Chữ ký truy vấn gọn để gắn vòng lặp phản hồi (Hard Positive / Hard Negative).
        sig_seed = f"{query_analysis.get('dhash') or hashlib.sha256(cropped_bytes[:2048]).hexdigest()[:16]}|{clean_refine.lower()}"
        query_signature = "vis:" + hashlib.sha256(sig_seed.encode()).hexdigest()[:24]
        fb_map = self.repository.feedback_map(owner, query_signature)

        # --- TẦNG 2: Multi-Path Recall (Multi-Region CLIP + Màu HSV + dHash + OCR/Caption BM25) ---
        t2 = time.perf_counter()
        auto_filtered = min_score is None
        default_min = self.settings.image_visual_min_score if self.settings else 0.66
        # Khi kết hợp thêm chữ (Multisearch), độ cosine ảnh-chữ pha trộn thấp hơn thuần ảnh-ảnh khoảng 0.12.
        if auto_filtered and clean_refine:
            effective_min = round(max(0.50, default_min - 0.12), 3)
        else:
            effective_min = default_min if auto_filtered else float(min_score)

        recall_limit = max(top_k, 8) if use_rerank else top_k
        results = rank_visual_multipath(
            query_vec,
            entries,
            recall_limit,
            effective_min,
            query_dhash=query_analysis.get("dhash", ""),
            query_color_hist=query_analysis.get("color_hist"),
            refine_text=clean_refine,
            filter_tags=tags,
            filter_category=category,
            filter_color=color,
            feedback_map=fb_map,
        )
        stage2_ms = round((time.perf_counter() - t2) * 1000)
        pipeline_trace.append(
            {
                "stage": "recall",
                "label": "Tầng 2 · Truy hồi đa nhánh",
                "duration_ms": stage2_ms,
                "detail": f"Quét {len(entries)} vector vùng ({len(assets)} ảnh) · Giữ {len(results)} ứng viên",
            }
        )

        # --- TẦNG 3: Optional VLM Re-rank & Giải thích chi tiết ---
        rerank_provider = "skipped"
        if use_rerank and results and self.vision is not None:
            t3 = time.perf_counter()
            assets_by_id = {a["id"]: a for a in assets}
            cand_payload = [
                {
                    "asset_id": r["asset_id"],
                    "title": r["title"],
                    "category": r.get("category", ""),
                    "image": (assets_by_id.get(r["asset_id"]) or {}).get("image"),
                }
                for r in results[:5]
            ]
            reranked_map, used_provider, vlm_ms = self.vision.rerank_candidates(
                cropped_bytes, clean_refine, cand_payload
            )
            rerank_provider = used_provider
            if reranked_map:
                dropped_by_vlm = 0
                kept = []
                for item in results:
                    rr = reranked_map.get(item["asset_id"])
                    if rr:
                        old_score = item["score"]
                        new_score = round(0.60 * rr["rerank_score"] + 0.40 * old_score, 4)
                        item["score"] = new_score
                        item.setdefault("signals", {})["rerank"] = rr["rerank_score"]
                        if rr.get("explanation"):
                            item["explanation"] = rr["explanation"]
                            item["reranked_by"] = used_provider
                        # Khi lọc tự động bật: loại bỏ luôn những ảnh mà VLM khẳng định không khớp (< 0.45).
                        if auto_filtered and rr["rerank_score"] < 0.45:
                            dropped_by_vlm += 1
                            continue
                    kept.append(item)
                results = kept
                results.sort(key=lambda it: (-it["score"], it["asset_id"]))
            else:
                dropped_by_vlm = 0
            pipeline_trace.append(
                {
                    "stage": "rerank",
                    "label": "Tầng 3 · VLM Re-rank & Giải thích",
                    "duration_ms": vlm_ms or round((time.perf_counter() - t3) * 1000),
                    "detail": (
                        f"Đã chấm lại {len(reranked_map)} ứng viên qua {used_provider}"
                        + (f" · Đã lọc bỏ {dropped_by_vlm} ảnh không khớp" if dropped_by_vlm else "")
                        if reranked_map
                        else "Chưa cấu hình VLM hoặc lỗi mạng — giữ thứ hạng Tầng 2"
                    ),
                }
            )
        else:
            pipeline_trace.append(
                {
                    "stage": "rerank",
                    "label": "Tầng 3 · VLM Re-rank",
                    "duration_ms": 0,
                    "detail": "Đang tắt (ưu tiên tốc độ <50 ms · bật công tắc để AI nhìn ảnh chấm lại)",
                }
            )

        self.repository.confirm_snapshot(owner, "image", state["revision"], fingerprint)
        return {
            "results": results[:top_k],
            "mode": "visual",
            "strategy": strategy_label,
            "query": clean_refine or "[Ảnh tải lên trực tiếp]",
            "source_id": None,
            "revision": state["revision"],
            "fingerprint": fingerprint,
            "candidate_assets": len(assets),
            "candidate_vectors": len(entries),
            "dimension": len(query_vec),
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "metric": "multipath_vlm_rerank" if rerank_provider not in {"skipped", "local_cv"} else strategy_label,
            "aggregation": "multi_region_fusion",
            "translation": translation,
            "applied_min_score": effective_min,
            "auto_filtered": auto_filtered,
            "pipeline_trace": pipeline_trace,
            "query_signature": query_signature,
            "query_analysis": {
                "crop_box": crop_box,
                "palette": query_analysis.get("palette") or [],
                "color_names": query_analysis.get("color_names") or [],
                "dhash": query_analysis.get("dhash", ""),
                "regions": full_analysis.get("regions") or [],
            },
        }

    def search_by_image_url(
        self,
        owner,
        url: str,
        *,
        top_k: int = 6,
        min_score=None,
        tags=None,
        refine_text: str = "",
        text_weight: float = 0.35,
        category: str = "",
        color: str = "",
        use_rerank: bool = False,
    ):
        """Tải ảnh an toàn từ URL công khai (có SSRF Guard) rồi chạy pipeline tìm kiếm 3 tầng."""
        safe_url = _validate_public_image_url(url)
        try:
            with httpx.Client(
                timeout=12.0,
                follow_redirects=False,
                headers={"User-Agent": "MaySearchVisual/0.3"},
            ) as client:
                resp = client.get(safe_url)
                if resp.status_code != 200:
                    raise AppError("url_fetch_failed", f"Không tải được ảnh từ URL (HTTP {resp.status_code}).", 422)
                raw = resp.content
                if len(raw) > 5 * 1024 * 1024:
                    raise AppError("image_too_large", "Ảnh từ URL vượt quá giới hạn 5 MiB.", 413)
        except AppError:
            raise
        except Exception as exc:
            raise AppError("url_fetch_failed", "Không tải được ảnh từ URL đã nhập.", 422) from exc

        return self.search_by_image(
            owner,
            raw,
            top_k=top_k,
            min_score=min_score,
            tags=tags,
            refine_text=refine_text,
            text_weight=text_weight,
            category=category,
            color=color,
            use_rerank=use_rerank,
        )

    def record_feedback(self, owner, query_signature: str, asset_id: str, verdict: str) -> dict:
        return self.repository.record_feedback(owner, query_signature, asset_id, verdict)
