"""Hỏi một câu từ CLI; chế độ offline luôn được in rõ."""
import argparse
from pathlib import Path
from library_rag.config import INDEX_PATH,MIN_SCORE
from library_rag.factory import create_service
from library_rag.schemas import AskRequest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question')
    parser.add_argument('--index',type=Path,default=INDEX_PATH)
    parser.add_argument('--generator',choices=['offline','ollama'],default='offline')
    parser.add_argument('--min-score',type=float,default=MIN_SCORE)
    args=parser.parse_args()
    request=AskRequest(question=args.question)
    result=create_service(args.index,args.generator,args.min_score).ask(request.question,request.top_k)
    print(result.model_dump_json(indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
