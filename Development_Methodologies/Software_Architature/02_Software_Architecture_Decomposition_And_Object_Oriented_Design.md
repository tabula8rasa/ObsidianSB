---
title: "Lesson 2. Decomposition and Object-Oriented Design"
aliases:
  - "Software Decomposition"
  - "Object-Oriented Design"
tags:
  - software-architecture
  - object-oriented-design
  - solid
---

# Lesson 2. Decomposition and Object-Oriented Design

Learn to divide a system into modules so that a change in one rule affects as little code as possible. For example, changing an order discount should leave the database and email code untouched.

## Lecture notes

### Where complexity comes from

Much of the value of software development lies in managing complex problems. Two kinds of complexity call for different responses.

- **Essential complexity** belongs to the problem. Removing a required discount rule would change what the product does.
- **Accidental complexity** comes from architecture, technology, or tooling choices. Writing a parser in assembly language can make a straightforward problem much harder. Architects can reduce this kind of complexity.

Complex systems often evolve from simpler ones. Their elements can be grouped by kind, and their hierarchical structure lets us break them down into smaller parts.

### Two directions for decomposition

Both approaches use divide and conquer.

| Approach | Starting point | Benefit |
| --- | --- | --- |
| Bottom-up | Implement small tasks, then combine the working parts into a system. | You can test each part as soon as it exists. |
| Top-down | Start with the overall goal. Use stubs for unfinished details and replace them as the design develops. | Each design decision can be traced back to the goal. The lecture treats this as the primary approach. |

### What makes a good module

A **module** is the basic unit of decomposition. Give it a clear responsibility and a small public interface. Hide its internal state and avoid unintended side effects.

- **Coupling** measures how much modules depend on one another. Aim for low coupling so that changes stay local.
- **Cohesion** measures how closely the tasks inside a module relate to its purpose. Aim for high cohesion so that related changes happen together.

The lecture suggests keeping files under roughly 300–400 lines and components under roughly 10–20 classes. Treat these figures as prompts to review the design. Size alone tells you little about cohesion.

### Objects and invariants

An **object** has identity, state, and behavior. Two orders can have identical contents and still be distinct orders.

An **invariant** is a condition that must hold whenever callers can observe the object. For example, if a discount cannot exceed the order subtotal, every public operation must preserve that rule. Callers can then rely on it without repeating the check.

| Principle | How it shapes the design |
| --- | --- |
| Abstraction | Expose the characteristics that matter to the task and leave out irrelevant details. |
| Encapsulation | Keep data and behavior together. Hide implementation details so the object can protect its invariants. |
| Inheritance | Model an “is a” relationship that supports polymorphism. Composition often offers more flexibility because collaborators can be replaced at runtime. |
| Polymorphism | With late binding, the receiving object's runtime type determines which method implementation handles a call. |

### From requirements to interfaces

1. Look for candidate entities among the nouns in the requirements.
2. Assign responsibilities and express them as methods.
3. Identify relationships between the entities.
4. Define the interfaces through which they collaborate.

Use the five **SOLID** principles to review the result.

| Principle | Design rule |
| --- | --- |
| Single Responsibility | Give a class one responsibility and one reason to change. |
| Open/Closed | Make it possible to extend behavior without editing existing code. |
| Liskov Substitution | A subtype must honor the contract wherever clients expect the base type. |
| Interface Segregation | Keep clients independent of methods they never use. |
| Dependency Inversion | Make dependencies point toward abstractions. Keep concrete implementations behind those abstractions. |

The **Law of Demeter** advises objects to talk to their immediate collaborators. A “train wreck” such as `order.customer.address.city` can expose several objects' internal structures to a single caller.

## Additional commentary

### How to assess the cost of change

A useful architecture makes the system understandable, extensible, and safe to change. Counting diagrams or design patterns tells you little about those outcomes. As accidental complexity grows, the team spends more time untangling code and less time improving the product.

Tax calculations, banking entries, and logistics rules illustrate essential complexity. Tangled class dependencies, duplicate code, an unsuitable framework, and excessive inheritance all add accidental complexity.

Ask three questions about a proposed module.

1. What does it do?
2. What changes would force you to rewrite it?
3. Can you explain its purpose in one sentence?

Several unrelated answers to the second question often indicate a violation of the Single Responsibility Principle.

### Worked example with order processing

Suppose `OrderService` validates orders, writes them to a database, sends email, logs actions, calculates discounts, and calls an external application programming interface (API). These tasks have little in common, and the class depends on several external systems. The result is low cohesion and high coupling.

One way to divide the work is to assign each decision to a separate collaborator.

| Component | Responsibility |
| --- | --- |
| `OrderValidator` | Check whether an order is valid. |
| `OrderRepository` | Store and retrieve orders. |
| `DiscountPolicy` | Calculate the discount. |
| `NotificationService` | Send order notifications. |
| `OrderApplicationService` | Coordinate the steps of placing an order. |

Keep logging and external API calls behind the relevant interfaces. The application service can use composition to select a discount policy at runtime. Each part can now change for its own reason, and a discount test can run without a database or mail server.

## Practice

Change a 10% discount to 15% for an eligible order with a subtotal of 100. Identify the component to edit and write down the expected discount and total.

> [!question]- Check your answer
> Only the rule in `DiscountPolicy` changes. The discount rises from 10 to 15, and the total falls from 90 to 85. If the test needs an email account or a database connection, inspect the policy's dependencies.

---

[[01_Software_Architecture_Fundamentals|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[03_Software_Architecture_UML_Modeling|Next lesson]]
