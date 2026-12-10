"""Kiểm runner HTTP bằng cookie thực hành riêng, không sửa file hoặc bài làm của người học."""
import hashlib
import http.cookiejar
import json
from pathlib import Path
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[2]
BASE = 'http://127.0.0.1:5176'
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def request(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {} if body is None else {'Origin': BASE, 'Content-Type': 'application/json', 'X-AI-Path-Token': token}
    with client.open(urllib.request.Request(BASE + '/_ai-path/runner' + path, data=data, headers=headers), timeout=15) as response:
        return json.load(response)


def run(path, code, mode='run', **changes):
    body = dict(request_id=uuid.uuid4().hex, path=path, code=code, language='python', mode=mode, snippet=False, stdin='', arguments='', timeout=30)
    body.update(changes)
    job = request('/runs', body)
    deadline = time.monotonic() + 75
    while job['status'] == 'running' and time.monotonic() < deadline:
        time.sleep(.08)
        job = request('/runs/' + job['id'])
    return job


token = request('/info')['token']
results = []
paths = []
for stage in sorted(ROOT.glob('0[1-6]-*')):
    paths.extend(stage.glob('*/example.py'))
    paths.extend(stage.glob('*/*exercises.py'))
for path in sorted(paths):
    relative = path.relative_to(ROOT).as_posix()
    code_path = path
    mode = 'run'
    if path.name.endswith('exercises.py'):
        code_path = path.with_name(path.name.replace('exercises', 'solutions'))
        mode = 'check'
    original_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    job = run(relative, code_path.read_text(), mode)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == original_hash
    result = {'path': relative, 'mode': mode, 'status': job['status'], 'duration_ms': job['durationMs'], 'artifact_count': len(job['artifacts'])}
    if job['status'] != 'completed':
        result['output'] = job['output'][-3500:]
        result['message'] = job['message']
    results.append(result)
    (ROOT / 'learning-app/runtime/lab-verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print(job['status'], relative, flush=True)
report = ROOT / 'learning-app/runtime/lab-verification.json'
report.write_text(json.dumps(results, ensure_ascii=False, indent=2))
print('Kết quả:', sum(row['status'] == 'completed' for row in results), '/', len(results), 'Báo cáo:', report, flush=True)
