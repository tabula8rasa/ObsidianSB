---
title: "06. Filesystem Layers and the Container Root Filesystem"
aliases:
  - "Docker Layers and rootfs"
tags:
  - docker
---

# 06. Filesystem Layers and the Container Root Filesystem

Follow a file from an image layer to the path a process opens under `/`. A **layer** records filesystem changes. The **root filesystem** (`rootfs`) is the tree the process sees after those changes have been applied.

## What a layer contains

```dockerfile
FROM python:3.12-alpine

COPY requirements.txt .
RUN pip install -r requirements.txt
```

Suppose the requirements include FastAPI. The installer sees the entire current root filesystem. Its layer contains the resulting changes, including paths such as these.

```text
/usr/local/lib/python.../site-packages/fastapi/
/usr/local/lib/python.../site-packages/pydantic/
/usr/local/lib/python.../site-packages/starlette/
```

An OCI layer is usually a compressed tar archive with files, directories, symbolic links, metadata and deletion markers. Commands such as `pip install fastapi` and `COPY main.py` have already run. Applying the layer restores their results without rerunning them or storing another copy of the Python and Alpine base.

## Apply changes in order

If A is the base, B records dependency changes relative to A. C records source changes relative to A+B. Two cases show why order matters.

| Path in A | Entry in B | Result in A+B |
| --- | --- | --- |
| `/etc/app.conf` contains `MODE=dev` | `/etc/app.conf` contains `MODE=prod` | The process reads `MODE=prod`. |
| `/app/old.py` | `/app/.wh.old.py` | The whiteout hides `old.py`. |

The whiteout name is the OCI archive representation. The snapshotter can translate it into a filesystem-specific marker during unpacking.

## From archive to mount

On the example host, the [[08_Docker_Content_Store_Theory|content store]] keeps blobs under `/var/lib/containerd/io.containerd.content.v1.content/blobs/sha256/`. Unpacking applies the layers to snapshots. With the [[09_Docker_Snapshotter_And_OverlayFS_Theory|OverlayFS snapshotter]], the runtime combines the resulting directories into a mount.

```text
shared image snapshots (lower) + writable container snapshot (upper)
                              ↓
                        OverlayFS mount
                              ↓
                       rootfs seen as /
```

Think of `mount /dev/sdb1 /mnt/disk`. The files become visible at the mount point without being copied there. Similarly, the merged root can look complete even when the backing data is shared.

## Estimate the storage for two containers

| Image data | Example size |
| --- | ---: |
| Python and Alpine | 300 MB |
| Dependencies | 400 MB |
| Application | 20 MB |
| Total | 720 MB |

Both containers can share the same 720 MB of unpacked lower data. Each adds its own writable upper directory. This estimate excludes compressed blobs, metadata and other mounts.

```text
container 1 = shared image + upper1
container 2 = shared image + upper2
```

When the process opens `/usr/bin/python`, OverlayFS searches from the top down for the visible entry. A write to an existing lower file normally triggers **copy-up** into that container's upper directory. The [[14_Docker_Linux_Namespaces|mount namespace]] determines which mounts the process sees. OverlayFS determines how the directories within this mount combine.

## Check the two views

Assume both containers start with `MODE=prod` from B. Container 1 writes `MODE=test` to the same path without a volume or bind mount. Predict what each process reads.

Container 1 sees `MODE=test` in its upper directory. Container 2 still reads `MODE=prod` from the shared image. Only the modified file needs a private copy in this example.

---

[[00_Docker_Index|Course index]] · [[05_Docker_OCI_Specifications|← 05. OCI Specifications in Docker]] · [[07_Docker_containerd|07. How Docker Uses containerd →]]
