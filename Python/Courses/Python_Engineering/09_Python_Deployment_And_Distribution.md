---
title: "09 — Deploying a Python Application"
aliases:
  - "Python deployment"
  - "Python distribution"
  - "Docker, server, wheel, PyInstaller"
tags:
  - python
  - python-engineering
  - packaging
  - deployment
  - docker
  - pyinstaller
---

# 09 — Deploying a Python Application

Deliver a price calculator to another environment and verify the same result through each chosen interface. The core reads a bundled resource, so an incomplete build fails visibly.

## 1. Choose the deliverable

| Recipient | Deliver | Verify |
| --- | --- | --- |
| Developer | Source, tests and lock | Fresh sync and tests |
| Compatible Python environment | Wheel and dependencies | Installed command |
| Offline machine | Wheelhouse | Installation with index access disabled |
| HTTP client | Running service | Health check and a real calculation |
| Container host | Image | Mapped port and resource lookup |
| Desktop without Python | Platform-specific bundle | Launch on the target platform |

## 2. Create the project

```bash
mkdir -p "$LAB/09/src/delivery_demo/data"
cd "$LAB/09"
echo 'Calculate delivery quotes in integer minor units.' > README.md
uv python pin 3.12
```

Save these files. Click belongs to the base installation. The `server` extra adds FastAPI and Uvicorn. The `build-exe` group supplies build tools.

### `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "delivery-demo"
version = "0.1.0"
requires-python = ">=3.12,<3.14"
dependencies = ["click>=8.1,<9"]

[project.optional-dependencies]
server = ["fastapi>=0.115,<1", "uvicorn>=0.30,<1"]

[project.scripts]
delivery-quote = "delivery_demo.cli:main"

[dependency-groups]
build-exe = ["pyinstaller>=6,<7"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
delivery_demo = ["data/*.json"]
```

### `src/delivery_demo/__init__.py`

```python
"""Delivery course example."""
```

### `src/delivery_demo/core.py`

```python
import json
from importlib.resources import files

def quote(qty: int, unit_price: int) -> dict[str, int | str]:
    if qty < 1 or unit_price < 0:
        raise ValueError("qty must be positive and unit_price non-negative")

    metadata = json.loads(
        files("delivery_demo")
        .joinpath("data", "metadata.json")
        .read_text(encoding="utf-8")
    )

    return {
        "qty": qty,
        "unit_price": unit_price,
        "total": qty * unit_price,
        "unit": metadata["unit"],
    }
```

### `src/delivery_demo/data/metadata.json`

```json
{"unit": "minor-units"}
```

### `src/delivery_demo/cli.py`

```python
import json
import click

from .core import quote

@click.command()
@click.argument("qty", type=click.IntRange(min=1))
@click.argument("unit_price", type=click.IntRange(min=0))
def main(qty: int, unit_price: int) -> None:
    click.echo(json.dumps(quote(qty, unit_price)))
```

### `src/delivery_demo/api.py`

```python
from fastapi import FastAPI, Query

from .core import quote

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/quote")
def get_quote(
    qty: int = Query(ge=1),
    unit_price: int = Query(ge=0),
):
    return quote(qty, unit_price)
```

### `freeze.py`

```python
from delivery_demo.cli import main

if __name__ == "__main__":
    main()
```

## 3. Reproduce the result outside the source tree

```bash
uv lock
uv run --locked delivery-quote 3 1250
uv build
uv venv --python 3.12 "$LAB/check09"
uv pip install --python "$LAB/check09/bin/python" dist/*.whl
cd "$LAB"
check09/bin/delivery-quote 3 1250
```

```json
{"qty": 3, "unit_price": 1250, "total": 3750, "unit": "minor-units"}
```

The `unit` field proves that the installed program can read its packaged JSON file. The computed total tests the application logic.

## Practice

Return to `$LAB/09`. Pick a different delivery route and compare the total and unit with the result above.

- [[Python_Wheelhouse|Install without a package index]].
- [[Python_Linux_Service|Run the local API as a Linux service]].
- [[Python_Docker_Deployment|Build and inspect a Docker image]].
- [[PyInstaller|Bundle the CLI for a machine without Python]].

The original lab tested the local command and API. Docker and a remote server deployment were not run. Treat those paths as procedures to validate on the intended host.

[[00_Python_Engineering_Index|Course index]] · [[08_Python_Versions_And_Isolated_Tools|Previous · Python Versions and Isolated Tools]] · [[10_Python_Capstone_Project|Next · Sales Report CLI]]

> [!note]- Sources and further reading
> - [Python Packaging User Guide: Packaging Python projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
> - [PyPA: Using TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/)
> - [pip: Secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/)
> - [pip: download](https://pip.pypa.io/en/stable/cli/pip_download/)
> - [uv: Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
> - [uv: Docker integration](https://docs.astral.sh/uv/guides/integration/docker/)
> - [uv: CLI reference](https://docs.astral.sh/uv/reference/cli/)
> - [FastAPI: Deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/)
> - [Uvicorn: Settings](https://www.uvicorn.org/settings/)
> - [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
> - [systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)
> - [Docker: Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
> - [Docker: Multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
> - [Docker: Publishing ports](https://docs.docker.com/engine/network/port-publishing/)
> - [Docker: Storage](https://docs.docker.com/engine/storage/)
> - [Docker: Compose](https://docs.docker.com/compose/)
> - [PyInstaller: Manual](https://pyinstaller.org/en/stable/)
> - [PyInstaller: Operating mode](https://pyinstaller.org/en/stable/operating-mode.html)
> - [PyInstaller: Usage](https://pyinstaller.org/en/stable/usage.html)
