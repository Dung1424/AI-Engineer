"""Lớp tương thích provider cloudflare; điều phối thuộc ChatOrchestrator."""

from support_chat.providers.cloudflare_client import CloudflareClient
from support_chat.services.chat_orchestrator import ChatOrchestrator
from support_chat.services.chat_workflow import ChatWorkflowConfig
from support_chat.services.tool_executor import ToolExecutor


class CloudflareProvider:
    def __init__(self, settings, tools, transport=None):
        self.client = CloudflareClient(settings, transport)
        self.orchestrator = ChatOrchestrator(
            self.client,
            ToolExecutor(tools, settings.max_tool_calls),
            ChatWorkflowConfig.from_settings(settings),
        )

    def close(self):
        self.client.close()

    def status(self):
        return self.client.status()

    def reply(self, history, actor=None):
        return self.orchestrator.reply(history, actor)
