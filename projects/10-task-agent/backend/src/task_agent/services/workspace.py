from task_agent.domain.errors import AppError
from task_agent.domain.schemas import ENGINE


class WorkspaceService:
    def __init__(self, store, manager, settings):
        self.store, self.manager, self.settings = store, manager, settings

    def provider(self):
        ready = self.settings.cloudflare_ready
        return {
            "provider": "cloudflare" if ready else "demo",
            "model": self.settings.cloudflare_model if ready else "",
            "available": ready,
            "engine": ENGINE,
            "tools_count": 8,
            "message": (
                f"Cloudflare Workers AI ({self.settings.cloudflare_model}) sẵn sàng chạy Tool-Calling thật."
                if ready
                else "Chưa cấu hình Cloudflare AI; có thể dùng chế độ Luồng mẫu offline."
            ),
        }

    def create_ticket(self, owner, data):
        return {"ticket": self.store.create_ticket(owner, data)}

    def reset(self, owner):
        return self.store.reset_workspace(owner)

    def start(self, owner, data):
        if data.mode == "cloudflare" and not self.settings.cloudflare_ready:
            raise AppError(
                "model_not_configured",
                "Chưa cấu hình AGENT_CLOUDFLARE_ACCOUNT_ID / TOKEN; chọn Luồng mẫu offline hoặc cấu hình .env.",
                409,
            )
        provider = (
            {
                "provider": "cloudflare",
                "model": self.settings.cloudflare_model,
                "label": f"Cloudflare AI · {self.settings.cloudflare_model.split('/')[-1]}",
            }
            if data.mode == "cloudflare"
            else {
                "provider": "demo",
                "model": "",
                "label": "Luồng mẫu xác định (offline)",
            }
        )
        run_id, duplicate = self.store.reserve(owner, data, provider)
        if not duplicate:
            self.manager.submit(run_id)
        return {"run_id": run_id, "duplicate": duplicate}

    def decide(self, owner, run_id, data):
        duplicate = self.store.decide(owner, run_id, data)
        if not duplicate:
            self.manager.submit(run_id)
        return {"run_id": run_id, "duplicate": duplicate}

    def retry(self, owner, run_id):
        self.store.retry(owner, run_id)
        self.manager.submit(run_id)
        return {"run_id": run_id}
