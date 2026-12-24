"""REST API cho Mây Vision: workspace, upload video, luật ROI/vạch đếm, phân tích nền, media/snapshot và xuất báo cáo."""

from pathlib import Path

from fastapi import APIRouter, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse

from video_analytics.domain.errors import AppError
from video_analytics.domain.schemas import StartJobInput, VideoProfileUpdate, ZoneRuleCreate

router = APIRouter(prefix="/api")


@router.get("/health/ready")
def health_ready(request: Request):
    request.app.state.store.check_ready()
    return {"status": "ready", "database": "connected", "scope": "local_workspace"}


@router.get("/provider")
def get_provider(request: Request):
    return request.app.state.service.provider_status()


@router.get("/workspace")
def get_workspace(request: Request):
    return request.app.state.service.workspace()


@router.post("/workspace/reset")
def reset_workspace(request: Request):
    return request.app.state.service.reset_workspace()


@router.post("/videos/upload", status_code=201)
async def upload_video(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    analytics_profile: str = Form(default=""),
):
    content = await file.read()
    video = request.app.state.service.save_uploaded_video(
        filename=file.filename or "upload.mp4",
        content=content,
        title=title,
        analytics_profile=analytics_profile,
    )
    return {"video": video, "workspace": request.app.state.service.workspace()}


@router.get("/videos/{video_id}")
def get_video(video_id: str, request: Request):
    return request.app.state.store.get_video(video_id)


@router.patch("/videos/{video_id}/profile")
def update_video_profile(video_id: str, payload: VideoProfileUpdate, request: Request):
    return request.app.state.service.update_video_profile(video_id, payload.analytics_profile)


@router.delete("/videos/{video_id}")
def delete_video(video_id: str, request: Request):
    return request.app.state.service.delete_video(video_id)


@router.delete("/videos")
def delete_all_videos(request: Request):
    return request.app.state.service.delete_all_videos()


@router.get("/videos/{video_id}/poster")
def get_video_poster(video_id: str, request: Request):
    video = request.app.state.store.get_video(video_id)
    path = Path(video["poster_path"])
    if not path.is_file():
        raise AppError("poster_missing", "Chưa có ảnh đại diện video.", 404)
    return FileResponse(path, media_type="image/jpeg")


@router.get("/videos/{video_id}/media")
def get_video_media(video_id: str, request: Request):
    video = request.app.state.store.get_video(video_id)
    path = Path(video["source_path"])
    if not path.is_file():
        raise AppError("media_missing", "Không tìm thấy file video nguồn.", 404)
    return FileResponse(path, media_type="video/mp4")


@router.post("/videos/{video_id}/rules", status_code=201)
def create_rule(video_id: str, payload: ZoneRuleCreate, request: Request):
    rule = request.app.state.store.add_rule(video_id, payload.model_dump())
    return {
        "rule": rule,
        "video": request.app.state.store.get_video(video_id),
        "workspace": request.app.state.service.workspace(),
    }


@router.delete("/videos/{video_id}/rules/{rule_id}")
def delete_rule(video_id: str, rule_id: str, request: Request):
    request.app.state.store.delete_rule(video_id, rule_id)
    return {
        "video": request.app.state.store.get_video(video_id),
        "workspace": request.app.state.service.workspace(),
    }


@router.post("/jobs", status_code=202)
async def start_analysis_job(payload: StartJobInput, request: Request):
    job = request.app.state.service.start_job(
        video_id=payload.video_id,
        engine=payload.engine,
        target_fps=payload.target_fps,
        confidence_threshold=payload.confidence_threshold,
        use_ai_summary=payload.use_ai_summary,
        focus_crop=payload.focus_crop,
    )
    return {"job": job, "workspace": request.app.state.service.workspace()}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, request: Request):
    return request.app.state.store.get_job(job_id)


@router.delete("/jobs/{job_id}")
def delete_job(job_id: str, request: Request):
    return request.app.state.service.delete_job(job_id)


@router.delete("/jobs")
def delete_all_jobs(request: Request):
    return request.app.state.service.delete_all_jobs()


@router.get("/jobs/{job_id}/media")
def get_job_media(job_id: str, request: Request):
    job = request.app.state.store.get_job(job_id)
    path = Path(job["annotated_video_path"])
    if not job["annotated_video_path"] or not path.is_file():
        raise AppError("annotated_missing", "Video đã gắn khung AI chưa sẵn sàng.", 404)
    return FileResponse(path, media_type="video/mp4")


@router.get("/jobs/{job_id}/export")
def export_job(
    job_id: str,
    request: Request,
    export_format: str = Query(default="markdown", alias="format"),
):
    service = request.app.state.service
    if export_format == "csv":
        content = service.export_csv(job_id)
        return PlainTextResponse(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{job_id}-events.csv"'},
        )
    if export_format == "json":
        return request.app.state.store.get_job(job_id)
    md = service.export_markdown(job_id)
    return PlainTextResponse(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{job_id}-report.md"'},
    )


@router.get("/events/{event_id}/snapshot")
def get_event_snapshot(event_id: str, request: Request):
    ev = request.app.state.store.get_event(event_id)
    path = Path(ev["snapshot_path"])
    if not ev["snapshot_path"] or not path.is_file():
        raise AppError("snapshot_missing", "Không tìm thấy ảnh bằng chứng sự kiện.", 404)
    return FileResponse(path, media_type="image/jpeg")
