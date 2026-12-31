---
title: "Lesson 8. Behavioral Design Patterns"
aliases:
  - "Behavioral Patterns"
tags:
  - software-architecture
  - design-patterns
---

# Lesson 8. Behavioral Design Patterns

**Behavioral design patterns** describe how objects interact and share responsibilities. Learn to choose a pattern by asking who should react to a change, carry out a request, or decide what happens next.

## Lecture notes

When `NewsFeed` publishes a story, several subscribers need to hear about it. With **Observer**, the feed can notify them through a common interface. Each subscriber decides how to deliver the news.

### How objects collaborate

| Pattern | How it distributes work |
| --- | --- |
| Observer | A subject notifies all subscribers when its state changes. In the **push** model, the subject sends the data. In the **pull** model, each observer requests the data it needs. |
| Template Method | A base class defines the sequence of steps in an algorithm. Subclasses can override individual steps, including optional hooks. |
| Mediator | A mediator coordinates communication among a group of objects. Each participant can talk to the mediator without knowing the others directly. |
| Command | An object represents a request. The caller can queue or log it, and an editor can keep a history of reversible commands for undo and redo. |
| Chain of Responsibility | Each handler can handle a request or pass it along until another handler accepts it or the chain ends. Examples include events bubbling through a user interface and exceptions propagating to a matching handler. |
| State | An object delegates behavior to its current state object. When the state changes, the object can appear to change class because the same request produces a different response. |
| Visitor | A visitor adds an operation to classes that already support visits without changing those classes. **Double dispatch** selects the implementation based on both the element type and the visitor type. |

### Builder and document conversion

The lecture also covers **Builder**, usually classified as a creational pattern. It separates the steps for constructing a complex object from its final representation. A document converter can read the source once per conversion and use the same sequence of steps with different builders to produce different output formats.

## Additional commentary

Structural patterns describe how objects fit together. Behavioral patterns describe how they work together. They are especially useful when participants depend too closely on one another, when an algorithm or request deserves its own object, or when several participants need a central coordinator. These choices can make it easier to add behavior while keeping existing code intact.

### Observer for news notifications

`NewsFeed` publishes one event. Three subscribers receive it, each through the same notification interface.

- `EmailSubscriber` sends an email.
- `PushSubscriber` sends a push notification.
- `SmsSubscriber` sends a text message.

The feed can reach another delivery channel as soon as a new subscriber registers.

### Command for editor history

A text editor executes `InsertText` and then `DeleteSelection`. Each command records enough information to reverse its edit. The `Undo` command can now look up the last edit in the history and restore the deleted text. Redo can apply the deletion again.

### State for a network connection

A Transmission Control Protocol (TCP) connection model might include `Closed`, `Listening`, and `Established`. An application can send data over an established connection. A listening socket waits for incoming connections.

Giving each state its own implementation keeps the rules for that state together and avoids repeating large `if` or `switch` statements throughout the code.

## Practice

Add a `DigestSubscriber` that collects stories for a daily email. Choose Observer, Command, or State for connecting it to `NewsFeed`. Explain how the subscriber obtains the story title in both the push and pull models.

> [!question]- Check your answer
> Register the new observer alongside the three existing subscribers. Publish one story and verify that all four receive the event. In the push model, the event includes the title. In the pull model, the digest subscriber fetches it from the feed. The feed needs no special case for daily delivery.

---

[[07_Software_Architecture_Creational_Patterns|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[09_Software_Architecture_Antipatterns|Next lesson]]
