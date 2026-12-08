"""Dropout, eval và thử overfit một batch nhỏ."""
import torch
from torch import nn

def main():
    torch.set_num_threads(1)
    torch.manual_seed(2)
    dropout=nn.Dropout(.5)
    values=torch.ones(12)
    print("Dropout train:",dropout(values).tolist())
    dropout.eval()
    print("Dropout eval:",dropout(values).tolist())
    validation_losses=[.8,.5,.6,.7]
    print("Epoch min validation loss:",min(range(len(validation_losses)),key=validation_losses.__getitem__)+1)
    features=torch.tensor([[0.,0.],[0.,1.],[1.,0.],[1.,1.]])
    target=torch.tensor([0,1,1,0])
    model=nn.Sequential(nn.Linear(2,8),nn.Tanh(),nn.Linear(8,2))
    optimizer=torch.optim.Adam(model.parameters(),lr=.05)
    initial=nn.functional.cross_entropy(model(features),target).item()
    for _ in range(200):
        optimizer.zero_grad(set_to_none=True)
        loss=nn.functional.cross_entropy(model(features),target)
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.inference_mode():
        print("Overfit bốn mẫu, loss trước/sau:",initial,nn.functional.cross_entropy(model(features),target).item())
        print("Nhãn:",model(features).argmax(dim=1).tolist())
    print("Khớp batch nhỏ giúp debug; không phải báo cáo test.")

if __name__=='__main__': main()
