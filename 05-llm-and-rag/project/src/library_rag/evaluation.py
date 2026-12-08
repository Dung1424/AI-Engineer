"""Chấm retrieval riêng; các phép so từ khóa/ID không thay đánh giá faithfulness."""
import argparse
import json
from pathlib import Path
import time
from library_rag.config import EVALUATION_PATH,INDEX_PATH,OUTPUT_DIR
from library_rag.factory import create_service

def retrieval_metrics(ranked_documents,relevant_documents,k):
    relevant=set(relevant_documents)
    if not relevant: return None
    ranked=list(dict.fromkeys(ranked_documents))[:k]
    found=relevant.intersection(ranked)
    reciprocal=next((1/(index+1) for index,document in enumerate(ranked) if document in relevant),0.)
    return {'document_recall_at_k':len(found)/len(relevant),'mrr_at_k':reciprocal}

def evaluate(service,questions,split='test'):
    selected=[row for row in questions if row['split']==split]
    if not selected: raise ValueError('Tập câu hỏi rỗng.')
    rows=[]
    for case in selected:
        hits=service.retriever.search(case['question'],3)
        retrieval=retrieval_metrics([hit.chunk.document_id for hit in hits],case['relevant_documents'],3)
        response=service.ask(case['question'])
        terms=case['expected_terms']
        coverage=sum(term.casefold() in response.answer.casefold() for term in terms)/len(terms) if terms else None
        citation_membership=all(citation.chunk_id in response.retrieved_ids for citation in response.citations)
        rows.append({'question_id':case['question_id'],'question':case['question'],'answerable':case['answerable'],
                     'retrieval':retrieval,'fact_term_coverage_proxy':coverage,
                     'abstention_correct':response.abstained== (not case['answerable']),
                     'citation_membership_valid':citation_membership,'response':response.model_dump()})
    positive=[row for row in rows if row['answerable']]
    answered=[row for row in rows if not row['response']['abstained']]
    report={'split':split,'question_count':len(rows),'mode':service.generator.mode,'retrieval_backend':service.retriever.backend,
            'min_score':service.min_score,'index_fingerprint':service.retriever.index_fingerprint,
            'document_recall_at_3':sum(row['retrieval']['document_recall_at_k'] for row in positive)/len(positive) if positive else None,
            'document_mrr_at_3':sum(row['retrieval']['mrr_at_k'] for row in positive)/len(positive) if positive else None,
            'mean_fact_term_coverage_proxy':sum(row['fact_term_coverage_proxy'] for row in positive)/len(positive) if positive else None,
            'abstention_accuracy':sum(row['abstention_correct'] for row in rows)/len(rows),
            'answered_count':len(answered),'abstained_count':len(rows)-len(answered),
            'citation_membership_rate':sum(row['citation_membership_valid'] for row in answered)/len(answered) if answered else None,
            'limitations':'Bộ giả lập nhỏ có thiên lệch biên soạn; từ khóa/ID hợp lệ không chứng minh mọi claim được nguồn hỗ trợ. Offline không đo chất lượng sinh LLM.',
            'results':rows}
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index',type=Path,default=INDEX_PATH)
    parser.add_argument('--questions',type=Path,default=EVALUATION_PATH)
    parser.add_argument('--split',choices=['dev','test'],default='test')
    parser.add_argument('--generator',choices=['offline','ollama'],default='offline')
    parser.add_argument('--min-score',type=float,default=.18)
    parser.add_argument('--output',type=Path,default=OUTPUT_DIR)
    args=parser.parse_args()
    questions=json.loads(args.questions.read_text(encoding='utf-8'))
    report=evaluate(create_service(args.index,args.generator,args.min_score),questions,args.split)
    args.output.mkdir(parents=True,exist_ok=True)
    path=args.output/f'evaluation-{args.split}-{args.generator}.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print('Chế độ:',report['mode'],'; split:',report['split'],'; số câu:',report['question_count'])
    print('Recall tài liệu@3:',report['document_recall_at_3'],'; MRR@3:',report['document_mrr_at_3'])
    print('Đúng quyết định trả lời/từ chối:',report['abstention_accuracy'])
    print('Báo cáo:',path.resolve())
    print('Proxy từ khóa và ID nguồn không thay đánh giá tính được nguồn hỗ trợ của từng claim.')
    return 0

if __name__=='__main__': raise SystemExit(main())
