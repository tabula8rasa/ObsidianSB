---
title: "Lesson 9. Antipatterns"
aliases:
  - "Software Antipatterns"
  - "Architectural Antipatterns"
tags:
  - software-architecture
  - antipatterns
---

# Lesson 9. Antipatterns

Learn to recognize an **antipattern**, a recurring practice that seems reasonable at first but makes a system harder to maintain. For example, adding user creation to a class called `SystemManager` saves time today, but where will the next five features go?

## Lecture notes

### Why antipatterns appear

A team under pressure may promise to fix a shortcut after release. Other causes include indifference, the urge to design for every imaginable use case, and **Not Invented Here**, a reluctance to reuse code written elsewhere.

### Technical antipatterns

| Antipattern | How to recognize it | How to address it |
| --- | --- | --- |
| Circular dependency | Module A depends on B, which depends on A. You need to understand both together. In C++, a cycle that requires both types to be fully defined before the other can prevent compilation. | Extract a shared interface or move a responsibility to break the cycle. |
| Sequential coupling | An object works only if callers invoke its methods in a specific order, such as calling `init` after construction. | Use a Builder or Factory that returns a ready-to-use object. |
| Call Super | Every override must remember to call the base class implementation. | Use Template Method so the base class controls the sequence and subclasses customize individual steps. |
| Yo-Yo problem | Following one operation sends the reader back and forth across many levels of an inheritance hierarchy. | Flatten the hierarchy or delegate part of the work to another object. |
| Busy Waiting | A thread repeatedly checks a variable and consumes processor time while it waits. | Use an operating system synchronization primitive that lets the thread sleep until work is available. |
| Error Hiding | An empty `catch` block discards evidence of a failure. | Follow the Fail Fast principle. Surface unexpected errors where they occur so developers can diagnose the bug. |
| Magic numbers and strings | Readers must guess what an unexplained literal means. | Name constants and move translatable text into localization files. |

### Architectural antipatterns

- **God Object.** One class knows about the entire system and makes nearly every decision. Other classes become passive data containers.
- **Swiss Army Knife.** A class tries to cover every possible use case. Its public interface grows until callers struggle to find the few methods they need.
- **Lava Flow.** Old prototype code remains in production because nobody understands it well enough to remove it without fear of breaking the system.

## Additional commentary

### When a shortcut becomes expensive

A shortcut can help a small team get started. Its cost often becomes apparent when the team grows, requirements change, developers try to test the system, or the system needs to scale.

Look for a recurring decision that makes later changes much more expensive, leaves code fragile, and hides dependencies. God Objects and circular dependencies are particularly damaging because they make it difficult to change one part of the architecture independently. Repeated promises to fix the problem later accumulate technical debt.

### God Object in a user management system

Suppose `SystemManager` stores settings, creates users, accesses the database, validates data, draws the user interface, and communicates over the network. Every part of the system depends on the same class. Even a small test of user validation may require setting up a database connection and a window.

### Busy Waiting in a worker thread

A worker waits for a flag to change by running this loop.

```cpp
while (!ready) {}
```

Even if the flag is atomic, the worker consumes processor time for the entire wait. For a potentially long wait, use a condition variable, semaphore, or event. A blocked worker can release the processor until another thread signals it.

## Practice

A change to the email validation rule in `SystemManager` requires a test that opens a window and connects to a database. Identify the antipattern and extract one responsibility. How would you verify that the change helped?

> [!question]- Check your answer
> The class is a God Object. Move the email rule into a validator that accepts an address and returns the validation result. You should be able to test valid and invalid addresses without opening a window or connecting to the database.

---

[[08_Software_Architecture_Behavioral_Patterns|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[10_Software_Architecture_Styles|Next lesson]]
