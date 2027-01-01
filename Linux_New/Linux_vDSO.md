---
title: "The Linux vDSO"
aliases:
  - "linux-vdso.so.1"
  - "Virtual Dynamic Shared Object"
  - "vDSO"
tags:
  - linux
  - virtual-memory
  - system-calls
---

# The Linux vDSO

The **virtual dynamic shared object (vDSO)** is a small library that the Linux kernel maps into a process’s virtual address space. Its code runs in user mode, so a program can often read the clock without entering the kernel.

## Why ldd lists a library with no path

On an x86-64 Linux system, inspect a dynamically linked executable.

```bash
ldd /bin/ls
```

Typical output includes these lines.

```text
linux-vdso.so.1 (0x00007ffd...)
libc.so.6 => /usr/lib/libc.so.6 (...)
...
```

The address beside `linux-vdso.so.1` identifies a mapping in memory. The dynamic linker can report it even though there is no corresponding file in `/lib` or `/usr/lib`.

| Property | Ordinary shared library | vDSO |
| --- | --- | --- |
| Example | `libc.so.6` | `linux-vdso.so.1` |
| Source | File on the filesystem | Running Linux kernel |
| How it enters memory | The dynamic loader maps the file with `mmap()` | The kernel maps the object during `execve()` |
| How to locate it | Follow the path in the `ldd` output | Inspect the process’s `[vdso]` mapping |

Try the same check with Bash. The filesystem search can return no matches even when `ldd` lists the vDSO.

```bash
ldd /bin/bash
find / -name 'linux-vdso.so.1'
```

The name depends on the architecture and application binary interface (ABI). On i386, for example, the name has historically been `linux-gate.so.1`. Avoid hard-coding either name.

## Inspect the shell’s memory mappings

In Bash, `$$` expands to the shell’s process ID. Use the first command to inspect all mappings and the second to select the vDSO and its associated data.

```bash
cat /proc/$$/maps
grep -E '\[vdso\]|\[vvar\]' /proc/$$/maps
```

A typical pair of mappings looks like this.

```text
7ffd6c1d9000-7ffd6c1dd000 r--p ... [vvar]
7ffd6c1dd000-7ffd6c1df000 r-xp ... [vdso]
```

- `[vdso]` contains executable code. The permissions `r-xp` indicate a readable, executable, private mapping.
- `[vvar]` contains kernel-provided data that the code can read. Here the process has read-only access. The layout depends on the architecture.

To see only the code mapping, run this command.

```bash
grep '\[vdso\]' /proc/$$/maps
```

For example, another shell might show the following range.

```text
7ffca10a4000-7ffca10a6000 r-xp 00000000 00:00 0 [vdso]
```

The mapping starts at `0x7ffca10a4000` and ends just before `0x7ffca10a6000`. Address space layout randomization (ASLR) can place the same object at different virtual addresses on successive runs.

The following variation shows the mappings of `grep` itself because `/proc/self` refers to the process opening the file.

```bash
grep -E '\[vdso\]|\[vvar\]' /proc/self/maps
```

## How the program finds the vDSO

When `execve()` loads an executable in Executable and Linkable Format (ELF), the kernel replaces the calling process’s program image. It maps the executable and the vDSO, prepares the initial stack, and passes startup information to user space.

A simplified [[Linux_CPU_Modes_And_Virtual_Memory|virtual address space]] might look like this. The order and addresses can vary.

```text
High addresses
    Stack
    [vdso]
    [vvar]
    Shared libraries and loader (libc.so.6, ld-linux-x86-64.so.2)
    Heap
    Executable
Low addresses
```

The vDSO has an ELF header, program headers, a dynamic section, and a symbol table. Once the dynamic linker or C library knows the base address, it can use ELF symbol lookup to find the exported functions.

The kernel supplies that address through the **auxiliary vector** (`auxv`), a sequence of type–value pairs on the initial stack. Alongside entries such as `AT_PAGESZ` and `AT_UID`, the entry `AT_SYSINFO_EHDR` points to the vDSO’s ELF header when available.

The shell’s auxiliary vector is binary. Pipe it through a hex dump utility to inspect the raw bytes.

```bash
cat /proc/$$/auxv | od -tx1
```

To retrieve a specific entry, save this program as `vdso.c`.

```c
#include <stdio.h>
#include <sys/auxv.h>

int main(void)
{
    unsigned long vdso = getauxval(AT_SYSINFO_EHDR);

    printf("vDSO: 0x%lx\n", vdso);

    return 0;
}
```

Compile and run it twice.

```bash
gcc vdso.c -o vdso
./vdso
./vdso
```

With ASLR enabled, two runs might print different addresses.

```text
vDSO: 0x7ffd12340000
vDSO: 0x7ffe98760000
```

Each invocation reads its own auxiliary vector. Compare the addresses across runs with that in mind. A zero result can indicate that the entry is absent.

## How clock_gettime uses the vDSO

An application normally calls the C library. For example, the GNU C Library (glibc) can handle a call to `clock_gettime()` in two ways.

```text
Application → glibc → clock_gettime implementation
                         ├─ Supported fast path → vDSO reads time data → result
                         └─ Fallback → system call → kernel → result
```

On x86, a [[Linux_System_Calls|system call]] transfers control from user mode (ring 3) to kernel mode (ring 0) and back. When the vDSO can compute the time from kernel-provided data, execution stays in ring 3. Avoiding this transition reduces the cost of repeated clock reads.

The available functions depend on the processor architecture, platform, kernel version, and ABI. Some systems export these symbols.

```text
__vdso_clock_gettime
__vdso_gettimeofday
__vdso_time
__vdso_getcpu
```

If the required function is unavailable or the requested clock needs kernel assistance, libc or the vDSO implementation can fall back to a system call. The application uses the same interface either way.

Operations such as `open()`, `read()`, `write()`, `fork()`, and `mount()` generally require kernel access. They involve protected state such as filesystem permissions, drivers, the page cache, the scheduler, and kernel memory.

## Where a container gets its vDSO

Inside a Linux container with `ldd` and a dynamically linked shell, run the following command.

```bash
ldd /bin/sh
```

The output may include `linux-vdso.so.1`. Searching the unpacked Docker image under `snapshot/fs/usr/lib/` or `snapshot/fs/lib/` for that mapping misses its source.

- The image supplies the container’s root filesystem, including user-space files such as `/bin/sh`, glibc, and nginx when installed.
- The shared host kernel provides namespaces, control groups, system calls, and the vDSO. It maps the vDSO into the container process when loading the program.

**To locate the vDSO, inspect the running process’s mappings or auxiliary vector.** The container image alone cannot tell you its address.

## Sources

- [Linux manual page for vdso(7)](https://man7.org/linux/man-pages/man7/vdso.7.html)
- Linux kernel documentation on the vDSO ABI
- [Linux kernel documentation on procfs and process memory mappings](https://docs.kernel.org/filesystems/proc.html)
