---
title: "Packaging a Python API with Docker"
aliases: []
tags:
  - python
  - packaging
  - docker
  - deployment
---

# Packaging a Python API with Docker

Build the delivery demo’s API in a separate stage, then copy the installed environment into a runtime image with the same Python base and filesystem paths. This example assumes Docker with BuildKit and the lesson 09 source, README and lock file.

## 1. Define the build context

Save `.dockerignore` with at least the following exclusions. Inspect the directory for credentials before sending any build context.

```dockerignore
.venv
.git
__pycache__
**/__pycache__
*.pyc
**/*.egg-info
build
dist
.pytest_cache
.ruff_cache
.env
.env.*
!.env.example
```

Save the following as `Dockerfile`. The dependency layer uses the lock before source code is copied, so editing a module need not trigger a full dependency install.

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

FROM base AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --python /usr/local/bin/python \
      --no-default-groups --extra server --no-install-project --no-editable

COPY README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --python /usr/local/bin/python \
      --no-default-groups --extra server --no-editable

FROM base AS runtime
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY --from=builder /app/.venv /app/.venv
USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]

CMD ["/app/.venv/bin/python", "-m", "uvicorn", "delivery_demo.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 2. Build and verify

The original lab did not run Docker. Check that the specified image tags are available and match the lock’s uv requirements before building.

```bash
docker build -t delivery-api:0.1.0 .
docker run --rm -d --name delivery-lab -p 127.0.0.1:18766:8000 delivery-api:0.1.0
docker logs delivery-lab
curl -fsS http://127.0.0.1:18766/health
curl -fsS 'http://127.0.0.1:18766/quote?qty=3&unit_price=1250'
```

Wait for Uvicorn to start before probing. Expect `ok` and a total of `3750`. The app listens on port 8000 in the container, while the host publishes port 18766 only on loopback.

> [!warning]
> Stopping this disposable container also removes it because of `--rm`. Store any required persistent data outside its writable layer.

```bash
docker stop delivery-lab
```

Practice in [[09_Python_Deployment_And_Distribution|Deploying a Python Application]].

[[00_Python_Index|Python index]]
