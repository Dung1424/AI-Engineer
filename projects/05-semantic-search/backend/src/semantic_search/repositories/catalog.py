"""Kho lưu trữ tài nguyên, thẻ (tags), metadata thị giác đa tín hiệu, multi-region vector và feedback."""

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone

import numpy as np
from sqlalchemy import delete, select

from semantic_search.database import write_transaction
from semantic_search.domain.errors import AppError
from semantic_search.domain.ranking import normalize
from semantic_search.domain.visual import COLOR_FAMILIES
from semantic_search.repositories.models import Asset, Collection, Embedding, VisualFeedback


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def clean_tags(raw_tags) -> list:
    if not raw_tags:
        return []
    seen = set()
    cleaned = []
    for item in raw_tags:
        if not isinstance(item, str):
            continue
        tag = re.sub(r"\s+", " ", item).strip()[:32]
        low = tag.lower()
        if tag and low not in seen:
            seen.add(low)
            cleaned.append(tag)
        if len(cleaned) >= 10:
            break
    return cleaned


def parse_tags(tags_json: str) -> list:
    try:
        loaded = json.loads(tags_json or "[]")
        return clean_tags(loaded) if isinstance(loaded, list) else []
    except Exception:
        return []


def parse_visual_meta(raw: str) -> dict:
    try:
        loaded = json.loads(raw or "{}")
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        return {}


def parse_region(raw: str) -> dict:
    if not raw:
        return {"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]}
    try:
        loaded = json.loads(raw)
        if isinstance(loaded, dict) and loaded.get("id"):
            return loaded
    except Exception:
        pass
    return {"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]}


def _public_visual_meta(meta: dict) -> dict:
    if not meta:
        return {}
    return {
        "dhash": meta.get("dhash", ""),
        "palette": meta.get("palette") or [],
        "color_names": meta.get("color_names") or [],
        "caption_vi": meta.get("caption_vi", ""),
        "ocr_text": meta.get("ocr_text", ""),
        "regions": meta.get("regions") or [],
        "width": meta.get("width", 0),
        "height": meta.get("height", 0),
        "enriched_by": meta.get("enriched_by", "local_cv"),
    }


def public_asset(asset):
    meta = parse_visual_meta(getattr(asset, "visual_meta_json", "{}"))
    return {
        "id": asset.id,
        "kind": asset.kind,
        "title": asset.title,
        "body": asset.body,
        "tags": parse_tags(getattr(asset, "tags_json", "[]")),
        "category": getattr(asset, "category", "") or "",
        "visual_meta": _public_visual_meta(meta) if asset.kind == "image" else None,
        "created_at": asset.created_at,
    }


def collection_state(collection):
    return {
        key: getattr(collection, key)
        for key in ("kind", "revision", "indexed_revision", "fingerprint", "indexed_at")
    }


class CatalogRepository:
    def __init__(self, session_factory, max_texts: int = 40, max_images: int = 200):
        self.session_factory = session_factory
        self.max_texts = max_texts
        self.max_images = max_images

    @staticmethod
    def get_collection(session, owner, kind):
        collection = session.get(Collection, (owner, kind))
        if collection is None:
            collection = Collection(
                owner_id=owner,
                kind=kind,
                revision=0,
                indexed_revision=-1,
                fingerprint="",
                indexed_at="",
            )
            session.add(collection)
            session.flush()
        return collection

    @staticmethod
    def require_revision(collection, revision):
        if collection.revision != revision:
            raise AppError("revision_conflict", "Thư viện đã thay đổi. Tải lại rồi thử lại.", 409)

    def workspace(self, owner):
        with write_transaction(self.session_factory) as session:
            collections = [
                collection_state(self.get_collection(session, owner, kind))
                for kind in ("text", "image")
            ]
            assets = session.scalars(
                select(Asset)
                .where(Asset.owner_id == owner)
                .order_by(Asset.created_at.desc(), Asset.id)
            ).all()
            public_items = [public_asset(item) for item in assets]
            all_tags = sorted({tag for item in public_items for tag in item["tags"]}, key=str.lower)
            all_categories = sorted(
                {item["category"] for item in public_items if item.get("category")},
                key=str.lower,
            )
            present_colors = {
                cname
                for item in public_items
                if item.get("visual_meta")
                for cname in (item["visual_meta"].get("color_names") or [])
            }
            available_colors = [
                {"name": name, "hex": hx}
                for name, hx in COLOR_FAMILIES
                if name in present_colors
            ]
            feedback_count = len(
                session.scalars(
                    select(VisualFeedback.id).where(VisualFeedback.owner_id == owner)
                ).all()
            )
            return {
                "collections": collections,
                "assets": public_items,
                "tags": all_tags,
                "categories": all_categories,
                "colors": available_colors,
                "feedback_count": feedback_count,
                "limits": {"text": self.max_texts, "image": self.max_images},
            }

    def add(
        self,
        owner,
        kind,
        title,
        body="",
        image=None,
        tags=None,
        category="",
        visual_meta=None,
    ):
        cleaned_tags = clean_tags(tags)
        clean_cat = re.sub(r"\s+", " ", (category or "")).strip().lower()[:48]
        meta_json = json.dumps(visual_meta or {}, ensure_ascii=False)
        source = image if image is not None else (title + "\n" + body).encode()
        digest = hashlib.sha256(source).hexdigest()
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(Asset).where(
                    Asset.owner_id == owner, Asset.kind == kind, Asset.source_hash == digest
                )
            )
            if duplicate:
                # Nếu ảnh trùng từ seed cũ chưa có visual_meta/category, bổ sung nhẹ mà không tăng revision.
                if kind == "image" and visual_meta and not parse_visual_meta(duplicate.visual_meta_json):
                    duplicate.visual_meta_json = meta_json
                    if clean_cat and not duplicate.category:
                        duplicate.category = clean_cat
                    if cleaned_tags and not parse_tags(duplicate.tags_json):
                        duplicate.tags_json = json.dumps(cleaned_tags, ensure_ascii=False)
                return {"asset": public_asset(duplicate), "duplicate": True}
            count = len(
                session.scalars(
                    select(Asset.id).where(Asset.owner_id == owner, Asset.kind == kind)
                ).all()
            )
            limit = self.max_texts if kind == "text" else self.max_images
            if count >= limit:
                raise AppError(
                    "collection_full",
                    f"Thư viện nhận tối đa {self.max_texts} văn bản và {self.max_images} ảnh.",
                    409,
                )
            item = Asset(
                id=uuid.uuid4().hex,
                owner_id=owner,
                kind=kind,
                title=title,
                body=body,
                tags_json=json.dumps(cleaned_tags, ensure_ascii=False),
                category=clean_cat,
                visual_meta_json=meta_json,
                image=image,
                source_hash=digest,
                created_at=utc_now(),
            )
            session.add(item)
            col = self.get_collection(session, owner, kind)
            col.revision += 1
            return {
                "asset": public_asset(item),
                "duplicate": False,
                "revision": col.revision,
            }

    def get(self, owner, asset_id):
        with self.session_factory() as session:
            item = session.scalar(
                select(Asset).where(Asset.owner_id == owner, Asset.id == asset_id)
            )
            if item is None:
                raise AppError("not_found", "Không tìm thấy tài nguyên trong phiên này.", 404)
            return {
                **public_asset(item),
                "image": item.image,
                "visual_meta_full": parse_visual_meta(item.visual_meta_json),
            }

    def remove(self, owner, asset_id, revision, keep_indexed=False):
        with write_transaction(self.session_factory) as session:
            item = session.scalar(
                select(Asset).where(Asset.owner_id == owner, Asset.id == asset_id)
            )
            if item is None:
                raise AppError("not_found", "Không tìm thấy tài nguyên trong phiên này.", 404)
            collection = self.get_collection(session, owner, item.kind)
            self.require_revision(collection, revision)
            was_synced = collection.indexed_revision == collection.revision
            session.delete(item)
            collection.revision += 1
            if keep_indexed and was_synced:
                collection.indexed_revision = collection.revision
                collection.indexed_at = utc_now()

    def upsert_asset_vectors(self, owner, kind, asset_id, expected_revision, fingerprint, vectors):
        """Incremental indexing: chỉ ghi vector của 1 tài nguyên mới (hỗ trợ multi-region cho ảnh)."""
        with write_transaction(self.session_factory) as session:
            collection = self.get_collection(session, owner, kind)
            asset = session.scalar(
                select(Asset).where(Asset.owner_id == owner, Asset.id == asset_id)
            )
            if asset is None:
                return False
            session.execute(delete(Embedding).where(Embedding.asset_id == asset_id))
            dimension = 384 if kind == "text" else 512
            for entry in vectors:
                region_str = (
                    json.dumps(entry["region"], ensure_ascii=False) if entry.get("region") else ""
                )
                session.add(
                    Embedding(
                        asset_id=asset_id,
                        snippet=entry.get("snippet", ""),
                        region_json=region_str,
                        vector=normalize(entry["vector"], dimension).astype("<f4").tobytes(),
                    )
                )
            total_assets = len(
                session.scalars(
                    select(Asset.id).where(Asset.owner_id == owner, Asset.kind == kind)
                ).all()
            )
            can_advance = collection.revision == expected_revision and (
                (
                    collection.indexed_revision == expected_revision - 1
                    and (not collection.fingerprint or collection.fingerprint == fingerprint)
                )
                or total_assets == 1
            )
            if can_advance:
                collection.indexed_revision = collection.revision
                collection.fingerprint = fingerprint
                collection.indexed_at = utc_now()
            return can_advance

    def snapshot(self, owner, kind):
        # Transaction ngắn tạo snapshot nhất quán; inference thực hiện sau khi đóng session.
        with write_transaction(self.session_factory) as session:
            state = collection_state(self.get_collection(session, owner, kind))
            items = session.scalars(
                select(Asset).where(Asset.owner_id == owner, Asset.kind == kind).order_by(Asset.id)
            ).all()
            entries = session.execute(
                select(Embedding, Asset)
                .join(Asset)
                .where(Asset.owner_id == owner, Asset.kind == kind)
            ).all()
            return (
                state,
                [
                    {
                        **public_asset(item),
                        "image": item.image,
                        "visual_meta_full": parse_visual_meta(item.visual_meta_json),
                    }
                    for item in items
                ],
                [
                    {
                        "asset_id": asset.id,
                        "title": asset.title,
                        "body": asset.body,
                        "tags": parse_tags(asset.tags_json),
                        "category": asset.category or "",
                        "visual_meta": parse_visual_meta(asset.visual_meta_json),
                        "kind": asset.kind,
                        "snippet": vector.snippet,
                        "region": parse_region(vector.region_json),
                        "vector": np.frombuffer(vector.vector, dtype="<f4").copy(),
                    }
                    for vector, asset in entries
                ],
            )

    def replace_index(self, owner, kind, revision, fingerprint, vectors):
        with write_transaction(self.session_factory) as session:
            collection = self.get_collection(session, owner, kind)
            self.require_revision(collection, revision)
            ids = set(
                session.scalars(
                    select(Asset.id).where(Asset.owner_id == owner, Asset.kind == kind)
                ).all()
            )
            if {entry["asset_id"] for entry in vectors} != ids:
                raise AppError("index_incomplete", "Chỉ mục chưa bao phủ đủ tài nguyên.", 503)
            if ids:
                session.execute(delete(Embedding).where(Embedding.asset_id.in_(ids)))
            dimension = 384 if kind == "text" else 512
            for entry in vectors:
                region_str = (
                    json.dumps(entry["region"], ensure_ascii=False) if entry.get("region") else ""
                )
                session.add(
                    Embedding(
                        asset_id=entry["asset_id"],
                        snippet=entry.get("snippet", ""),
                        region_json=region_str,
                        vector=normalize(entry["vector"], dimension).astype("<f4").tobytes(),
                    )
                )
            collection.indexed_revision = revision
            collection.fingerprint = fingerprint
            collection.indexed_at = utc_now()

    def confirm_snapshot(self, owner, kind, revision, fingerprint):
        state, _, _ = self.snapshot(owner, kind)
        if (
            state["revision"] != revision
            or state["indexed_revision"] != revision
            or state["fingerprint"] != fingerprint
        ):
            raise AppError("revision_conflict", "Thư viện hoặc chỉ mục đã thay đổi. Tìm lại.", 409)

    def record_feedback(self, owner, query_signature: str, asset_id: str, verdict: str) -> dict:
        with write_transaction(self.session_factory) as session:
            exists = session.scalar(
                select(Asset.id).where(Asset.owner_id == owner, Asset.id == asset_id)
            )
            if not exists:
                raise AppError("not_found", "Không tìm thấy ảnh để ghi nhận phản hồi.", 404)
            # Cập nhật lại nếu đã có feedback cùng chữ ký truy vấn + asset_id.
            session.execute(
                delete(VisualFeedback).where(
                    VisualFeedback.owner_id == owner,
                    VisualFeedback.query_signature == query_signature,
                    VisualFeedback.asset_id == asset_id,
                )
            )
            row = VisualFeedback(
                owner_id=owner,
                query_signature=query_signature[:128],
                asset_id=asset_id,
                verdict=verdict,
                created_at=utc_now(),
            )
            session.add(row)
            session.flush()
            return {
                "asset_id": asset_id,
                "query_signature": query_signature[:128],
                "verdict": verdict,
                "created_at": row.created_at,
            }

    def feedback_map(self, owner, query_signature: str) -> dict[str, str]:
        if not query_signature:
            return {}
        with self.session_factory() as session:
            rows = session.scalars(
                select(VisualFeedback).where(
                    VisualFeedback.owner_id == owner,
                    VisualFeedback.query_signature == query_signature[:128],
                )
            ).all()
            return {row.asset_id: row.verdict for row in rows}
