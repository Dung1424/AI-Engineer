"""Trình điều phối Job chạy nền (1 worker nối tiếp) giúp phân tích video dài không làm treo API."""

import asyncio
from typing import Dict

from video_analytics.providers.narrator import ShiftNarrator
from video_analytics.repositories.store import Store
from video_analytics.services.pipeline import VideoAnalysisPipeline


class JobManager:
    def __init__(self, store: Store, pipeline: VideoAnalysisPipeline, narrator: ShiftNarrator):
        self.store = store
        self.pipeline = pipeline
        self.narrator = narrator
        self._tasks: Dict[str, asyncio.Task] = {}

    def submit(
        self,
        job_id: str,
        video_id: str,
        engine: str,
        target_fps: float,
        confidence_threshold: float,
        use_ai_summary: bool,
        focus_crop: bool = True,
    ) -> asyncio.Task:
        task = asyncio.create_task(
            self._run_job(
                job_id=job_id,
                video_id=video_id,
                engine=engine,
                target_fps=target_fps,
                confidence_threshold=confidence_threshold,
                use_ai_summary=use_ai_summary,
                focus_crop=focus_crop,
            )
        )
        self._tasks[job_id] = task
        task.add_done_callback(lambda _t: self._tasks.pop(job_id, None))
        return task

    async def _run_job(
        self,
        job_id: str,
        video_id: str,
        engine: str,
        target_fps: float,
        confidence_threshold: float,
        use_ai_summary: bool,
        focus_crop: bool = True,
    ) -> None:
        try:
            video = self.store.get_video(video_id)
            self.store.update_job_progress(
                job_id, status="running", progress_pct=4, frames_processed=0, total_frames_sampled=1
            )

            def _progress(pct: int, done: int, total: int, engine_used: str):
                self.store.update_job_progress(
                    job_id,
                    status="running",
                    progress_pct=pct,
                    frames_processed=done,
                    total_frames_sampled=total,
                    engine_used=engine_used,
                )

            result = await asyncio.to_thread(
                self.pipeline.run,
                job_id,
                video,
                engine,
                target_fps,
                confidence_threshold,
                _progress,
                focus_crop,
            )

            summary_text, summary_source = await self.narrator.summarize(
                video=video,
                metrics=result["metrics"],
                events=result["events"],
                engine_used=result["engine_used"],
                use_ai=use_ai_summary,
            )

            self.store.complete_job(
                job_id=job_id,
                video_id=video_id,
                engine_used=result["engine_used"],
                annotated_video_path=result["annotated_video_path"],
                metrics=result["metrics"],
                timeline=result["timeline"],
                events=result["events"],
                tracks=result["tracks"],
                summary_text=summary_text,
                summary_source=summary_source,
            )
        except asyncio.CancelledError:
            self.store.fail_job(job_id, "Tác vụ phân tích đã bị hủy.")
        except Exception as exc:
            self.store.fail_job(job_id, f"Lỗi phân tích video: {exc}")

    def cancel_job(self, job_id: str) -> None:
        task = self._tasks.pop(job_id, None)
        if task is not None and not task.done():
            task.cancel()

    def cancel_all(self) -> None:
        for task in list(self._tasks.values()):
            if not task.done():
                task.cancel()
        self._tasks.clear()

    async def shutdown(self) -> None:
        for task in list(self._tasks.values()):
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks.values(), return_exceptions=True)
        self._tasks.clear()
