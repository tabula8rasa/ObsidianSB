---
title: "Linux Namespaces and unshare"
aliases:
  - "Linux Namespaces"
  - "Creating Namespaces with unshare"
tags:
  - linux
  - namespaces
  - docker
---

# Linux Namespaces and unshare

A **Linux namespace** gives a group of processes a shared view of one kind of system resource. Two processes can share a hostname while seeing different network interfaces and mount points.

## How processes share resources

Each process belongs to a namespace of each supported type. For example, processes A and B below share UTS namespace 2. Their network and mount namespaces differ. The numbers are illustrative.

```text
Process A                 Process B
├── UTS → UTS #2          ├── UTS → UTS #2
├── NET → NET #1          ├── NET → NET #8
├── MNT → MNT #7          └── MNT → MNT #9
├── PID → PID #4
└── IPC → IPC #1
```

Both processes run on the same kernel. Each namespace type controls a different part of their environment.

| Type | What the namespace isolates |
| --- | --- |
| `uts` (UNIX Time-sharing System) | Hostname and Network Information Service (NIS) domain name |
| `net` (network) | Network interfaces, IP addresses, routing tables, sockets, firewall rules, and network stack |
| `pid` (process ID) | Process IDs and which processes are visible by ID |
| `mnt` (mount) | The visible tree of filesystem mounts |
| `user` | User IDs (UIDs), group IDs (GIDs), and the scope of capabilities |
| `ipc` (interprocess communication) | System V shared memory, semaphores, and message queues, plus POSIX message queues |
| `cgroup` (control group) | The apparent root of the control group hierarchy |
| `time` | Offsets for the monotonic and boot-time clocks |

## Inspect a process's namespaces

Run `ls -l /proc/<PID>/ns` with the process ID in place of `<PID>`. In Bash, `$$` expands to the shell's PID.

```bash
ls -l /proc/$$/ns
```

A sample listing includes these symbolic links.

```text
uts -> uts:[4026531838]
net -> net:[4026531840]
pid -> pid:[4026531836]
mnt -> mnt:[4026531841]
```

Compare the same link for two live processes on the same system. If both show `uts:[4026531838]`, they share that UTS namespace. Check `net` separately to determine whether they share a network.

```bash
readlink /proc/$$/ns/uts
lsns
sudo lsns -t uts
```

The first command prints one link target. The next lists visible namespaces, and the last restricts the list to UTS namespaces with elevated privileges.

## Create a private hostname with unshare

The `unshare [OPTIONS] [COMMAND]` utility uses the `unshare()` system call to stop sharing selected parts of a process's execution context. For this exercise, use Bash, the util-linux tools, Python 3, and a Linux host where you can run `sudo`. Start each experiment in your original shell and use `exit` to leave each nested shell.

1. Record your hostname and UTS namespace. Start a new shell.

   ```bash
   uname -n
   readlink /proc/$$/ns/uts
   sudo unshare --uts bash
   ```

2. Check the new shell's identity and namespace.

   ```bash
   id
   readlink /proc/$$/ns/uts
   uname -n
   ```

   The namespace ID changes even though the new namespace initially inherits the hostname. The shell runs as root because `sudo` normally runs the command as UID 0. The `--uts` option leaves the UID unchanged.

   ```text
   Original Bash (UID 1000, UTS A)
       └── sudo → unshare (UID 0, UTS A)
                      └── unshare(CLONE_NEWUTS) → exec bash (UID 0, UTS B)
   ```

3. **Confirm that the UTS ID differs before changing the hostname.** Call `sethostname()` from a process in the new namespace.

   ```bash
   python3 -c 'import socket; socket.sethostname(b"container-demo")'
   uname -n
   ```

   ```text
   container-demo
   ```

4. In a second terminal on the host, run `uname -n`. The original hostname should still appear. Run `exit` in the nested shell.

> [!warning] Avoid `hostnamectl` for this experiment
> A request from `hostnamectl` can travel over D-Bus to the host's `systemd-hostnamed` service. If that service performs the change, it can change the host's hostname. The namespace of the process that calls `sethostname()` determines which hostname changes.

## Try other namespace types

### Network interfaces

```bash
sudo unshare --net bash
```

In the new shell, run `ip addr`. A fresh network namespace usually contains only the loopback interface, `lo`. It has its own routes and firewall rules.

In a typical Docker bridge network, Docker connects the container to the host with a virtual Ethernet (`veth`) pair. Routing and network address translation (NAT) can provide external connectivity.

```text
Host network namespace               Container network namespace
Docker bridge ── veth-host ───────── eth0
                            veth pair
```

### Process IDs

```bash
sudo unshare --pid --fork --mount-proc bash
```

Run `echo $$` in the new Bash shell. It should print `1`. The host might identify that same process as PID `18345`.

- `--pid` creates a PID namespace for future children. The caller keeps its current PID namespace.
- `--fork` creates the first child, which becomes PID 1 in the new namespace.
- `--mount-proc` mounts a fresh `/proc` in a new mount namespace so tools such as `ps` see processes in the new PID namespace.

### Mount points

```bash
sudo unshare --mount bash
```

Use an existing, unused `/mnt` directory. Mounting a temporary filesystem there hides its previous contents while the mount is visible. In the new shell, run the following commands.

```bash
mount -t tmpfs tmpfs /mnt
findmnt /mnt
```

With private mount propagation, the new mount appears in this namespace and stays out of the original one. Compare `findmnt /mnt` in a second host terminal.

A mount namespace controls which mounts form the visible filesystem tree. `chroot()` changes which directory a process treats as `/`. Container runtimes can combine mount isolation with a change of root directory.

### User IDs and privileges

On a system that permits unprivileged user namespaces, run this command as an ordinary user.

```bash
unshare --user --map-root-user bash
```

Inside the shell, `id` can show `uid=0(root)`. Inspect `/proc/$$/uid_map` to see how the kernel translates IDs. For a host user with UID 1000, the mapping is as follows.

```text
Inside the namespace     Host
UID 0                 →  UID 1000
```

Capabilities granted inside this namespace have limited scope. The process retains its ordinary user identity on the host. Rootless containers rely on this distinction.

### Control groups and resource limits

A cgroup namespace changes how a process sees its place in the control group hierarchy. To enforce limits on CPU time, memory, input/output, or the number of tasks, configure the appropriate [[Linux_cgroups|control group]] controllers. Creating a cgroup namespace alone imposes no resource limits.

## Choose a system call

These three [[Linux_System_Calls|Linux system calls]] cover common namespace operations. The examples show the relevant flags or target in shorthand.

| Goal | Operation | Result |
| --- | --- | --- |
| Start a child with new namespaces | `clone(CLONE_NEWNET \| CLONE_NEWUTS)` | The child starts in new network and UTS namespaces. |
| Give the caller a new network namespace | `unshare(CLONE_NEWNET)` | The same process continues in a new network namespace. |
| Join an existing network namespace | `setns()` with a descriptor for process A's network namespace | Process B moves from NET #2 to NET #1 and shares A's network. |

The `nsenter` utility uses `setns()` to enter selected namespaces of another process, such as a running container process. PID namespace changes through `setns()` apply to future children, as with `unshare()`.

## How Docker combines namespaces

A container runtime chooses a combination of namespaces for its processes. One possible configuration looks like this.

```text
Container process
├── MNT  → namespace A
├── PID  → namespace B
├── NET  → namespace C
├── UTS  → namespace D
├── IPC  → namespace E
└── USER → namespace F
```

The runtime also supplies a root filesystem (`rootfs`), assigns processes to control groups, restricts capabilities, and can filter system calls with secure computing mode (`seccomp`). The processes still execute on the host kernel.

When diagnosing unexpected sharing, identify the resource first. Compare the `uts` links for a shared hostname, the `net` links for shared interfaces, or the `mnt` links for shared mounts.
