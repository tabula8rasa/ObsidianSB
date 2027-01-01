---
title: "11. Running an OCI Bundle with runc"
aliases:
  - "runc"
tags:
  - docker
  - oci
---

# 11. Running an OCI Bundle with runc

**`runc`** is a low-level Open Container Initiative (OCI) runtime. Use it to turn a runtime configuration and a root filesystem into an ordinary Linux process.

## What runc receives

```text
OCI bundle/
├── config.json
└── rootfs/
```

In this example, `rootfs/` becomes the process's `/`. The [[05_Docker_OCI_Specifications|OCI]] configuration in `config.json` supplies the rest.

| Setting | What it controls |
| --- | --- |
| Process arguments, environment and working directory | Which program starts and what it inherits |
| User and group IDs (UID and GID), capabilities | Process identity and privileges |
| Namespaces, hostname and mounts | Which resources and files the process sees |
| Control group resources and resource limits (`rlimits`) | Group and process limits |
| Secure computing mode (`seccomp`) | Which system calls the process can make |

In `runc run ubuntu:latest`, the argument occupies the **container ID** position. It cannot trigger an image pull. Docker and containerd acquire and unpack images before the runtime needs the files.

## From configuration to process

The following model groups the work that `runc` performs through [[12_Docker_libcontainer|libcontainer]] and [[16_Docker_Linux_Kernel_Primitives|Linux kernel primitives]]. The exact order depends on the settings.

1. Read `config.json` and prepare or join [[14_Docker_Linux_Namespaces|namespaces]].
2. Set up [[09_Docker_Snapshotter_And_OverlayFS_Theory|mounts and the root filesystem]] and configure [[15_Docker_cgroups|control groups]].
3. Switch the process to its new root (see [[13_Docker_chroot|root directory isolation]]). Apply the requested identity, capabilities, system call filters and resource limits.
4. Call `execve` to replace the process image with the application.

## Lifecycle commands

| Command | Purpose |
| --- | --- |
| `runc create`, `runc start` | Create the container, then start its application |
| `runc run` | Combine creation and startup |
| `runc state`, `runc list` | Inspect one container or list containers |
| `runc exec`, `runc kill` | Start an extra process or send a signal |
| `runc delete` | Remove container state after exit |

Under Docker, the [[10_Docker_Runtime_Shim|runtime shim]] handles ongoing supervision. A foreground `runc run` can stay attached until the program exits without acting as a daemon.

## Practice

On a Linux test host with Docker, `runc`, `jq` and administrator access, use a fresh directory and unused names `runc-rootfs` and `demo`.

### 1. Export BusyBox

```bash
mkdir -p ~/runc-demo/rootfs
cd ~/runc-demo
```

> [!warning] The extraction runs as root and can overwrite files in `rootfs/`. Use an empty directory and a trusted image. The final command removes the temporary container. Stop if creation fails.

```bash
docker pull busybox
docker create --name runc-rootfs busybox
docker export runc-rootfs | sudo tar -C rootfs -xf -
docker rm runc-rootfs
```

### 2. Generate and inspect the configuration

```bash
runc spec
jq '.process' config.json
jq '.root' config.json
jq '.linux.namespaces' config.json
jq '.linux.resources' config.json
jq '.mounts' config.json
```

Find the shell in `.process.args` and confirm that `.root.path` points to `rootfs`. Start the bundle and leave the shell open.

```bash
sudo runc run demo
```

### 3. Compare the two views

In the BusyBox shell, run `echo $$`. In another host terminal, inspect the same process by its host process ID (PID).

```bash
PID=$(sudo runc state demo | jq -r '.pid')
echo "$PID"
sudo readlink /proc/$PID/ns/pid
sudo readlink /proc/$PID/ns/net
sudo readlink /proc/$PID/ns/mnt
sudo readlink /proc/$PID/ns/uts
cat /proc/$PID/cgroup
```

**Check.** With a private PID namespace, the shell can have PID `1` inside and PID `23456` on the host. Your host number will vary. Each `readlink` reports a namespace identifier, while `cgroup` reports group membership. Type `exit` in BusyBox to end the experiment.

---

[[00_Docker_Index|Course index]] · [[10_Docker_Runtime_Shim|← 10. The containerd Runtime Shim]] · [[12_Docker_libcontainer|12. How runc Uses libcontainer →]]
