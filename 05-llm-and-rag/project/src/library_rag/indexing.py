"""Lập chỉ mục riêng với request; JSON giữ chunks và không dùng pickle."""
import argparse
import json
from pathlib import Path
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from library_rag.chunking import split_document
from library_rag.config import DOCUMENTS_DIR, INDEX_PATH, INDEX_VERSION, provider_config
from library_rag.ingestion import load_documents,corpus_fingerprint
from library_rag.providers import OllamaClient

def build_index(documents_dir=DOCUMENTS_DIR,index_path=INDEX_PATH,backend='tfidf',client=None):
    documents=load_documents(documents_dir)
    chunks=[chunk for document in documents for chunk in split_document(document['document_id'],document['text'])]
    texts=[chunk.text for chunk in chunks]
    payload={'format_version':INDEX_VERSION,'backend':backend,'corpus_fingerprint':corpus_fingerprint(documents),
             'chunking':{'max_chars':420,'overlap':60},'chunks':[chunk.model_dump() for chunk in chunks]}
    if backend=='tfidf':
        vectorizer=TfidfVectorizer(ngram_range=(1,2),lowercase=True,strip_accents='unicode')
        vectorizer.fit(texts)
        payload['vocabulary']={term:int(position) for term,position in vectorizer.vocabulary_.items()}
        payload['idf']=vectorizer.idf_.tolist()
        payload['sklearn_version']=sklearn.__version__
    elif backend=='ollama':
        client=client or OllamaClient(**provider_config())
        payload['embedding_model']=client.embedding_model
        payload['vectors']=client.embed(texts).tolist()
    else: raise ValueError('Backend phải là tfidf hoặc ollama.')
    index_path=Path(index_path)
    index_path.parent.mkdir(parents=True,exist_ok=True)
    serialized=json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)
    temporary=index_path.with_suffix('.tmp')
    temporary.write_text(serialized,encoding='utf-8')
    temporary.replace(index_path)
    return payload

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documents',type=Path,default=DOCUMENTS_DIR)
    parser.add_argument('--output',type=Path,default=INDEX_PATH)
    parser.add_argument('--backend',choices=['tfidf','ollama'],default='tfidf')
    args=parser.parse_args()
    payload=build_index(args.documents,args.output,args.backend)
    print('Backend:',payload['backend'],'; số chunk:',len(payload['chunks']))
    print('Chỉ mục:',args.output.resolve())
    return 0

if __name__=='__main__': raise SystemExit(main())
