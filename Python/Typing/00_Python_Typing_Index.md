---
title: "Python Typing Index"
aliases:
  - "Type Hints in Python"
  - "Python Type Annotations Course"
tags:
  - python
  - typing
---

# Python Typing Index

Start with a type error you want to catch. The examples use Python 3.10 or later and flag constructs that need a newer interpreter.

## Describe the data

1. [[Python_Type_Annotations|Annotate parameters, collections and return values]]
2. [[Python_Type_Aliases_And_NewType|Distinguish order IDs from customer IDs]]
3. [[Python_Literal|Limit an argument to known values]]
4. [[Python_TypedDict|Describe required, optional and nullable keys]]
5. [[Python_Class_Annotations|Separate instance attributes from class variables]]

## Describe behavior

1. [[Python_Protocol|Accept any payment processor with a compatible method]]
2. [[Python_Callable_And_Awaitable|Pass a callback or await its result]]
3. [[Python_Generics|Keep the same element type across a function or class]]
4. [[Python_Overload|Infer the return type from the argument]]
5. [[Python_Decorator_Typing|Preserve a decorated function’s parameters]]

## Check a project

- [[Mypy|Find incompatible calls without running the program]]
- [[MonkeyType|Draft annotations from observed calls in existing code]]

## Course sources

These notes adapt the [type annotations video](https://www.youtube.com/watch?v=SH1jRM2vz2A) and [companion repository](https://github.com/Afaneor/python-type-annotations-examples). The original [order example](https://github.com/Afaneor/python-type-annotations-examples/blob/main/c/new_types.py) combines several techniques shown here separately.

The repository groups cover introductory types (`a`, `b`), order data (`c`), callables (`d`), classes (`e`), generics (`f`), decorators (`g`) and overloads (`h`). The examples here include working implementations and extra checks.

[[00_Python_Index|Python index]]
