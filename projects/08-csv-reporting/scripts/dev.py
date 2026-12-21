"""Build Go và chạy hai server local; chỉ dừng process thuộc phiên này."""

import argparse
import http.client
import os
import signal
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api-port', type=int, default=8017)
    parser.add_argument('--web-port', type=int, default=5182)
    args = parser.parse_args()
    if args.api_port == args.web_port or not all(1024 <= p <= 65535 for p in (args.api_port, args.web_port)):
        parser.error('Cổng API/web phải khác nhau và trong khoảng 1024–65535.')
    for port in (args.api_port, args.web_port):
        with socket.socket() as connection:
            if connection.connect_ex(('127.0.0.1', port)) == 0:
                raise SystemExit(f'Cổng {port} đang được dùng; script không tự tắt process khác.')
    if not (ROOT / 'frontend/node_modules').is_dir():
        raise SystemExit('Chạy npm --prefix frontend ci trước.')
    environment = dict(os.environ)
    env_file = ROOT / 'backend/.env'
    if env_file.is_file():
        for raw_line in env_file.read_text(encoding='utf-8').splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, val = line.split('=', 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and not environment.get(key):
                environment[key] = val
    runtime = ROOT / 'backend/runtime'
    runtime.mkdir(parents=True, exist_ok=True)
    environment.update(GOPATH=str(runtime/'go-path'), GOCACHE=str(runtime/'go-cache'), GOMODCACHE=str(runtime/'go-mod'))
    environment['REPORT_API_URL'] = f'http://127.0.0.1:{args.api_port}'
    environment['REPORT_ALLOWED_ORIGINS'] = ','.join(f'http://{host}:{port}' for host in ['localhost', '127.0.0.1'] for port in [args.api_port, args.web_port])
    binary = runtime / 'reports-server'
    subprocess.run(['go', 'build', '-o', str(binary), './cmd/server'], cwd=ROOT/'backend', env=environment, check=True)
    processes = []
    try:
        processes.append(subprocess.Popen([str(binary), '-addr', f'127.0.0.1:{args.api_port}'], cwd=ROOT/'backend', env=environment, start_new_session=True))
        deadline = time.monotonic()+20
        ready = False
        while time.monotonic() < deadline:
            if processes[0].poll() is not None:
                raise SystemExit('API Go đã dừng trước khi sẵn sàng.')
            connection = http.client.HTTPConnection('127.0.0.1', args.api_port, timeout=1)
            try:
                connection.request('GET', '/api/health/ready')
                if connection.getresponse().status == 200:
                    ready = True
                    break
            except (OSError, http.client.HTTPException):
                pass
            finally:
                connection.close()
            time.sleep(.2)
        if not ready:
            raise SystemExit('API chưa sẵn sàng sau 20 giây.')
        processes.append(subprocess.Popen(['npm', 'run', 'dev', '--', '--port', str(args.web_port)], cwd=ROOT/'frontend', env=environment, start_new_session=True))
        print(f'Giao diện: http://127.0.0.1:{args.web_port}/\nAPI: http://127.0.0.1:{args.api_port}/api\nCtrl+C để dừng.', flush=True)
        while all(p.poll() is None for p in processes):
            time.sleep(.3)
        raise SystemExit('Một server đã dừng; đóng các process của phiên này.')
    except KeyboardInterrupt:
        print('\nĐang dừng ứng dụng local…', flush=True)
    finally:
        for process in processes:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
        for process in processes:
            try:
                process.wait(timeout=6)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


if __name__ == '__main__':
    main()
