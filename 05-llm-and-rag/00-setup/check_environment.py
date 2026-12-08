"""Kiểm môi trường core/corpus,không tải model/gọi provider hoặc mở server."""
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
    if sys.prefix==sys.base_prefix: print('Lưu ý: nên kích hoạt .venv của chặng.')
    for name in ['numpy','sklearn','httpx','fastapi','pydantic','uvicorn','pytest','matplotlib','library_rag']:
        try: module=importlib.import_module(name)
        except ImportError as exc: errors.append(f'{name}: {exc}')
        else:
            print('ĐẠT |',name,getattr(module,'__version__','package học tập'))
            if name=='sklearn' and module.__version__!='1.6.1': errors.append('Bộ đối chiếu dùng sklearn 1.6.1.')
    documents=list((root/'data'/'documents').glob('*.md'))
    if len(documents)!=8: errors.append('Corpus mẫu cần tám tài liệu .md.')
    if not (root/'data'/'questions.json').is_file(): errors.append('Thiếu bộ câu hỏi đánh giá.')
    for error in errors: print('CẦN SỬA |',error)
    if not errors: print('Core sẵn sàng, corpus:',len(documents),'file. Torch/Ollama không bắt buộc cho core.')
    return 1 if errors else 0

if __name__=='__main__': raise SystemExit(main())
