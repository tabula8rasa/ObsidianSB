---
title: "Linux Control Groups"
aliases:
  - "Linux cgroups"
  - "cgroup v2"
tags:
  - linux
  - cgroups
  - containers
---

# Linux Control Groups

**Control groups (cgroups)** let the Linux kernel track and limit resource use across a group of processes. A limit applies to the group as a whole, so its processes share the available resources.

Suppose one container runs three programs.

```text
/my-container
├── python
├── nginx
└── postgres
```

The kernel can limit their combined memory use to 1 GB, give them up to 50% of one CPU's time, cap the group at 100 tasks, and limit disk input/output (I/O). If Python uses most of the memory budget, nginx and PostgreSQL have less available.

## How Docker sets a memory limit

Run an nginx container with a 512 MiB memory limit.

```bash
docker run --memory=512m nginx
```

On a host using cgroup v2, Docker and its runtime arrange for nginx to run in a cgroup with the following settings. The group name is illustrative.

```text
container-123
├── nginx
└── memory.max = 536870912
```

The value is in bytes. When nginx calls `malloc()`, the allocator may reuse existing memory. When Linux needs to charge new pages to the group, it checks the group's memory budget. The kernel enforces the limit even when several nginx workers allocate memory at once.

## Inspect a cgroup v2 hierarchy

Many Linux distributions use cgroup v2. Check the mounted hierarchy.

```bash
mount | grep cgroup
```

Look for a line beginning with the following text.

```text
cgroup2 on /sys/fs/cgroup type cgroup2
```

The kernel exposes a virtual filesystem at `/sys/fs/cgroup`. Each directory represents a group. Reading its files queries kernel state.

```bash
ls /sys/fs/cgroup
```

The root directory and its subgroups expose different files. For example, a subgroup with the memory, CPU, and task controllers enabled might contain these entries.

```text
/sys/fs/cgroup/my-container/
├── cgroup.procs
├── memory.max
├── memory.current
├── cpu.max
└── pids.max
```

Replace `my-container` with the actual path on your host. On a host managed by [[Linux_Systemd|systemd]], that path may include slice and scope units.

```bash
cat /sys/fs/cgroup/my-container/cgroup.procs
```

Example output shows three process identifiers (PIDs).

```text
18342
18351
18377
```

These processes belong directly to the same group. A child cgroup has its own membership list.

## Read resource limits and usage

A **controller** manages a particular resource. The available files depend on which controllers the parent group has enabled.

| Resource | Limit | Usage and statistics |
| --- | --- | --- |
| Memory | `memory.max` sets the hard memory limit in bytes. | `memory.current` gives current usage. `memory.stat` breaks it down by category. |
| CPU time | `cpu.max` sets a quota per scheduling period. | `cpu.stat` reports CPU time and, when available, throttling statistics. |
| Tasks | `pids.max` caps the number of tasks, including individual threads. | `pids.current` reports the current task count. |
| Block device I/O | `io.max` limits reads and writes per device. | `io.stat` reports per-device activity. |

A multithreaded process appears once in `cgroup.procs` but can contribute several tasks to `pids.current`. A task limit helps contain a fork bomb by preventing the group from creating more tasks once it reaches the limit.

## How cgroups fit into a container

A container with separate process, network, mount, and hostname namespaces can still exhaust host memory, occupy every CPU, create too many tasks, or saturate disk I/O. Each part of the container configuration answers a different question.

- **Where does an absolute path start?** The root filesystem (`rootfs`) supplies the file tree. A mechanism such as [[Linux_chroot|chroot]] changes the process's root directory.
- **What can the process see?** [[Linux_Namespaces_And_unshare|Linux namespaces]] isolate process IDs, networking, mounts, the hostname, interprocess communication (IPC), and user identities.
- **How much can the processes use?** Cgroup controllers account for and limit CPU time, memory, block I/O, and task counts.

A **cgroup namespace** changes the process's view of the cgroup hierarchy. Creating one alone sets no resource limits. To check a container's memory limit, inspect its group's `memory.max` and any limits imposed by ancestor groups.

Container runtimes also configure mounts and networking, restrict Linux capabilities, and apply secure computing mode (`seccomp`) filters to system calls.
