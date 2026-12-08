"""API client trong tiến trình,không mở server; so cùng service offline."""
from fastapi.testclient import TestClient
from library_rag.api import create_app
from library_rag.config import INDEX_PATH
from library_rag.factory import create_service

def main():
    if not INDEX_PATH.is_file():
        print('Chạy library-rag-index trước.')
        return
    question='Phí thẻ thành viên mỗi năm bao nhiêu?'
    expected=create_service().ask(question).model_dump()
    with TestClient(create_app()) as client:
        print('Health:',client.get('/health').json())
        response=client.post('/ask',json={'question':question})
        actual=response.json()
        print('HTTP:',response.status_code,'; mode:',actual['mode'])
        print('Input sai:',client.post('/ask',json={'question':' '}).status_code)
    for item in [actual,expected]: item.pop('latency_ms')
    print('API khớp offline:',actual==expected)
    assert actual==expected

if __name__=='__main__': main()
