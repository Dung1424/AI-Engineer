"""Transformer cực nhỏ dự đoán ký tự: kiểm tra đường học, không phải LLM dùng được để hỏi đáp."""
import argparse
import json
from pathlib import Path
import torch
from torch import nn

class TinyLanguageModel(nn.Module):
    def __init__(self,vocabulary_size,block_size=32):
        super().__init__()
        self.block_size=block_size
        self.token_embedding=nn.Embedding(vocabulary_size,32)
        self.position_embedding=nn.Embedding(block_size,32)
        layer=nn.TransformerEncoderLayer(d_model=32,nhead=4,dim_feedforward=64,dropout=0,batch_first=True)
        self.transformer=nn.TransformerEncoder(layer,num_layers=1,enable_nested_tensor=False)
        self.output=nn.Linear(32,vocabulary_size)

    def forward(self,token_ids):
        length=token_ids.shape[1]
        positions=torch.arange(length,device=token_ids.device)
        hidden=self.token_embedding(token_ids)+self.position_embedding(positions)
        mask=torch.triu(torch.ones(length,length,dtype=torch.bool,device=token_ids.device),diagonal=1)
        return self.output(self.transformer(hidden,mask=mask))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--steps',type=int,default=300)
    args=parser.parse_args()
    if args.steps<1: parser.error('Số step phải dương.')
    torch.manual_seed(42)
    torch.set_num_threads(1)
    paragraph='RAG tìm tài liệu rồi trả lời có nguồn. Model học dự đoán ký tự tiếp theo. Không đủ thông tin thì cần nói rõ.\n'
    text=paragraph*30
    vocabulary=sorted(set(text))
    encode={character:index for index,character in enumerate(vocabulary)}
    tokens=torch.tensor([encode[character] for character in text],dtype=torch.long)
    split=int(len(tokens)*.8)
    train,validation=tokens[:split],tokens[split:]
    model=TinyLanguageModel(len(vocabulary))
    optimizer=torch.optim.AdamW(model.parameters(),lr=.003)
    def batch(sequence):
        starts=torch.randint(len(sequence)-33,(8,))
        features=torch.stack([sequence[start:start+32] for start in starts])
        targets=torch.stack([sequence[start+1:start+33] for start in starts])
        return features,targets
    fixed_features,fixed_targets=batch(validation)
    model.eval()
    with torch.inference_mode(): initial=nn.functional.cross_entropy(model(fixed_features).reshape(-1,len(vocabulary)),fixed_targets.reshape(-1)).item()
    model.train()
    for _ in range(args.steps):
        features,targets=batch(train)
        optimizer.zero_grad(set_to_none=True)
        logits=model(features)
        loss=nn.functional.cross_entropy(logits.reshape(-1,len(vocabulary)),targets.reshape(-1))
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.inference_mode():
        final=nn.functional.cross_entropy(model(fixed_features).reshape(-1,len(vocabulary)),fixed_targets.reshape(-1)).item()
        generated=torch.tensor([[encode[character] for character in 'RAG ']],dtype=torch.long)
        for _ in range(80):
            next_token=model(generated[:,-32:])[:,-1].argmax(dim=-1,keepdim=True)
            generated=torch.cat([generated,next_token],dim=1)
    output=''.join(vocabulary[index] for index in generated[0].tolist())
    result={'mode':'tiny_character_lm_not_chat_llm','steps':args.steps,'parameter_count':sum(parameter.numel() for parameter in model.parameters()),'initial_loss':initial,'final_loss':final,'generated_text':output,
            'limitation':'Văn bản giả lập lặp lại, validation cùng mẫu câu; giảm loss không chứng minh hiểu ngôn ngữ hoặc chất lượng hỏi đáp.'}
    destination=Path(__file__).resolve().parents[1]/'outputs'/'tiny-lm'
    destination.mkdir(parents=True,exist_ok=True)
    (destination/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
