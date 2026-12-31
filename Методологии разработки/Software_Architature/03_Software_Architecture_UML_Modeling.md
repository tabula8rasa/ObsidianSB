---
title: "Lesson 3. Modeling with UML"
aliases:
  - "UML Modeling"
  - "Unified Modeling Language"
tags:
  - software-architecture
  - uml
---

# Lesson 3. Modeling with UML

Learn to choose a model that answers a specific design question. In an online store, a class diagram can show what an order contains, while a component diagram can show where the store connects to a payment gateway.

## Lecture notes

### What to model

A **model** is a simplified representation of something that lets you draw conclusions about the original. Models help developers manage software complexity, communicate with customers, and document decisions.

> “All models are wrong, but some are useful.”

Include only the details that matter to the decision at hand.

### Ways to describe a system

| Form | When to use it | What to expect |
| --- | --- | --- |
| Natural language | Explore requirements with a customer. | Prose is expressive, but ambiguity makes automated analysis difficult. |
| Informal graphics | Share an idea quickly with a sketch in PowerPoint or Excel. | Readers rely on the author's explanation of the symbols. |
| Formal graphical languages | Describe a design using a shared notation such as the Unified Modeling Language (UML). | These languages define precise syntax. The precision of their semantics varies. |
| Textual architecture languages | Analyze a critical system, such as aircraft software, using the Architecture Analysis and Design Language (AADL). | Engineers can analyze reliability and response time before writing code. |

### Reading a UML class diagram

UML is an international standard with 14 diagram types in two groups. Structural diagrams describe the parts of a system and their relationships. Behavioral diagrams describe what the system does.

The lecture identifies the **class diagram** as the most widely used UML diagram. It shows object types and their relationships. A rectangle represents a class and can list its attributes and operations.

| Relationship | Notation | Meaning |
| --- | --- | --- |
| Generalization (inheritance) | Solid line with a hollow triangle pointing to the parent | The child specializes the parent type. |
| Association | Solid line, optionally labeled with multiplicities | Instances can be linked. A `*` at the `Order` end means a customer can have zero or more orders. |
| Shared aggregation | Hollow diamond at the whole | A weak whole–part relationship allows parts to exist independently. |
| Composition | Filled diamond at the whole | The whole owns its parts. Deleting the whole also deletes the parts it still owns. |
| Dependency | Dashed arrow toward the class being used | One class knows about or uses another. |

### Other structural diagrams

- An **object diagram** captures a moment at runtime. It shows individual instances and their field values.
- A **package diagram** groups model elements into a hierarchy.
- A **component diagram** shows high-level modules. Of these views, it often stays the most stable as implementation details change.

## Additional commentary

### Why model a system when the code already exists?

Code shows how the system is implemented. A model helps readers decide how to think about it. Teams use models to discuss a design, analyze it, document decisions, and pass knowledge to others.

A model is especially helpful when onboarding a new team, dividing work among developers, agreeing on a shared understanding with a customer, or recording architectural boundaries.

### What UML cannot guarantee

A detailed diagram can still describe a poor design. Check that component boundaries make sense, that the entities represent the domain accurately, and that the diagram keeps a consistent level of abstraction.

### What does an order contain?

The store's classes include `Customer`, `Order`, `OrderItem`, `Product`, and `Payment`. The following diagram shows the three relationships specified in the example. The relationship between orders and payments remains open.

```mermaid
classDiagram
    Customer -- "*" Order : places
    Order *-- "1..*" OrderItem : contains
    OrderItem -- "1" Product : references
    class Payment
```

A customer can place many orders. In this model each order contains one or more line items, and each line item refers to exactly one product. The filled diamond marks `Order` as the owner of its line items.

### Where does payment processing happen?

Four components are enough to explain the overall design. In this example the web user interface (UI) calls the backend through its application programming interface (API). The backend communicates with the database and the external payment gateway.

```mermaid
flowchart LR
    UI[Web UI] --> API[API / Backend]
    API --> DB[(Database)]
    API --> Gateway[External Payment Gateway]
```

The team can see where the external integration occurs without inspecting the internal structure of any class.

### When to draw a diagram

Every model simplifies reality. Judge a diagram by the decision it helps the team make. UML gives the team a shared visual language, so draw a diagram when it helps people answer a question.

## Practice

Sketch an object diagram for order `O42` with two line items. Both refer to the same product, `P7`. Give each line item a distinct identifier and a quantity.

> [!question]- Check your answer
> You should see one order, two separate line items, and one shared product. Each line item links to exactly one product. The multiplicity at the product end allows both items to reference the same instance.

---

[[02_Software_Architecture_Decomposition_And_Object_Oriented_Design|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[04_Software_Architecture_Modeling_And_Analysis|Next lesson]]
