"""Hai câu hỏi qua pipeline offline; không sinh bằng LLM."""
from library_rag.config import INDEX_PATH
from library_rag.factory import create_service

def main():
    if not INDEX_PATH.is_file():
        print('Chưa có index. Chạy library-rag-index trước.')
        return
    service=create_service()
    for question in ['Phí thẻ thành viên mỗi năm bao nhiêu?','xyzunknownterm']:
        result=service.ask(question)
        print('Câu hỏi:',question,'; mode:',result.mode,'; abstained:',result.abstained)
        print('Trả lời:',result.answer)
        print('Nguồn:',[citation.document_id for citation in result.citations])
    print('Trích nguyên chunk chỉ kiểm tra luồng; không tuyên bố LLM đã trả lời.')

if __name__=='__main__': main()
