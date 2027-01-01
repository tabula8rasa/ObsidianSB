---
title: "13. Path Resolution with chroot"
aliases:
  - "chroot"
tags:
  - docker
  - linux
---

# 13. Path Resolution with chroot

**`chroot`** changes the root directory used by a process and its descendants. Trace an absolute path through the new root to predict which executables will work.

```bash
chroot NEW_ROOT COMMAND
```

For a prepared root filesystem at `/tmp/rootfs`, start Bash as follows.

```bash
sudo chroot /tmp/rootfs /usr/bin/bash
```

## Why the shell needs its libraries

```text
chroot("/tmp/rootfs") → new / → exec /usr/bin/bash
```

The path `/usr/bin/bash` now resolves to `HOST:/tmp/rootfs/usr/bin/bash`. A dynamically linked shell also needs its interpreter and shared libraries under the new root. If you omit the command, the `chroot` utility tries to run a default shell.

In `chroot /tmp/rootfs /usr/bin/bash`, the absolute path bypasses the `PATH` search for Bash. The utility can preserve environment variables. Even if `PATH=/usr/bin:/bin` stays unchanged, each directory now resolves under the new `/`.

## What stays shared

Changing the root alone leaves process IDs, networking, the hostname, interprocess communication and the kernel shared. It imposes no CPU or memory limit. A runtime such as [[11_Docker_runc|runc]] also uses [[14_Docker_Linux_Namespaces|namespaces]] and other controls for isolation.

## Practice

In a working Bash session under the new root, determine why `echo` might work while `ls` fails.

```bash
type echo
type ls
```

**Check.** Bash normally identifies `echo` as a shell builtin. The external program `ls` needs an executable on the new search path and any libraries it depends on. Check for aliases if the shell reports one.

---

[[00_Docker_Index|Course index]] · [[12_Docker_libcontainer|← 12. How runc Uses libcontainer]] · [[14_Docker_Linux_Namespaces|14. Linux Namespaces and unshare →]]
