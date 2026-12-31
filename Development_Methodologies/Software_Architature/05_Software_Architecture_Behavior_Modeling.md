---
title: "Lesson 5. Behavior Modeling"
aliases:
  - "Modeling System Behavior"
  - "Behavioral Models in Software Architecture"
tags:
  - software-architecture
  - uml
  - petri-nets
---

# Lesson 5. Behavior Modeling

Learn to choose a model that explains how a system behaves over time. For an online order, a state machine tells you when you can ship it, while a sequence diagram shows which services handle checkout.

## Lecture notes

### State machines

A **state machine** describes how a reactive system, such as an embedded device or a network protocol, responds to events in each of its states. A transition connects two states and can carry a label of the form `event [guard] / action`.

For example, an order in `Paid` can move to `Shipped` on `ship [inStock] / printLabel`. The event triggers the transition, the guard must be true, and the system prints a label as it takes the transition.

A composite state can contain nested states or several regions that run in parallel. A **history pseudostate** lets the system resume the last active substate when it reenters a composite state.

In code, you can use a `switch` statement with a `case` for each state, a transition table, or the **State** design pattern with a separate class for each state.

### Interaction diagrams

A **sequence diagram** shows how objects exchange messages over time. Read it from top to bottom.

- A **lifeline** represents a participant over the course of the interaction. An activation bar marks the time it spends executing an operation.
- A synchronous call makes the sender wait for a return. An asynchronous message lets the sender continue.
- A `loop` frame encloses repeated messages. An `alt` frame shows alternative paths.

A **communication diagram** fits the same exchange into a more compact view. It numbers the message arrows to show their order without an explicit time axis.

### Specialized diagrams

| Diagram | What it shows | When to use it |
| --- | --- | --- |
| Timing diagram | Changes in object states along a timeline | Check timing constraints in a real-time system. |
| Interaction overview diagram | An activity diagram that incorporates interactions such as sequence diagram fragments | Trace control flow across several interactions. |
| Data flow diagram (DFD) | Data moving between processes and data stores, with control flow omitted | Identify where data comes from, how it changes, and where it goes. |

### Petri nets

A **Petri net** is a mathematical model of concurrent behavior. Places hold tokens, and transitions consume and produce tokens when they fire. The distribution of tokens across places is called a **marking**.

For a concurrent program, model the available resources and pending work as tokens. You can then ask whether the program can deadlock, whether a buffer can exceed its capacity, or whether a particular marking is reachable.

One analysis method uses matrix equations to constrain the possible markings. Another builds a graph of reachable markings, with each edge representing a transition firing. A solution to the state equation alone may still lack a valid firing sequence.

## Additional commentary

### When to use a state machine

A structural diagram identifies the parts of a system. To explain how those parts behave over time, choose a model that captures the events, messages, or concurrent actions that matter.

A state machine works well when an object has a finite set of operating modes and its response to an event depends on the active mode. Examples include an automated teller machine (ATM), an elevator, a network protocol, an order going through checkout, and an Internet of Things (IoT) device.

### Which events can change an order?

The following model lists all allowed transitions for a simplified order.

```text
Created   --pay-----> Paid
Paid      --ship----> Shipped
Shipped   --deliver-> Delivered
Created   --cancel--> Cancelled
```

The order can take either path out of `Created`. Once the customer pays, the order is in `Paid`, where the only allowed event in this model is `ship`. A business that accepts cancellations after payment would need to define another transition.

### Which services handle checkout?

A sequence diagram for a successful checkout would show this exchange in order.

1. The user sends a `Checkout` request to the order service.
2. The order service validates the cart.
3. The payment service attempts to charge the customer.
4. After payment succeeds, the order service creates a record in the database.
5. The notification service emails the user.

Even before you design each service internally, this sequence identifies the participants and the order of their actions.

### Choosing a model

Use a state machine to check how a system reacts to events, a sequence diagram to trace messages over time, and a Petri net to analyze concurrency and possible deadlocks.

## Practice

Start with an order in `Created`. Apply `pay`, then try `cancel`. Identify the last state you can reach and the rule that stops you. Which model would you use to check whether the notification service sends an email before the database write?

> [!question]- Check your answer
> The order reaches `Paid`. Only `Created` has a `cancel` transition. In the checkout sequence, the database write comes before the email, so a sequence diagram can show whether the services follow that order.

---

[[04_Software_Architecture_Modeling_And_Analysis|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[06_Software_Architecture_Structural_Patterns|Next lesson]]
