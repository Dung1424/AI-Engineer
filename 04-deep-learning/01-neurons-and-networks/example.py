"""Tự đối chiếu neuron, parameter count và cross entropy nhỏ."""
import math
import torch
from torch import nn

def main():
    features=torch.tensor([[2.,3.],[4.,1.]])
    weight=torch.tensor([[.5,-1.]])
    preactivation=features@weight.T+1
    print("z từng mẫu:",preactivation.flatten().tolist())
    print("Sau ReLU:",preactivation.relu().flatten().tolist())
    model=nn.Sequential(nn.Linear(2,3),nn.ReLU(),nn.Linear(3,1))
    print("Số tham số mạng 2→3→1:",sum(parameter.numel() for parameter in model.parameters()))
    logits=torch.tensor([[0.,math.log(3)]])
    print("Softmax hai lớp:",logits.softmax(dim=1).tolist())
    print("CE nhãn 1:",nn.CrossEntropyLoss()(logits,torch.tensor([1])).item())
    print("Weights ở ví dụ neuron được đặt tay; chưa phải một thí nghiệm đánh giá model.")

if __name__=='__main__': main()
