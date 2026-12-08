"""Cấu hình do người vận hành chọn, không nhận địa chỉ provider từ request."""
import os
from pathlib import Path
STAGE_ROOT=Path(__file__).resolve().parents[3]
DOCUMENTS_DIR=STAGE_ROOT/'data'/'documents'
OUTPUT_DIR=STAGE_ROOT/'outputs'/'library-capstone'
INDEX_PATH=OUTPUT_DIR/'index.json'
EVALUATION_PATH=STAGE_ROOT/'data'/'questions.json'
INDEX_VERSION=1
MIN_SCORE=.18
MAX_CONTEXT_CHARS=1800
ABSTENTION_TEXT='Chưa đủ thông tin trong tài liệu để trả lời.'

def provider_config():
    return {'base_url':os.environ.get('OLLAMA_BASE_URL','http://127.0.0.1:11434'),
            'chat_model':os.environ.get('OLLAMA_CHAT_MODEL',''),
            'embedding_model':os.environ.get('OLLAMA_EMBED_MODEL','')}
