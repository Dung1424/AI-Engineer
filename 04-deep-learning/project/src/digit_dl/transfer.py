"""Helper cho lab transfer; chỉ tải weights khi người gọi chọn pretrained=True."""
from torch import nn
from torchvision.models import resnet18, ResNet18_Weights


def build_transfer_model(pretrained=False, num_classes=10):
    weights = ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
    model = resnet18(weights=weights)
    for parameter in model.parameters():
        parameter.requires_grad = False
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model, weights


def set_head_training_mode(model):
    # Giữ BatchNorm của backbone ở eval; chỉ head mới học trong lab này.
    model.eval()
    model.fc.train()
