---
title: "01. Docker CLI"
aliases:
  - "Docker Engine Client"
tags:
  - docker
---

# 01. Docker CLI

Use the Docker command-line interface (CLI) to send requests to Docker Engine. When you type `docker run alpine`, the client parses your arguments and asks the daemon to create and start a container.

## Follow the request

On a typical local Linux installation, the client talks to the Docker application programming interface (API) over a Unix socket. The runtime components further down the chain set up namespaces, control groups and the application process.

```text
docker → /run/docker.sock → dockerd → containerd → shim → runc
```

The client works with images, containers, networks, volumes, builds, contexts and plugins. These commands are independent examples. The build needs a Dockerfile in the current directory and the shell needs a running container named `container`.

```bash
docker run nginx
docker ps
docker pull alpine
docker build .
docker exec container sh
docker network ls
```

## Check which engine you are using

User settings live under `~/.docker`. Look there for `config.json`, contexts and registry credential settings. The daemon manages image data separately, as shown in [[21_Docker_Host_Directories|Docker host directories]].

```bash
docker context show
docker context inspect
ls -l /var/run/docker.sock
readlink -f /var/run
docker version
```

Compare the context endpoint with the socket path. On many systems `/var/run` resolves to `/run`. A remote context or an environment override such as `DOCKER_HOST` can point elsewhere. With a reachable [[02_Docker_Daemon|Docker daemon]], `docker version` reports both client and server details. The client can print its own version even if the server is unreachable.

---

[[00_Docker_Index|Course index]] · [[02_Docker_Daemon|02. Docker Engine Daemon →]]
