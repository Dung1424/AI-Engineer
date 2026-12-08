"""Cắt theo ký tự để thấy offset/overlap; đây không phải token chunker của LLM."""
import hashlib
from library_rag.schemas import Chunk

def split_document(document_id,text,max_chars=420,overlap=60):
    if not 80<=max_chars<=2000 or not 0<=overlap<max_chars:
        raise ValueError('Cần 80<=max_chars<=2000 và 0<=overlap<max_chars.')
    chunks=[]
    start=0
    while start<len(text):
        end=min(start+max_chars,len(text))
        piece=text[start:end]
        if piece.strip():
            digest=hashlib.sha256(piece.encode('utf-8')).hexdigest()[:10]
            chunks.append(Chunk(chunk_id=f'{document_id}:{start}:{digest}',document_id=document_id,text=piece,start=start,end=end))
        if end==len(text): break
        start=end-overlap
    return chunks
