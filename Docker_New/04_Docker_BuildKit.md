---
title: "04. Building Images with BuildKit"
aliases:
  - "Docker BuildKit"
tags:
  - docker
---

# 04. Building Images with BuildKit

Predict which build steps BuildKit can reuse when you edit a Python application. Start with a project containing `main.py`, `requirements.txt` and this Dockerfile.

```dockerfile
FROM python:3.12-alpine

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

## What each step produces

[[03_Docker_Buildx|Buildx]] submits the build. BuildKit runs `pip` against the entire filesystem available at that step, including Python and the copied requirements. The resulting layer records **only the filesystem changes**. The exported image pairs the layers with configuration through a manifest.

| Instruction | Effect |
| --- | --- |
| `COPY`, `ADD`, `RUN` | Can add, replace or remove files. The result is a [[06_Docker_Filesystem_Layers_And_Rootfs|filesystem changeset]]. |
| `CMD`, `ENTRYPOINT`, `ENV`, `USER` | Set configuration defaults. For example, `CMD` records the command to run later. |
| `WORKDIR` | Sets the working directory and can create it if missing. |

## Test the cache

Build once, edit only `main.py` and repeat the same command.

```bash
docker build --progress=plain -t cache-demo .
```

With the same builder, base and available cache, look for `CACHED` on the dependency installation. The simplified graph groups the unchanged base and working directory as A.

```text
A (base) → B (requirements) → C (dependencies) ─┬→ D1 (old source)
                                                └→ D2 (new source)
```

Copying the dependency list before the rest of the source keeps edits to `main.py` out of the inputs to `pip install`. Changing `requirements.txt` invalidates that step too.

The result is an [[05_Docker_OCI_Specifications|OCI image]]. At [[22_Docker_Build_Pull_And_Run|run time]], containerd and runc use that image to start the process.

---

[[00_Docker_Index|Course index]] · [[03_Docker_Buildx|← 03. Docker Buildx]] · [[05_Docker_OCI_Specifications|05. OCI Specifications in Docker →]]
