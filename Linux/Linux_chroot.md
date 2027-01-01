---
title: "How chroot Changes Path Lookup in Linux"
aliases:
  - "Linux chroot"
  - "Changing the Root Directory in Linux"
tags:
  - linux
  - filesystems
  - containers
---

# How chroot Changes Path Lookup in Linux

**`chroot` (change root)** changes the directory where a process starts resolving absolute paths. Children created afterward inherit that root.

Suppose you have a trusted root filesystem (`rootfs`) prepared under `/tmp/rootfs`. To start Bash there with administrative privileges, run this command on the host.

```bash
sudo chroot /tmp/rootfs /usr/bin/bash
```

The utility changes the root **before launching Bash**. The same files now have different paths depending on which process looks them up.

| Path inside Bash | Path on the host |
| --- | --- |
| `/` | `/tmp/rootfs` |
| `/usr/bin` | `/tmp/rootfs/usr/bin` |
| `/usr/bin/bash` | `/tmp/rootfs/usr/bin/bash` |

## How the command starts

The general syntax is

```text
chroot NEW_ROOT [COMMAND [ARG]...]
```

In the example, the utility makes the [[Linux_System_Calls|system call]] `chroot("/tmp/rootfs")`, changes its working directory to the new `/`, and runs `/usr/bin/bash`. The system call alone leaves the working directory unchanged.

If you omit the command, GNU `chroot` tries to run the shell named by `$SHELL`, falling back to `/bin/sh` if the variable is unset. The selected shell must exist inside the new root.

```bash
sudo chroot /tmp/rootfs
```

## What a minimal root filesystem needs

The new root is an existing directory. Changing the root creates no filesystem and copies no files. A dynamically linked Bash requires its executable, its dynamic linker, its shared libraries, and any other files it relies on.

If you are using the host's Bash binary, check its dependencies on the host.

```bash
ldd /usr/bin/bash
```

Check which interpreter the executable specifies in its Executable and Linkable Format (ELF) headers.

```bash
readelf -l /usr/bin/bash | grep interpreter
```

For example, an x86-64 binary may request `/lib64/ld-linux-x86-64.so.2`. That path must resolve inside the new root, at `/tmp/rootfs/lib64/ld-linux-x86-64.so.2` on the host. A missing interpreter can produce the following error even when Bash itself is present.

```text
No such file or directory
```

## How PATH affects program lookup

Compare these commands from a privileged host shell.

```bash
chroot /tmp/rootfs /usr/bin/bash
chroot /tmp/rootfs bash
```

The first command specifies an absolute path. The second searches `PATH` for `bash`. The utility can inherit environment variables, so `PATH=/usr/bin:/bin` can keep its original value while `/usr/bin` now refers to `/tmp/rootfs/usr/bin` on the host.

Inside Bash, use `env` or `printenv` to inspect exported variables if those programs are installed. The Bash builtin `set` also displays unexported shell variables.

## Why echo can work when ls fails

Ask Bash how it resolves `echo`.

```bash
type echo
```

A typical result is

```text
echo is a shell builtin
```

Bash already contains the code for `echo`, `cd`, `pwd`, `export`, and `unset`. These commands can work even in a minimal root filesystem.

`ls` usually runs an external executable such as `/usr/bin/ls`. Check that `/tmp/rootfs/usr/bin/ls` and its dependencies exist on the host. The same requirement applies to `cat`, `ps`, `curl`, and `python`.

## What remains shared with the host

> [!warning] A privileged process can escape a changed root.
> Use a trusted root filesystem. Relying on `chroot` alone to confine untrusted code is unsafe.

The process keeps its existing namespaces. On a typical host, it still shares the host's process IDs (PIDs), network, hostname, interprocess communication (IPC) resources, user identities, and kernel. Changing the root also imposes no CPU or memory limits.

### Why /proc may be empty

The kernel's process information filesystem (`procfs`) does not appear automatically in the new root. If you bind-mount the host's `/proc`, the shell can see host processes subject to the usual permissions. The PID namespace remains unchanged.

For example, a privileged host shell can create this mount if `/tmp/rootfs/proc` already exists as a directory.

```bash
mount --bind /proc /tmp/rootfs/proc
```

After leaving the chroot and stopping any processes using this mount, remove the bind mount from the host shell.

```bash
umount /tmp/rootfs/proc
```

### How Docker provides a root filesystem

A Docker image supplies files for a container's root filesystem. The container process resolves absolute paths from that root, just as Bash does in this example.

Container runtimes also use [[Linux_Namespaces_And_unshare|Linux namespaces]] to separate views of system resources, [[Linux_cgroups|control groups]] to account for and limit resource use, and capabilities to restrict privileged operations. The container still uses the host's Linux kernel.
