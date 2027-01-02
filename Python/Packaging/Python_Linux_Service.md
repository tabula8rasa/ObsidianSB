---
title: "Running a Python API with systemd"
aliases: []
tags:
  - python
  - packaging
  - deployment
  - systemd
---

# Running a Python API with systemd

Use a systemd user service to supervise a Python API independently of an interactive terminal. The example assumes a Linux user session with systemd and the delivery demo’s wheel.

## 1. Verify the release locally

Use a fresh release directory. From the project root run the following commands with Python 3.12 available.

```bash
base="$HOME/apps/delivery-demo"
release="$base/0.1.0"
mkdir -p "$release"
python3.12 -m venv "$release/.venv"
wheel=(dist/delivery_demo-*.whl)
"$release/.venv/bin/python" -m pip install "${wheel[0]}[server]"
"$release/.venv/bin/python" -m uvicorn delivery_demo.api:app --host 127.0.0.1 --port 18765
```

Open a second terminal and check both routes.

```bash
curl -fsS http://127.0.0.1:18765/health
curl -fsS 'http://127.0.0.1:18765/quote?qty=3&unit_price=1250'
```

Expect status `ok` and total `3750`. Stop the foreground process with Ctrl+C before starting the service.

## 2. Register a user unit

In the first terminal create the release pointer for the first installation and the unit directory.

```bash
ln -sT "$release" "$base/current"
mkdir -p ~/.config/systemd/user
```

Save `~/.config/systemd/user/delivery-demo.service`.

```ini
[Unit]
Description=Delivery demo API

[Service]
Type=simple
WorkingDirectory=%h/apps/delivery-demo/current
ExecStart=%h/apps/delivery-demo/current/.venv/bin/python -m uvicorn delivery_demo.api:app --host 127.0.0.1 --port 18765
Restart=on-failure
RestartSec=3
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user start delivery-demo.service
systemctl --user status delivery-demo.service
journalctl --user -u delivery-demo.service -n 30
```

Repeat both HTTP checks. A user service may stop after logout depending on host policy. Starting it once does not enable automatic startup. For an upgrade, keep the old release until the new pointer and restart have passed both probes. A code rollback cannot reverse database changes by itself.

The original lab tested the local API only. Validate systemd behavior on the target host.

Practice in [[09_Python_Deployment_And_Distribution|Deploying a Python Application]].

[[00_Python_Index|Python index]]
