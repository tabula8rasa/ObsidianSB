---
title: "Python Mixins"
aliases:
  - "Mixin Classes"
  - "Cooperative Multiple Inheritance"
tags:
  - python
  - oop
---

# Python Mixins

A **mixin** contributes a small behavior through inheritance. A logging mixin can wrap the same operation on several services as long as they agree on a method signature.

```python
class Base:
    def process(self, order):
        return f"Saved {order}"

class LoggingMixin:
    def process(self, order):
        print("Starting", order)
        return super().process(order)

class ValidationMixin:
    def process(self, order):
        if not order:
            raise ValueError("Missing order")
        return super().process(order)

class Service(LoggingMixin, ValidationMixin, Base):
    pass

print([cls.__name__ for cls in Service.__mro__])
print(Service().process("A1"))
```

```text
['Service', 'LoggingMixin', 'ValidationMixin', 'Base', 'object']
Starting A1
Saved A1
```

## Predict the call order

Python searches the **method resolution order** (MRO) for `process`. Inside `LoggingMixin`, `super()` continues after that class in the MRO of the actual instance. Here the next implementation belongs to `ValidationMixin`.

Try an empty order. Logging runs before validation raises. Swapping the two mixins validates first, so an invalid order produces no log line.

When extending a cooperative chain, keep signatures compatible, forward the arguments and return the result. A direct call to `Base.process` would bypass validation. The last implementation must finish the operation.

## Choose a mixin or composition

- Use a mixin when a small behavior belongs in a known inheritance chain. Django class-based views combine compatible view mixins. In scikit-learn, `TransformerMixin` supplies `fit_transform` for estimators that implement the required operations.
- Pass in a helper object when a caller must choose a serializer or logger at runtime. This keeps configuration and state out of the inheritance chain.
- Use a [[Python_Protocol|protocol]] to describe the methods a caller needs without sharing their implementation.

## Sources

- [Python classes](https://docs.python.org/3/tutorial/classes.html), [method resolution order](https://docs.python.org/3/howto/mro.html) and [super](https://docs.python.org/3/library/functions.html#super)
- [Django view mixins](https://docs.djangoproject.com/en/6.0/topics/class-based-views/mixins/) and [TransformerMixin](https://scikit-learn.org/stable/modules/generated/sklearn.base.TransformerMixin.html)
- [Real Python mixin guide](https://realpython.com/python-mixin/), [docs-python.ru](https://docs-python.ru/tutorial/klassy-jazyke-python/takoe-klassy-miksiny/), [Hexlet](https://ru.hexlet.io/courses/python-classes/lessons/mixins/theory_unit) and [Habr](https://habr.com/ru/companies/skillfactory/articles/683744/)

[[00_Python_Index|Python index]]
