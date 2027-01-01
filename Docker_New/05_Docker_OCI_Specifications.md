---
title: "05. OCI Specifications in Docker"
aliases:
  - "Open Container Initiative"
tags:
  - docker
---

# 05. OCI Specifications in Docker

Distinguish the image a registry distributes from the runtime bundle a process needs. The **Open Container Initiative (OCI)** defines specifications that let separate tools exchange these objects.

| Specification | Question it answers |
| --- | --- |
| Image | How do manifests, configuration, layers, digests and media types describe an image? |
| Distribution | How can clients push and pull content through a registry? |
| Runtime | What does a runtime need to create and manage a container? |

## Follow one image

A manifest references its configuration and ordered [[06_Docker_Filesystem_Layers_And_Rootfs|filesystem layers]] by digest. Here the digest values are abbreviated. The [[08_Docker_Content_Store_Theory|containerd content store]] can hold each object separately.

```text
image manifest
├── config
└── layers
    ├── sha256:A
    ├── sha256:B
    └── sha256:C
```

BuildKit turns the Dockerfile into an image. At container creation, containerd and a snapshotter prepare a filesystem. The runtime receives that filesystem and a per-container configuration in a **runtime bundle**.

```text
bundle/
├── config.json
└── rootfs/
```

## Compare the configurations

Image defaults include `Cmd`, `Entrypoint`, `Env`, `WorkingDir` and `User`. Docker combines them with command-line overrides, mounts, resource limits, security defaults and other runtime decisions.

The bundle's `config.json` describes `process.args`, `process.env`, `process.cwd`, user and group IDs, the root filesystem, mounts, namespaces, control group resources, capabilities, system call filtering (seccomp) and the hostname. [[11_Docker_runc|runc]] implements runtime operations including `create`, `start`, `kill` and `delete`.

For example, in `docker run -p 8080:80 …`, the runtime can join a network namespace. [[17_Docker_Networking|Docker networking]] connects virtual Ethernet interfaces to a bridge, assigns addresses, sets routes and configures firewall rules, address translation and an optional proxy.

## Test a command override

With Alpine available locally, inspect the default command before and after a one-off run. The temporary container is removed on exit.

```bash
docker image inspect alpine --format '{{json .Config.Cmd}}'
docker run --rm alpine echo hello
docker image inspect alpine --format '{{json .Config.Cmd}}'
```

The process prints `hello`. The two inspections return the same default because the override belongs to this container.

---

[[00_Docker_Index|Course index]] · [[04_Docker_BuildKit|← 04. Building Images with BuildKit]] · [[06_Docker_Filesystem_Layers_And_Rootfs|06. Filesystem Layers and the Container Root Filesystem →]]
