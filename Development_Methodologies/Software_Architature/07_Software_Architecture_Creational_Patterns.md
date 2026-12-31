---
title: "Lesson 7. Creational Design Patterns"
aliases:
  - "Creational Design Patterns"
  - "Object Creation Patterns"
tags:
  - software-architecture
  - design-patterns
---

# Lesson 7. Creational Design Patterns

Learn to separate **how an object is created** from **how it is used**. A dialog, for example, can ask the active theme for a button and a scrollbar without naming either widget's concrete class.

## Lecture notes

### Choosing a creation mechanism

| Pattern | What does it control? | How does it work? |
| --- | --- | --- |
| Factory Method | Which class to instantiate | A base class declares a creation method. Subclasses choose the concrete class, so the method acts as a “virtual constructor.” |
| Abstract Factory | Which family of related objects to create | A common interface lets a client request matching products, such as a themed button and scrollbar. Each factory supplies a particular family. |
| Singleton | How many instances exist and how callers access them | The class restricts itself to a single instance and provides a global access point. |
| Lazy Initialization | When to create an object | Defer construction until the first use. |
| Object Pool | Which initialized objects to reuse | Keep a set of objects available for repeated use. A thread pool reuses worker threads across tasks. |
| Prototype | Which existing object to copy | Call a method such as `clone` on a prototype. Decide which nested objects the copy should share and which it should duplicate. |

### Concurrent access to a Singleton

Global state complicates testing. With lazy initialization, two threads can also try to create the first instance at the same time.

The lecture discusses **double-checked locking**. A thread checks whether the instance exists, acquires a lock if it appears absent, then checks again before creating it. In Java 5 and later, the conventional implementation declares the shared instance field `volatile` so that readers can safely observe the initialized object. Other initialization strategies can avoid this locking scheme.

### Pointer to Implementation in C++

The **Pointer to Implementation (Pimpl)** idiom hides a class's private data behind a pointer to an implementation structure. The header can forward-declare that structure and leave its definition in a source file. This reduces header dependencies and can speed up recompilation when implementation details change.

The lecture describes Pimpl as a simplified form of the Bridge pattern. Its purpose here is to hide implementation details.

## Additional commentary

Creational patterns help when initialization is complex, clients need to be independent of concrete classes, or the application must manage object lifetimes. The choice depends on what varies.

### Factory Method for documents

The base class `DocumentCreator` declares a method that returns a document. Depending on the subclass, the method creates a `PdfDocument`, `WordDocument`, or `HtmlDocument`. The client uses the common document interface, so its processing code stays the same across formats.

### Abstract Factory for themes

The dialog needs a **family of compatible widgets**. It asks one factory for both widgets.

| Active factory | Button | Scrollbar |
| --- | --- | --- |
| Light theme | `LightButton` | `LightScrollbar` |
| Dark theme | `DarkButton` | `DarkScrollbar` |

Switching factories changes both widgets together. The dialog needs no separate theme check for each widget.

### Prototype for a graphics editor

When copying a configured shape is easier than rebuilding it, use the shape as a prototype. Clone it and edit the copy. A shallow copy can share a mutable style object with the original, so editing that style can change both shapes. A deep copy of the style lets the two shapes change independently.

### When to reconsider Singleton

An application may need only one instance of a service. Global access hides which components depend on it, and mutable state can carry over between tests. Consider creating the service once at startup and passing it explicitly to each component that needs it. Tests can then supply their own instances.

## Practice

Add a high-contrast theme to the dialog. Name the two products its factory should return and decide which code needs to change when the user selects the new theme.

> [!question]- Check your answer
> The new factory returns a `HighContrastButton` and a `HighContrastScrollbar`. The theme selector supplies that factory to the dialog. The dialog still makes the same two creation calls, and both controls use the selected theme.

---

[[06_Software_Architecture_Structural_Patterns|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[08_Software_Architecture_Behavioral_Patterns|Next lesson]]
