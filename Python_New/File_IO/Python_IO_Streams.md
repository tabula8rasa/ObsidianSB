---
title: "Python I/O Streams"
aliases:
  - "TextIOWrapper"
  - "File Descriptors"
tags:
  - python
  - file-io
---

# Python I/O Streams

A regular text file usually has three **input/output (I/O) layers**. The text wrapper converts characters to bytes, the buffer groups operations, and the raw stream talks to the operating system.

```python
from tempfile import TemporaryFile

with TemporaryFile(mode="w+", encoding="utf-8") as f:
    print(type(f).__name__)
    print(type(f.buffer).__name__)
    print(type(f.buffer.raw).__name__)
    print(f.write("é"))
    f.seek(0)
    print(f.read())
```

Typical CPython output on Linux follows.

```text
TextIOWrapper
BufferedRandom
FileIO
1
é
```

`write` counts one character. Its UTF-8 representation uses two bytes. Reading through `f.buffer` while also reading through `f` can skip data already fetched by the decoder.

## Select the layer

| Request | Typical outer object | Data |
|---|---|---|
| `open(path, "r", encoding="utf-8")` | `TextIOWrapper` | `str` |
| `open(path, "rb")` | `BufferedReader` | `bytes` |
| `open(path, "wb")` | `BufferedWriter` | `bytes` |
| `open(path, "r+b")` | `BufferedRandom` | `bytes` |
| `open(path, "rb", buffering=0)` | `FileIO` | `bytes` |

`buffering=1` enables line buffering for text writes. `flush()` pushes Python's pending output toward the operating system. When persistence matters, flush before `os.fsync(f.fileno())`. An in-memory `StringIO` has no usable file descriptor.

## Keep ownership of an existing descriptor

```python
import os
from tempfile import TemporaryFile

with TemporaryFile() as owner:
    fd = owner.fileno()
    with open(fd, "wb", closefd=False) as writer:
        writer.write(b"ok")
    os.fstat(fd)
    owner.seek(0)
    print(owner.read())
```

The result is `b'ok'`. The outer stream still owns the descriptor. `closefd=False` requires an integer descriptor. For a path, `opener(path, flags)` can customize descriptor creation by returning the result of `os.open`.

See [[Python_Open|file modes]] and the [io module](https://docs.python.org/3/library/io.html).

[[00_Python_Index|Python index]]
