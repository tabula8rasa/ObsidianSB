---
title: "Python Sentinel"
aliases:
  - "Sentinel Object"
  - "Missing Argument Pattern"
tags:
  - python
  - design-patterns
---

# Python Sentinel

A **sentinel** is a unique marker for a special state, such as a missing argument. Use one when omitting a field should leave it unchanged and explicitly passing `None` should clear it.

```python
MISSING = object()

def update_user(name=MISSING):
    if name is MISSING:
        return "Unchanged"
    if name is None:
        return "Cleared"
    return f"Updated to {name}"

print(update_user())
print(update_user(None))
print(update_user("Ivan"))
```

```text
Unchanged
Cleared
Updated to Ivan
```

## Why identity matters

Create the marker once. Each new `object()` has a different identity, so `name is object()` would always fail here. Use `is` because an arbitrary value may implement its own equality test. A truth test would also confuse an empty string with an omitted value.

The same pattern can mark the end of a stream within one process.

```python
STOP = object()
for item in [0, None, STOP, 3]:
    if item is STOP:
        break
    print(item)
```

```text
0
None
```

A plain object may lose its identity after a serialization round trip. For a queue that crosses processes, define a message format with an explicit type field. For a dictionary with optional keys, see [[Python_TypedDict|missing and nullable keys]].

[[00_Python_Index|Python index]]
