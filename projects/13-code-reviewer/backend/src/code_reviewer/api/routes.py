"""Các endpoint REST API cho Mây Guard AI Code Reviewer."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from starlette.datastructures import UploadFile as StarletteUploadFile

from code_reviewer.domain.models import RepoPreviewRequest, ReviewRequest
from code_reviewer.domain.repo_loader import preview_directory_folders
from code_reviewer.services.reviewer import CodeReviewerService


class BundleFileItem(BaseModel):
    path: str
    content: str


class BundleUploadRequest(BaseModel):
    title: str = "Quét Repo tải lên"
    scope_profile: str = "production_code"
    include_dirs: list[str] = Field(default_factory=list)
    use_ai: bool = True
    files: list[BundleFileItem] = Field(default_factory=list)


def build_router(service: CodeReviewerService) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/health/ready")
    def health_ready():
        return {
            "status": "ok",
            "service": "may-guard-code-reviewer",
            "cloudflare_ai_ready": service.settings.has_cloudflare_ai,
            "model": service.settings.cf_code_model,
            "overview_model": service.settings.cf_overview_model,
        }

    @router.get("/samples")
    def list_samples():
        return {"samples": [s.model_dump() for s in service.list_samples()]}

    @router.get("/reviews")
    def list_reviews():
        return {"reviews": service.store.list_recent(limit=40)}

    @router.post("/reviews")
    def create_review(req: ReviewRequest):
        try:
            report = service.run_review(req, persist=True)
            return report.model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/repo/preview")
    def preview_repo_folders(req: RepoPreviewRequest):
        try:
            folders = preview_directory_folders(Path(req.repo_path))
            return {"folders": folders}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/reviews/upload")
    async def upload_and_review(request: Request):
        """Nhận upload .zip hoặc hàng nghìn tệp thư mục (gỡ giới hạn mặc định 1.000 file của Starlette)."""
        form = await request.form(
            max_files=10_000,
            max_fields=10_000,
            max_part_size=100 * 1024 * 1024,
        )
        title = str(form.get("title") or "Quét Repo tải lên")
        scope_profile = str(form.get("scope_profile") or "production_code")
        include_dirs_raw = str(form.get("include_dirs") or "")
        use_ai = str(form.get("use_ai") or "true").lower() not in {"false", "0", "no"}

        entries: list[tuple[str, bytes]] = []
        for item in form.getlist("files"):
            if isinstance(item, StarletteUploadFile):
                name = item.filename or "file.py"
                raw = await item.read()
                entries.append((name, raw))

        parsed_dirs = [d.strip() for d in include_dirs_raw.split(",") if d.strip()]
        try:
            report = service.run_upload_review(
                entries=entries,
                title=title,
                scope_profile=scope_profile,
                include_dirs=parsed_dirs or None,
                use_ai=use_ai,
                persist=True,
            )
            return report.model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/reviews/upload-bundle")
    def upload_bundle_and_review(req: BundleUploadRequest):
        """Nhận trọn gói mã nguồn JSON từ trình duyệt — vượt hoàn toàn giới hạn multipart khi quét >1.000 file."""
        entries = [(f.path, f.content.encode("utf-8")) for f in req.files]
        try:
            report = service.run_upload_review(
                entries=entries,
                title=req.title,
                scope_profile=req.scope_profile,
                include_dirs=req.include_dirs or None,
                use_ai=req.use_ai,
                persist=True,
            )
            return report.model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/reviews/{review_id}")
    def get_review(review_id: str):
        report = service.store.get(review_id)
        if not report:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo review.")
        return report.model_dump()

    @router.get("/reviews/{review_id}/markdown", response_class=PlainTextResponse)
    def export_markdown(review_id: str):
        report = service.store.get(review_id)
        if not report:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo review.")
        return report.markdown_comment

    @router.delete("/reviews/{review_id}")
    def delete_review(review_id: str):
        deleted = service.store.delete(review_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo để xóa.")
        return {"deleted": True, "id": review_id}

    @router.delete("/reviews")
    def clear_reviews():
        count = service.store.clear_all()
        return {"cleared": count}

    @router.post("/benchmark/run")
    def run_benchmark(use_ai: bool = Query(default=False)):
        summary = service.run_golden_benchmark(use_ai=use_ai)
        return summary.model_dump()

    return router
