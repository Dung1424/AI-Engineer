"""Mọi truy vấn tài nguyên đều bị giới hạn bởi owner của phiên hiện tại."""

import hashlib
import uuid
from datetime import datetime, timezone

import numpy as np
from sqlalchemy import delete, select

from semantic_search.database import write_transaction
from semantic_search.domain.errors import AppError
from semantic_search.domain.ranking import normalize
from semantic_search.repositories.models import Asset, Collection, Embedding


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def public_asset(asset):
    return {key: getattr(asset, key) for key in ("id", "kind", "title", "body", "created_at")}


def collection_state(collection):
    return {
        key: getattr(collection, key)
        for key in ("kind", "revision", "indexed_revision", "fingerprint", "indexed_at")
    }


class CatalogRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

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
            return {"collections": collections, "assets": [public_asset(item) for item in assets]}

    def add(self, owner, kind, title, body="", image=None):
        source = image if image is not None else (title + "\n" + body).encode()
        digest = hashlib.sha256(source).hexdigest()
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(Asset).where(
                    Asset.owner_id == owner, Asset.kind == kind, Asset.source_hash == digest
                )
            )
            if duplicate:
                return {"asset": public_asset(duplicate), "duplicate": True}
            count = len(
                session.scalars(
                    select(Asset.id).where(Asset.owner_id == owner, Asset.kind == kind)
                ).all()
            )
            if count >= (40 if kind == "text" else 24):
                raise AppError("collection_full", "Thư viện nhận tối đa 40 văn bản và 24 ảnh.", 409)
            item = Asset(
                id=uuid.uuid4().hex,
                owner_id=owner,
                kind=kind,
                title=title,
                body=body,
                image=image,
                source_hash=digest,
                created_at=utc_now(),
            )
            session.add(item)
            self.get_collection(session, owner, kind).revision += 1
            return {"asset": public_asset(item), "duplicate": False}

    def get(self, owner, asset_id):
        with self.session_factory() as session:
            item = session.scalar(
                select(Asset).where(Asset.owner_id == owner, Asset.id == asset_id)
            )
            if item is None:
                raise AppError("not_found", "Không tìm thấy tài nguyên trong phiên này.", 404)
            return {**public_asset(item), "image": item.image}

    def remove(self, owner, asset_id, revision):
        with write_transaction(self.session_factory) as session:
            item = session.scalar(
                select(Asset).where(Asset.owner_id == owner, Asset.id == asset_id)
            )
            if item is None:
                raise AppError("not_found", "Không tìm thấy tài nguyên trong phiên này.", 404)
            collection = self.get_collection(session, owner, item.kind)
            self.require_revision(collection, revision)
            session.delete(item)
            collection.revision += 1

    def snapshot(self, owner, kind):
        # Transaction ngắn tạo một snapshot nhất quán; inference thực hiện sau khi đóng session.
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
                [{**public_asset(item), "image": item.image} for item in items],
                [
                    {
                        "asset_id": asset.id,
                        "title": asset.title,
                        "kind": asset.kind,
                        "snippet": vector.snippet,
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
            session.execute(delete(Embedding).where(Embedding.asset_id.in_(ids)))
            dimension = 384 if kind == "text" else 512
            for entry in vectors:
                session.add(
                    Embedding(
                        asset_id=entry["asset_id"],
                        snippet=entry["snippet"],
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
