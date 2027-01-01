---
title: "21. Docker Host Directories"
aliases:
  - "Docker Engine Paths on Linux"
tags:
  - docker
---

# 21. Docker Host Directories

Locate Docker data on a Linux host by asking who owns it and whether it must survive a daemon restart. These paths describe a typical rootful installation with a containerd image store. Configuration and storage drivers can change them.

## The four main directories

| Owner | Persistent data | Live state |
| --- | --- | --- |
| Docker Engine | `/var/lib/docker` holds Docker metadata, volumes, network and build state. | `/run/docker` holds temporary daemon state. |
| containerd | `/var/lib/containerd` holds OCI content, image metadata, unpacked snapshots and plugin data. | `/run/containerd` holds Runtime v2 tasks, shim state, bundles, rootfs mount points, sockets and process ID or state files. |

For example, look for stored layer bytes under `/var/lib/containerd`. To investigate a live mount, start with the process's mount table. A mount can also appear under a persistent directory while the container runs.

## Configuration, logs and kernel interfaces

| Path | What to look for |
| --- | --- |
| `/etc/docker` | Docker daemon configuration |
| `/etc/containerd` | containerd configuration |
| `~/.docker` | The current user's CLI configuration |
| `/var/log/journal` | Persistent logs when journald stores them here |
| `/var/lib/buildkit` | Possible persistent root for a separate `buildkitd` |
| `/proc` | Process IDs, namespaces, mount information, control groups and process roots |
| `/sys` | Kernel, system and device information |
| `/sys/fs/cgroup` | Virtual filesystem for control groups |
| `/dev` | Host device interfaces |

Rootless Docker typically uses user-specific paths such as `~/.local/share/docker` for data, `~/.config/docker` for daemon configuration and `/run/user/$UID` for runtime files.

## Check the data root

Run these read-only checks on the engine host.

```bash
docker info --format '{{.DockerRootDir}}'
ls -ld /var/lib/docker /var/lib/containerd /run/docker /run/containerd
head -n 3 /proc/self/mountinfo
```

Compare Docker's reported root with the first row of the table. The mount records describe the reading process's view. A separate containerd root will not appear in the Docker root value. A missing directory can reflect a different configuration or an inactive service.

---

[[00_Docker_Index|Course index]] · [[20_Docker_Compose|← 20. Docker Compose]] · [[22_Docker_Build_Pull_And_Run|22. The Docker Build, Pull and Run Lifecycle →]]
