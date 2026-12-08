"""Chỉ đọc tài liệu Markdown UTF-8 cục bộ từ thư mục đã cấu hình."""
import hashlib
from pathlib import Path

def load_documents(directory):
    directory=Path(directory)
    documents=[]
    for path in sorted(directory.rglob('*.md')):
        if path.is_symlink(): raise ValueError('Không dùng symlink làm nguồn tài liệu học tập.')
        text=path.read_text(encoding='utf-8').strip()
        if not text: raise ValueError(f'Tài liệu rỗng: {path.name}')
        documents.append({'document_id':path.relative_to(directory).as_posix(),'text':text})
    if not documents: raise ValueError('Không tìm thấy tài liệu .md hợp lệ.')
    return documents

def corpus_fingerprint(documents):
    payload='\n'.join(item['document_id']+'\n'+item['text'] for item in documents)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()
