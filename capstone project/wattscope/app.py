"""Run this file to open WattScope in a browser."""
import argparse
from http.client import HTTPConnection, HTTPException
import os
from pathlib import Path
import socket
import subprocess
import sys
import time


APP_FILE = Path(__file__).resolve()
APP_DIR = APP_FILE.parent
LOCAL_HOST = '127.0.0.1'
# Change this marker when an older background server cannot serve the updated dashboard.
READY_RESPONSE = b'wattscope-historical-evaluation-ready\n'


def project_python():
    interpreter = Path('Scripts/python.exe') if os.name == 'nt' else Path('bin/python')
    for environment in (APP_DIR / '.venv', APP_DIR.parent / '.lstm-env'):
        candidate = environment / interpreter
        if candidate.is_file():
            return candidate
    return sys.executable


def is_wattscope(port):
    connection = HTTPConnection(LOCAL_HOST, port, timeout=0.4)
    try:
        connection.request('GET', '/api/health')
        response = connection.getresponse()
        return response.status == 200 and response.read(64) == READY_RESPONSE
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def pick_port(first_port):
    for port in range(first_port, min(first_port + 10, 65536)):
        if is_wattscope(port):
            return port, True
        with socket.socket() as listener:
            if os.name == 'nt':
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                listener.bind((LOCAL_HOST, port))
            except OSError:
                continue
            return port, False
    raise RuntimeError(f'No free local port near {first_port}.')


def worker_command(host, port, prepare=False):
    command = [str(project_python()), '-u', str(APP_FILE), '--worker', '--host', host, '--port', str(port)]
    if prepare:
        command.append('--prepare')
    return command


def launch_background(port):
    log_dir = APP_DIR / '.cache'
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f'server-{port}.log'
    detached = (
        {'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == 'nt' else {'start_new_session': True}
    )
    with log_path.open('ab') as log:
        process = subprocess.Popen(worker_command(LOCAL_HOST, port), cwd=APP_DIR,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log, **detached)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if is_wattscope(port):
            return
        if process.poll() is not None:
            break
        time.sleep(0.15)
    if process.poll() is None:
        process.terminate()
    raise RuntimeError(f'WattScope could not start. See {log_path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default=8000, type=int)
    parser.add_argument('--host', default=LOCAL_HOST)
    parser.add_argument('--prepare', action='store_true', help='Build and validate the local panel index.')
    parser.add_argument('--foreground', action='store_true', help='Show server logs in the current terminal.')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    options = parser.parse_args()
    if not 1 <= options.port <= 65535:
        parser.error('Choose a port between 1 and 65535.')

    if options.worker:
        from server import app, panel

        if options.prepare:
            data = panel()
            print(f'Indexed {len(data.buildings)} buildings and {data.test_rows:,} test rows.')
        else:
            app.run(host=options.host, port=options.port, debug=False, use_reloader=False)
        return 0

    if options.prepare or options.foreground or options.host != LOCAL_HOST:
        return subprocess.call(worker_command(options.host, options.port, options.prepare), cwd=APP_DIR)

    try:
        port, already_running = pick_port(options.port)
        if not already_running:
            print('Starting WattScope...', flush=True)
            launch_background(port)
    except (OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1

    print(f'\nOpen WattScope: http://{LOCAL_HOST}:{port}/\n')
    print('WattScope is running in the background. You can close this terminal.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
