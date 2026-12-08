"""TF-IDF trên corpus và cosine hai vector minh họa."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from library_rag.config import DOCUMENTS_DIR
from library_rag.ingestion import load_documents

def main():
    documents=load_documents(DOCUMENTS_DIR)
    vectorizer=TfidfVectorizer(ngram_range=(1,2),strip_accents='unicode')
    matrix=vectorizer.fit_transform([document['text'] for document in documents])
    query=vectorizer.transform(['Phí thẻ thành viên mỗi năm bao nhiêu?'])
    scores=cosine_similarity(query,matrix)[0]
    for index in np.argsort(-scores)[:3]: print(documents[index]['document_id'],round(float(scores[index]),4))
    print('Cosine [1,0] với [1,1]:',cosine_similarity([[1,0]],[[1,1]])[0,0])
    print('Đây là lexical baseline,không phải semantic embedding đã học.')

if __name__=='__main__': main()
