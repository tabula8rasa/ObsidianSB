---
title: "Docker Under the Hood"
aliases:
  - "Docker Architecture"
  - "Docker Course Index"
tags:
  - docker
---

# Docker Under the Hood

A Linux container runs ordinary processes on the host kernel. Follow `docker run nginx` from the command line to the process that serves requests, then trace the files it sees back to the image.

## Course map

Read in numerical order to follow Docker from the client down to Linux. The labs use recorded output from a Linux host running Docker Engine with the containerd image store, the OverlayFS snapshotter and runc. Other configurations can use different paths and components.

### Client and daemon

- [[01_Docker_CLI|01. Docker CLI]]
- [[02_Docker_Daemon|02. Docker Engine Daemon]]

### Building and describing images

- [[03_Docker_Buildx|03. Docker Buildx]]
- [[04_Docker_BuildKit|04. Building Images with BuildKit]]
- [[05_Docker_OCI_Specifications|05. OCI Specifications in Docker]]

### Layers, storage and mounts

- [[06_Docker_Filesystem_Layers_And_Rootfs|06. Filesystem Layers and the Container Root Filesystem]]
- [[07_Docker_containerd|07. How Docker Uses containerd]]
- [[08_Docker_Content_Store_Theory|08. The containerd Content Store]]
  - [[08_Docker_Content_Store_Exercises|Lab · Tracing a Docker Pull Through the Content Store]]
- [[09_Docker_Snapshotter_And_OverlayFS_Theory|09. The containerd Snapshotter and OverlayFS]]
  - [[09_Docker_Snapshotter_And_OverlayFS_Exercises|Lab · Inspect a Docker Container’s Root Filesystem]]

### Starting the process

- [[10_Docker_Runtime_Shim|10. The containerd Runtime Shim]]
- [[11_Docker_runc|11. Running an OCI Bundle with runc]]
- [[12_Docker_libcontainer|12. How runc Uses libcontainer]]

### Linux isolation and resource control

- [[13_Docker_chroot|13. Path Resolution with chroot]]
- [[14_Docker_Linux_Namespaces|14. Linux Namespaces and unshare]]
- [[15_Docker_cgroups|15. Resource Limits with cgroups]]
- [[16_Docker_Linux_Kernel_Primitives|16. Linux Kernel Primitives Behind Docker]]

### Networking, initialization and Compose

- [[17_Docker_Networking|17. Docker Networking]]
- [[18_Docker_Port_Proxy|18. Published Ports and docker-proxy]]
- [[19_Docker_Container_Init|19. docker-init and Tini]]
- [[20_Docker_Compose|20. Docker Compose]]

### Host inspection and lifecycle

- [[21_Docker_Host_Directories|21. Docker Host Directories]]
- [[22_Docker_Build_Pull_And_Run|22. The Docker Build, Pull and Run Lifecycle]]

## Start with Linux instead

The original reading order starts with the kernel and works back up to the client. Take each lab with its corresponding lesson, then return to the architecture below.

1. [[13_Docker_chroot|13 chroot]] → [[14_Docker_Linux_Namespaces|14 namespaces]] → [[15_Docker_cgroups|15 cgroups]] → [[16_Docker_Linux_Kernel_Primitives|16 kernel primitives]]
2. [[06_Docker_Filesystem_Layers_And_Rootfs|06 layers]] → [[09_Docker_Snapshotter_And_OverlayFS_Theory|09 OverlayFS]] → [[05_Docker_OCI_Specifications|05 OCI]]
3. [[12_Docker_libcontainer|12 libcontainer]] → [[11_Docker_runc|11 runc]] → [[10_Docker_Runtime_Shim|10 shim]] → [[08_Docker_Content_Store_Theory|08 content store]] → [[07_Docker_containerd|07 containerd]] → [[21_Docker_Host_Directories|21 host paths]]
4. [[17_Docker_Networking|17 networks]] → [[18_Docker_Port_Proxy|18 proxy]] → [[19_Docker_Container_Init|19 init]]
5. [[02_Docker_Daemon|02 daemon]] → [[01_Docker_CLI|01 CLI]] → [[04_Docker_BuildKit|04 BuildKit]] → [[03_Docker_Buildx|03 Buildx]] → [[22_Docker_Build_Pull_And_Run|22 lifecycle]] → [[20_Docker_Compose|20 Compose]]

## Docker architecture

The Docker command-line interface (CLI) sends requests to the engine. In the example below, `nginx` shares the host kernel but gets a separate filesystem view, network stack and process ID space. Control groups regulate resources. Capabilities and seccomp filters restrict what the process can do.

![[Pasted image 20260813153905.png|700]]

```text
Docker CLI
├── docker build → Buildx → BuildKit → OCI image
└── docker run   → Docker API → dockerd → containerd
                                          ├── content store → image blobs
                                          ├── snapshotter → rootfs mounts
                                          └── task → shim → runc
                                                              ↓
                                                         Linux kernel
                                                              ↓
                                                     nginx / Python / Bash
```

### Build the image

Buildx submits the Dockerfile and build context to BuildKit. Steps such as `RUN`, `COPY` and `ADD` produce filesystem changes. The Open Container Initiative (OCI) image manifest references the configuration and layers. The same image can supply many containers.

### Prepare the runtime bundle

At run time, Docker uses the existing image or pulls it if needed. The Dockerfile plays no further role. The content store holds the image bytes. The snapshotter prepares a writable snapshot on top of the unpacked image and returns mount instructions.

```text
bundle/
├── config.json
└── rootfs/    ← OverlayFS mount over image snapshots and a writable snapshot
    ├── bin
    ├── etc
    ├── lib
    ├── usr
    └── app
```

The bundle combines a runtime configuration with the mounted filesystem. A directory that looks like a full Linux installation can share its underlying files with other containers.

### Start and supervise the application

containerd starts `containerd-shim-runc-v2`. The shim invokes `runc`, which uses `libcontainer` to configure namespaces, control groups, mounts, capabilities and system call filters. The process calls `execve()` to run the application. The shim remains available to handle signals, input, output and exit status.

Docker networking connects virtual Ethernet interfaces to a bridge, sets routes and handles network address translation. A published port may also use `docker-proxy`. With `--init`, `docker-init` (Tini) takes process ID 1 and starts the application as its child. Compose coordinates these same operations for multiple services.

### Locate the state

| Lifetime or interface | Typical host paths | What to look for |
| --- | --- | --- |
| Survives daemon restarts | `/var/lib/docker`, `/var/lib/containerd` | Image blobs, metadata, unpacked snapshots and volumes |
| Live runtime state | `/run/docker`, `/run/containerd` | Sockets, tasks, shim state, bundles, mount points and process ID files |
| Kernel interfaces | `/proc`, `/sys`, `/sys/fs/cgroup`, `/dev` | Processes, mounts, device information and resource controls |

**Check your understanding.** Two containers start from the same image. Which parts can they share? Both can read the same immutable blobs and lower snapshots. Each normally has its own writable snapshot and process. Stopping one ends that process while leaving its writable changes available for a restart.

[[01_Docker_CLI|Start with the Docker CLI]] · [[13_Docker_chroot|Start with Linux]]
