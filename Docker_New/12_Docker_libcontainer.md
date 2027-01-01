---
title: "12. How runc Uses libcontainer"
aliases:
  - "libcontainer"
tags:
  - docker
  - linux
---

# 12. How runc Uses libcontainer

**`libcontainer`** is the Linux-specific library in the [[11_Docker_runc|runc]] project. Follow a setting such as the process user ID from the Open Container Initiative (OCI) configuration to the kernel.

```text
runc command line → libcontainer → Linux system calls and kernel interfaces
```

## Where the work happens

The command-line interface selects a lifecycle operation. The library handles much of the Linux process setup.

- It prepares namespaces, mounts and the root filesystem.
- It sets user and group IDs and adjusts capabilities.
- It integrates with control groups and secure computing mode (`seccomp`) filters.

When reading the `runc` source, follow the command into the library to find the [[16_Docker_Linux_Kernel_Primitives|kernel operations]] behind a particular setting. Routine Docker operation rarely requires reading the library itself.

## Practice

Suppose a bundle requests user ID `1000` and a private mount namespace. Identify the roles of the configuration, the library and the kernel.

**Check.** The configuration describes both settings. The library arranges the process credentials and mount namespace through Linux interfaces. The kernel enforces them when the application runs.

---

[[00_Docker_Index|Course index]] · [[11_Docker_runc|← 11. Running an OCI Bundle with runc]] · [[13_Docker_chroot|13. Path Resolution with chroot →]]
