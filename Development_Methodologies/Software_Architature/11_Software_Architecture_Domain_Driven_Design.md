---
title: "Lesson 11. Domain-Driven Design"
aliases:
  - "Domain-Driven Design"
  - "DDD"
tags:
  - software-architecture
  - domain-driven-design
---

# Lesson 11. Domain-Driven Design

**Domain-driven design (DDD)** starts with a close study of how a business works and expresses that understanding in code. Learn to distinguish the identity of a customer from the value of an address and decide which object should enforce the rules for changing an order.

## Lecture notes

### Keeping the model and the code in sync

Domain experts and developers agree on a **ubiquitous language**, a shared vocabulary that also appears in class and method names. If an expert says that a customer can change the delivery address on an order, the code might express that action as `Order.changeDeliveryAddress(address)`.

Revise the model and the code together as the team learns more. Once the two diverge, the model stops explaining what the software actually does.

Keep business rules separate from the user interface and infrastructure such as database access. The same rule for changing an address should apply whether a customer uses a website or a support agent makes the change on their behalf.

### Building blocks of a domain model

| Building block | How to recognize it | Example |
| --- | --- | --- |
| Entity | A unique identity persists as attributes change. | A customer or a tracked cargo shipment |
| Value object | Its attributes fully determine its meaning. It is usually immutable. | An address or a color |
| Domain service | An operation has no natural home on an entity or value object. | Comparing shipping quotes across carriers |
| Aggregate | A group of related objects has one entry point, the aggregate root. The root enforces rules that must remain true after each change, called invariants. | An order with its line items and delivery address |

### Creating, storing, and selecting objects

- A **repository** lets callers work with aggregate roots as if they were in an in-memory collection. It hides the database operations. In this approach, only aggregate roots have repositories.
- A **factory** assembles a complex aggregate and ensures that it satisfies its invariants from the start.
- A **specification** captures a logical condition. Use it to test an object or select matching objects from a repository.

For example, a factory can create a valid order, a repository can save it, and a specification can select orders awaiting shipment.

## Additional commentary

### When DDD pays off

DDD is especially useful when a business has many rules, exceptions, and constraints, and the model needs to evolve. For a simple application that only creates, reads, updates, and deletes records (CRUD), maintaining a detailed domain model may cost more than it saves.

### Agreeing on one term

Suppose the code calls a class `Contract`, the documentation uses `Agreement`, and the customer says *dogovor*, the Russian word for a contract. The team may start treating one concept as three. Confirm that everyone means the same thing, agree on a term, and use it consistently in code, discussions, documentation, and test cases.

### Identity and equality

A `Customer` remains the same customer after changing both their address and phone number. The customer's identifier lets the team track that continuity.

Two instances of `Money(amount, currency)` are equal when both values match. For example, two instances of `Money(50, "USD")` represent the same monetary value. Changing the currency to `"EUR"` changes the value even if the amount stays at 50.

### Protecting an order's invariants

An `Order` aggregate can include the order itself, its line items, and its delivery address. External code makes changes through `Order`, the aggregate root. This gives the root a chance to check the rules before changing any part of the aggregate.

Suppose the business forbids changing the delivery address after shipment. If external code could edit the address directly, it could bypass that rule. Routing the request through `Order.changeDeliveryAddress(address)` keeps the decision in one place.

## Practice

Write two test cases for the address change. Start with delivery address `A` and request address `B` on an order awaiting shipment. Repeat the request on a shipped order. Decide which object the repository should return and what address each test should observe.

> [!question]- Check your answer
> Load the `Order` root through its repository and call the same method in both cases. The first order now has address `B`. The shipped order rejects the change and retains address `A`.

---

[[10_Software_Architecture_Styles|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[12_Software_Architecture_Git|Next lesson]]
