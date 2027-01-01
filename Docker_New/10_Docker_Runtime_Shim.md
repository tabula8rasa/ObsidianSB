---
title: "10. The containerd Runtime Shim"
aliases:
  - "containerd-shim-runc-v2"
tags:
  - docker
  - containerd
---

# 10. The containerd Runtime Shim

**`containerd-shim-runc-v2`** manages a running task on behalf of [[07_Docker_containerd|containerd]]. Its lifetime explains why the container can keep running after [[11_Docker_runc|runc]] disappears from the host process list.

## Startup and supervision

```text
containerd → shim → runc → container process
```

The shim invokes `runc` to create and start the process. Once those commands finish, the usual long-lived processes are `containerd`, the shim and the application.

The shim prepares the runtime filesystem, communicates with the runtime and handles task operations. It manages standard input and output streams, extra processes started through `exec`, signals and exit status.

## Where to look for live state

A typical runtime v2 task directory starts at the following path.

```text
/run/containerd/io.containerd.runtime.v2.task/
```

Docker commonly uses the `moby` namespace in containerd. Look under `moby/<task-id>/` for the runtime bundle, the root filesystem mount and other task state. The exact layout depends on the installation.

## Practice

With a container running on a Linux host using the runc v2 shim, inspect the host process list.

```bash
ps -ef | grep '[c]ontainerd-shim'
```

**Check.** Look for `containerd-shim-runc-v2` and match its task ID to the full container ID. The absence of a separate `runc` process is normal after startup.

---

[[00_Docker_Index|Course index]] · [[09_Docker_Snapshotter_And_OverlayFS_Exercises|← 09. Inspect a Docker Container’s Root Filesystem]] · [[11_Docker_runc|11. Running an OCI Bundle with runc →]]
