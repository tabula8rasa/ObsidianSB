---
title: "Python Object Lifetime and Memory Management"
aliases:
  - "Python Object Lifetime"
  - "Python Memory Management"
tags:
  - python
  - memory
  - cpython
---

# Python Object Lifetime and Memory Management

A **name** refers to an object. Assignment can give the same object another name, and a container can keep it alive after both names disappear.

```python
items = ["tea"]
alias = items
cart = [items]
alias.append("coffee")
print(items is alias, cart)
del items, alias
print(cart[0])
cart.clear()
```

```text
True [['tea', 'coffee']]
['tea', 'coffee']
```

The inner list stayed reachable through `cart[0]`. Clearing the cart removes that last reference in this example. Whether the process returns memory to the operating system is a different question.

## Follow the references

![[Pasted image 20260811154556.png]]

The stack and heap diagram is a conceptual model. A call has a [[Python_Call_Stack_And_Frames|frame]] with local bindings. The objects those bindings refer to can outlive the call. CPython manages storage for ordinary objects on its private heap.

| Question | Mechanism |
|---|---|
| What keeps an object alive? | A live name, a container, an attribute or another strong reference |
| What happens when the last reference goes away? | [[CPython_Reference_Counting\|Reference counting in CPython]] |
| What if two objects keep each other alive? | [[CPython_Cyclic_Garbage_Collector\|Cycle detection]] |
| Can an observer avoid extending a lifetime? | [[Python_Weak_References\|Weak references]] |
| Why does process memory stay high? | [[CPython_Memory_Reuse\|Allocator reuse and fragmentation]] |

When debugging, first ask which objects are still reachable. Only investigate allocator behavior once you know the objects have gone away. Use [[Python_Context_Managers|with]] for resources that must close at a specific time.

[[00_Python_Index|Python index]]
