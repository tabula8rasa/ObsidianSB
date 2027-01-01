---
title: "Linux System Calls"
aliases:
  - "Linux Syscalls"
tags:
  - linux
  - system-calls
  - kernel
---

# Linux System Calls

A **system call** lets a program ask the Linux kernel to perform an operation on its behalf. For example, the kernel knows which object file descriptor `1` refers to, so a program asks the kernel to write to it.

```c
write(1, "hello\n", 6);
```

Descriptor `1` is standard output. If it points to a terminal and the write succeeds in full, the terminal shows `hello` followed by a newline. Redirect the same program and the six bytes can go to a file or a pipe instead.

## Where a C function enters the kernel

An ordinary function call such as `foo();` can run entirely in user mode. For example, `strlen("hello");` only needs to examine a string, and a compiler may even compute the length in advance.

The C expression `write(fd, buf, size);` looks similar. In a typical program linked with the GNU C Library (glibc), it calls a **wrapper** that issues a system call.

```text
Application in user mode
    ↓ C function call
glibc write()
    ↓ system call instruction
Linux kernel in kernel mode
    ↓ look up fd and write to the underlying object
glibc wrapper in user mode
    ↓ return the byte count or report an error
Application
```

The kernel controls process state, credentials, namespaces, mount trees, file systems, page tables, devices, and the network stack. The transition between [[Linux_CPU_Modes_And_Virtual_Memory|user mode and kernel mode]] gives the kernel a chance to check arguments and permissions before acting.

A library function and its underlying system call can have different names. For instance, glibc can implement `fork()` using `clone()`. Some library operations can also use the [[Linux_vDSO|virtual dynamic shared object (vDSO)]] to obtain kernel-provided information in user mode.

## Files and directories

### Opening a file

```c
open("/etc/passwd", O_RDONLY);
```

The kernel resolves the path, checks access permissions, opens the object, and adds an entry to the process's file descriptor table. The return value is the new **file descriptor** (fd). If the first three descriptors are in use and the next is free, the table now looks like this.

```text
0 → stdin
1 → stdout
2 → stderr
3 → /etc/passwd
```

With `openat()`, a directory descriptor can supply the starting point for a relative path.

```c
openat(dirfd, "config.txt", O_RDONLY);
```

If `dirfd` refers to `/etc/myapp`, the call opens `/etc/myapp/config.txt` even when the working directory is elsewhere. Other operations follow the same pattern, including `mkdir()` and `mkdirat()`, `unlink()` and `unlinkat()`, `rename()` and `renameat()`, and `chmod()` and `fchmodat()`.

### Reading, writing, and closing

| Call | Effect |
| --- | --- |
| `read(fd, buffer, 100);` | Read up to 100 bytes into `buffer` from a regular file, socket, pipe, terminal, or device. |
| `write(fd, buf, size);` | Request a transfer of `size` bytes from `buf` to the object behind `fd`. |
| `close(fd);` | Remove the descriptor from the process's table. |

Check the return value of `read()` and `write()`. A successful call can transfer fewer bytes than requested.

### Changing the starting point for path lookup

**The root directory** determines where absolute paths begin. **The current working directory** determines where ordinary relative paths begin. The following examples are independent and assume success.

| Call | Before | After |
| --- | --- | --- |
| `chroot("/home/user/dump");` | Root is `/` | Root is the directory previously known as `/home/user/dump` |
| `chdir("/tmp");` | Working directory is `/home/user` | Working directory is `/tmp` |

After `chroot()`, the same process resolves `/etc/passwd` to what was previously `/home/user/dump/etc/passwd`. Its process ID (PID) and working directory stay the same.

To save a reference to a directory and make it the working directory later, pass its open descriptor to `fchdir()`.

```c
int fd = open("/tmp", O_RDONLY);
fchdir(fd);
```

## Pipes, redirection, and device control

A shell pipeline connects one program's standard output to another's standard input.

```bash
cat file | grep hello
```

`pipe()` creates a kernel buffer with a read end, `fd[0]`, and a write end, `fd[1]`. The shell can use `dup2()` to assign the appropriate end to each program's standard descriptor.

```text
cat → stdout → fd[1] → kernel pipe → fd[0] → stdin → grep
```

Both `dup()` and `dup2()` create another descriptor for the same **open file description**. For example, descriptors `3` and `7` can refer to the same open file and share its file offset. With `dup2()`, the caller chooses the destination descriptor.

`ioctl()` stands for input/output control. It sends a request through a descriptor to a driver or kernel subsystem for operations specific to that object.

## Virtual memory

The kernel maintains the process's virtual address space and the page tables that enforce access permissions.

| Call | Effect |
| --- | --- |
| `mmap()` | Create a mapping backed by anonymous memory, a file, or a shared memory object. A loader can map segments of `libc.so.6` this way. |
| `munmap(addr, size);` | Remove mappings from the specified address range. |
| `mprotect()` | Change read, write, or execute permissions for a range. The kernel updates mappings and page tables as needed. |
| `brk()` | Move the **program break**, the end of the process's traditional data segment used for heap storage. |

An allocator can keep free space below the program break and reuse it later. Allocators can use both `brk()` and `mmap()`.

```text
Traditional heap
[ allocated ][ allocated ][ free ] ← program break
```

## Process creation, execution, and termination

### Creating a process or thread

```c
pid_t pid = fork();
```

After a successful `fork()`, two processes continue from the call. The parent receives the child's PID, and the child receives zero. Each can call `getpid()` to obtain its own PID.

The lower-level Linux interfaces `clone()` and `clone3()` let the caller choose which resources the new task shares. Flags control sharing of memory, the descriptor table, file system state, and signal handlers. Other flags create separate namespaces. These options support both processes and threads.

### Replacing the running program

The name `execve()` combines *execute*, an argument *vector* (`argv`), and an *environment* (`envp`).

```c
execve(
    "/bin/bash",
    argv,
    envp
);
```

On success, the kernel replaces the current program's executable image, memory mappings, and stack. The old program never resumes. For example, a program named `exploit` can become `bash` while retaining PID `5000`.

```text
PID 5000  exploit → execve("/bin/bash", ...) → PID 5000  bash
```

### Signaling, exiting, and waiting

`kill(pid, signal);` sends a signal. Its effect depends on the signal and how the recipient handles it. For example, `SIGSTOP` stops execution and `SIGCONT` resumes it. Other common signals include `SIGTERM`, `SIGKILL`, `SIGHUP`, and `SIGUSR1`.

The C library's `exit()` runs registered `atexit` handlers and flushes standard I/O buffers. `_exit()` skips that user-space cleanup. When a process terminates, the kernel closes its descriptors, releases mappings and other resources, and normally retains termination status for the parent.

A parent can call `wait()`, `wait4()`, or `waitid()` to collect child status. Depending on the call and options, it can wait for termination or another state change, such as a child stopping.

## Network sockets

```c
socket(AF_INET, SOCK_STREAM, 0);
```

This creates an IPv4 socket for the Transmission Control Protocol (TCP). The kernel returns a descriptor, for example `4`, that refers to the socket.

| Step | Server | Client |
| --- | --- | --- |
| 1 | Create a socket with `socket()`. | Create a socket with `socket()`. |
| 2 | Use `bind()` to assign a local address and port, such as `0.0.0.0:80`. | Identify the server's address and port. |
| 3 | Call `listen()` to queue incoming connections. | Call `connect()` to start the TCP handshake. |
| 4 | Call `accept()` to obtain a descriptor for an incoming connection. | Use the connected socket to exchange data. |

The kernel's TCP stack handles the handshake.

```text
Client                 Server
   ├───── SYN ──────────►│
   │◄──── SYN-ACK ───────┤
   ├───── ACK ──────────►│
```

On the server, descriptor `3` can keep listening on port `80` while descriptor `4` handles client A. A later `accept()` can return another descriptor for client B.

For datagrams, `sendto()` lets the caller specify a destination, and `recvfrom()` can return the sender's address along with the data.

## Mounts and namespaces

`mount()` attaches a file system to the mount tree. For example, the following call mounts the process information file system (`procfs`) at `/proc` in the caller's mount namespace. It requires appropriate privileges.

```c
mount(
    "proc",
    "/proc",
    "proc",
    0,
    NULL
);
```

```text
/
├── etc
├── usr
└── proc → procfs
```

`umount2()` detaches a mount. The historical spelling of the operation is `umount`.

To stop sharing a particular kernel context, a process can call `unshare()`. For example, this call creates a separate mount namespace.

```c
unshare(CLONE_NEWNS);
```

| Flag | Namespace |
| --- | --- |
| `CLONE_NEWNS` | Mounts |
| `CLONE_NEWPID` | Process IDs for subsequent children |
| `CLONE_NEWNET` | Networking |
| `CLONE_NEWUTS` | Hostname and domain name |
| `CLONE_NEWIPC` | Interprocess communication |
| `CLONE_NEWUSER` | User and group IDs |
| `CLONE_NEWCGROUP` | Control group hierarchy as seen by the process |

The `nsenter` utility uses `setns()` to join existing namespaces through descriptors. Container runtimes can also use `pivot_root()` to replace the root mount of a mount namespace and move the old root to another location. The [[Linux_chroot|chroot system call]] changes the directory used as a process's root for path lookup.

## Credentials and process controls

The kernel maintains user IDs (UIDs), group IDs (GIDs), and capabilities. Editing a number in application memory cannot grant root privileges.

| Call | Purpose |
| --- | --- |
| `setuid(1000);` | Request a change of user identity to UID `1000`. The caller's privileges determine which IDs can change. |
| `setgid()` | Change group identity subject to permission checks. |
| `capset()` | Adjust capability sets within the limits enforced by the kernel. |
| `prctl()` | Configure process or thread attributes according to the selected operation. |

## How a container runtime combines these calls

Linux has no `create_container()` system call. In a Docker setup, `containerd` can delegate to `runc`, a user-space runtime that combines kernel operations. The exact calls and their order depend on the configuration.

```text
runc
├── clone / clone3          create a task and optionally namespaces
├── unshare                 separate selected contexts
├── setns                   join existing namespaces
├── mount                   prepare the file system tree
├── pivot_root              make the container's file system the root
├── setuid / setgid         configure credentials
├── prctl / capset / seccomp restrict privileges and system calls
└── execve                  run the container's program
```

[[Linux_Namespaces_And_unshare|Namespaces]] determine what the process can see, mounts provide its file system view, and [[Linux_cgroups|control groups (cgroups)]] account for and limit resource use. To understand what a call contributes, identify the kernel state it affects. For example, `clone()` can create the task, `pivot_root()` changes its mount environment, and `execve()` starts the chosen program in that environment.
