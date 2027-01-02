---
title: "ELF and Virtual Memory in CPython"
aliases:
  - "Linux Process Maps"
  - "libpython"
tags:
  - python
  - cpython
  - linux
---

# ELF and Virtual Memory in CPython

One executable can appear several times in `/proc/PID/maps` because the process needs different permissions and file offsets for code, read-only data and writable state.

## Inspect the current process

On Linux, read the map from inside Python so `self` identifies the interpreter.

```python
from pathlib import Path

rows = Path("/proc/self/maps").read_text().splitlines()
total = 0
for row in rows:
    if "/libpython" in row:
        print(row)
        start, end = row.split()[0].split("-")
        total += int(end, 16) - int(start, 16)
print(total // 1024, "KiB mapped")
```

A build with no mapped `libpython` shared library can report zero. On the original x86-64 CPython 3.14.10 system, one recorded mapping was as follows.

```text
7fb4aca3d000-7fb4acd9a000 r-xp 0003d000 ... /usr/lib/libpython3.14.so.1.0
```

Subtracting the start from the exclusive end gives 3444 KiB. `r-xp` means readable, executable and private. `0003d000` is the file offset in hexadecimal. The ellipsis replaces device and inode fields in this excerpt.

## Reconcile the measurements

The original trace contained five named regions of 244, 3444, 1620, 352 and 572 KiB, totaling **6232 KiB of virtual mappings**. The next anonymous region of 284 KiB was excluded. Adjacency alone cannot establish ownership.

| Inspect | What the result measures |
|---|---|
| `readelf -SW` | File sections used by tools and the linker |
| `readelf -lW` | Program headers including segments used at load time |
| `/proc/PID/maps` | Live address ranges and permissions, including libraries loaded later |
| `/proc/PID/smaps` | Resident set size (RSS) and proportional set size (PSS) per mapping |

Private mappings can share clean physical pages. A private write can trigger copying. Never treat the sum of virtual ranges as physical memory consumption.

See [[CPython_Process_Startup|the native loader]], [ELF](https://man7.org/linux/man-pages/man5/elf.5.html), [maps](https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html) and [smaps](https://man7.org/linux/man-pages/man5/proc_pid_smaps.5.html).

[[00_Python_Index|Python index]]
