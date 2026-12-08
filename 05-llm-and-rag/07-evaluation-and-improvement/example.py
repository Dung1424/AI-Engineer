"""Xem báo cáo đã tạo và tính hai metric retrieval nhỏ."""
import json
from library_rag.config import OUTPUT_DIR
from library_rag.evaluation import retrieval_metrics

def main():
    print('Relevant a,c; rank b,a,d:',retrieval_metrics(['b','a','d'],['a','c'],3))
    path=OUTPUT_DIR/'evaluation-test-offline.json'
    if not path.is_file():
        print('Chạy library-rag-evaluate --split test để tạo report.')
        return
    report=json.loads(path.read_text())
    print('Document recall@3:',report['document_recall_at_3'],'; abstention accuracy:',report['abstention_accuracy'])
    print('Các câu sai quyết định từ chối:',[row['question_id'] for row in report['results'] if not row['abstention_correct']])
    print('ID nguồn hợp lệ và term coverage cao không chứng minh mọi claim đúng.')

if __name__=='__main__': main()
