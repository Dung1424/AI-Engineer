"""Thông tin cấu hình công khai và readiness; không gọi inference Cloudflare."""

from sqlalchemy import text


class SystemService:
    def __init__(self, settings, engine, clients, policies):
        self.settings = settings
        self.engine = engine
        self.clients = clients
        self.policies = policies

    def info(self):
        settings = self.settings
        models = {
            "cloudflare": settings.cloudflare_model,
            "ollama": settings.ollama_model or None,
        }
        return {
            "app_name": "Mây Support",
            "version": "0.1.0",
            "default_provider": settings.default_provider,
            "model": models.get(settings.default_provider),
            "models": models,
            "ollama": self.clients["ollama"].status(),
            "cloudflare": self.clients["cloudflare"].status(),
            "demo_available": True,
            "session_scope": "authenticated_account",
            "store_data": "fictional",
        }

    def store_info(self):
        return {"name": "Mây Store", "policies": self.policies.published()}

    def ready(self):
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        provider = self.settings.default_provider
        status = self.clients[provider].status() if provider != "demo" else {"state": "demo"}
        is_ready = status["state"] in {"available", "demo", "configured"}
        return {
            "status": "ready" if is_ready else "degraded",
            "database": "connected",
            "provider": status,
        }, 200 if is_ready else 503
