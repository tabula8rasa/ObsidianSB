---
title: "02. Docker Engine Daemon"
aliases:
  - "dockerd"
tags:
  - docker
---

# 02. Docker Engine Daemon

Trace how `dockerd`, the long-running server behind the Docker API, translates one command into work for the runtime and the network subsystem.

```bash
docker run -p 8080:80 --memory=512m myapp
```

This example assumes a local image named `myapp`. Publishing without a host address can expose the port on all host interfaces. For a local test, use `-p 127.0.0.1:8080:80`.

## Who handles each option?

The daemon resolves the image and combines its defaults with the requested command, environment, volumes and network attachments. It manages containers, images, networks, volumes, build coordination, authentication and configuration.

| Request | How it takes effect |
| --- | --- |
| `--memory=512m` | The Open Container Initiative (OCI) runtime configuration carries a 512 MiB resource limit. A Linux control group enforces it. |
| Network isolation | The runtime creates or joins a network namespace. |
| `-p 8080:80` | Docker configures host forwarding to container port 80 through network address translation (NAT), firewall rules or a proxy as appropriate. |

Publishing a port requires host networking work beyond the settings in `config.json`. See [[17_Docker_Networking|Docker networking]].

```text
dockerd → containerd → containerd-shim-runc-v2 → runc
```

Docker-specific management stays in `dockerd`. [[07_Docker_containerd|containerd]] manages content and the container lifecycle. [[11_Docker_runc|runc]] performs low-level process setup.

## Find the daemon

On the Linux host, check the process and, on systems using systemd, its service.

```bash
ps -ef | grep '[d]ockerd'
systemctl status docker
docker info --format '{{.DockerRootDir}}'
```

Look for a running daemon and compare the reported data root with the usual `/var/lib/docker`. Configuration typically lives in `/etc/docker` and live state in `/run/docker`. With the containerd image store, much of the image data can live under `/var/lib/containerd`. See [[21_Docker_Host_Directories|Docker host directories]].

---

[[00_Docker_Index|Course index]] · [[01_Docker_CLI|← 01. Docker CLI]] · [[03_Docker_Buildx|03. Docker Buildx →]]
