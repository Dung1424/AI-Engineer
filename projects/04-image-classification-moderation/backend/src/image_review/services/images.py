import hashlib
import re

from image_review.config import BACKEND_ROOT
from image_review.domain.errors import AppError
from image_review.services.analysis import MAX_UPLOAD

SAMPLES = {
    "flower": {
        "filename": "flower.jpg",
        "title": "Cận cảnh một bông hoa",
        "description": "Thử phân loại ảnh tự nhiên, quan sát top 5 nhãn.",
    },
    "architecture": {
        "filename": "architecture.jpg",
        "title": "Một góc kiến trúc",
        "description": "Quan sát model phân biệt các loại công trình.",
    },
    "dark": {
        "filename": "dark-flower.jpg",
        "title": "Khi ảnh thiếu sáng",
        "description": "Bản giảm sáng để thử tín hiệu chất lượng.",
    },
    "blurred": {
        "filename": "blurred-flower.jpg",
        "title": "Khi ảnh ít chi tiết",
        "description": "Bản làm mờ để thử cảnh báo và độ chắc của nhãn.",
    },
}


class ImageService:
    def __init__(self, repository, analyzer):
        self.repository, self.analyzer = repository, analyzer

    def upload(self, owner, filename, data):
        if not data or len(data) > MAX_UPLOAD:
            raise AppError("file_size", "Ảnh cần có nội dung, tối đa 5 MiB.", 413)
        name = re.sub(
            r"[\x00-\x1f\x7f]", "", (filename or "image").replace("\\", "/").split("/")[-1]
        )[:180]
        fingerprint = hashlib.sha256(data).hexdigest()
        duplicate = self.repository.find_duplicate(owner, fingerprint)
        if duplicate:
            return duplicate, False
        canonical, analysis = self.analyzer.run(data)
        return self.repository.create(owner, fingerprint, name or "image", canonical, analysis)

    def sample_path(self, sample_id):
        if sample_id not in SAMPLES:
            raise AppError("sample_not_found", "Không có ảnh mẫu này.", 404)
        return BACKEND_ROOT / "data/samples" / SAMPLES[sample_id]["filename"]

    def sample(self, owner, sample_id):
        path = self.sample_path(sample_id)
        return self.upload(owner, path.name, path.read_bytes())

    def review(self, owner, image_id, request):
        if not request.inspected:
            raise AppError(
                "inspection_required",
                "Cần xác nhận đã xem ảnh và các tín hiệu trước khi lưu quyết định.",
                422,
            )
        if len(request.reason.strip()) < 5:
            raise AppError("reason_required", "Lý do cần ít nhất 5 ký tự có nội dung.", 422)
        return self.repository.review(owner, image_id, request)

    def reanalyze(self, owner, image_id, revision):
        before = self.repository.get(owner, image_id)
        if before.revision != revision:
            raise AppError(
                "revision_conflict", "Ảnh đã có bản mới. Tải lại trước khi phân tích.", 409
            )
        canonical = self.repository.content(owner, image_id)
        _, analysis = self.analyzer.run(canonical, canonical=True)
        # Người khác có thể đã duyệt hoặc xóa lúc inference đang chạy.
        return self.repository.replace_analysis(owner, image_id, revision, analysis)

    def export(self, owner, image_id):
        image = self.repository.get(owner, image_id)
        return {
            "schema_version": 1,
            "image": image.model_dump(),
            "note": "Quyết định thủ công trong phiên local, chưa phải chứng nhận ảnh an toàn hoặc đúng bản quyền.",
        }
