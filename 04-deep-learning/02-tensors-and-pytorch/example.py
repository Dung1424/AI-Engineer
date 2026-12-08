"""Xem shape trước khi tin rằng phép tính đã ghép đúng mẫu."""
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader

def main():
    features=torch.tensor([[1.,2.],[3.,4.],[5.,6.]])
    print("Shape/dtype/device:",features.shape,features.dtype,features.device)
    print("Một cột giữ shape:",features[:,0:1].shape)
    print("Broadcast ngoài ý muốn:",(torch.tensor([[1.],[2.]])-torch.tensor([1.,2.])).tolist())
    model=nn.Linear(2,3)
    print("Linear output:",model(features).shape)
    dataset=TensorDataset(features,torch.tensor([0,1,0]))
    for batch_features,batch_targets in DataLoader(dataset,batch_size=2,shuffle=False):
        print("Batch features/target:",batch_features.shape,batch_targets.shape)
    print("Batch cuối nhỏ hơn vẫn là một batch hợp lệ.")

if __name__=='__main__': main()
