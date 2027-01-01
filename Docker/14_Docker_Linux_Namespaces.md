---
title: "14. Linux Namespaces and unshare"
aliases:
  - "unshare"
tags:
  - docker
  - linux
---

# 14. Linux Namespaces and unshare

A **Linux namespace** gives a group of processes its own view of a particular system resource. Compare two processes one namespace type at a time to see which resources they share.

## One membership per type

A process belongs to one active namespace of each supported type. Two processes can share a network namespace while using different process ID (PID) namespaces.

```text
PID namespaces: PID #1, PID #2
NET namespaces: NET #1, NET #2
MNT namespaces: MNT #1, MNT #2
UTS namespaces: UTS #1, UTS #2
```

| Type | Resource or view |
| --- | --- |
| `mnt` | Mount tree |
| `pid` | Process ID space |
| `net` | Network stack, interfaces, addresses, routes and sockets |
| `uts` | Hostname and domain name |
| `ipc` | Interprocess communication (IPC) objects |
| `user` | User and group ID mappings and the scope of capabilities |
| `cgroup` | View of the control group hierarchy |
| `time` | Offsets for certain clocks |

Inspect the current shell. Matching IDs for the same type on the same running kernel mean the processes share that namespace.

```bash
ls -l /proc/$$/ns
```

## Creating and joining namespaces

The `clone` system call can create a child in new namespaces. `unshare` separates parts of the calling process's execution context. `setns` joins an existing namespace. The `nsenter` utility lets you enter namespaces associated with another process.

## Practice

Run each experiment from the original Linux shell. Compare `ls -l /proc/$$/ns` before and inside each new shell, then type `exit` to return. Some hosts restrict namespace creation.

### Hostname

```bash
sudo unshare --uts bash
```

```text
current UTS → unshare(CLONE_NEWUTS) → new UTS → bash
```

**Check.** The `uts` identifier changes even if the hostname initially looks identical. A tool such as `hostnamectl` can communicate with a service through D-Bus, a userspace IPC message bus. The service may run in a different namespace.

```text
client → D-Bus broker → service
hostnamectl → systemd-hostnamed
```

### Network

```bash
sudo unshare --net bash
ip addr
```

**Check.** Expect a loopback interface without the host's regular interfaces. [[17_Docker_Networking|Docker networking]] adds a virtual Ethernet pair, bridge connectivity and routes for a typical bridge network.

### Process IDs

```bash
sudo unshare --pid --fork --mount-proc bash
echo $$
```

**Check.** The forked shell has PID `1` in the new namespace and can have PID `18345` on the host. Mounting a fresh `/proc` also requires a separate mount namespace.

### Mounts

```bash
sudo unshare --mount bash
```

**Check.** The `mnt` identifier changes. The mount namespace determines which mounts the process sees. `chroot` determines which directory counts as `/`.

### Users

```bash
unshare --user --map-root-user bash
id -u
cat /proc/self/uid_map
```

**Check.** For a user with host ID `1000`, the mapping can associate ID `0` inside with `1000` outside. See [[16_Docker_Linux_Kernel_Primitives|Linux kernel primitives]] for the role of capabilities.

---

[[00_Docker_Index|Course index]] · [[13_Docker_chroot|← 13. Path Resolution with chroot]] · [[15_Docker_cgroups|15. Resource Limits with cgroups →]]
