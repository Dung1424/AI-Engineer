"""Đối chiếu gradient và SGD với tính tay, rồi học đường 2x+1."""
import torch
from torch import nn

def main():
    torch.set_num_threads(1)
    weight=torch.tensor(1.,requires_grad=True)
    bias=torch.tensor(0.,requires_grad=True)
    optimizer=torch.optim.SGD([weight,bias],lr=.05)
    optimizer.zero_grad(set_to_none=True)
    loss=(weight*2+bias-5)**2
    loss.backward()
    print("Loss trước step:",loss.item(),"; gradient w/b:",weight.grad.item(),bias.grad.item())
    optimizer.step()
    print("w/b mới:",weight.item(),bias.item(),"; loss mới:",((weight*2+bias-5)**2).item())
    torch.manual_seed(7)
    model=nn.Linear(1,1)
    features=torch.tensor([[1.],[2.],[3.]])
    target=2*features+1
    optimizer=torch.optim.SGD(model.parameters(),lr=.05)
    initial=nn.functional.mse_loss(model(features),target).item()
    model.train()
    for _ in range(300):
        optimizer.zero_grad(set_to_none=True)
        loss=nn.functional.mse_loss(model(features),target)
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.inference_mode():
        print("Loss dữ liệu nhỏ trước/sau:",initial,nn.functional.mse_loss(model(features),target).item())
        print("Dự đoán x=4:",model(torch.tensor([[4.]])).item())
    print("Đây là kiểm tra đường học, chưa đánh giá tổng quát hóa.")

if __name__=='__main__': main()
