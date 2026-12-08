"""Offsets/hash của các chunk theo ký tự."""
from library_rag.chunking import split_document

def main():
    text='0123456789'*35
    chunks=split_document('demo.md',text,max_chars=100,overlap=20)
    for chunk in chunks: print(chunk.start,chunk.end,'; ID:',chunk.chunk_id)
    print('Số chunk:',len(chunks),'; mọi text khớp offset:',all(chunk.text==text[chunk.start:chunk.end] for chunk in chunks))
    print('Đây là character chunking; không tự bảo toàn câu hoặc token budget.')

if __name__=='__main__': main()
