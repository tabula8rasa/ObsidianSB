---
title: "Starting a CPython Process on Linux"
aliases:
  - "CPython Process Startup"
  - "execve"
tags:
  - python
  - cpython
  - linux
---

# Starting a CPython Process on Linux

Running `python3 app.py` starts with the shell resolving a command. Linux loads the interpreter executable. CPython later opens and runs the script.

## Identify the executable

Use Bash on Linux with GNU Binutils installed. Inspect a trusted system interpreter.

```bash
type -a python3
exe=$(readlink -f "$(type -P python3)")
printf '%s\n' "$exe"
file "$exe"
readelf -lW "$exe" | grep INTERP
readelf -dW "$exe" | grep NEEDED
ldd "$exe"
```

`type -a` also exposes aliases or functions. `type -P` searches executable paths. A virtual environment may link to a base interpreter, so resolving the link can hide the environment's entry path.

## From a file to running instructions

1. For an external command the shell typically creates a child. `execve` replaces the calling process image while keeping its process ID.
2. The kernel reads the Executable and Linkable Format (ELF) program headers and maps loadable segments. For a dynamic executable, `PT_INTERP` identifies the native loader.
3. The loader resolves dependencies and relocations, then transfers control to the executable's entry point. The C runtime reaches `main` and CPython's startup code.

The original Linux x86-64 lab recorded this dependency for `/usr/bin/python3.14`.

```text
libpython3.14.so.1.0 => /usr/lib/libpython3.14.so.1.0 (0x00007fc973600000)
```

That build also loaded `libc` and `libm`. A statically linked build can differ. The address is specific to one run. Mapping `libm` does not create a Python `math` module.

Compare [[CPython_ELF_And_Virtual_Memory|live mappings]] with [[CPython_Interpreter_Initialization|interpreter startup]]. Sources include [execve](https://man7.org/linux/man-pages/man2/execve.2.html), [ld.so](https://man7.org/linux/man-pages/man8/ld.so.8.html), [ldd](https://man7.org/linux/man-pages/man1/ldd.1.html) and [CPython's program entry](https://github.com/python/cpython/blob/v3.14.10/Programs/python.c).

> [!note]- Original lab record
> The startup and import notes condense the [[CPython_от_ELF_до_import|original Linux experiments and terminal traces]]. The recorded paths, addresses and optional modules describe that installation.

[[00_Python_Index|Python index]]
