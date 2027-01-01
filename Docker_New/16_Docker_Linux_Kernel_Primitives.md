---
title: "16. Linux Kernel Primitives Behind Docker"
aliases:
  - "Linux Container Primitives"
tags:
  - docker
  - linux
---

# 16. Linux Kernel Primitives Behind Docker

A containerized application runs as an **ordinary Linux process** on the host kernel. Follow a program such as `/usr/bin/python` from filesystem lookup to execution and identify which kernel mechanisms govern it.

## Finding and starting the program

For a root filesystem backed by OverlayFS, a file lookup follows this simplified path.

```text
open("/usr/bin/python")
   ↓
Virtual filesystem (VFS)
   ↓
OverlayFS
   ↓
upper/lower snapshots
   ↓
backing inode
```

OverlayFS combines read-only lower directories and a writable upper directory into one view. It uses a work directory for internal operations.

After runtime setup, `execve(application)` replaces the current program with the application. As in a `chroot` environment, a dynamically linked Executable and Linkable Format (ELF) binary can require an interpreter and shared libraries inside the root filesystem.

## What governs the running process?

| Mechanism | Effect |
| --- | --- |
| [[14_Docker_Linux_Namespaces\|Namespaces]] | Separate views of process IDs, networks, mounts, hostnames, interprocess communication and users |
| [[15_Docker_cgroups\|Control groups]] | Account for and limit CPU, memory, task counts and input/output |
| Capabilities | Divide root privileges into individual powers such as `CAP_NET_ADMIN`, `CAP_SYS_ADMIN`, `CAP_CHOWN` and `CAP_SETUID` |
| Secure computing mode (`seccomp`) | Filter system calls |
| [[17_Docker_Networking\|Linux networking]] | Provide virtual Ethernet pairs, bridges, routing and network namespaces |

Root inside a container can have only a subset of the host root user's capabilities.

## Practice

Suppose the Python executable is visible, but launching it reports a missing file. Which part of the startup path should you inspect first?

**Check.** For a dynamically linked ELF binary, check whether the requested interpreter exists under the process's root. Finding the executable in the merged filesystem only verifies the first lookup.

---

[[00_Docker_Index|Course index]] · [[15_Docker_cgroups|← 15. Resource Limits with cgroups]] · [[17_Docker_Networking|17. Docker Networking →]]
