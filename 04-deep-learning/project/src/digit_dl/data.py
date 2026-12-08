"""Dữ liệu chữ số đi kèm sklearn; không tải dataset qua mạng."""
import hashlib
from dataclasses import dataclass
import numpy as np
import torch
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset, DataLoader
from digit_dl.config import SEED
from digit_dl.preprocessing import digit_to_image, prepare_image

@dataclass
class DigitSplits:
    images: np.ndarray
    labels: np.ndarray
    train: np.ndarray
    validation: np.ndarray
    test: np.ndarray
    dataset_sha256: str

def load_splits(seed=SEED):
    data = load_digits()
    indices = np.arange(len(data.target))
    development, test = train_test_split(indices, test_size=.2, stratify=data.target, random_state=seed)
    train, validation = train_test_split(development, test_size=.25, stratify=data.target[development], random_state=seed)
    digest = hashlib.sha256(data.images.astype("<f8").tobytes() + data.target.astype("<i8").tobytes()).hexdigest()
    return DigitSplits(data.images, data.target, train, validation, test, digest)

class DigitDataset(Dataset):
    def __init__(self, images, labels, indices):
        # Tiền xử lý xác định một lần để lab CPU nhỏ chạy nhanh; không fit thống kê.
        self.features = torch.stack([prepare_image(digit_to_image(images[index])) for index in indices])
        self.targets = torch.as_tensor(labels[indices], dtype=torch.long)
        self.indices = np.asarray(indices)

    def __len__(self):
        return len(self.targets)

    def __getitem__(self, index):
        return self.features[index], self.targets[index]

def make_loader(dataset, batch_size=64, shuffle=False, seed=SEED):
    generator = torch.Generator().manual_seed(seed)
    # num_workers=0 giúp người mới chạy được ngay trên macOS; chưa cần multiprocessing.
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=0, generator=generator)
