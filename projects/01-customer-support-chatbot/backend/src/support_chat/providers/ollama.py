"""Lớp tương thích provider ollama; điều phối thuộc ChatOrchestrator."""

from support_chat.providers.ollama_client import OllamaClient
from support_chat.services.chat_orchestrator import ChatOrchestrator
from support_chat.services.chat_workflow import ChatWorkflowConfig
from support_chat.services.tool_executor import ToolExecutor


class OllamaProvider:
    def __init__(self, settings, tools, transport=None):
        self.client = OllamaClient(settings, transport)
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
