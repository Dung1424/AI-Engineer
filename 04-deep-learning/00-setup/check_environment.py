"""Kiểm tra cài đặt, dataset offline và phép forward; không train hoặc mở server."""
import importlib
import os
import platform
import sys
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    os.environ.setdefault('MPLCONFIGDIR',str(root/'.matplotlib-cache'))
    errors=[]
    print('Python:',sys.executable,'; phiên bản:',platform.python_version())
    if not (3,9)<=sys.version_info[:2]<=(3,13): errors.append('Dùng Python 3.9–3.13 cho project này.')
    if sys.prefix==sys.base_prefix: print('Lưu ý: nên kích hoạt .venv của chặng trước khi cài/chạy.')
    for name in ['torch','torchvision','numpy','sklearn','PIL','fastapi','pydantic','uvicorn','python_multipart','matplotlib','pytest','httpx','digit_dl']:
        try: module=importlib.import_module(name)
        except ImportError as exc: errors.append(f'{name}: {exc}')
        else: print('ĐẠT |',name,getattr(module,'__version__','package học tập'))
    if not errors:
        import torch
        import torchvision
        from sklearn.datasets import load_digits
        from digit_dl.models import TinyCNN
        for name,actual,expected in [('torch',torch.__version__,'2.7.1'),('torchvision',torchvision.__version__,'0.22.1')]:
            if actual!=expected: errors.append(f'{name} cần {expected} cho bộ đối chiếu hiện tại.')
        torch.set_num_threads(1)
        with torch.inference_mode(): output=TinyCNN().eval()(torch.zeros(1,1,32,32))
        print('ĐẠT | Forward shape:',tuple(output.shape),'; digits:',load_digits().images.shape)
        print('MPS sẵn sàng:',torch.backends.mps.is_available(),'; CUDA sẵn sàng:',torch.cuda.is_available())
    for error in errors: print('CẦN SỬA |',error)
    if errors: print('Xem 00-setup/README.md và cài lại từ requirements trong đúng venv.')
    else: print('Môi trường sẵn sàng. Bắt đầu bài 01.01, chưa cần chạy project cuối chặng.')
    return 1 if errors else 0

if __name__=='__main__': raise SystemExit(main())
