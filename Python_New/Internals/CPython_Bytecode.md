---
title: "CPython Bytecode and Machine Code"
aliases:
  - "Python Virtual Machine"
  - "Python Bytecode"
tags:
  - python
  - cpython
  - bytecode
---

# CPython Bytecode and Machine Code

CPython compiles source into a **code object** containing bytecode. On the ordinary interpreter path, the processor runs native instructions implementing the bytecode operations.

```python
import dis

def add(a, b):
    return a + b

print(add(2, 3), add("a", "b"))
dis.dis(add)
```

The first line is `5 ab`. Look for the load operations, addition and return. The compiler can combine loads, and instruction names vary by release. The same source expression dispatches to different behavior based on operand types.

## Inspect the other side on Linux

On the original dynamically linked CPython 3.14.10 system, these commands inspect the native implementation. Substitute the library path from [[CPython_Process_Startup|ldd]] on another build.

```bash
lib=/usr/lib/libpython3.14.so.1.0
nm -D "$lib" | grep -w Py_BytesMain
DEBUGINFOD_URLS="" objdump -d --disassemble=Py_BytesMain "$lib" | head -n 20
```

`nm -D` lists dynamic symbols. `T` indicates a definition in a code section and `U` an undefined reference supplied elsewhere. A hidden or inlined function can be absent. `objdump` shows processor instructions for that entry point. `Py_BytesMain` starts the interpreter, so its instructions will differ from handlers executing `add`.

## Optional compilation

A just-in-time (JIT) compiler can translate frequently executed paths into native code at runtime. On CPython 3.14 inspect the build without assuming the experimental JIT is enabled.

```python
import sys

jit = getattr(sys, "_jit", None)
print(bool(jit and jit.is_available()), bool(jit and jit.is_enabled()))
```

See [[Python_Call_Stack_And_Frames|frames and code objects]], [dis](https://docs.python.org/3.14/library/dis.html), [GNU nm](https://sourceware.org/binutils/docs/binutils/nm.html), [objdump](https://sourceware.org/binutils/docs/binutils/objdump.html) and [PEP 744](https://peps.python.org/pep-0744/).

[[00_Python_Index|Python index]]
