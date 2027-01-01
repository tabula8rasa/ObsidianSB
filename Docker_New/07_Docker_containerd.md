---
title: "07. How Docker Uses containerd"
aliases:
  - "containerd Daemon"
tags:
  - docker
---

# 07. How Docker Uses containerd

Use containerd to distinguish stored container metadata from a live task. A **container** describes configuration and associated resources. A **task** represents execution, including the application process.

```text
dockerd → containerd → containerd-shim-runc-v2 → runc
```

## Follow a start request

1. containerd locates the image metadata and the content it references. The [[08_Docker_Content_Store_Theory|content store]] holds OCI blobs, including compressed layers.
2. The [[09_Docker_Snapshotter_And_OverlayFS_Theory|snapshotter]] provides mountable, unpacked image data and prepares a writable snapshot. It returns a mount specification.
3. The runtime integration prepares the configuration and environment. Runtime v2 starts a [[10_Docker_Runtime_Shim|shim]] that invokes runc and stays available for task operations after startup.

containerd also manages namespaces, shims and garbage collection. Its persistent root is typically `/var/lib/containerd`. Live runtime state usually goes under `/run/containerd`.

## Compare objects on the host

On a Linux host with a systemd-managed containerd service and the `ctr` client, check the service and list the objects Docker manages.

```bash
ps -ef | grep '[c]ontainerd'
systemctl status containerd
sudo ctr -n moby containers ls
sudo ctr -n moby tasks ls
```

Docker commonly uses the `moby` containerd namespace. It groups API objects independently of Linux process namespaces. Match the ID of a running container across the lists. The task row adds a process ID and execution status. The lists can differ because a metadata object can exist without a live process. If both are empty, check that `ctr` addresses the same daemon and namespace as Docker.

---

[[00_Docker_Index|Course index]] · [[06_Docker_Filesystem_Layers_And_Rootfs|← 06. Filesystem Layers and the Container Root Filesystem]] · [[08_Docker_Content_Store_Theory|08. The containerd Content Store →]]
