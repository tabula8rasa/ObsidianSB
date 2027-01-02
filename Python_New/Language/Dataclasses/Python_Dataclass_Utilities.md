---
title: "Python Dataclass Utilities"
aliases:
  - "dataclasses.replace"
  - "Dataclass Conversion and Inspection"
tags:
  - python
  - dataclass
---

# Python Dataclass Utilities

Use `replace` for an updated instance, `fields` for inspection and `asdict` or `astuple` when you need ordinary containers.

```python
from dataclasses import asdict, astuple, dataclass, fields, is_dataclass, replace

@dataclass(frozen=True)
class Product:
    name: str
    price: int

tea = Product("tea", 5)
sale = replace(tea, price=4)
print(tea, sale)
print(asdict(sale))
print(astuple(sale))
print([f.name for f in fields(sale)])
print(is_dataclass(Product), is_dataclass(sale))
```

```text
Product(name='tea', price=5) Product(name='tea', price=4)
{'name': 'tea', 'price': 4}
('tea', 4)
['name', 'price']
True True
```

## What gets copied?

- `replace` calls the initializer with the original input fields plus the requested changes. Unchanged mutable values can remain shared. The generated initializer runs [[Python_Dataclass_Initialization|post-initialization]] again. Fields marked `init=False` are left to initialization, and required `InitVar` values must be supplied again.
- `asdict` and `astuple` recursively convert nested dataclasses and traverse dictionaries, lists and tuples. They deep-copy other leaf objects. Neither function guarantees JSON-compatible values.
- `fields` returns field descriptions and skips `ClassVar` and `InitVar`. `is_dataclass` recognizes both a dataclass and its instances.

## Export only selected fields

For a shallow projection, list the public names explicitly. This keeps passwords out even if a future field is added to the class.

```python
public = {key: getattr(sale, key) for key in ("name", "price")}
print(public)
```

```text
{'name': 'tea', 'price': 4}
```

`repr=False` affects only display. A full `asdict` conversion would still export the password from the [[Python_Dataclasses|user transfer object]].

[[00_Python_Index|Python index]]
