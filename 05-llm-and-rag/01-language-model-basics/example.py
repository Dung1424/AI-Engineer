"""Byte tokenizer minh họa và shape embedding tự đặt,không phải tokenizer LLM pretrained."""
import numpy as np

def main():
    text='Học AI'
    token_ids=list(text.encode('utf-8'))
    print('Văn bản:',text,'; ký tự:',len(text),'; byte IDs:',token_ids)
    print('Giải mã lại:',bytes(token_ids).decode('utf-8'))
    table=np.arange(15).reshape(5,3)/10
    ids=[2,0,4]
    print('Bảng embedding tự đặt:',table.shape,'; chuỗi ID:',ids,'; vector:',table[ids].tolist())
    print('Context minh họa còn:',4096-500-600,'token trước overhead khác.')
    print('Không dùng byte count này như token count chính xác của model khác.')

if __name__=='__main__': main()
