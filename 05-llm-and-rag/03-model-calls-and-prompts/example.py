"""Schema và provider contract bằng HTTP giả; không là model inference thật."""
import json
import httpx
from library_rag.providers import OllamaClient

def main():
    def handler(request):
        payload=json.loads(request.content)
        print('Endpoint:',request.url.path,'; stream:',payload['stream'],'; model:',payload['model'])
        return httpx.Response(200,json={'done':True,'message':{'content':json.dumps({'answer':'Đáp án giả để kiểm tra schema','citation_ids':['example-id'],'abstained':False})}})
    client=OllamaClient(chat_model='mock-model',transport=httpx.MockTransport(handler))
    print('Draft đã parse:',client.generate([{'role':'user','content':'Câu hỏi minh họa'}]).model_dump())
    print('MockTransport không gọi model thật và không đo chất lượng sinh.')

if __name__=='__main__': main()
