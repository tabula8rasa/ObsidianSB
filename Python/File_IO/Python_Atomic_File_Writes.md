---
title: "Atomic File Replacement in Python"
aliases:
  - "AtomicFileWriter"
  - "Atomic Writes"
tags:
  - python
  - file-io
---

# Atomic File Replacement in Python

To preserve a working file during a rewrite, write a temporary file in the same directory. Close it and replace the destination only after the body succeeds.

> [!warning]
> A successful `os.replace` overwrites the destination. The example uses a disposable directory.

```python
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

@contextmanager
def atomic_writer(path):
    path = Path(path).absolute()
    temp = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    )
    pending = Path(temp.name)
    try:
        with temp:
            yield temp
        os.replace(pending, path)
    except BaseException:
        pending.unlink(missing_ok=True)
        raise

with TemporaryDirectory() as directory:
    target = Path(directory) / "config.txt"
    target.write_text("old", encoding="utf-8")
    try:
        with atomic_writer(target) as f:
            f.write("partial")
            raise ValueError("invalid config")
    except ValueError:
        print(target.read_text(encoding="utf-8"))
    with atomic_writer(target) as f:
        f.write("complete")
    print(target.read_text(encoding="utf-8"))
```

```text
old
complete
```

The inner `with` closes the temporary stream before replacement. A failure during writing, closing or replacement triggers a cleanup attempt. An abrupt process termination can still leave a temporary file.

## What atomicity covers

Keeping both paths on one filesystem allows an atomic rename where supported. Readers opening the destination see the old or new file. Existing open descriptors may keep referring to the old file.

- Concurrent writers can overwrite each other's results. Coordinate writers if that matters.
- Replacement installs the temporary file's metadata. Decide how to preserve permissions and ownership.
- Crash durability is separate. On systems that support it, sync the file before replacement and the parent directory afterward.

See [[Python_Custom_Context_Managers|generator-based managers]] and [os.replace](https://docs.python.org/3/library/os.html#os.replace).

[[00_Python_Index|Python index]]
