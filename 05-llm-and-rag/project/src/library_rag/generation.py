"""Hai chế độ được đặt tên rõ: trích nguyên văn offline hoặc gọi model thật."""
from library_rag.schemas import GenerationDraft
from library_rag.prompting import build_messages

class ExtractiveGenerator:
    mode='offline_extractive'
    def generate(self,question,hits):
        # Không sinh văn bản bằng LLM: trả nguyên chunk tốt nhất để kiểm tra luồng.
        return GenerationDraft(answer=hits[0].chunk.text,citation_ids=[hits[0].chunk.chunk_id],abstained=False)

class OllamaGenerator:
    mode='ollama_llm'
    def __init__(self,client): self.client=client
    def generate(self,question,hits): return self.client.generate(build_messages(question,hits))
