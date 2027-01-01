---
title: "03. Docker Buildx"
aliases:
  - "Buildx Client"
tags:
  - docker
---

# 03. Docker Buildx

Use Buildx to select the builder that will execute a Docker build. Buildx is the client. [[04_Docker_BuildKit|BuildKit]] executes the build steps.

```text
Docker CLI → Buildx → BuildKit → image exporter → OCI image
```

## From a directory to an image

In a project containing a Dockerfile, the final `.` selects the current directory as the build context.

```bash
docker buildx build .
```

Buildx sends the build request, including the Dockerfile and context, to the builder. It also manages builder instances, target platforms for multi-platform builds and export options. The selected driver and output options determine whether an image appears in the local image store. For a single-platform build, use `--load` to request that explicitly.

## Identify the builder

```bash
docker buildx ls
docker buildx inspect
```

Find the selected builder in the list and match its name, driver and platforms to the inspection output. For a typical modern `docker build`, the same client and engine roles apply. Once the image exists, Buildx has no role in supervising the running container. Follow that handoff in [[22_Docker_Build_Pull_And_Run|build, pull and run]].

---

[[00_Docker_Index|Course index]] · [[02_Docker_Daemon|← 02. Docker Engine Daemon]] · [[04_Docker_BuildKit|04. Building Images with BuildKit →]]
