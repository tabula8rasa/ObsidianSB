---
title: "Linux CPU Modes and Virtual Memory"
aliases:
  - "User Mode and Kernel Mode in Linux"
  - "Linux Pages, Page Tables, and the MMU"
tags:
  - linux
  - virtual-memory
  - operating-systems
---

# Linux CPU Modes and Virtual Memory

The **CPU executes application instructions directly in user mode**. Linux schedules the application and sets up its memory mappings. Hardware then enforces those mappings on ordinary loads and stores.

Consider two operations in a running program.

```c
int a = 10;
int b = 20;
int c = a + b;
x = array[100];
```

The compiler can compute `30` in advance or generate a sequence of moves and an addition. Reading `array[100]` can also complete entirely in user mode if the page is present and readable. What happens if the page is missing?

## When the CPU enters kernel mode

Linux on x86 normally uses two privilege levels.

| Mode | Typical code | What it can do |
| --- | --- | --- |
| User mode (ring 3) | Python, nginx, PostgreSQL, Bash, a browser | Work with registers, perform arithmetic, compare values, branch, call functions, use single instruction, multiple data (SIMD) operations, and access permitted memory |
| Kernel mode (ring 0) | Linux kernel and drivers | Manage page tables, schedule tasks, control devices, enforce permissions, and manage filesystems, mounts, networking, namespaces, and control groups |

Instructions such as `MOV`, `ADD`, `CMP`, `JMP`, and `MUL` can run in user mode. For example, with `RAX = 5` and `RBX = 10`, the x86 instruction `ADD RAX, RBX` leaves `15` in `RAX` using Intel syntax.

Three kinds of events can transfer control from user code to the kernel.

- A **system call** lets an application request a kernel service.
- An **exception** occurs when the CPU detects a condition while executing an instruction. Examples include a page fault, integer division by zero, an invalid instruction, and a general protection fault.
- A **hardware interrupt** can arrive when a network adapter receives a packet, a disk completes an operation, or a timer expires.

### A system call to write data

```c
write(fd, "hello", 5);
```

The C library (`libc`) wrapper issues a system call. Linux looks up the file descriptor `fd`, checks whether the operation is allowed, attempts the write, and returns a result. A successful write of all five bytes returns `5`.

```text
Application → libc → system call
                         ↓
                  Linux kernel
                         ↓
Application ← libc ← result
```

Other familiar interfaces include `open`, `read`, `mmap`, `brk`, `fork`, `clone`, `socket`, `connect`, and `mount`. A library wrapper may invoke a differently named [[Linux_System_Calls|Linux system call]].

### A timer interrupt during a calculation

Even a loop that repeats `ADD`, `CMP`, and `JMP` can lose the CPU. A timer interrupt gives the kernel a chance to run the scheduler. The scheduler may resume the same task or select another one. Only the latter requires a **task context switch**.

## How virtual addresses identify physical memory

An application uses **virtual addresses** in its own address space. For example, a 48-bit x86-64 layout can reserve the lower range from `0x00000000` through `0x7fffffffffff` for user addresses. Only some of that range is mapped.

A **page** is a fixed-size block of virtual memory. A corresponding block of physical memory is a **page frame**. The usual base page size on x86-64 is 4 KiB (4,096 bytes). Supported systems can also use huge pages of 2 MiB or 1 GiB.

Linux maintains **page tables** for each address space. They describe how virtual pages map to physical frames. Consecutive virtual pages can occupy widely separated frames in physical memory.

| Virtual page start in process A | Physical frame |
| --- | --- |
| `0x1000` | 120 |
| `0x2000` | 901 |
| `0x3000` | 77 |
| `0x4000` | Unmapped |

These low addresses are illustrative. For a 4 KiB page, the address `0x2004` refers to the byte at offset `4` in frame 901. Translation changes the page number and preserves the offset.

Page table entries also describe whether a page is present and accessible from user mode. They help determine whether a read, write, or instruction fetch is allowed. Accessed and dirty flags record use and modification. The exact flags depend on the architecture.

### The MMU and the TLB

The **memory management unit (MMU)** is CPU hardware that translates addresses and checks permissions. The **translation lookaside buffer (TLB)** caches recent translations and their access permissions.

Suppose the load from `array[100]` uses virtual address `0x7f1234567000`. In pseudocode, the operation is `x = *(0x7f1234567000);`. On x86-64 the CPU can resolve the address as follows.

```text
Virtual address
       ↓
    TLB lookup
       ├── hit  → cached translation ────────┐
       └── miss → hardware page table walk ──┤
                                             ↓
                               Check mapping and permissions
                                 ├── allowed → physical address → CPU cache or RAM
                                 └── missing or denied → page fault
```

A successful page table walk can populate the TLB for later accesses. **A TLB miss alone does not require kernel entry.** A cached translation can also trigger a fault if it denies the requested access.

## What Linux does with a page fault

A **page fault** is an exception raised when the current translation or permissions prevent a memory access from completing. The page may be absent, waiting to be loaded, or write-protected.

1. The CPU transfers control to the kernel's page fault handler.
2. Linux checks the address, the requested operation, and the rules for the memory region.
3. For a valid access, Linux may allocate a frame, load data, or copy a shared page. It updates the page tables so the instruction can retry.
4. For an invalid access, Linux may deliver a signal such as `SIGSEGV` to the process.

### Demand paging

Consider a successful allocation of 100 MiB in C.

```c
p = malloc(100 * 1024 * 1024);
```

The allocator can obtain a virtual address range before Linux provides physical frames for every page. Suppose the first page has no backing frame when the program writes to it.

```c
p[0] = 1;
```

The write faults. Linux can supply a zero-filled frame, install the mapping, and let the CPU retry the write. This is **demand paging**. Subsequent accesses to the page can proceed in user mode while the mapping remains present and permits them.

| Fault type | Work needed | Examples |
| --- | --- | --- |
| Minor | Resolve the fault without reading from storage | Supply a zero-filled page, copy a shared page, or map a page already in the page cache |
| Major | Perform input/output to bring in data | Read a missing page of an executable or a memory-mapped file from storage |

Waiting for storage usually makes a major fault much more expensive.

### Allocation in Python

An allocator can satisfy a request from free space in its existing heap. Creating a small list, for example, may require no system call.

```python
x = [1, 2, 3]
```

When an allocator needs more address space, it may request a new mapping with `mmap()` or expand the heap using `brk()`. A large allocation illustrates one possible path.

```python
data = bytearray(100_000_000)
```

```text
Python → Python allocator → libc allocator → mmap() → Linux
                                                        ↓
Python ← allocated buffer ← virtual address of the mapping
```

The runtime may touch pages while initializing the buffer to zero. In that case, the first writes and their page faults can happen inside the constructor. A later assignment by the application may find the frames already present.

## Why a write can fail or trigger a copy

Typical permissions depend on what a region contains.

| Region | Typical permissions |
| --- | --- |
| Program code | Read and execute |
| Writable data | Read and write |
| Stack | Read and write |
| Read-only data | Read |

Writing to read-only data can cause a page fault followed by `SIGSEGV`. A write to a temporarily protected page can have a different outcome.

Linux uses **copy-on-write (COW)** for private writable memory after `fork()`. The parent and child can initially share physical frames. Linux write-protects their mappings so the first write to a shared page traps into the kernel.

```text
Before the write                  After the child writes
Parent ─┐                         Parent → frame X
        ├── frame X
Child  ─┘                         Child  → frame Y
```

If the parent still uses frame X, Linux can copy its contents into frame Y, give the child a writable mapping, and retry the write. The parent continues to see the original data. This applies the same idea of deferring a copy until modification that also appears in OverlayFS.

## How context switches preserve isolation

In a separate example, two processes use the same virtual address.

```text
Process A    0x1000 → frame 10
Process B    0x1000 → frame 900
```

During a context switch, the kernel saves and restores registers, including the instruction pointer and stack pointer. When the tasks use different address spaces, it also switches the active memory context. The MMU now uses process B's translations.

Knowing the address in process A therefore gives process B no direct access to frame 10. Processes can still share a frame through an explicit shared mapping. Threads in the same process normally share an address space.

## How this applies to containers and the vDSO

### Docker containers

An nginx process in a standard Linux container shares the host's Linux kernel. It runs user instructions, uses virtual pages and the MMU, makes system calls, and takes page faults just like a host process. Namespaces isolate its view of resources, and control groups (cgroups) account for and limit resource use.

### Reading the clock in user mode

The kernel maps the [[Linux_vDSO|virtual dynamic shared object (vDSO)]] into a process. On x86-64 it commonly appears as `linux-vdso.so.1`. For supported clocks, `libc` can use that code to answer `clock_gettime()` without paying the cost of a round trip through kernel mode.

```text
Linux kernel
    ├── [vdso] → executable timekeeping code
    └── [vvar] → kernel-maintained timing parameters

User mode
    clock_gettime() → vDSO code → read [vvar] and CPU counter
                                → compute and return the time
```

When this path is unavailable, the library can fall back to a system call.

## Key takeaways

- The kernel sets up an address space and schedules a task. The CPU executes its ordinary instructions directly.
- For a memory access, first ask whether hardware can resolve the address and allow the operation. A TLB miss can be handled in hardware on x86-64.
- A page fault brings the kernel into the decision. Linux may satisfy a valid request on demand or signal an invalid access.
- Entering kernel mode and switching tasks are separate events. A system call or page fault can return to the same task.
