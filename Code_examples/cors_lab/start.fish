#!/usr/bin/env fish

set -l lab (path resolve (status filename))
cd (path dirname "$lab"); or exit 1

# Use a new OS window for every server, even if a terminal is already open.
set -l terminal
for candidate in konsole gnome-terminal kitty alacritty foot wezterm xfce4-terminal xterm
    if command -q $candidate
        set terminal $candidate
        break
    end
end

if not set -q terminal[1]
    echo "Не найден терминал. Поддерживаются Konsole, GNOME Terminal, Kitty, Alacritty, Foot, WezTerm, Xfce Terminal и XTerm." >&2
    exit 1
end

python -m venv .venv; or exit 1
.venv/bin/python -m pip install uvicorn fastapi; or exit 1

function start_server --inherit-variable terminal --argument-names server
    # Keep the interactive shell and its virtual environment after Ctrl+C.
    set -l directory (string escape -- "$PWD")
    set -l launch fish -i -C "cd $directory; and source .venv/bin/activate.fish; and $server"

    switch $terminal
        case konsole
            konsole --separate -e $launch &
        case gnome-terminal
            gnome-terminal --window -- $launch &
        case kitty foot
            command $terminal $launch &
        case wezterm
            wezterm start --always-new-process -- $launch &
        case xfce4-terminal
            xfce4-terminal --window --execute $launch &
        case alacritty xterm
            command $terminal -e $launch &
    end
    disown $last_pid 2>/dev/null
end

start_server 'python -m uvicorn backend:app --port 8888'
start_server 'python -m http.server 5501'
start_server 'python -m http.server 5502'
start_server 'python -m http.server 5503'

# Wait for all four listeners before opening the pages.
python -c '
import socket
import time
import webbrowser

pages = {5501: "all.html", 5502: "none.html", 5503: "part.html"}
deadline = time.monotonic() + 20
for port in (8888, *pages):
    while True:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                break
        except OSError:
            if time.monotonic() >= deadline:
                raise SystemExit(f"Порт {port} недоступен. Проверьте логи в окне сервера.")
            time.sleep(0.2)

for port, page in pages.items():
    url = f"http://localhost:{port}/{page}"
    if not webbrowser.open_new_tab(url):
        print(f"Не удалось открыть {url}")
'
