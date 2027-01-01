---
title: "15. Resource Limits with cgroups"
aliases:
  - "Control Groups"
tags:
  - docker
  - linux
---

# 15. Resource Limits with cgroups

Linux **control groups** (`cgroups`) group processes, account for their resource use and enforce limits. Trace a Docker memory setting to the kernel and check what the group actually consumes.

```bash
docker run --memory=512m nginx
```

Docker passes the memory limit through the Open Container Initiative (OCI) resource settings. [[11_Docker_runc|runc]] arranges the control group, and the Linux kernel enforces the limit.

## Visibility and resource use

Even with private process, network, mount and hostname namespaces, a workload can still exhaust available CPU time or memory or create too many processes. A **cgroup namespace** changes how the hierarchy looks to the process. The controllers in that hierarchy account for and limit resources.

## Reading cgroup v2

Check the mounted hierarchy on the Linux host.

```bash
mount | grep cgroup
```

Look for `cgroup2`, commonly mounted at `/sys/fs/cgroup`. This virtual filesystem exposes controller settings and counters. Available files depend on the enabled controllers and the group.

| Resource | Files | What to inspect |
| --- | --- | --- |
| Membership | `cgroup.procs` | Process IDs in this group |
| Memory | `memory.max`, `memory.current`, `memory.stat` | Limit, current usage and breakdown |
| CPU | `cpu.max`, `cpu.stat` | Quota and period, usage and throttling |
| Tasks | `pids.max`, `pids.current` | Task limit and current count |
| Input/output | `io.max` | Per-device limits |

## Practice

On a cgroup v2 host with the memory controller enabled and a private cgroup namespace, run a short command in the same image.

```bash
docker run --rm --memory=512m nginx cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory.current
```

**Check.** The first line should show `536870912` bytes (512 MiB). The second reports the current charge, which varies. For the other isolation mechanisms, see [[16_Docker_Linux_Kernel_Primitives|Linux kernel primitives]].

---

[[00_Docker_Index|Course index]] · [[14_Docker_Linux_Namespaces|← 14. Linux Namespaces and unshare]] · [[16_Docker_Linux_Kernel_Primitives|16. Linux Kernel Primitives Behind Docker →]]
