---
title: "22. The Docker Build, Pull and Run Lifecycle"
aliases:
  - "Docker Image and Container Lifecycle"
tags:
  - docker
---

# 22. The Docker Build, Pull and Run Lifecycle

Trace which objects exist before a container starts and which belong to that particular run. Building and pulling are two ways to obtain an image. Running supplies the writable filesystem and process.

## 1. Build an image

```text
Dockerfile → Buildx → BuildKit → build steps
                                   ↓
               filesystem layers + image config + manifest → image
```

`RUN`, `COPY` and `ADD` can change files. `CMD`, `ENTRYPOINT`, `ENV` and `USER` mainly set image defaults. See [[04_Docker_BuildKit|BuildKit caching]].

## 2. Pull and unpack an image

A registry supplies the manifest, configuration and layers, possibly through a multi-platform index. The [[08_Docker_Content_Store_Theory|content store]] commits the blobs under a path such as `/var/lib/containerd/io.containerd.content.v1.content/blobs/sha256/`.

```text
layer blobs → unpack through snapshotter → committed image snapshots
```

Compressed blobs and unpacked snapshots can occupy disk space at the same time. The image can have both representations before the first container starts.

## 3. Run a process

Once the image is available, Docker needs no Dockerfile. Two inputs come together at runtime.

```text
image snapshot chain → new writable snapshot → mount specification
                                                     ↓
                                              OverlayFS rootfs
image config + docker run options + defaults → OCI runtime config
```

containerd passes the task to `containerd-shim-runc-v2`, which invokes `runc`. The runtime arranges mounts, namespaces and a control group, then launches the application with `execve()`.

The writable snapshot belongs to the container and can be allocated at creation. Starting adds the live task, shim, mounted root filesystem and process. By default the process uses isolated namespaces and a container-specific control group.

## 4. Compare stopping and removing

With a free name `lifecycle-demo`, create a temporary Alpine container and write a file into its writable layer.

```bash
docker pull alpine
docker run -d --name lifecycle-demo alpine sleep 600
docker exec lifecycle-demo sh -c 'echo retained > /tmp/example'
docker stop lifecycle-demo
docker inspect --format '{{.State.Status}}' lifecycle-demo
docker start lifecycle-demo
docker exec lifecycle-demo cat /tmp/example
```

Expect `exited` after the stop and `retained` after the restart. Stopping ends execution and leaves the container's writable state available.

> [!warning] Removing the demo discards its writable layer, including the example file.

```bash
docker stop lifecycle-demo
docker rm lifecycle-demo
docker image inspect alpine --format '{{.Id}}'
```

The image ID remains available. Shared data stays in use as long as images or containers reference it.

---

[[00_Docker_Index|Course index]] · [[21_Docker_Host_Directories|← 21. Docker Host Directories]]
