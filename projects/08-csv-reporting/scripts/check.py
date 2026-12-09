"""Kiểm Go với cache trong repo, giữ kiểm checksum module mặc định."""

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
environment = dict(os.environ)
runtime = ROOT / 'backend/runtime'
environment.update(GOPATH=str(runtime/'go-path'), GOCACHE=str(runtime/'go-cache'), GOMODCACHE=str(runtime/'go-mod'))
for command in [['go', 'test', '-race', '-count=1', './...'], ['go', 'vet', './...'], ['go', 'mod', 'verify']]:
    subprocess.run(command, cwd=ROOT/'backend', env=environment, check=True)
