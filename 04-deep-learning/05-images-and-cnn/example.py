"""Tính kernel bằng số nhỏ rồi kiểm tra từng shape của TinyCNN."""
import torch
from torch import nn
from digit_dl.models import TinyCNN
from digit_dl.data import load_splits, DigitDataset

def main():
    torch.set_num_threads(1)
    image=torch.arange(1.,10.).reshape(1,1,3,3)
    kernel=torch.tensor([[[[1.,0.],[0.,-1.]]]])
    print("Cross-correlation:",nn.functional.conv2d(image,kernel).tolist())
    splits=load_splits()
    dataset=DigitDataset(splits.images,splits.labels,splits.train[:2])
    features=torch.stack([dataset[index][0] for index in range(2)])
    model=TinyCNN().eval()
    with torch.inference_mode():
        for layer in model.features:
            features=layer(features)
            print(type(layer).__name__,"→",list(features.shape))
        print("Classifier →",list(model.classifier(features).shape))
    print("Số tham số:",sum(parameter.numel() for parameter in model.parameters()))
    print("Model vừa khởi tạo để kiểm tra cấu trúc; chưa train.")

if __name__=='__main__': main()
