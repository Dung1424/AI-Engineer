"""Chọn thiết bị có chủ đích và seed phục vụ đối chiếu."""
import random
import numpy as np
import torch

def seed_everything(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

def choose_device(name="cpu"):
    if name == "auto":
        name = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    if name not in {"cpu", "cuda", "mps"}:
        raise ValueError("Thiết bị phải là cpu, cuda, mps hoặc auto.")
    if name == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA chưa sẵn sàng; thử --device cpu.")
    if name == "mps" and not torch.backends.mps.is_available():
        raise ValueError("MPS chưa sẵn sàng; thử --device cpu.")
    return torch.device(name)
