---
title: "Opening Files in Python"
aliases:
  - "Python open"
  - "File Modes"
tags:
  - python
  - file-io
---

# Opening Files in Python

**open()** returns a stream. Choose the mode based on what should happen to existing data, then choose text (`str`) or binary (`bytes`).

| Mode | Existing file | Missing file | Operations |
|---|---|---|---|
| `r` | Keep | Error | Read |
| `w` | **Truncate immediately** | Create | Write |
| `x` | Error | Create | Write |
| `a` | Append | Create | Write at end |
| `r+` | Keep | Error | Read and write |
| `w+` | **Truncate immediately** | Create | Read and write |
| `a+` | Append | Create | Read after seeking, write at end |

Add `b` for binary data, as in `rb` or `wb`. Text mode is the default. Use [[Python_Atomic_File_Writes|atomic replacement]] if a failed rewrite must leave the previous file intact.

## Read one line and return to it

```python
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as directory:
    path = Path(directory) / "names.txt"
    with open(path, "x", encoding="utf-8") as f:
        f.writelines(["Ada\n", "Grace\n"])
    with open(path, encoding="utf-8") as f:
        print(f.readline().strip())
        mark = f.tell()
        print(f.read().strip())
        f.seek(mark)
        print(f.readline().strip())
```

```text
Ada
Grace
Grace
```

`writelines` adds no separators. `read()` starts at the current position. In text mode treat `tell()` as an opaque bookmark. For large files iterate with `for line in f` to avoid loading all lines.

## Decide how to decode data

- Specify the known `encoding`. Use binary mode when you need exact bytes.
- The default `errors="strict"` exposes decoding failures. `"replace"` marks unreadable sequences and `"ignore"` silently loses them.
- On input, `newline=None` normalizes line endings to `\n`. Use `newline=""` to retain them and let the `csv` module handle record boundaries.
- [[Python_Context_Managers|with]] closes the stream even if decoding fails. Check `f.closed` after the block.

For buffering and file descriptors see [[Python_IO_Streams|the layers below open]]. [Built-in open](https://docs.python.org/3/library/functions.html#open)

[[00_Python_Index|Python index]]
