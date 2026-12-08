"""Một bước học head và kiểm tra backbone/buffer; không chấm chất lượng model."""
import argparse
import os
import torch
from torch import nn
from torchvision.models import ResNet18_Weights
from digit_dl.config import STAGE_ROOT
from digit_dl.data import load_splits
from digit_dl.preprocessing import digit_to_image
from digit_dl.transfer import build_transfer_model, set_head_training_mode

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pretrained',action='store_true')
    args=parser.parse_args()
    os.environ.setdefault('TORCH_HOME',str(STAGE_ROOT/'.torch-cache'))
    torch.manual_seed(11)
    torch.set_num_threads(1)
    model,weights=build_transfer_model(pretrained=args.pretrained)
    print("Nguồn weights:","IMAGENET1K_V1 pretrained" if weights else "Khởi tạo ngẫu nhiên, chỉ kiểm tra cơ chế")
    transform=ResNet18_Weights.IMAGENET1K_V1.transforms()
    splits=load_splits()
    indices=splits.train[:4]
    features=torch.stack([transform(digit_to_image(splits.images[index]).convert('RGB')) for index in indices])
    targets=torch.as_tensor(splits.labels[indices],dtype=torch.long)
    set_head_training_mode(model)
    before={name:value.clone() for name,value in model.state_dict().items()}
    optimizer=torch.optim.SGD(model.fc.parameters(),lr=.01)
    optimizer.zero_grad(set_to_none=True)
    loss=nn.CrossEntropyLoss()(model(features),targets)
    loss.backward()
    optimizer.step()
    unchanged=all(torch.equal(value,before[name]) for name,value in model.state_dict().items() if not name.startswith('fc.'))
    changed=not torch.equal(model.fc.weight,before['fc.weight'])
    print("Số tham số trainable:",sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad))
    print("Backbone và buffers giữ nguyên:",unchanged,"; head đã đổi:",changed)
    print("Loss một batch:",loss.item(),"; chưa có đánh giá chất lượng transfer trên tập giữ riêng.")
    assert unchanged and changed

if __name__=='__main__': main()
