"""Kiểm tra code theo phần; không tự hoàn thành các câu giải thích."""
import argparse
import importlib.util
import math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
MODULES={'01':'01-language-model-basics','02':'02-transformer-and-generation','03':'03-model-calls-and-prompts','04':'04-embeddings-and-search','05':'05-documents-and-indexing','06':'06-rag-and-grounding','07':'07-evaluation-and-improvement','08':'08-rag-project-and-api'}

def close(actual,expected):
    assert math.isclose(actual,expected,rel_tol=1e-7,abs_tol=1e-7),f'Nhận {actual},cần {expected}.'

def rejects(function,*args):
    try: function(*args)
    except ValueError: return
    raise AssertionError('Đầu vào sai cần báo ValueError.')

def check_01(module):
    assert module.encode_utf8('á')==[195,161]
    assert module.encode_utf8('')==[]
    assert module.context_budget(4096,500,600)==2996
    rejects(module.context_budget,10,8,3)
    rejects(module.encode_utf8,123)

def check_02(module):
    np.testing.assert_allclose(module.stable_softmax([1000,1001]),[1/(1+math.e),math.e/(1+math.e)])
    rejects(module.stable_softmax,[1,2],0)
    output,weights=module.causal_attention([[1,0],[0,1]],[[1,0],[0,1]],[[10,0],[0,20]])
    np.testing.assert_allclose(weights[0],[1,0])
    np.testing.assert_allclose(output[0],[10,0])
    np.testing.assert_allclose(np.sum(weights,axis=1),[1,1])
    rejects(module.causal_attention,[[1]],[[1,2]],[[1]])

def check_03(module):
    value=module.parse_draft('{"answer":"Có nguồn","citation_ids":["a"],"abstained":false}')
    assert value['citation_ids']==['a'] and value['abstained'] is False
    rejects(module.parse_draft,'not-json')
    rejects(module.parse_draft,'{"answer":"X","citation_ids":[],"abstained":"false"}')
    rejects(module.parse_draft,'{"answer":"X","citation_ids":[],"abstained":true,"extra":1}')

def check_04(module):
    close(module.cosine_similarity_vectors([1,0],[1,1]),1/math.sqrt(2))
    close(module.cosine_similarity_vectors([10,0],[1,1]),1/math.sqrt(2))
    close(module.recall_at_k(['b','b','a','d'],['a','c'],3),.5)
    rejects(module.cosine_similarity_vectors,[0,0],[1,0])
    rejects(module.cosine_similarity_vectors,[math.nan],[1])
    rejects(module.recall_at_k,['a'],[],1)

def check_05(module):
    assert module.chunk_ranges(350,100,20)==[(0,100),(80,180),(160,260),(240,340),(320,350)]
    assert module.chunk_ranges(0,100,20)==[]
    assert module.chunk_ranges(100,100,0)==[(0,100)]
    rejects(module.chunk_ranges,100,80,80)
    rejects(module.chunk_ranges,-1,100,0)

def check_06(module):
    items=[{'id':'a','text':'x'*367},{'id':'b','text':'x'*267},{'id':'c','text':'x'*117}]
    assert module.pack_evidence(items,600)==[items[0],items[2]]
    assert module.validate_citations(['a'],['a','b']) is True
    rejects(module.validate_citations,['c'],['a','b'])
    rejects(module.validate_citations,['a','a'],['a'])
    rejects(module.pack_evidence,items,-1)

def check_07(module):
    close(module.reciprocal_rank(['b','b','a','c'],['a','c'],3),.5)
    close(module.reciprocal_rank(['x','a'],['a'],1),0)
    close(module.reciprocal_rank(['a'],['a'],1),1)
    rejects(module.reciprocal_rank,['a'],[],1)

def check_08(module):
    assert module.validate_answer_state('Có nguồn',['a'],False) is True
    assert module.validate_answer_state('Chưa đủ thông tin',[],True) is True
    rejects(module.validate_answer_state,'Có nguồn',[],False)
    rejects(module.validate_answer_state,'Không biết',['a'],True)
    rejects(module.validate_answer_state,' ',[],True)
    rejects(module.validate_answer_state,'Có nguồn',['a'],'false')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--module',choices=MODULES)
    group.add_argument('--all',action='store_true')
    parser.add_argument('--source',choices=['exercises','solutions'],default='exercises')
    args=parser.parse_args()
    selected=list(MODULES) if args.all else [args.module]
    if args.source=='solutions': print('Đang kiểm tra đáp án; không tự đánh dấu tiến độ của người học.')
    passed=0
    for number in selected:
        try:
            path=ROOT/MODULES[number]/f'{args.source}.py'
            spec=importlib.util.spec_from_file_location(f'rag_{number}_{args.source}',path)
            module=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            globals()[f'check_{number}'](module)
        except NotImplementedError as exc: print(f'CHƯA XONG | {number}: {exc}')
        except Exception as exc: print(f'CẦN SỬA | {number}: {type(exc).__name__}: {exc}')
        else:
            passed+=1
            print(f'ĐẠT | {number}: {MODULES[number]}')
    print(f'Kết quả: {passed}/{len(selected)} phần đạt kiểm tra code.')
    return 0 if passed==len(selected) else 1

if __name__=='__main__': raise SystemExit(main())
