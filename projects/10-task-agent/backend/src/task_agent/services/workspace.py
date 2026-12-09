import httpx

from task_agent.domain.errors import AppError


class WorkspaceService:
    def __init__(self, store, manager, settings):
        self.store, self.manager, self.settings = store, manager, settings

    def provider(self):
        model = self.settings.ollama_model
        status = {
            "model": model,
            "base_url": self.settings.ollama_base_url,
            "available": False,
            "message": "Chưa cấu hình model. Workflow mẫu vẫn chạy, không dùng LLM.",
        }
        if not model:
            return status
        try:
            with httpx.Client(timeout=2, trust_env=False, follow_redirects=False) as client:
                response = client.get(self.settings.ollama_base_url + "/api/tags")
                response.raise_for_status()
                models = response.json().get("models", [])
                found = next((item for item in models if item.get("name") == model), None)
                if found:
                    status.update(
                        available=True,
                        digest=found.get("digest", ""),
                        message="Model đã có trong Ollama; cần chạy tác vụ để kiểm tool calling thực tế.",
                    )
                else:
                    status["message"] = (
                        "Ollama đang chạy nhưng chưa thấy đúng model/tag đã cấu hình."
                    )
        except (httpx.HTTPError, ValueError, TypeError):
            status["message"] = "Chưa kết nối được Ollama. Không tự thay thế bằng workflow mẫu."
        return status

    def start(self, owner, data):
        if data.mode == "ollama" and not self.settings.ollama_model:
            raise AppError(
                "model_not_configured",
                "Cần đặt AGENT_OLLAMA_MODEL và chạy Ollama trước khi dùng agent model.",
                409,
            )
        provider = (
            {
                "model": self.settings.ollama_model,
                "base_url": self.settings.ollama_base_url,
                "label": "Ollama · model tự chọn tool",
            }
            if data.mode == "ollama"
            else {"model": "", "label": "Workflow mẫu · không dùng LLM"}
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
