from io import BytesIO
import pytest
import torch
from digit_dl.artifacts import save_checkpoint
from digit_dl.data import load_splits
from digit_dl.models import TinyCNN
from digit_dl.preprocessing import digit_to_image

@pytest.fixture(scope='session', autouse=True)
def limit_threads():
    torch.set_num_threads(1)

@pytest.fixture
def checkpoint(tmp_path):
    torch.manual_seed(3)
    model=TinyCNN().eval()
    path=tmp_path/'model.pt'
    save_checkpoint(path,model,1)
    return path

@pytest.fixture
def image_bytes():
    splits=load_splits()
    stream=BytesIO()
    digit_to_image(splits.images[splits.test[0]]).save(stream,format='PNG')
    return stream.getvalue()
