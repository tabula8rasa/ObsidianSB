#!/usr/bin/env fish

set -l lab (path resolve (status filename))
cd (path dirname "$lab"); or exit 1

python -m venv .venv; or exit 1
source .venv/bin/activate.fish; or exit 1
python -m pip install --quiet --disable-pip-version-check uvicorn fastapi; or exit 1

exec python -c '
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser

pages = {5501: "all.html", 5502: "none.html", 5503: "part.html"}
frontends = {}
backend = None
stop_signal = None


def request_stop(signum, frame):
    global stop_signal
    stop_signal = signum


def wait_for_port(process, port):
    deadline = time.monotonic() + 20
    while stop_signal is None and process.poll() is None:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return
        except OSError:
            if time.monotonic() >= deadline:
                raise SystemExit(f"Порт {port} недоступен.")
            time.sleep(0.1)
    if stop_signal is not None:
        raise SystemExit(128 + stop_signal)
    if process is backend:
        raise SystemExit(process.returncode)
    raise SystemExit(f"Не удалось запустить frontend на порту {port}. Проверьте, свободен ли порт.")


def open_pages():
    for port, page in pages.items():
        if stop_signal is not None or backend.poll() is not None:
            return
        webbrowser.open_new_tab(f"http://localhost:{port}/{page}")


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    signal.signal(sig, request_stop)

try:
    for port in pages:
        frontends[port] = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_for_port(frontends[port], port)

    # Uvicorn shares the calling terminal and receives Ctrl+C directly.
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend:app", "--port", "8888"]
    )
    wait_for_port(backend, 8888)
    threading.Thread(target=open_pages, daemon=True).start()

    while backend.poll() is None and stop_signal is None:
        time.sleep(0.1)
    if stop_signal is not None:
        raise SystemExit(128 + stop_signal)
    raise SystemExit(backend.returncode)
finally:
    if backend is not None:
        stop(backend)
    for process in frontends.values():
        stop(process)
'
