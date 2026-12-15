"""Publish snapshot theo revision, không giữ transaction trong lúc tính embedding."""

import json
import uuid

import numpy as np
from sqlalchemy import delete, select

from document_rag.database import write_transaction
from document_rag.domain.entities import QuerySnapshot
from document_rag.domain.errors import ConflictError, NotFoundError
from document_rag.repositories.library import chunk_data, timestamp
from document_rag.repositories.models import Chunk, Document, IndexSnapshot, Workspace


class IndexRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def previous_vectors(self, owner_id, previous_id):
        """Đọc các vector của snapshot gần nhất để tái dùng khi lập chỉ mục tăng dần."""
        if not previous_id:
            return None
        with self.session_factory() as session:
            index = session.scalar(
                select(IndexSnapshot).where(
                    IndexSnapshot.id == previous_id,
                    IndexSnapshot.owner_id == owner_id,
                )
            )
            if index is None:
                return None
            try:
                chunk_ids = json.loads(index.chunk_ids_json)
                recipe = json.loads(index.recipe_json)
            except (TypeError, ValueError):
                return None
            if (
                not isinstance(chunk_ids, list)
                or not isinstance(recipe, dict)
                or len(chunk_ids) != index.row_count
                or len(set(chunk_ids)) != len(chunk_ids)
                or index.dimension < 1
                or len(index.vector_bytes) != index.row_count * index.dimension * 4
            ):
                return None
            matrix = (
                np.frombuffer(index.vector_bytes, dtype="<f4")
                .reshape(index.row_count, index.dimension)
                .copy()
            )
            if not np.isfinite(matrix).all():
                return None
            return recipe, {chunk_id: matrix[pos] for pos, chunk_id in enumerate(chunk_ids)}

    def publish(self, owner_id, revision, previous_id, chunks, encoded):
        matrix = np.asarray(encoded.matrix, dtype="<f4")
        if (
            matrix.ndim != 2
            or matrix.shape[0] != len(chunks)
            or not 1 <= matrix.shape[1] <= 4096
            or not np.isfinite(matrix).all()
        ):
            raise ValueError("Vector matrix không đúng giao ước.")
        with write_transaction(self.session_factory) as session:
            workspace = session.get(Workspace, owner_id)
            if workspace.corpus_revision != revision or workspace.active_index_id != previous_id:
                raise ConflictError(
                    "corpus_changed",
                    "Kho hoặc chỉ mục đã thay đổi trong lúc xây. Hãy thử lập chỉ mục lại.",
                )
            index = IndexSnapshot(
                id=uuid.uuid4().hex,
                owner_id=owner_id,
                corpus_revision=revision,
                backend=encoded.recipe["backend"],
                recipe_json=json.dumps(encoded.recipe, allow_nan=False),
                chunk_ids_json=json.dumps([chunk["id"] for chunk in chunks]),
                vector_bytes=matrix.tobytes(),
                row_count=matrix.shape[0],
                dimension=matrix.shape[1],
                created_at=timestamp(),
            )
            session.add(index)
            session.flush()
            workspace.active_index_id = index.id
            session.execute(
                delete(IndexSnapshot).where(
                    IndexSnapshot.owner_id == owner_id, IndexSnapshot.id != index.id
                )
            )
            return {
                "id": index.id,
                "backend": index.backend,
                "corpus_revision": revision,
                "chunk_count": index.row_count,
                "dimension": index.dimension,
                "created_at": index.created_at,
                "state": "ready",
            }

    def query_snapshot(self, owner_id, document_ids):
        with self.session_factory() as session:
            workspace = session.get(Workspace, owner_id)
            if workspace.active_index_id is None:
                raise ConflictError(
                    "index_missing", "Chưa có chỉ mục. Thêm tài liệu rồi chọn Lập chỉ mục."
                )
            index = session.scalar(
                select(IndexSnapshot).where(
                    IndexSnapshot.id == workspace.active_index_id,
                    IndexSnapshot.owner_id == owner_id,
                )
            )
            if index is None or index.corpus_revision != workspace.corpus_revision:
                raise ConflictError(
                    "index_stale", "Tài liệu đã thay đổi. Cập nhật chỉ mục trước khi hỏi."
                )
            rows = session.execute(
                select(Chunk, Document)
                .join(Document)
                .where(Document.owner_id == owner_id, Document.is_active == 1)
            )
            known = {chunk.id: chunk_data(chunk, document) for chunk, document in rows}
            requested = set(document_ids)
            if not requested.issubset({chunk["document_id"] for chunk in known.values()}):
                raise NotFoundError()
            chunk_ids = json.loads(index.chunk_ids_json)
            recipe = json.loads(index.recipe_json)
            if (
                len(chunk_ids) != index.row_count
                or len(set(chunk_ids)) != len(chunk_ids)
                or any(key not in known for key in chunk_ids)
            ):
                raise ConflictError(
                    "invalid_index",
                    "Chunk trong chỉ mục không còn khớp dữ liệu. Hãy lập lại chỉ mục.",
                )
            if len(index.vector_bytes) != index.row_count * index.dimension * 4:
                raise ConflictError(
                    "invalid_index", "Kích thước vector không hợp lệ. Hãy lập lại chỉ mục."
                )
            matrix = (
                np.frombuffer(index.vector_bytes, dtype="<f4")
                .reshape(index.row_count, index.dimension)
                .copy()
            )
            if not np.isfinite(matrix).all():
                raise ConflictError("invalid_index", "Vector không hữu hạn. Hãy lập lại chỉ mục.")
            selection = [
                position
                for position, key in enumerate(chunk_ids)
                if not requested or known[key]["document_id"] in requested
            ]
            return QuerySnapshot(
                index.id,
                index.corpus_revision,
                recipe,
                matrix[selection],
                [known[chunk_ids[position]] for position in selection],
            )
