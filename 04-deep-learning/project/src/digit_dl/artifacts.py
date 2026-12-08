"""state_dict kèm giao ước: chỉ nạp checkpoint tin cậy, không nạp model upload."""
from pathlib import Path
import torch
from digit_dl.config import ARCHITECTURE, CLASSES, MODEL_VERSION, PREPROCESSING
from digit_dl.models import TinyCNN

def save_checkpoint(path, model, selected_epoch):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"format_version": 1, "architecture": ARCHITECTURE, "classes": CLASSES,
               "preprocessing": PREPROCESSING, "model_version": MODEL_VERSION,
               "torch_version": str(torch.__version__), "selected_epoch": int(selected_epoch),
               "state_dict": {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}}
    torch.save(payload, path)

def load_checkpoint(path):
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(payload, dict):
        raise ValueError("Checkpoint phải có metadata và state_dict.")
    expected = {"format_version": 1, "architecture": ARCHITECTURE, "classes": CLASSES,
                "preprocessing": PREPROCESSING, "torch_version": str(torch.__version__), "model_version": MODEL_VERSION}
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(f"Checkpoint không khớp giao ước: {key}.")
    model = TinyCNN()
    model.load_state_dict(payload["state_dict"], strict=True)
    model.eval()
    return model, payload
